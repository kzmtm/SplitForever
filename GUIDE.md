# SplitForever player guide

[Installation and launch modes](INSTALL.md) · [Feature overview](README.md)

Press **F3** for the top bar. Hover to preview, click to pin and click the pinned tab to collapse it. Choose **Window** to drag the menu by its title and resize it by its lower-right corner. Double-click the title to reset it. **Top bar** restores the dropdown layout.

Choose **Kacky maps → Eject maps** to keep browsing independently of F3. Drag or resize the separate window. **Dock in F3** returns the browser with its search and selection.

## Kacky maps

Open F3 → Kacky maps. **All** and **Edition** are selected on first use. Records and edition membership load in the background. Public maps are cached in hunting-maps.json for a day. Refresh updates the catalogue and any configured profile. KK ? means the edition has not been matched yet. Unknown means the profile has no confirmed status. Unknown maps stay out of Finned, Unfinned and the wheel.

- Choose **Unfinned** and **Most finishers** to see the most widely finished maps you still need. Use **Then** to break ties by playtime, edition or another statistic.
- Choose **All**, **Unfinned first**, then **Most finishers** to keep completed maps visible below unfinished ones.
- Choose **Edition**, then **Worst placement** to order maps within each edition by personal rank. Missing values sort last. Use Filters → Reset all to restore defaults.

To check Medal, save Medal window capture, reopen F3 → Capture, start a recording and choose **10s test with F3 open**. Leave F3 open until the countdown ends. Review the saved clip for F3, stats, keys and the countdown. Switch tabs halfway through and check that the menu disappears when you close it. If it fails, use F3 → Settings → Export log. The recording diagnostics track window readiness, refresh failures and copy recovery without storing frames.

The compact stats panel removes the gear, RPM gauge and unlimited-time message. Timed rounds show the remaining clock in the header. Music and docked inputs move up automatically.

## Automatic map checks

**F3 → Settings → Auto-link maps** is on by default. SplitForever checks each new visit, including solo play. A live GBX UID takes priority. Without a live UID, regular maps use a unique exact title from maps.sqlite3, including capitalization and formatting. Online Kackiest Kacky titles also use your cached hunting list and preserve the sign of the map number. Use Load stats once with your hunting player ID and save F3 to populate that list. The local check requires no network requests. A profile refresh rechecks the current map.

**TOTAL** shows verified UID time. **TOTAL ~** includes time from visits matched by title. Same-name edits can fool title matching, so those visits are saved separately in title_visits and excluded from verified totals and finish counts. A live UID is retried every four seconds. If it arrives or you confirm a GBX, only the current visit moves into the verified record. This can make TOTAL smaller than the estimate. Previous title-only visits remain separate.

If no UID or unique match exists, use **F3 → Select GBX** once for the exact version. Unlinked visits without a match are discarded on leaving the map. Turn off Auto-link maps to use only live or manually confirmed UIDs.

## If only the inputs are missing

Press F3 and choose **Dock inputs** at the bottom, then **Save & close**. This enables the four keys and draws them below playtime and playback on the same HUD. It preserves capture preferences and the old independent position. If the button says **Separate inputs**, the keys are already docked. Choose that button to move the inputs independently again. Input size still works while docked, up to the width of the main panel.

When upgrading with Medal window capture enabled and no saved docking choice, enabled keys start docked. Other profiles keep independent positioning. Leave **Restore both overlays** unchecked during a normal upgrade.

## If F3 opens but the racing panels are missing

Use **Show both panels** at the bottom of F3, then **Save & close**. This shows stats and inputs in floating windows, enables borderless mode and disables both capture presets and embedding. It keeps your positions, colors and statistics. If Windows cannot release a game child window immediately, restart TMUF after saving. For a position reset only, use Ctrl+Shift+F10.

You can also choose **Restore both overlays** on the setup wizard's components page with the old HUD closed. Keep it unchecked for a routine update. While using floating panels, Medal game recording can miss them. If you try Medal window capture again and the panels disappear, use Show both panels to return to floating mode.

## Saving the HUD across restarts

The installed HUD saves both panel positions, sizes, visibility, colors and capture preferences in %LOCALAPPDATA%\SplitForever\settings.json. The previous valid file is kept as settings.bak. The HUD saves after a drag, checks for layout and capture changes every 0.4 seconds while F3 is open, and writes on Save & close. Close F3 to commit text fields and activate Medal. Preview demo never writes preferences.

