# SplitForever

**A input + grinding stats HUD and Kacky map browser for TrackMania United Forever on Windows.**

See how much driving time you’ve put into a track, show your steering inputs on stream, and pick your next unfinished Kacky map without leaving the game. Press **F3** to open the menu.

**[Download SplitForever 0.5.0 Beta 8 for Windows](https://github.com/kzmtm/SplitForever/releases/download/v0.5.0-beta.8/SplitForeverSetup-Beta8.exe)** · [Installation](INSTALL.md) · [ZIP and checksums](https://github.com/kzmtm/SplitForever/releases/tag/v0.5.0-beta.8)

Run the supplied installer or extract the Windows ZIP and open Setup.cmd. In **F3 → Settings**, enter your Hunting ID and click **Load stats**. Check the finished and unfinished counts below the field.

**Medal test** — Under **F3 → Capture**, enable **Medal window capture** and **Include F3 menu in Medal clips**. Press F3 to save, reopen it and record the open-menu test.

Use Windows 10 or 11, 64-bit [Python 3.12](https://www.python.org/downloads/windows/) with Tcl/Tk, and windowed or borderless TMUF. The installer is unsigned. Capture support is experimental.

![SplitForever’s F3 menu showing the detachable Kacky browser with demo maps and filters](docs/maps.png)

## Your first session

1. Install [Tomashu’s TMLoader](https://tomashu.dev/software/tmloader/) and run it once. Close it and TMUF.
2. Run **SplitForeverSetup-Beta8.exe**. Select **TMLoader → Next**, confirm the configuration file and choose **Install and start**.
3. Wait for **Ready**, click **Open TMLoader**, enable **SplitForever** in Products and launch TMUF. Leave setup open while you play.
4. Press **F3** and choose **Layout & inputs** to position your HUD. Press F3 again to save and close.

Prefer to try it first? Choose **Preview demo** in setup. You can also [attach directly to one running game](INSTALL.md#direct-mode) without TMLoader.

## What you can do

| Feature | How it works |
| --- | --- |
| Practice stats | Track session and lifetime driving time, respawns and finishes by map UID. Start countdowns pause the timer. |
| Input display | Show gas, brake and steering on four customizable tiles. Analog steering fills the active tile and shows a percentage. |
| Kacky maps | Browse every edition, filter by finish status, combine two sorts, save favorites and see records and TMX previews when available. Choose **Eject maps** to keep browsing with F3 closed. |
| No-fin wheel | Pick from your unfinished maps with edition and finisher limits you choose. |
| Jukebox | Copy an exact map search or enable assisted lookup on supported servers. Verify the server row before sending a request. |
| Replays | Find replays for a linked map on TrackMania Exchange and open the 3D viewer. |
| Music and Discord | Control supported Windows media sessions and optionally share map details through Discord Rich Presence. |
| Sync | Share confirmed totals and favorites between PCs through your own private synced folder. |

Hover over any of the eight sections to preview it. Click to pin it, then click again to collapse it. **Window** switches to a movable, resizable menu. **Top bar** switches back.

## Before you play

- **Map identity** — A tilde beside a total means the match is provisional. Select the current `.Challenge.Gbx` to confirm the map before leaving it.
- **Kacky** — Enter the numeric player ID from [Kacky Hunting](https://kackiestkacky.com/hunting) in Settings and load your stats. Unknown results stay out of the no-fin wheel.
- **Capture** — Check a short clip with F3 open and closed. Recorder compatibility varies. See the [capture guide](GUIDE.md#f3--capture).
- **Privacy** — The HUD reads game telemetry and saves data under `%LOCALAPPDATA%\SplitForever`. Online features contact external services. Optional jukebox scanning reads the game area and moves the pointer. Use it only where the server permits it. A public Kacky ID identifies a profile. Your cloud provider controls access to synced files.

[Player guide](GUIDE.md) · [Release notes](CHANGELOG.md) · [Report a bug](https://github.com/kzmtm/SplitForever/issues/new?template=beta-report.md) · [Contributing](CONTRIBUTING.md)

Issues are public. Include your build, launch mode and steps to reproduce the problem. Remove personal paths, account details and chat messages before posting logs or screenshots.
