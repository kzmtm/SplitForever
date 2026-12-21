"""Verify the bundled x86 DLL in an isolated 32-bit process, outside TMForever."""
import os, hashlib, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parent
EXPECTED='542ba8368523e98547f0b0295e98a8babea9c02fc8e6bb50ed41d4910d7026fc'
CHECK=r"""
$ErrorActionPreference = 'Stop'
if ([IntPtr]::Size -ne 4) { throw 'Expected x86 host.' }
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class SplitCheck {
  [DllImport("kernel32.dll", CharSet=CharSet.Unicode, SetLastError=true, ExactSpelling=true)]
  public static extern IntPtr LoadLibraryW(string name);
  [DllImport("kernel32.dll", ExactSpelling=true, SetLastError=true)]
  public static extern IntPtr GetProcAddress(IntPtr module, IntPtr ordinal);
}
'@
$h = [SplitCheck]::LoadLibraryW($env:SPLIT_CHECK_FILE)
$err = [Runtime.InteropServices.Marshal]::GetLastWin32Error()
if ($h -eq [IntPtr]::Zero) { throw "LoadLibraryW failed with Win32 error $err" }
if ([SplitCheck]::GetProcAddress($h,[IntPtr]1) -eq [IntPtr]::Zero) { throw 'Ordinal 1 unavailable.' }
Write-Output 'PASS: Windows loaded the x86 DLL and resolved ordinal 1.'
"""
def verify():
    dll=ROOT/'SplitForever.dll'
    if hashlib.sha256(dll.read_bytes()).hexdigest()!=EXPECTED:
        raise ValueError('SplitForever.dll does not match the 0.5.0 build. Extract a fresh copy.')
    windows=Path(os.environ['SystemRoot'])
    folder='SysWOW64' if (windows/'SysWOW64').is_dir() else 'System32'
    host=windows/folder/'WindowsPowerShell/v1.0/powershell.exe'
    result=subprocess.run([str(host),'-NoProfile','-NonInteractive','-Command',CHECK],
            cwd=windows,env=dict(os.environ,SPLIT_CHECK_FILE=str(dll)),timeout=30,
            stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    log=result.stdout.decode(errors='replace')
    print(log)
    if result.returncode or 'PASS:' not in log:
        raise RuntimeError('32-bit DLL check did not pass. Leave SplitForever disabled and use Direct in Setup.cmd.')
if __name__=='__main__':
    verify()