Ctrl+F10 refreshes the windows and retries Medal attachment while preserving the saved layout. Ctrl+Shift+F10 resets positions, sizes and visibility to defaults. A temporary window size at startup no longer rewrites the preferred position. Floating mode leaves the normal embedding preference untouched. Recovery mode saves explicit edits and keeps untouched layout groups. A layout overwritten before this update may need to be arranged again once.

The HUD still needs its launcher after a reboot. Saving settings does not start a Windows background service.

## F3 → Colors

Select a swatch and use Pick color or enter a six-digit hex color and click Apply hex. The preview and racing panels update immediately. Press F3 to save. Undo changes restores the palette from when you opened F3. Defaults restores the original theme. The menu retains its own colors for readability.

Choose individual colors for left, right, gas, brake, idle keys and key labels. The same direction colors apply to smooth steering fills. Customize the background, cards, text, accent, secondary text and warning colors for the stats and music panels.

## Independent inputs and playtime

Open F3 → Settings → Layout & inputs. Drag the four keys separately from the playtime HUD while F3 is open. The input slider adjusts only the keys, from 50% to 250%. The main slider adjusts the stats and music. Hide either panel independently. Reset to bottom right moves the keys back into view. Ctrl+F10 refreshes both panels. The input window stays floating in both capture presets.

**Gas and brake** default to ↑ and ↓. Auto combines the game actions with the two configured keys, even while steering smoothly. Choose Keyboard to use only those two keys for the pedals. Game uses the original telemetry. Triggers uses RT and LT on the first connected XInput controller. Steering has its own setting.

The Left, Right, Gas and Brake fields in Settings double as keyboard bindings. Left and Right default to ← and →. For WASD use A, D, W and S respectively. Use arrows, cursor names, a single letter or digit, Space, Shift, Ctrl, Alt, Enter or Num0 through Num9. F3 must be closed, the game focused and a driving frame active for the fallback. Physical input checks only affect the tiles. They are excluded from the debug log. The demo uses simulated input.

## F3 → Capture

In Medal mode F3 opens a mouse-operated menu that keeps the game in focus. Click an entry to type and click a blank part of the menu to return focus to TMUF. If the game traps your pointer, press F3 to close it and Shift+F3 to open the normal focused menu. Either way, SplitForever requests a repaint of the attached HUD copies during menu use. When **Include F3 menu in Medal clips** is checked, the game also receives a read-only copy of the visible F3 controls. Test by recording a short clip with F3 open for five seconds.

Medal copies stay attached when F3 opens and closes. The interactive settings window stays separate. The recording copy refreshes up to ten times a second and closes with F3. It masks the player ID and Discord application ID fields and the sync folder path. The rest of the visible menu can appear in clips. Desktop recording can show all fields. Desktop recording can include the menu. The copies reuse unchanged items and match the visible input sample. During F3 the game child windows are raised and repainted without taking focus. A brief gap in foreground detection during switching is tolerated. Switching to another app still hides the floating panels.

Switching presets takes effect on Save & close. Both presets keep the live panels floating and respect your current borderless preference. Use windowed or borderless TMUF. Exclusive fullscreen can hide floating windows. With Medal enabled, SplitForever waits for a stable game window and draws separate copies behind the live panels. Ctrl+F10 retries only the copies. If attaching fails, the live HUD continues. Disable Medal if you see duplicated edges or reduced performance.

### Medal window capture (experimental)

1. Enable F3 → Capture → Medal window capture. Press F3 to save and request attachment in the current TMLoader or Direct session. Floating and Recover HUD intentionally keep both windows separate.
2. Keep Medal on Game Recording. Go to Medal Settings → Advanced → Advanced Recording, then enable Force Window Capture. Use borderless mode. If needed, try Advanced Window Capture. Medal may change setting names between releases.
3. Open F3 → Capture again and check the last copy status. The music panel shares the stats window. Failed copies can leave panels missing from clips. Check that **F3** appears in the copy status. Detached Kacky maps, native dialogs and standalone popup lists stay separate.
4. Start a recording. Select Save & show 10-second test. Steer and accelerate, save a clip and check the actual video for both the countdown and the keys. The marker only tests visibility. SplitForever cannot inspect the recording.
5. If clips stutter or panels are missing, turn off the preset and save. This uses Windows child windows, so results depend on the recording backend. It does not draw directly into the Direct3D frame.

