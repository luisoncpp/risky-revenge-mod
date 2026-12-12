# Fog fix (widescreen) — done
Cause: fog is a full-screen tint quad (global 0x703288) built 256 wide per room load, drawn with no matrix → centred 4:3 only.
Fix: hook 0x42f1b2 → .ws+0x580 rewrites quad x to 128±W/2. In rr_widescreen_asm.py (routine J), both patchers regenerated, release\RiskysRevengeFixes-1.1.zip built.
Verified: dev and release patchers give identical output (sha 03d93137…); no-widescreen output unchanged (7a8ab1bb…); PyInstaller exe gives the same; no personal paths in release files.
Real exe NOT re-patched yet (game was running; fix is installed live in memory only).
