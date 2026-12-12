# Widescreen hooks for Shantae: Risky's Revenge (PC). Assembled with keystone at a given base.
import struct
from keystone import Ks, KS_ARCH_X86, KS_MODE_32
ks = Ks(KS_ARCH_X86, KS_MODE_32)

# data layout (offsets from data base)
D = dict(WS_W=0x00, WS_OFF=0x04, HUDOFF=0x08, HUD_DX=0x0C, C_NEG128=0x10, C_HALF=0x14, C_THL=0x18,
         C_THR=0x1C, LBAR=0x20, RBAR=0x24, LASTKEY=0x28, C_ONE=0x2C, C_256=0x30, C_NEGHALF=0x34,
         C_ROUND=0x38, SAVE=0x40, RECTS=0x60,
         S0=0x80, S1=0x84, H0=0x88, H1=0x8C, SURF=0x90, MRECTS=0xA0, MENU=0xC0,
         GUIOFF=0xD0, C_NEG256=0xD4, C_GR=0xD8, C_GRMIN=0xDC, C_GL=0xE0, C_GLMAX=0xE4, LASTSC=0xE8,
         RMENU=0xEC, XSCALE=0xF0, LBSCALE=0xF4, C_64=0xF8, C_192=0xFC)
# Threads: the game thread builds each frame's command list (F, G, C, I, K, D run there) and hands it
# to the render thread at 0x4b2178 (message 0xA); the render thread plays it back (E) and Presents (H).
# So per-frame state is reset on the game thread (L), never in H, and H learns about menu frames
# through a render command in that frame's list (M -> N), not through a shared flag.
DATA_SIZE = 0x100

def data_init():
    b = bytearray(DATA_SIZE)
    def put(k, fmt, v): struct.pack_into(fmt, b, D[k], v)
    put('WS_W', '<i', 256); put('WS_OFF', '<f', -128.0); put('HUDOFF', '<f', -128.0); put('HUD_DX', '<f', 0.0)
    put('C_NEG128', '<f', -128.0); put('C_HALF', '<f', 0.5); put('C_THL', '<f', 100.0); put('C_THR', '<f', 156.0)
    put('C_ONE', '<f', 1.0); put('C_256', '<f', 256.0); put('C_NEGHALF', '<f', -0.5); put('C_ROUND', '<f', 0.999)
    # HD GUI layer (x 0..512, 4:3 screen = 128..384): right/left edge tests for edge-anchored quads.
    # 8 units of slack: the portrait slide-in overshoots its resting spot by 2 for one frame.
    put('GUIOFF', '<f', -256.0); put('C_NEG256', '<f', -256.0)
    # projection x factor per draw item (C resets it to [0x6cb1c4]); letterbox tiles use W/256
    put('XSCALE', '<f', 1.0); put('LBSCALE', '<f', 1.0); put('C_64', '<f', 64.0); put('C_192', '<f', 192.0)
    put('C_GR', '<f', 376.0); put('C_GRMIN', '<f', 192.0); put('C_GL', '<f', 136.0); put('C_GLMAX', '<f', 320.0)
    return bytes(b)