References for the Medal setting
- https://github.com/TwinkieTweaks/TwinkieForever#medaltv
- https://support.medal.tv/support/solutions/articles/48000922110
- https://support.medal.tv/support/solutions/articles/48001171330

### Optional desktop capture

Desktop capture uses your floating panels without creating game-window copies. Press F3 to save. The recorder must already be configured to capture that display.

1. In Medal for Windows open Settings → Screen Recording. Turn off Switch to Game Recording on Launch. From the recording dropdown choose Desktop and select the display with TMUF. Click Start Recording.
2. Select F3 → Capture → Save & show 10-second test in SplitForever. The menu closes and a countdown appears. Save a short clip and check the countdown, stats and inputs in playback.
3. Stop Desktop Capture when done. Review your clip before sharing it, since a whole-monitor recording can include other apps, notifications, media titles and F3 settings.
4. For Streamable, upload the saved video with the HUD visible. Existing clips recorded without the HUD cannot gain it from this update. OBS Display Capture is another option.

SplitForever does not start a recorder, upload files or change Medal settings. The countdown tests visibility only. Game-only capture may omit the HUD because it is a separate Windows layer. See https://support.medal.tv/support/solutions/articles/48001263799/ for the Medal controls.

## Restore a missing overlay

Close the old HUD, game and loader before updating. Use the setup wizard → TMLoader and leave the wizard open when launching the game. Use windowed or borderless mode. The installer checks that both the console and windowed Python runtimes can start Tk and import the installed HUD.

- In the game press Ctrl+F10 to refresh the windows. Press Ctrl+Shift+F10 only if you want to reset your layout. This shortcut requires the HUD process to be running. It also brings an open F3 window forward.
- If nothing appears, close the game, disable SplitForever in TMLoader, start one game and wait for the main menu. Click Recover HUD on the start page of the wizard, then switch back to TMUF. This runs a separate HUD for this session, skipping optional package downloads and preserving your saved layout. Do not enable a second instance.
- If the overlay still fails to appear, use Export log on the wizard start page after closing the game. The debug.log includes startup checks and window visibility when diagnostics are enabled.

## Setup wizard

Run **SplitForeverSetup-Beta8.exe** or use **Setup.cmd** from the extracted Windows ZIP. See [installation](INSTALL.md) for Python, optional dependencies and TMLoader.

## Which version is running?

The movable F3 window header displays the HUD version. Setup installs the HUD separately in %LOCALAPPDATA%\SplitForever. The launcher DLL from 0.1.1 starts the same local HUD as 0.5.0. Choosing an older launcher entry does not roll the HUD back. Avoid the incompatible 0.1.0 DLL.

The local feed offers a single 0.5.0 launcher or the original 0.1.1 listing in compatibility mode. Setup temporarily prioritizes its server. Click **Open TMLoader** to start the copy next to config.yaml. Use the setup wizard → TMLoader and wait for Ready before opening TMLoader. Direct, Floating and Install only do not publish a feed. If only older entries appear, check the wizard.

- **Waiting for the release list request** means the wizard has not served the list yet. Close all TMLoader windows and restart TMLoader while this wizard stays open. Check that Browse points to the config.yaml for that installation.
- **Release list sent** means the server delivered the catalog to a client. It cannot confirm the loader accepted or displayed it.
- **Package sent** identifies the launcher archive delivered. Already installed packages may not need a new download.

If the loader still lists only 0.1.1 and 0.1.0, select 0.1.1 after updating the HUD. Check for 0.5.0 in F3. There is no need to delete your loader database or your stats.

## F3 → Wheel

Select Kacky support during setup. Enter your hunting player ID in Settings. Open Wheel and press Refresh to update the cached unfinished maps. The date below the wheel shows when the profile was loaded. Refresh after a new finish.

- Minimum and maximum refer to the hunting leaderboard's finisher count for each map. Both endpoints count. Leave either field blank for no limit. A minimum of 50 includes a map with exactly 50 finishers. With a limit set, maps without counts are skipped and reported.
- Leave Editions blank for all. Enter a single edition, a comma-separated list or a range like 1, 3-5. Click Load selected editions if prompted, then Spin. Records load by exact map UID and are cached during this session.
- Each eligible UID gets one equal slice. Large pools show a subset of labels. The center shows the map under the arrow. No repeats excludes earlier draws for this player during the HUD session. Reset draws clears that history. F3 saves your filter settings.
- Queue winner uses the same chat permissions and signed map lookup as the browser. The spin itself sends nothing. With chat disabled the button copies the list command.
- Preview demo includes two simulated editions. Test a minimum of 50 or any other number without contacting a server.

