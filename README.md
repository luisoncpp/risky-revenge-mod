# Shantae: Risky's Revenge – PC fixes (mod workspace)

Fan patch for the Steam *Director's Cut* exe. Fixes, all confirmed in-game:

1. **Jump on Accept** – JUMP may share a button with INTERACT.
2. **Map button** – RT (pad) / M (keyboard) opens and closes the map.
3. **Widescreen** – Screen Mode *Stretch* becomes real widescreen (more level, HUD and dialogue portraits at the edges, narrow rooms centred with bars, menus kept 4:3).
4. **Fog / fades** (1.1) – full-screen tints cover the whole wide screen.
5. **Cutscene letterbox** (1.2) – cutscene black bars span the whole wide screen.
6. **Quick transform** (1.2) – hold DANCE + d-pad: Up Monkey, Down Elephant, Left/Right Mermaid (unlocked forms only). Always on, in both patchers.

Game exe: `E:\SteamLibrary\steamapps\common\RiskysRevenge\executable\RiskysRevenge.exe`
(original kept next to it as `RiskysRevenge.exe.bak`, sha256 `e6493143…`).

## Layout

| Path | What |
|---|---|
| `rr_widescreen_asm.py` | Source of all widescreen hooks (x86 asm, assembled with keystone into the new `.ws` section at 0x9DE000; data at +0x800). |
| `rr_jump_accept_patch.py` | Dev patcher: `python rr_jump_accept_patch.py --widescreen` (always rebuilds from the `.bak`; `--restore` puts the original back). |
| `release/RiskysRevengeFixes/` | Release files: `rr_fixes.py` (stand-alone patcher, menu + CLI), `README.txt`, built `RiskysRevengeFixes.exe`. |
| `release/RiskysRevengeFixes-1.2.zip` | Current release (1.0 and 1.1 zips kept for reference). |
| `docs/re-notes.md` | Reverse-engineering notes for all patches (input system, map, renderer). |
| `docs/widescreen-findings.md` | Widescreen design and findings, step by step. |
| `docs/fog-fix.md` | The 1.1 fog fix. |
| `tools/` | Live-debugging and analysis helpers (below). |
| `old/` | Previous patcher before widescreen. |

## Changing the widescreen hooks

1. Edit `rr_widescreen_asm.py` (each routine has a fixed slot in `LAYOUT`; new hook sites go in `site_patches`).
2. Refresh the embedded code in both patchers:
   ```
   python tools/gen_patcher.py rr_jump_accept_patch.py
   python tools/gen_patcher.py release/RiskysRevengeFixes/rr_fixes.py
   ```
   (add a description for any new site in the `desc` table in `tools/gen_patcher.py`).
3. Check both patchers give the same file on copies of the original exe (`--exe COPY`), and that output without widescreen is unchanged.
4. Release: bump `VERSION` in `rr_fixes.py` + README changelog, then build the exe and zip:
   ```
   pyinstaller --onefile --console --name RiskysRevengeFixes rr_fixes.py
   ```
   Zip `RiskysRevengeFixes.exe`, `rr_fixes.py`, `README.txt` under a `RiskysRevengeFixes/` folder. Check no personal paths end up inside.

## Tools (`tools/`)

Needs Python 3 with `requirements.txt` installed. Live tools attach to the running game (32-bit, fixed base 0x400000).

- `mem.py` – read/write/scan game memory, `alloc`, `shot2(path)` screenshot (PrintWindow; works when the window is partly off-screen).
- `hwbp.py ADDR [count] [w|x]` / `hwbp_trace.py` – hardware breakpoints: which code writes/executes an address.
- `logitems.py [out.pkl]` – log one frame of draw items (sort key, item, matrix slot, vertices); chains in front of the patched hook at 0x4a03c0.
- `logwindow.py SECONDS out.pkl` – log every draw item for a time window (catches short scenes like cutscenes); vertices read from outside the game.
- `hook_items.py` – same for an unpatched exe.
- `ws_live.py`, `cam_live.py` – early live prototypes of the widescreen/camera hooks.
- `re_lib.py` – static analysis of the original exe (`show(va)`, `find_str`, `find_dword`); `dump.py` writes `full.asm` (whole `.text` disassembly, ~24 MB, regenerate when needed); `rng.sh A B` prints an address range from it; `ctx.py` lists strings used by a function; `strs.py`, `toc.py` – strings / data-archive listing.
- `build.py` – original jump/accept patch prototype.

Workflow used so far: poke or hook live, screenshot with `mem.shot2`, restore everything afterwards, then move the change into the patcher. Re-patch the real exe only with the game closed.
