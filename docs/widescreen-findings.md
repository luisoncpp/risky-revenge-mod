# Widescreen findings (side session)

- Earlier "front tiles culled ~2 tiles past 4:3" was wrong. Re-measured: front tiles draw to about ±370 world units (16:9 needs ±341). Far sky layer reached -344..+332 at the test spot → thin black strip top-right.
- Widescreen = display mode 1 (Stretch) with x factor `0x6cb1c4` = 1.0. Factor is only computed at `0x499868` (on resize/reset), not per frame.
- Level and HUD share one projection, built per draw item in `0x49f6e0` (only caller: per-item draw `0x4a03c0`, called from the render-list loop at `0x4a0754`).
- Render item: +0 mesh (vtable 0x69d690; +0x28 = CPU vertex array, stride 0x18, x at +0), +0xc word = matrix index into `0x945698 + i*0x40` (x translation at +0x30, DS 256x192 coords), +0x18 VB.
- HUD = items with sort key (edx at 0x4a03c0) >= 0xfffe1000 (keys fffe1000/2000/3000).
- HUD fix: hook 0x4a03c0; for HUD items, centre x = matrix tx + (v0.x+v1.x)/2; <100 shift left, >156 shift right by dx = 128*(W/H*0.75)-128 DS px; done by swapping the -128 constant operand at 0x49f816 for a per-item variable.
- Live prototype: scratchpad ws_live.py (on/off).

## Update: logical screen width
- Globals `0x6d4b0c` = logical width (256), `0x6d4b08` = height (192). Reset every frame at `0x44c185`/`0x44c199` (imm at 0x44c19f). Also temporarily forced to 256x192 at 0x48fba6 around a vtable+0x34 call.
- Tile layer visible range (layer obj +0x40..+0x4c, margins +0x30..+0x3c) is computed in `0x4a1ac0` from these globals; mesh built in `0x4a2250` (vertex write at 0x4a2ee7, found with hwbp.py hardware breakpoint).
- Setting width 342 (16:9) fixes the background gap, and the camera centres on width/2 → world projection offset must be -width/2 (-171) instead of -128. HUD: left -171, right -85.33, centre -128.

## Update: camera in narrow rooms
- Camera object: [world+0x3d8]; +4/+8 = top-left (20.12 fixed), +0x44..+0x50 = room bounds rect, +0x70 = followed entity. Follow/pan code 0x42bef0, clamp 0x4aa4f0 → 0x4ae150 (slides view rect inside bounds; called only at 0x4aa51c, 0x4aa549).
- Fix: wrap those two calls: after clamp, if room width < view width, centre view on room (cam_live.py).
- Objects clamped to camera+256 (hard-coded 0x100000) at 0x455efb/0x455f0b and 0x4905c0, 0x490d9b, 0x49a39c: unchecked, likely boss/arena behaviour.

## Update: black bars + patcher
- Narrow rooms: camera hook records bar widths; the per-item hook inserts render command 0x20 ({0x20, fn, arg} = cdecl fn(arg) at playback) before the first HUD item; fn calls IDirect3DDevice9::Clear (vtbl+0xac) on the two side strips.
- .text has only ~0x90 free bytes, so the patcher adds a new RWX section ".ws" (VA 0x9DE000, raw 0x388400, 0x1000; code +0, data +0x800). Header slot at 0x320 was free; no overlay/signature.
- Patcher: `rr_jump_accept_patch.py --widescreen` (Stretch display mode becomes widescreen). Source of the hooks: rr_widescreen_asm.py (keystone). Without the flag the output is byte-identical to the previous patcher.