## Music and video • off by default

1. Close the HUD. Run **SplitForeverSetup-Beta8.exe** with Music support selected once with internet access. It installs PyWinRT packages into SplitForever's private Python environment. Use Windows 10 or 11 and 64-bit Python 3.11 or 3.12.
2. Choose TMLoader or Direct on the start page and complete setup.
3. Open **F3 → Music** and enable **Show music and video on the HUD**. Press F3 again to save. For a simulated preview use **Preview demo** without installing media packages.
4. Start playback in a player or browser that shares its session with Windows. The HUD follows the session chosen by Windows and shows the title, artist or channel when available, and playback status. Use Previous, Play/Pause and Next in F3. Unsupported buttons stay disabled. The racing HUD remains click-through.

Titles can appear on stream. SplitForever saves only the on/off preference for this feature. It excludes media metadata from its diagnostics, map records and Discord presence. Turn it off to hide the panel and stop polling. If the HUD says IDLE, try playing the item again and check whether Windows shows media controls for it.

## Diagnostics • enabled by default

1. Close the existing HUD and game. Install this version with the same launcher you used before. Either **TMLoader** in setup or **Direct** in setup collects live data. Demo mode does not log.
2. Reproduce the problem. For input or timer issues, drive, steer both ways, respawn and restart. For map issues, open F3, refresh the Kacky list and hover over a map. Queue only if you actually want to send a request. The logger does not initiate any queue requests or add any game controls.
3. In **F3 → Settings** select **Export log**. A folder containing one debug.log opens. If the game or HUD closes unexpectedly, run **SplitForeverSetup-Beta8.exe → Export log** instead. It works without a running game or the optional packages. For a startup problem, export after trying the updated launcher.
4. Review the file and share only that debug.log if you want help. No automatic uploads. Do not send your settings, raw error.log, account details, or database.

The exporter merges recent HUD and setup events in UTC order into %LOCALAPPDATA%\SplitForever\Reports\<timestamp>\debug.log. It can include several sessions. Each event has a random session tag. The original debug.log and setup.log each rotate around 2 MiB and retain one previous file. Exported copies remain until you remove them.

The report includes software versions and startup stages, window and monitor dimensions, reported exclusive state when available, borderless attempts, map UIDs, clocks, respawns, sampled in-game driving actions, Kacky/TMX response codes and counts, jukebox row IDs and numbers, Discord connection state, and structured errors. It does not include screen images, chat, physical keystrokes, player IDs, credentials, Discord application IDs, or raw web responses. Controls are sampled at up to five changes per second in the focused game. Very brief inputs may be missed. F3 → Settings → Diagnostics turns off detailed HUD telemetry after saving. Setup, session boundaries and errors still log.

An unexpected HUD termination can leave a running marker. The next launch notes that no clean stop was recorded. A missing stop is a clue, not proof of a crash. The HUD records the game exit code when Windows makes it available. There are no native crash dumps. Failures before Python starts cannot be captured by this logger. For those, save the launcher error message separately.

## Automatic windowed fullscreen

Borderless fullscreen is on by default. Launch through **TMLoader** in setup, select 0.5.0 in TMLoader, and keep the game focused until the menu appears. After the window settles, the HUD removes the border and fills the monitor containing TMUF. Windows may briefly show the original window first. This also works when the HUD starts in direct mode.

If Windows reports exclusive Direct3D fullscreen with the game in front, SplitForever attempts Alt+Enter once. If the overlay stays hidden, press **Alt+Enter** once in the game to enter windowed mode and wait a couple of seconds. If needed, select windowed mode once in the TMUF launcher. The program leaves the game's graphics configuration and your desktop resolution alone. The game's internal render resolution may differ from the monitor size.

**Ctrl+F11** toggles the setting with the menu closed and saves the preference. Alternatively open **F3 → Settings → Borderless fullscreen on launch** and save. Turning it off restores the previous framed window if SplitForever resized it. It does not automatically reenter exclusive fullscreen. To return to exclusive mode, disable the option before pressing Alt+Enter. If the game repeatedly reverses the resize, automatic sizing pauses to prevent flicker. Switch the option off and back on to retry.

