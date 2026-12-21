import unittest, threading
from types import SimpleNamespace as Obj
from unittest.mock import AsyncMock, Mock, patch
from nowplaying import Player, Track, inspect_session, dispatch

class MediaTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.props=Obj(title='Music\n🎵',artist='',subtitle='Video channel',album_artist='')
        self.controls=Obj(is_play_enabled=True,is_pause_enabled=True,is_previous_enabled=False,
                          is_next_enabled=True,is_play_pause_toggle_enabled=False)
        self.info=Obj(controls=self.controls,playback_status=4)
        self.session=Obj(source_app_user_model_id='browser',get_playback_info=lambda:self.info,
                         try_get_media_properties_async=AsyncMock(return_value=self.props),
                         try_pause_async=AsyncMock(return_value=True),try_play_async=AsyncMock(return_value=True),
                         try_skip_next_async=AsyncMock(return_value=True),try_skip_previous_async=AsyncMock(return_value=True),
                         try_toggle_play_pause_async=AsyncMock(return_value=True))
        self.manager=Obj(get_current_session=lambda:self.session)
        self.stop=threading.Event()

    async def test_metadata_and_pause(self):
        track=await inspect_session(self.session)
        self.assertEqual((track.status,track.title,track.artist),('PLAYING','Music 🎵','Video channel'))
        self.assertTrue(await dispatch(self.manager,track,'toggle',self.stop))
        self.session.try_pause_async.assert_awaited_once()
        self.info.playback_status=5
        paused=await inspect_session(self.session)
        self.assertTrue(await dispatch(self.manager,paused,'toggle',self.stop))
        self.session.try_play_async.assert_awaited_once()

    async def test_skip(self):
        track=await inspect_session(self.session)
        self.assertFalse(await dispatch(self.manager,track,'prev',self.stop))
        self.assertTrue(await dispatch(self.manager,track,'next',self.stop))
        self.controls.is_previous_enabled=True
        self.assertTrue(await dispatch(self.manager,await inspect_session(self.session),'prev',self.stop))
        self.session.try_skip_previous_async.assert_awaited_once()

    async def test_stale(self):
        track=await inspect_session(self.session)
        self.session.source_app_user_model_id='different'
        self.assertFalse(await dispatch(self.manager,track,'next',self.stop))
        self.session.source_app_user_model_id='browser'
        self.props.title='New video'
        self.assertFalse(await dispatch(self.manager,track,'next',self.stop))
        self.stop.set()
        self.assertFalse(await dispatch(self.manager,await inspect_session(self.session),'next',self.stop))
        self.session.try_skip_next_async.assert_not_awaited()

    async def test_idle_and_toggle(self):
        self.assertEqual((await inspect_session(None)).status,'IDLE')
        self.controls.is_pause_enabled=False
        self.assertFalse((await inspect_session(self.session)).action)
        self.controls.is_play_pause_toggle_enabled=True
        self.assertTrue(await dispatch(self.manager,await inspect_session(self.session),'toggle',self.stop))
        self.session.try_toggle_play_pause_async.assert_awaited_once()

    def test_disabled(self):
        with patch('nowplaying.threading.Thread') as thread:
            p=Player()
            p.set_enabled(False)
            thread.assert_not_called()
            p.set_enabled(True)
            old=p.stop
            p.set_enabled(False)
            p.publish(old,Track(title='stale'))
            self.assertTrue(old.is_set())
            self.assertEqual(p.state,Track())

    def test_demo(self):
        p=Player(True)
        p.set_enabled(True)
        p.command('toggle',p.state)
        self.assertEqual(p.state.status,'PAUSED')
        p.command('next',p.state)
        self.assertEqual(p.state.artist,'Demo video')
        p.command('prev',p.state)
        self.assertEqual(p.state.artist,'Demo music')
        p.set_enabled(False)
        self.assertEqual(p.state,Track())
