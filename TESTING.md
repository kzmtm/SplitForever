# Beta test card

Record the Windows version, game build, screen resolution, display scaling, launcher mode and F3 version. Mark each row Pass, Fail or Skipped.

| Check | Expected result |
| --- | --- |
| Single EXE | Double-click SplitForeverSetup-Beta8.exe. Verify the wizard opens, the demo works and exiting cleans up the temporary files. |
| Clean install and update | Setup opens from a folder containing spaces. An update retains the old configuration and map totals. |
| Launcher | TMUF starts with a single HUD. TMLoader lists 0.5.0. Finish session removes only the temporary entry. |
| Timing | Restart a run and respawn. No time accumulates during countdown. Map A and map B retain distinct records. |
| Inputs | Up, Down, Left and Right light the right tiles. Analog steering fills proportionally. |
| Layout | Move panels, adjust colors and scale, close F3 and restart the game. Settings persist. |
| Maps | All opens in edition order. Test completed and unfinished maps, signed numbers, sorting, favorites and reset. |
| Wheel | Check a known unfinished map against edition and finisher limits. |
| Jukebox | Start in clipboard mode. Check a negative map, positive map and multi-page match. No wrong IDs should be sent. |
| Capture | Record during driving, opening F3, the ten-second marker and closing F3. Compare what you see in game with the saved video. |
| Music and Discord | Test only if enabled. Check that pausing and changing maps update the displayed details. |

For a failure, include the smallest reproducible sequence, expected and actual behavior, and frequency. Export a log from F3 or setup if useful. Redact personal information first.