SRC = r"""
; ---------- A: on resize (0x499868), compute logical width; Stretch mode becomes widescreen
factor:
    pushfd
    push eax
    push ecx
    movups [{SAVE}], xmm1
    cmp dword ptr [0x702a10], 1
    jne factor_off
    movss xmm1, xmm0
    mulss xmm1, dword ptr [{C_256}]
    addss xmm1, dword ptr [{C_ROUND}]
    cvttss2si eax, xmm1
    inc eax
    and eax, 0xfffffffe
    cmp eax, 256
    jge factor_w
    mov eax, 256
factor_w:
    mov dword ptr [{WS_W}], eax
    cvtsi2ss xmm1, eax
    mulss xmm1, dword ptr [{C_NEGHALF}]
    movss dword ptr [{WS_OFF}], xmm1
    lea ecx, [eax - 256]
    cvtsi2ss xmm1, ecx
    mulss xmm1, dword ptr [{C_HALF}]
    movss dword ptr [{HUD_DX}], xmm1
    cvtsi2ss xmm1, eax
    divss xmm1, dword ptr [{C_256}]
    movss dword ptr [{LBSCALE}], xmm1
    movss xmm0, dword ptr [{C_ONE}]
    jmp factor_store
factor_off:
    mov dword ptr [{WS_W}], 256
    mov dword ptr [{WS_OFF}], 0xc3000000
    mov dword ptr [{HUD_DX}], 0
factor_store:
    movups xmm1, [{SAVE}]
    pop ecx
    pop eax
    popfd
    movss dword ptr [0x6cb1c4], xmm0
    jmp 0x499870

; ---------- B: per frame (0x44c199), logical screen width
width:
    push eax
    mov eax, dword ptr [{WS_W}]
    mov dword ptr [0x6d4b0c], eax
    pop eax
    jmp 0x44c1a3

; ---------- C: per draw item (0x4a03c0); ecx = item, edx = sort key
    push eax
    push ecx
    push edx
    mov dword ptr [{HUDOFF}], 0xc3000000
    mov eax, dword ptr [0x6cb1c4]
    mov dword ptr [{XSCALE}], eax
    cmp edx, 0xfffe1000
    jb item_noclear
    cmp dword ptr [{LASTKEY}], 0xfffe1000
    jae item_noclear
    mov eax, dword ptr [{LBAR}]
    or eax, dword ptr [{RBAR}]
    jz item_noclear
    mov eax, dword ptr [0x95182c]
    mov eax, dword ptr [eax + 4]
    imul eax, eax, 0x1a90
    add eax, 0x912e38
    mov edx, dword ptr [eax + 0x10]
    lea ecx, [edx + 0xc]
    mov dword ptr [eax + 0x10], ecx
    mov dword ptr [edx], 0x20
    mov dword ptr [edx + 4], {clear}
    mov eax, dword ptr [{LBAR}]
    shl eax, 16
    or eax, dword ptr [{RBAR}]
    mov dword ptr [edx + 8], eax
    mov ecx, dword ptr [esp + 4]
    mov edx, dword ptr [esp]
item_noclear:
    movzx eax, word ptr [ecx + 0xc]
    cmp eax, dword ptr [{H0}]
    jb item_scene
    cmp eax, dword ptr [{H1}]
    jb item_hud
item_scene:
    cmp eax, dword ptr [{S0}]
    jb item_other
    cmp eax, dword ptr [{S1}]
    jae item_other
    mov eax, dword ptr [{WS_OFF}]
    mov dword ptr [{HUDOFF}], eax
item_other:
    cmp edx, 0xffffd000
    jne item_done
    call {lbox}
    jmp item_done
item_hud:
    shl eax, 6
    movss xmm0, dword ptr [eax + 0x9456c8]
    mov eax, dword ptr [ecx]
    cmp dword ptr [eax], 0x69d690
    jne item_cls
    mov eax, dword ptr [eax + 0x28]
    test eax, eax
    jz item_cls
    movss xmm1, dword ptr [eax]
    addss xmm1, dword ptr [eax + 0x18]
    mulss xmm1, dword ptr [{C_HALF}]
    addss xmm0, xmm1
item_cls:
    comiss xmm0, dword ptr [{C_THL}]
    jb item_left
    comiss xmm0, dword ptr [{C_THR}]
    jbe item_done
    movss xmm0, dword ptr [{C_NEG128}]
    addss xmm0, dword ptr [{HUD_DX}]
    movss dword ptr [{HUDOFF}], xmm0
    jmp item_done
item_left:
    mov eax, dword ptr [{WS_OFF}]
    mov dword ptr [{HUDOFF}], eax
item_done:
    mov dword ptr [{LASTKEY}], edx
    pop edx
    pop ecx
    pop eax
    push ebp
    mov ebp, esp
    sub esp, 0xc
    jmp 0x4a03c6

; ---------- D: camera clamp (replaces calls to 0x4ae150 at 0x4aa51c / 0x4aa549)
cam:
    push ecx
    push dword ptr [esp + 8]
    call 0x4ae150
    pop ecx
    mov edx, dword ptr [esp + 4]
    push esi
    xor eax, eax
    mov dword ptr [{LBAR}], eax
    mov dword ptr [{RBAR}], eax
    mov eax, dword ptr [ecx + 8]
    sub eax, dword ptr [ecx]
    mov esi, dword ptr [edx + 8]
    sub esi, dword ptr [edx]
    cmp eax, esi
    jge cam_out
    sub eax, esi
    sar eax, 1
    add eax, dword ptr [ecx]
    and eax, 0xfffff000
    mov dword ptr [edx], eax
    add eax, esi
    mov dword ptr [edx + 8], eax
    mov eax, dword ptr [ecx]
    sub eax, dword ptr [edx]
    sar eax, 12
    mov dword ptr [{LBAR}], eax
    mov eax, dword ptr [edx + 8]
    sub eax, dword ptr [ecx + 8]
    sar eax, 12
    mov dword ptr [{RBAR}], eax
cam_out:
    pop esi
    ret 4

; ---------- E: render-command callback: clear the strips outside a narrow room to black
clear:
    push ebx
    push esi
    push edi
    mov edi, dword ptr [esp + 16]
    mov ebx, edi
    shr ebx, 16
    and edi, 0xffff
    mov esi, dword ptr [0x95182c]
    mov eax, dword ptr [{WS_W}]
    sub eax, ebx
    sub eax, ebx
    imul eax, dword ptr [esi + 0xc]
    cdq
    mov ecx, 384
    idiv ecx
    mov ecx, dword ptr [esi + 8]
    shr ecx, 1
    sub ecx, eax
    jge clear_l
    xor ecx, ecx
clear_l:
    mov dword ptr [{RECTS} + 8], ecx
    mov eax, dword ptr [{WS_W}]
    sub eax, edi
    sub eax, edi
    imul eax, dword ptr [esi + 0xc]
    cdq
    mov ecx, 384
    idiv ecx
    mov ecx, dword ptr [esi + 8]
    shr ecx, 1
    add ecx, eax
    cmp ecx, dword ptr [esi + 8]
    jle clear_r
    mov ecx, dword ptr [esi + 8]
clear_r:
    mov dword ptr [{RECTS} + 0x10], ecx
    xor eax, eax
    mov dword ptr [{RECTS}], eax
    mov dword ptr [{RECTS} + 4], eax
    mov dword ptr [{RECTS} + 0x14], eax
    mov eax, dword ptr [esi + 0xc]
    mov dword ptr [{RECTS} + 0xc], eax
    mov dword ptr [{RECTS} + 0x1c], eax
    mov eax, dword ptr [esi + 8]
    mov dword ptr [{RECTS} + 0x18], eax
    mov eax, dword ptr [esi + 0x48]
    push 0
    push 0x3f800000
    push 0xff000000
    push 1
    push {RECTS}
    push 2
    push eax
    mov eax, dword ptr [eax]
    call dword ptr [eax + 0xac]
    pop edi
    pop esi
    pop ebx
    ret

; ---------- F: gameplay scene draw (0x48fb83): remember its matrix slots
    mov eax, dword ptr [0x951830]
    mov eax, dword ptr [eax + 8]
    mov dword ptr [{S0}], eax
    mov ecx, dword ptr [esi + 0xc]
    mov eax, dword ptr [ecx]
    call dword ptr [eax + 0x34]
    mov eax, dword ptr [0x951830]
    mov eax, dword ptr [eax + 8]
    mov dword ptr [{S1}], eax
    jmp 0x48fb8b

; ---------- G: HUD draw (call at 0x430c64): remember its matrix slots
    mov eax, dword ptr [0x951830]
    mov eax, dword ptr [eax + 8]
    mov dword ptr [{H0}], eax
    call 0x492c40
    push eax
    mov eax, dword ptr [0x951830]
    mov eax, dword ptr [eax + 8]
    mov dword ptr [{H1}], eax
    pop eax
    ret

; ---------- H: before Present (0x4e3e20, render thread): frames whose list carried the menu command get 4:3 bars
    pushad
    cmp byte ptr [{RMENU}], 0
    mov byte ptr [{RMENU}], 0
    je pres_out
    cmp dword ptr [{WS_W}], 256
    jle pres_out
    mov esi, dword ptr [0x95182c]
    mov eax, dword ptr [esi + 0xc]
    add eax, eax
    xor edx, edx
    mov ecx, 3
    div ecx
    mov ebx, dword ptr [esi + 8]
    shr ebx, 1
    mov ecx, ebx
    sub ecx, eax
    jge pres_l
    xor ecx, ecx
pres_l:
    add ebx, eax
    xor eax, eax
    mov dword ptr [{MRECTS}], eax
    mov dword ptr [{MRECTS} + 4], eax
    mov dword ptr [{MRECTS} + 8], ecx
    mov dword ptr [{MRECTS} + 0x10], ebx
    mov dword ptr [{MRECTS} + 0x14], eax
    mov eax, dword ptr [esi + 8]
    mov dword ptr [{MRECTS} + 0x18], eax
    mov eax, dword ptr [esi + 0xc]
    mov dword ptr [{MRECTS} + 0xc], eax
    mov dword ptr [{MRECTS} + 0x1c], eax
    mov edi, dword ptr [esi + 0x48]
    mov dword ptr [{SURF}], 0
    push {SURF}
    push 0
    push 0
    push 0
    push edi
    mov eax, dword ptr [edi]
    call dword ptr [eax + 0x48]
    mov ebx, dword ptr [{SURF}]
    test ebx, ebx
    jz pres_out
    push 0xff000000
    push {MRECTS}
    push ebx
    push edi
    mov eax, dword ptr [edi]
    call dword ptr [eax + 0x8c]
    push 0xff000000
    push {MRECTS} + 0x10
    push ebx
    push edi
    mov eax, dword ptr [edi]
    call dword ptr [eax + 0x8c]
    push ebx
    mov eax, dword ptr [ebx]
    call dword ptr [eax + 8]
pres_out:
    popad
    push ebp
    mov ebp, esp
    sub esp, 0xc
    jmp 0x4e3e26

; ---------- I: inventory/map overlay draw (0x48fbbd): this frame gets 4:3 bars
    mov byte ptr [{MENU}], 1
    call {menuemit}
    mov ecx, dword ptr [esi + 0x10]
    mov eax, dword ptr [ecx]
    call dword ptr [eax + 0x34]
    jmp 0x48fbc5

; ---------- J: full-screen tint quad (fog, fades) built per room (0x42f1b2): span the whole wide screen
    push eax
    mov eax, 256
    sub eax, dword ptr [{WS_W}]
    sar eax, 1
    push eax
    fild dword ptr [esp]
    fst dword ptr [ecx]
    fstp dword ptr [ecx + 0x18]
    mov eax, 256
    add eax, dword ptr [{WS_W}]
    sar eax, 1
    mov dword ptr [esp], eax
    fild dword ptr [esp]
    fst dword ptr [ecx + 0x30]
    fstp dword ptr [ecx + 0x48]
    pop eax
    pop eax
    test byte ptr [edx + 0x20], 4
    jne 0x42f1c1
    jmp 0x42f1b8

; ---------- K: HD GUI element draw (0x404130, ecx = element; +8 x, +0x38 width, +0x24 x scale): in gameplay (scene drawn this or last frame), quads near one 4:3 edge (dialogue portraits) follow the wide screen edge
    movss xmm0, dword ptr [{C_NEG256}]
    cmp dword ptr [{S1}], 0
    jne gui_scene
    cmp byte ptr [{LASTSC}], 0
    je gui_set
gui_scene:
    cmp byte ptr [{MENU}], 0
    jne gui_set
    cvtsi2ss xmm1, dword ptr [ecx + 8]
    movss xmm2, dword ptr [ecx + 0x38]
    mulss xmm2, dword ptr [ecx + 0x24]
    addss xmm2, xmm1
    comiss xmm2, dword ptr [{C_GR}]
    jb gui_notright
    comiss xmm1, dword ptr [{C_GRMIN}]
    jbe gui_notright
    addss xmm0, dword ptr [{HUD_DX}]
    jmp gui_set
gui_notright:
    comiss xmm1, dword ptr [{C_GL}]
    ja gui_set
    comiss xmm2, dword ptr [{C_GLMAX}]
    jae gui_set
    subss xmm0, dword ptr [{HUD_DX}]
gui_set:
    movss dword ptr [{GUIOFF}], xmm0
    call gui_body
    mov dword ptr [{GUIOFF}], 0xc3800000
    ret
gui_body:
    push ebp
    mov ebp, esp
    and esp, 0xfffffff8
    jmp 0x404136

; ---------- L: end of a game frame (calls to 0x4e56a0 at 0x4b2062 / 0x4b2074 / 0x4b2178, game thread): the frame's list is complete; remember if it drew the scene, reset per-frame ranges, then hand it to the render thread
    push eax
    cmp dword ptr [{S1}], 0
    setne byte ptr [{LASTSC}]
    xor eax, eax
    mov dword ptr [{S0}], eax
    mov dword ptr [{S1}], eax
    mov dword ptr [{H0}], eax
    mov dword ptr [{H1}], eax
    mov byte ptr [{MENU}], al
    pop eax
    jmp 0x4e56a0

; ---------- M: append render command (0x20, menucb, 0) to the list being built (preserves all registers)
    push eax
    push ecx
    push edx
    mov eax, dword ptr [0x95182c]
    mov eax, dword ptr [eax + 4]
    imul eax, eax, 0x1a90
    add eax, 0x912e38
    mov edx, dword ptr [eax + 0x10]
    lea ecx, [edx + 0xc]
    mov dword ptr [eax + 0x10], ecx
    mov dword ptr [edx], 0x20
    mov dword ptr [edx + 4], {menucb}
    mov dword ptr [edx + 8], 0
    pop edx
    pop ecx
    pop eax
    ret

; ---------- N: render-command callback (render thread, during playback of a menu frame): bars at this frame's Present
    mov byte ptr [{RMENU}], 1
    ret

; ---------- O: called by C for non-HUD items with sort key 0xffffd000 (ecx = item): cutscene letterbox (letterbox.anm) = 64x32 tiles at x 0/64/128/192 with matrix tx 0 -> stretch over the wide screen (offset -128, x factor W/256 maps DS x 0..256 to -W/2..W/2); clobbers eax/xmm0/xmm1 only
    cmp dword ptr [{WS_W}], 256
    jle lb_out
    movzx eax, word ptr [ecx + 0xc]
    shl eax, 6
    cmp dword ptr [eax + 0x9456c8], 0
    jne lb_out
    mov eax, dword ptr [ecx]
    cmp dword ptr [eax], 0x69d690
    jne lb_out
    mov eax, dword ptr [eax + 0x28]
    test eax, eax
    jz lb_out
    movss xmm0, dword ptr [eax]
    xorps xmm1, xmm1
    comiss xmm0, xmm1
    jb lb_out
    comiss xmm0, dword ptr [{C_192}]
    ja lb_out
    movss xmm1, dword ptr [eax + 0x18]
    subss xmm1, xmm0
    ucomiss xmm1, dword ptr [{C_64}]
    jp lb_out
    jne lb_out
    mov dword ptr [{HUDOFF}], 0xc3000000
    mov eax, dword ptr [{LBSCALE}]
    mov dword ptr [{XSCALE}], eax
lb_out:
    ret
"""

