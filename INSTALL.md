# Installing SplitForever on Windows

## 1. Check Python

Use 64-bit Python 3.12 with Tcl/Tk and the Python launcher. Python 3.11 also works. The installer looks in the standard per-user and all-user Python installation folders. For a custom Python location, use the ZIP below.

[Get Python for Windows](https://www.python.org/downloads/windows/) or paste this command into PowerShell or Command Prompt.

```powershell
winget install -e --id Python.Python.3.12
```

Open a new terminal and run `py -3.12 -m tkinter`. A small test window confirms Tk is available. Close it before continuing.

## 2. Download the installer

[Download SplitForeverSetup.exe](https://github.com/kzmtm/SplitForever/releases/download/v0.5.0-beta.6/SplitForeverSetup.exe) from the [0.5.0 Beta 6 release](https://github.com/kzmtm/SplitForever/releases/tag/v0.5.0-beta.6). Save it somewhere you can find again. Double-click it to open the setup wizard. It includes the HUD, launcher and test suite. Python is separate.

The installer and DLL are unsigned. To check your download, open PowerShell in the download folder and compare the result with **SHA256SUMS.txt** on the release page.

```powershell
Get-FileHash .\SplitForeverSetup.exe -Algorithm SHA256
```

**ZIP option** — Download [SplitForever-0.5.0-beta.6-Windows.zip](https://github.com/kzmtm/SplitForever/releases/download/v0.5.0-beta.6/SplitForever-0.5.0-beta.6-Windows.zip). Choose **Extract All**, open the extracted folder and run **Setup.cmd** beside **app**. GitHub’s automatic source archives are intended for developers. The DLL alone cannot install the HUD.

## 3. Choose a launch mode

### TMLoader

1. Run [TMLoader](https://tomashu.dev/software/tmloader/) once. Close TMUF, TMLoader and any previous SplitForever session.
2. In setup choose **TMLoader → Next**. Check the path to `config.yaml`. For portable installations, browse to the file beside the TMLoader executable.
3. Choose optional features and click **Install and start**. Kacky support requires Edge. Music uses Windows media sessions. Both can download Python packages. Clear both boxes for a core installation without package downloads.
4. Wait for **Ready** and click **Open TMLoader** in the wizard. Enable **SplitForever** under Products and start TMUF in windowed or borderless mode.
5. Leave the wizard open while playing. It serves the launcher locally at `http://127.0.0.1:48763/`. When finished, close TMUF and TMLoader, then click **Finish session**. This removes the temporary entry if setup added it.

Reopen the installer when you need the local feed again. If the mod is missing, close TMLoader, finish the session and verify the configuration path. Retry with the compatibility listing if needed. That listing displays 0.1.1 but starts the current HUD.

### Direct mode

Leave SplitForever unchecked in TMLoader. Start one TMUF client and wait for the main menu. Run the installer and choose **Direct → Next → Install and start**. Try **Floating** if the embedded panels disappear. Avoid starting two HUDs.

### Preview or update only

Choose **Preview demo** to explore the controls with sample data, or **Install only** to update the local files without launching the HUD.

## 4. Set up the HUD

Press **F3**. Hover to preview a section or click to pin it. **Window** shows the movable layout and version. Open **Layout & inputs** to adjust the panels. Press F3 again to save. For a missing HUD, press **Ctrl + F10** or try **Recover HUD** in the wizard.

## Updating and removing

Close the game and finish the wizard session. Back up `%LOCALAPPDATA%\SplitForever` before installing a new build. Run the new installer with the same launch mode. Existing stats and settings stay in that folder.

To remove the plugin, disable it in TMLoader, close the game and loader, and finish setup. Remove the installer or extracted ZIP folder. Only delete the local SplitForever folder if you intend to erase your settings and stats. Disconnect sync on each PC before deleting shared files.

[Full guide](GUIDE.md) · [Troubleshooting and issues](https://github.com/kzmtm/SplitForever/issues)
