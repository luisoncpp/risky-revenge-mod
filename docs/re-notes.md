# Reverse-engineering notes (all patches)

Addresses are for the Steam exe, original sha256 e64931436ee3ae10316fb70f4bd3dc30c68733451b87c0d917384b73a9aab8f9 (base 0x400000).

User is modding Shantae: Risky's Revenge (Steam, E:\SteamLibrary\steamapps\common\RiskysRevenge) to fix port issues from a review: jump=cancel, no map button, 4:3 pillarbox.

Done (2026-11-07, confirmed working in-game): jump/accept patch via rr_jump_accept_patch.py (clears ASLR, code caves at 0x664860/0x6648a0 in .text slack; backup RiskysRevenge.exe.bak).

Also done (confirmed working): map button (RT / M) in the same patcher. Hooks builder end 0x49c9cd and inventory-open tail-jump 0x48fb53; sticky flag at 0x952ad0 (.data vsize grown), because the overlay opens a few frames after the press (pending flag 0x7032dd). Caves 0x6648e0, 0x664940. Patcher always rebuilds from the .bak original.

Inventory/map = DS bottom-screen object: mode byte +0x274 (0 items, 1 map, 2/3 transition, 5 shop, 6, 7 DLC), target +0x275; 0x48ae10 toggles map; 0x48c930 is its input handler; 0x48f950 the overlay manager.

Widescreen (2026-11-10): implemented as `--widescreen` in the patcher (Stretch display mode becomes widescreen; new ".ws" section at 0x9DE000 because .text slack is full; source rr_widescreen_asm.py). Keys: logical screen width global 0x6d4b0c (256, reset per frame at 0x44c199) drives tile culling + camera; world/HUD projection per draw item via 0x4a03c0 → 0x49f6e0 (x offset operand 0x49f816); HUD = sort key >= 0xfffe1000, matrices at 0x945698; camera clamp 0x4aa4f0 → 0x4ae150; render cmd 0x20 = callback. Earlier "front tiles culled 2 tiles past 4:3" was WRONG (bad test spot). Full details in side-session-notes widescreen-findings.md. Fog fix (2026-11-10, release 1.1): fog/fades = full-screen quad global 0x703288, built 256 wide per room load in the gameplay-object ctor; hook 0x42f1b2 (.ws+0x580) sets x to 128±W/2. Release zip in release\RiskysRevengeFixes-1.1.zip. Older notes: D3D9 renderer global [0x95182c] (device +0x48, backbuffer w/h +8/+0xc). resMode global 0x702a10 (0 Original, 1 Stretch, 2 Full). Camera obj (heap; find by +0x714=0x38d1b717,+0x718=1000.0) zoom at +0x70c = 12224 or 18368 / height; 4:3 box px = (16384,12288)/zoom. Stretch multiplies layer x by 0x6cb1c4 (=W/H*0.75) in 0x401840 (offsets -256/+192, world view = 512x384 units, 2x art). All render passes (statics 0x6f1640+n*0xa0) use full-screen viewports; RTs are full-size. Bars = nothing drawn: squashing x (mode1, K=0.75) reveals extra level, front tilemap culled ~2 tiles past 4:3 edge. Next: find tile-layer + sprite culling width, widen view without stretch, re-anchor HUD. Live tools in scratchpad: mem.py (read/write/scan/shot), hook_views.py.

Key RE facts (32-bit exe, base 0x400000, no DRM, stripped):
- 13 actions: ATTACK0 CANCEL1 DANCE2 DASH3 DOWN4 INTERACT5 INVENTORY6 JUMP7 LEFT8 MAGIC9 RIGHT10 PAUSE11 UP12.
- 0x49c4d0 builds DS-style bitmask: JUMP 0x40, ATTACK 0x4, DANCE 0x2, DASH 0x8, MAGIC 0x10, INVENTORY 0x800, PAUSE 0x1, INTERACT 0x4000, CANCEL 0x8000, L 0x100 R 0x200 U 0x80 D 0x400. Globals: 0x703b44 held, 0x703b48 pressed, 0x703b28 held-prev, 0x703b38 released.
- Input controller ptr at [0x8c8678]: pad map +0x14, kb map +0x4a4.
- Controls menu conflict rules ~0x443f20 (kb) / 0x444120 (pad); row→action table 0x6d6c54.


Quick transform (2026-11-10): hold DANCE + d-pad transforms at once. Player state byte [obj+0x1c], handler table 0x47d0b0 indexed by state-1 (dispatcher 0x479c08). State 0x26 = dancing, handler 0x47ca31: while DANCE held ([0x703b28] & 2; 0x703b28 is the gameplay "held" mask) it only bumps [obj+0x1d0] and returns; on release (after >15 frames, [obj+0x20]) the dance pose word [obj+0x96] picks the form: 0-15 → 1 Monkey, 16-31 → 2 Elephant, 32-47 → 3 Mermaid. Unlock check: has_flag 0x41bf30 (ecx=[0x951c3c], arg 0x11/0x12/0x13). Elephant also needs room: 0x47d220(ecx=player) != 0 → fail sound 0x73 at 0x47cb12. Transform: 0x47f0e0(ecx=player) ends the dance, then push dummy, push form, jmp 0x47cb68 (calls 0x46a330(form) on [obj+0x224], sets 0x702a17=1, returns). Hook 0x47ca67 (mov eax,[edi+0x1d0]) → cave 0x664970 (.text slack after the map cave; 4-byte direction table U/D/L/R first, code at +4). Directions read from the pressed mask 0x703b48 (U 0x80, D 0x400, L 0x100, R 0x200).