LAYOUT = {'factor': 0x000, 'width': 0x100, 'item': 0x120, 'cam': 0x280, 'clear': 0x300,
          'scene': 0x3C0, 'hud': 0x400, 'present': 0x440, 'overlay': 0x540, 'fog': 0x580, 'gui': 0x600,
          'endframe': 0x700, 'menuemit': 0x740, 'menucb': 0x780, 'lbox': 0x790}
CODE_SIZE = 0x800

def assemble(code_base, data_base):
    labels = {k: code_base + v for k, v in LAYOUT.items()}
    syms = {k: hex(data_base + v) for k, v in D.items()}
    for k in ('clear', 'menuemit', 'menucb', 'lbox'): syms[k] = hex(labels[k])
    parts = SRC.split('\n; ---------- ')[1:]
    code = bytearray(CODE_SIZE)
    for name, part in zip(LAYOUT, parts):
        body = part.split('\n', 1)[1].format(**syms)
        enc, _ = ks.asm(body, labels[name])
        nxt = [v for v in sorted(LAYOUT.values()) if v > LAYOUT[name]]
        limit = nxt[0] if nxt else CODE_SIZE
        assert LAYOUT[name] + len(enc) <= limit, (name, hex(len(enc)))
        code[LAYOUT[name]:LAYOUT[name] + len(enc)] = bytes(enc)
    return bytes(code), labels

