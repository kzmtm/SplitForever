# Maintaining the beta

Run the tests from the app directory with `python -m unittest -v`. Use Python 3.12 with Tk. Tests exercise the local server, map matching, simulated windows and recording logic. Windows must still be tested with TMUF and a real recording.

From the repository root run `python tools/package.py`. The script builds a tester ZIP and SHA-256 checksum under dist, extracts the ZIP into a temporary folder, then runs the bundled tests. Only the Windows installer, application, tests and tester documentation enter the package. The wizard installs optional dependencies when the tester selects them.

The checked-in DLL is the freestanding x86 bootstrap. From the repository root, rebuild it on Linux with `sh app/native/build.sh` using GCC with 32-bit support and GNU binutils with i386pe. Compare the output with the hash in app/verify.py. Investigate changes before updating a hash. That script also verifies the Windows loader and ordinal using 32-bit PowerShell.

Build the Windows installer on Linux with the same toolchain. Run `python tools/package.py` followed by `python tools/installer/build.py`. The installer includes the exact ZIP and verifies its checksum before extraction. Run `python -I dist/SplitForeverSetup-Beta8.exe --verify` to test its contents. This step bypasses the native entry point. Run the EXE on Windows to check startup. Use `python tools/check_menu.py` with a graphical display to test F3.

Use a fresh release tag for each build. Update download links, build label and changelog together. Publish both Windows packages and SHA256SUMS.txt as release assets. Mark beta builds as prereleases.

Keep local databases, configuration, debug logs, player identifiers, recordings and credentials out of commits and public issues.
