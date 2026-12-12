Risky's Revenge PC Fixes 1.2
============================

An unofficial fan patch for Shantae: Risky's Revenge - Director's Cut (Steam, PC).
It fixes three complaints about the PC version and adds quick transforms:

  1. Jump on the Accept button
     The game refuses to let JUMP share a button with menu Accept (INTERACT),
     so you can't have the classic "A jumps and confirms" layout. Now you can.

  2. Map button
     One button opens the map directly and closes it again.
     RT on a gamepad, M on the keyboard. Start still opens the item screen.

  3. Widescreen
     No more 4:3 side bars: you see more of the level left and right, nothing
     is stretched, and the HUD sits at the screen edges. Rooms narrower than
     the screen are centred with black bars. Menus and the inventory keep
     their original layout.

  4. Quick transform
     Hold DANCE and press a direction on the d-pad to transform at once:
     Up = Monkey, Down = Elephant, Left/Right = Mermaid (forms you have
     unlocked only). Dancing works as before otherwise.

No game files are included: the patcher changes your own copy of the game.
You need the game from Steam.


Install
-------
1. Close the game.
2. Run RiskysRevengeFixes.exe and choose 1 (all fixes) or 2 (without widescreen).
   The patcher finds the game through Steam. If it can't, drag
   RiskysRevenge.exe onto the patcher, or copy the patcher into the game's
   "executable" folder (Steam > right-click the game > Manage > Browse local files).
3. Start the game and set up:
   - Widescreen: Options > Screen Mode: Stretch (Stretch now means widescreen).
   - Jump on Accept: Options > Control Config: JUMP = A, INTERACT = A, CANCEL = B
     (or whichever buttons you like).
4. Restart the game for widescreen to take effect.

The original exe is saved next to it as RiskysRevenge.exe.bak.

Python users can run rr_fixes.py instead (Python 3, no extra packages):
    python rr_fixes.py                       (menu)
    python rr_fixes.py --install             (all fixes)
    python rr_fixes.py --install --no-widescreen
    python rr_fixes.py --install --map-button LB --map-key TAB
    python rr_fixes.py --uninstall


Uninstall
---------
Run the patcher and choose 3, or in Steam use
Properties > Installed Files > Verify integrity of game files.


Notes
-----
- Made for the Steam release. Other versions are detected and left untouched.
- A Steam update or "Verify integrity" puts the original exe back; just run
  the patcher again.
- The patcher can be run again any time (for example to change the map
  button); it always starts from the original exe.
- Widescreen works with any window shape that is wider than 4:3.
- Not affiliated with WayForward. Shantae is a trademark of WayForward.


Changes
-------
1.2  Widescreen: cutscene black bars now reach both screen edges.
     New: quick transform (hold DANCE + d-pad).
1.1  Widescreen: fog and screen fades now cover the whole screen, not just
     the middle 4:3 part.
1.0  First release.