def rel(nxt, dst): return struct.pack('<i', dst - nxt)

def site_patches(labels, data_base):
    """(va, original bytes, new bytes) for the hook sites in game code."""
    hudoff = data_base + D['HUDOFF']
    return [
        (0x499868, bytes.fromhex('f30f1105c4b16c00'), b'\xe9' + rel(0x49986d, labels['factor']) + b'\x90' * 3),
        (0x44c199, bytes.fromhex('c7050c4b6d0000010000'), b'\xe9' + rel(0x44c19e, labels['width']) + b'\x90' * 5),
        (0x4a03c0, bytes.fromhex('558bec83ec0c'), b'\xe9' + rel(0x4a03c5, labels['item']) + b'\x90'),
        (0x49f816, struct.pack('<I', 0x6bd928), struct.pack('<I', hudoff)),
        (0x4aa51c, b'\xe8' + rel(0x4aa521, 0x4ae150), b'\xe8' + rel(0x4aa521, labels['cam'])),
        (0x4aa549, b'\xe8' + rel(0x4aa54e, 0x4ae150), b'\xe8' + rel(0x4aa54e, labels['cam'])),
        (0x48fb83, bytes.fromhex('8b4e0c8b01ff5034'), b'\xe9' + rel(0x48fb88, labels['scene']) + b'\x90' * 3),
        (0x430c64, b'\xe8' + rel(0x430c69, 0x492c40), b'\xe8' + rel(0x430c69, labels['hud'])),
        (0x4e3e20, bytes.fromhex('558bec83ec0c'), b'\xe9' + rel(0x4e3e25, labels['present']) + b'\x90'),
        (0x404304, bytes.fromhex('8b0d0c4b6d00'), bytes.fromhex('b90001000090')),
        (0x48fbbd, bytes.fromhex('8b4e108b01ff5034'), b'\xe9' + rel(0x48fbc2, labels['overlay']) + b'\x90' * 3),
        (0x42f1b2, bytes.fromhex('f64220047509'), b'\xe9' + rel(0x42f1b7, labels['fog']) + b'\x90'),
        (0x40195d, struct.pack('<I', 0x6bd934), struct.pack('<I', data_base + D['GUIOFF'])),
        (0x404130, bytes.fromhex('558bec83e4f8'), b'\xe9' + rel(0x404135, labels['gui']) + b'\x90'),
        (0x49f7e0, struct.pack("<I", 0x6cb1c4), struct.pack("<I", data_base + D["XSCALE"])),
    ] + [(va, b'\xe8' + rel(va + 5, 0x4e56a0), b'\xe8' + rel(va + 5, labels['endframe']))
         for va in (0x4b2062, 0x4b2074, 0x4b2178)]

if __name__ == '__main__':
    import capstone
    code, labels = assemble(0x9de000, 0x9de800)
    print({k: hex(v) for k, v in labels.items()}, 'len', hex(len(code)))
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    for i in md.disasm(code, 0x9de000): print('%x: %s %s' % (i.address, i.mnemonic, i.op_str))