## Update: placement by draw pass (current design)
- Matrix slot counter [[0x951830]+8]. Slots made during gameplay scene draw (call at 0x48fb88) → wide view; during HUD draw (call 0x492c40 at 0x430c64) → edge anchoring; anything else (inventory overlay, title, menus) → centred -128.
- Inventory overlay draw = call at 0x48fbc2; frames that draw it get 4:3 black sides via backbuffer ColorFill before Present (0x4e3e20). 0x7032e2 is NOT a reliable "menu open" flag (stays 1 in options/gameplay).
- GUI class "set x = width/2 + arg" at 0x4042f0 patched to use 256 (Yes/No arrow).
- Exe patched with this build 2026-11-10; awaiting user play-test.

## Update: fog fix (2026-11-10, release 1.1)
- Fog (and other full-screen tints/fades) = one quad, mesh ptr in global `0x703288` (material `0x70328c`), drawn by 0x434100.. / 0x434220 with matrix slot 0xffff → gets the centred -128 offset. Built 0..256 x 0..192 in the gameplay-object constructor (vertex writes 0x42f107..0x42f1af), which runs on every room load (new mesh each room).
- Fix (routine J, .ws +0x580, site 0x42f1b2 `f6 42 20 04 75 09`): after the vertex writes, set x to 128-W/2 / 128+W/2. CODE_SIZE now 0x600.
- Mesh layout seen live: +0x24 VB object, +0x28 CPU vertex array; +0x2c is NOT a second fog copy (it held another sprite's verts).
- Confirmed live in the foggy forest room: fog reaches both edges. Patchers regenerated; release 1.1 zip built (VERSION 1.1, README changelog).

## Update: dialogue portraits (2026-11-11)
- Symptom: NPC portrait cut off at the old 4:3 right edge. Not a clip: the portrait quad itself ends there and the art is cropped to it (on 4:3 it sat flush with the screen edge).
- Portraits and the text box are HD GUI elements (vtable 0x69d6c4), not render-list items, so the 0x4a03c0 hook never sees them. Element: +8 x (int), +0xc y, +0x38/+0x3c width/height, +0x24/+0x28 scale, +0x48 mesh (VB only, no CPU copy). Mesh built by 0x4036a0 when a setter (vtable +0x10..+0x20) changes it; drawn each frame by vtable +0xc = 0x404130 → 0x401840.
- GUI space is 512x384, 4:3 screen = x 128..384; 0x401840 subtracts 256 (Stretch path: factor * [0x6bd934] at 0x401959).
- Seen: portrait x 252 w 132.48 (right edge 384.5); text box x 160 w 193.2 (centred).
- Fix (routine K, .ws +0x600, sites 0x404130 entry and 0x40195d operand → GUIOFF): per element, during gameplay frames (scene drawn, no inventory overlay), right edge >= 376 and left > 192 → offset -256 + HUD_DX; left <= 136 and right < 320 → -256 - HUD_DX; otherwise -256. Reset to -256 after the element draws (0x404afe text draw also uses 0x401840). CODE_SIZE now 0x700, DATA_SIZE 0xF0.
- Slide-in (logged live): set-x (vtable +0x14, caller 0x47683a) every frame, x 390 → 252 in steps of 10, then overshoots to 250 for one frame and settles at 252. The first version used 383.5 / 128.5, so the overshoot frame drew unshifted (a one-frame blink). Now 8 units of slack.
- Menu frames: full-width GUI elements x 128 w 256 (inventory overlay, M=1), never shifted.
- Mid-dialogue, a few isolated frames reach the GUI draw with S1 = 0 (no scene recorded since the last Present), which also drew the portrait unshifted. H now stores LASTSC (.ws data +0xE8) = scene drawn last frame; K treats "S1 != 0 or LASTSC" as gameplay.
- Confirmed live on the right-hand NPC portrait, slide-in included (no blink, user play-test 2026-11-11). Not yet seen: left-hand portraits, GUI elements in other screens.

## Update: random one-frame shifts = render-thread race (2026-11-24)
- Symptom (user): every few seconds, irregularly, the whole image jumps for one frame (too brief to capture).
- Cause: the game renders on its own thread. `_beginthread` at 0x51d57f starts the loop 0x51d800, which waits for messages; message 0xA (posted by the game thread at 0x4b2178, end of 0x4b2000) plays back the command list and calls Present 0x4e3e20 (0x51d9a0 → 0x51da58). Live hw-breakpoint trace: Present on the render thread; scene draw 0x48fb83, HUD 0x430c64, item loop 0x4a0650, GUI draw (writes the build list [[0x95182c]+4]) on the game thread.
- Hook H reset S0/S1/H0/H1 (and cleared MENU) at Present, i.e. at a random point of the *next* game frame. When it landed between the scene draw (F) and the item loop (C), scene items got the centred -128 offset instead of -W/2 and HUD items lost their edge anchoring: whole picture shifted ~43 DS px for one frame. Same race explains the earlier "GUI draw with S1 = 0" mid-dialogue frames (LASTSC workaround) and could drop or misplace menu bars for a frame.
- Fix: routine L (.ws +0x700) wraps the three end-of-frame posts `call 0x4e56a0` at 0x4b2062 / 0x4b2074 / 0x4b2178 (game thread, list complete) and does the LASTSC/S/H/MENU reset there. H no longer touches them. Menu bars: I calls M (+0x740), which appends render command {0x20, N, 0} to the frame's list; N (+0x780) runs on the render thread during that frame's playback and sets RMENU (data +0xEC), which H consumes at that frame's Present. CODE_SIZE 0x800.
- Installed live (threads suspended, no thread inside or returning into changed code) and both patchers regenerated: dev and release give identical widescreen output (sha 8fbdf511…); no-widescreen output unchanged vs the previous patcher (623f8820…, includes quick transform). Play-test 2026-11-24: jumps gone. Real exe re-patched with this build (sha 8fbdf511…).

## Update: cutscene letterbox (2026-11-24)
- Symptom (user): cutscene black bars (top/bottom) stop short of one side of the wide screen.
- Found with `tools/logwindow.py` (logs every draw item for N seconds) during the teleport cutscene. The bars come from `letterbox.anm` (preloaded at 0x42f8dc): 4 meshes of 64x32 tiles (x 0/64/128/192..+64, y -32..0), sort key 0xffffd000, drawn in the gameplay scene pass. Top bar matrix slot ty slides -54 -> 16, bottom 224 -> 207; tx 0. As scene items they got the -W/2 offset, so they covered DS x 0..256 of 342.
- In the logged teleport, key 0xffffd000 was used only by these 4 tiles (but the constant is written by several other objects, so the hook checks the shape too).
- Projection (0x49f6e0, Stretch path 0x49f7dc): x' = f*(M.x) + f*off + tx, with f = [0x6cb1c4] (1.0 in widescreen) and off = HUDOFF. Fix: the f operand at 0x49f7e0 -> per-item XSCALE (data +0xF0); C resets it to [0x6cb1c4] for every item. For non-HUD items with key 0xffffd000, C calls routine O (.ws +0x790): if WS_W > 256, matrix tx == 0, mesh vtable 0x69d690 with CPU vertices, v0.x in 0..192 and v1.x - v0.x == 64 -> off -128, f = LBSCALE (W/256, computed in A). This maps DS x 0..256 to -W/2..W/2. DATA_SIZE 0x100.
- Logger lesson: reading vertex arrays of *every* item inside the hook crashed the game in the teleport menu. logwindow.py now stores only pointers in the hook and reads vertices via ReadProcessMemory.
- Patchers regenerated: dev and release give the same widescreen output (sha 4c00ccc7…); no-widescreen output unchanged (623f8820…). Real exe re-patched with this build. Play-test 2026-11-24 (teleport cutscene): bars reach both edges.
- Release 1.2 built 2026-11-24 (VERSION 1.2, README changelog: letterbox fix + quick transform). Exe built with PyInstaller 6.22.3 in a throwaway venv; checked for personal paths (none) and that it gives the same exe hashes as the dev patcher. Zip: release/RiskysRevengeFixes-1.2.zip (sha 273e44cb…).