Window handling has been tested with simulated window states. Windows-specific behavior and HUD visibility still need a live TMUF check.

## F3 controls

Open Settings and enter the numeric pid from your Kacky hunting profile. Select **Load stats**, then **Kacky maps**. A fresh headless Edge window reads the rendered public player and all-edition records tables. The map list is cached locally. Refresh after new finishes. If the site is unavailable the last good list remains. Missing means unfinished on that hunting profile, independent of local GBX downloads.

- Choose **All**, **Finned** or **Unfinned**. Toggle **★ Favorites** independently. Status comes from your cached hunting profile.
- Open **Filters** and enter editions such as 1, 3-5. Leave fields empty for no restriction. Apply loads uncached editions through Edge and checks UID and signed number. Numeric limits are inclusive. You can combine placement, global finishers, verified local minutes and local finishes. Unknown counts are excluded from bounded searches.
- **Sort** includes best and worst personal placement, global finisher count, verified local playtime and finishes, WR duration and author. Missing values sort last. Placement starts at 1 and automatically selects Finned. Switching to Unfinned or All clears placement restrictions. Filters → Reset all clears the search and constraints. Applied filters stay in memory when you close F3 during the session.
- For example, choose Unfinned, enter 3-5 in Editions and 76 as the minimum finishers, then Apply and sort by Most playtime.
- Search by number, name or author. Type -200 to narrow to the negative map. Click the star to save a favorite by player ID and map UID. Hover a row to inspect the preview on the right. Hover requests begin after 380 ms.
- WR, holder and finisher count come from the hunting records table. The server's public player ID identifies personal finishes on each individual map. A missing map shows zero hunting finishes according to the last profile refresh. A dash means unavailable. The site can change, and some maps have no public TMX screenshot.
- Local playtime, local finishes and respawns are kept by exact UID across Windows sessions. These local numbers include all drivers using that Windows login. Local finishes start with this build and are counted once on a transition from driving to finished. Never add the local and hunting finish numbers together.
- If the HUD asks for an identity, select the current .Challenge.Gbx or use **Link Kacky UID** while playing the official version online. Confirm the exact version. A title match alone never changes verified totals. Pending counts are lost when leaving an unlinked visit. Session time resets on HUD exit. Countdown and frozen race clocks add no driving time. Full restarts are an optional extra count.
- Drag the HUD while F3 is open. Scale changes are live. Display inputs shows four keys with gas above brake and left/right on either side. Inactive keys are gray. Pressed keys turn mint. Smooth steering fills the active tile from below and shows its percentage. Key labels shows your configured bindings. Upgrading preserves custom labels.
- Click Steering in F3 Settings to cycle Auto, Keyboard, Smooth and Stick. Auto lights the configured keys fully when held and otherwise shows game telemetry including smooth percentages. Keyboard follows the two configured steering keys only. Smooth shows only the signed TMUF axis. Stick shows horizontal travel of the first available XInput left stick with a 6.25% neutral zone, falling back to game telemetry if unavailable. Hardware travel can differ from the game's processed steering. Pedals have their own mode. The demo uses simulated input.
- Select TMX replays on a linked map to open its replay table. Select a time to download and open the 3D viewer to choose your file. TMX lookup sends the UID to TMNF-X or TMUF-X. For Discord, enter only a public application ID to share your linked map name, TMX artwork, active session and remaining server time. Blank disables it. Never enter a token.

## Jukebox on the illustrated Kacky server

Use on a server that permits this feature. Start with chat and any old list closed. Space must be bound to chat. Leave the game in focus, the list unobstructed and the mouse still while the plugin checks pages.

