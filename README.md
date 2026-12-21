# SplitForever 0.5.0 Beta 1

A private Windows playtest for TrackMania United Forever. SplitForever shows driving time, respawns, inputs and optional music playback over the game. Press **F3** to configure the HUD, browse Kacky maps or spin the no-fin wheel.

## Start playing

1. Download **SplitForever-0.5.0-beta.1-Windows.zip** from the private prerelease. Extract everything into a new folder. Keep **Setup.cmd** beside **app**.
2. Install [64-bit Python 3.12](https://www.python.org/downloads/windows/) with the launcher and Tcl/Tk if needed. Use windowed or borderless TMUF. Close older HUD sessions before upgrading.
3. Double-click **Setup.cmd**. **Preview demo** lets you check the layout without opening TMUF. For game testing choose a mode below.
4. Press **F3** and check for **0.5.0 Beta 1**. Open **Layout & inputs** to move or resize the panels. Save by pressing F3 again.

| Mode | How to launch |
| --- | --- |
| Direct | Leave SplitForever unchecked in TMLoader. Start one TMUF client, then select Direct and Install and start. |
| TMLoader | Run the loader once, close it and TMUF, then choose TMLoader in setup. Confirm the loader config path. Wait for Ready, open TMLoader and select SplitForever 0.5.0. Leave setup open. Close both programs before choosing Finish session. |
| Floating | Use the Direct steps with Floating selected if a window disappears. |

Optional Kacky support downloads packages and uses Microsoft Edge. Music uses Windows media sessions. Clear both options for an offline HUD installation. The unsigned x86 DLL launches the local HUD. TMLoader setup runs a DLL check and temporarily serves the launcher on the loopback interface. Direct mode can run without the DLL.

## What to test

- Change maps and return. Confirm that countdowns pause the timer and the right totals return. **TOTAL ~** means a title match is provisional. Use Select GBX for an exact match.
- Try **Kacky maps → All → Edition**, then **Unfinned first → Most finishers**. Personal status needs a hunting player ID. A public map without a matching result shows Unknown.
- Try the jukebox only on permitted servers. Start with chat sending off. Verify the copied search command before trying F8 confirmation. The optional page scanner reads the game area and moves the mouse. Esc cancels a scan.
- Record a short Medal clip. Use **F3 → Capture → 10s test with F3 open**. Look for uninterrupted overlays in playback. Capture remains experimental.

## Report a problem

Open a private issue using **Beta report**. Include the build, launcher mode, display mode and steps. Review exported logs or clips before sharing. Never include credentials, your settings file, a full database or other players' private messages.

## Local data and rollback

Settings, favorites, cached maps, diagnostics and time records are under `%LOCALAPPDATA%\SplitForever`. Back up this folder with the game and HUD closed before testing. Setup reuses existing data. To stop using the beta, close the game and wizard session, disable the launcher in TMLoader and stop launching the HUD. To roll back, reinstall your previous build and restore your backup if needed.

The HUD reads game telemetry. Optional online features contact Kacky Hunting and TrackMania Exchange. Discord presence is optional. Reports are exported locally and are never submitted automatically.

[Full guide](GUIDE.md) · [Beta checklist](TESTING.md) · [Release notes](CHANGELOG.md)
