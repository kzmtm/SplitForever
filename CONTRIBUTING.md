# Maintaining the beta

Run the tests from the app directory with `python -m unittest -v`. Use Python 3.12 with Tk. Tests exercise the local server, map matching, simulated windows and recording logic. Windows must still be tested with TMUF and a real recording.

From the repository root run `python tools/package.py`. The script builds a tester ZIP and SHA-256 checksum under dist, extracts the ZIP into a temporary folder, then runs the bundled tests. Only the Windows installer, application, tests and tester documentation enter the package. The wizard installs optional dependencies when the tester selects them.

The checked-in DLL is the freestanding x86 bootstrap. From the repository root, rebuild it on Linux with `sh app/native/build.sh` using GCC with 32-bit support and GNU binutils with i386pe. Compare the output with the hash in app/verify.py. Investigate changes before updating a hash. That script also verifies the Windows loader and ordinal using 32-bit PowerShell.

For future releases update the build number, channel and tests together. Use a fresh tag for each distributed build. Keep the repository private throughout closed testing. Only invite testers you intend to give repository access. GitHub's automatic source archives are distinct from the packaged Windows installer.

Do not commit local databases, configuration, debug logs, private IDs, recordings or access tokens. No public distribution license is included in this beta.