1. By default **+ Queue** copies the lookup command. Enable **Send chat commands (Space)** to request the list in game. Try this with automatic sending disabled first.
2. Click **+ Queue** on a map. The HUD temporarily hides. For negative map 169 it sends `/list #–169` with an en dash (U+2013). For positive map 169 it sends `/list #169`. The clipboard uses the same format. SplitForever compares signed numbers in the Name column and reads the corresponding Id. It ignores the Author column. It verifies the target row twice and leaves the matching page open. Without a match it checks the forward arrow twice, retries incomplete pages and advances if at least three rows agree. It waits for IDs on the new page before clicking again. An unreadable target can be missed. The F8 prompt shows the page and ID. This moves the cursor and clicks the forward arrow. Escape cancels during scanning. Switching away or changing maps cancels the operation.
3. The default confirmation shows the proposed row for ten seconds. Keep the list open. Press **F8** to reread the row and send /jukebox followed by that ID. Press Escape to cancel. With **Auto-send verified /jukebox row** enabled the second command is sent on a stable match without F8. Also enable **Click map name to request queue** for a single click on the name. Stars are separate.
4. A signed map number, its GBX UID and the current server list ID are different identifiers. If the matching row is 001, SplitForever uses `/jukebox 1`, even for map #–169. IDs are never reused across searches. The search accepts IDs 1–650 inclusive, with at most 44 pages. On page 44 only IDs 646–650 qualify. The search ends when there is no recognized next page, the layout is uncertain or a row matches. Long searches take time.
5. The recognition model uses the illustrated server layout and character samples. Different colors, fonts, layouts, overlays and game resolutions may cause a miss or wrong match. Check the prompt first. The plugin processes visible game-window pixels in memory locally during a request. It never stores or uploads captures. A sent command does not guarantee the server accepted the request. If recognition fails, read the Id beside the exact signed name and manually type /jukebox followed by the numeric ID while the list is open.

## Files and verification

- %LOCALAPPDATA%\SplitForever\maps.sqlite3 stores lifetime totals, local finishes and favorites. Back it up with the HUD closed. This update adds tables without replacing existing map data. settings.json stores configuration. hunting-<pid>.json stores public profile results.
- **Run tests** runs the automated suite. Tests cover counters, migration-compatible tables, profile parsing, signed controls, ID limits, simulated 44-page navigation, cancellation and the DLL package. The recognition templates were calibrated and checked on 35 rows across the three provided screenshots. Those checks do not establish performance on new screenshots. Live TMUF embedding, networking, chat delivery and page clicks need Windows validation.
- To uninstall, disable the mod, close the game and TMLoader, finish the local feed console and remove the extracted folder. Preserve the stats file before removing the installed folder. From the source repository root, rebuild the bootstrap with sh app/native/build.sh on Linux with GCC -m32 and GNU binutils i386pe. verify.py checks the distributed binary hash.
- Reference implementations and data sources include Tomashu's TMLoader, AroPix/ForeverRPC, SuperKulPerson/TMFDisplay (including TMFDisplay Inputs), https://kackiestkacky.com/hunting, https://api.mania.exchange/methods/43 and https://docs.xaseco.org/commands.php. The UI and local counters are independent of those projects.

## Cloud sync on two PCs

Enable sync only in the live HUD. Back up %LOCALAPPDATA%\SplitForever before testing. Use a fresh, private folder in OneDrive or Google Drive for desktop, available offline on both PCs. Your drive account controls access. The public Kacky Hunting player ID selects a profile. SplitForever never requests a Kacky password.

1. On PC 1 open F3 → Settings, enter your numeric Kacky player ID and save with F3.
2. Reopen F3 → Cloud → Choose folder. Select the private folder. Choose Yes to import this PC's existing confirmed totals if they belong to you. Earlier versions recorded all players together. Choose No on shared computers.
3. Click Sync now. Wait for the drive app to finish uploading. Folder checked only confirms local file access.
4. On PC 2 repeat the steps using the same ID and same synced folder. Choose No if you already copied the first PC’s history. Import only independent histories. After the drive finishes downloading, use Sync now or wait about 30 seconds. The panel should report one other PC.

The folder holds one JSON snapshot per PC in SplitForever/<player ID>. It contains the player ID, a random device ID, confirmed map UIDs, playtime, respawns, finish counts and favorite changes. Anyone with access to the folder can read or modify these files. No passwords, logs, key presses, titles or screens are uploaded by SplitForever. Keep the folder private.

Each device contributes its own totals. Repeated syncs do not add the same snapshot twice. Simultaneous favorite edits resolve by change counter, then device ID. Session counters and provisional title matches stay local. Official rankings, records and other online stats still come from their original services.

After linking, this PC uses maps-<player ID>.sqlite3 in the local SplitForever folder. The original maps.sqlite3 remains untouched by imports. Do not copy a linked database between PCs or put it in the synced folder. Each PC needs a distinct device ID. Use one HUD at a time on each PC.

Offline play stays saved locally. Sync retries automatically. Disconnect stops new sync jobs on this PC and keeps the local profile and cached totals. An in-flight transfer may complete. Disconnect all PCs before deleting cloud files. Reconnect to the same folder to resume.
