# Log every draw item for a time window (chains in front of the widescreen item hook at 0x4a03c0).
# Per entry (0x50 bytes): key, item, slot, S0, S1, H0, H1, matrix tx, ty, mesh, mesh vtable,
# (+0x2c..+0x48 unused), tick (rdtsc >> 20). Vertices are read from outside (ReadProcessMemory, cannot crash
# the game) for each new mesh, while recording; reading them inside the hook crashed the teleport cutscene.
# usage: python logwindow.py SECONDS OUT.pkl [SHOTDIR]
import mem, struct, time, pickle, sys, os
from keystone import Ks, KS_ARCH_X86, KS_MODE_32
SITE = 0x4a03c0
cur = mem.read(SITE, 6); assert cur[0] == 0xe9, cur.hex()
tgt = SITE + 5 + struct.unpack('<i', cur[1:5])[0]
N = 400000; ST = 0x50
B = mem.alloc(0x1000 + N * ST); CAVE = B; CNT = B + 0x800; ARR = B + 0x1000
src = f"""
    pushad
    mov eax, dword ptr [{CNT}]
    cmp eax, {N}
    jae out
    inc dword ptr [{CNT}]
    imul edi, eax, {ST}
    add edi, {ARR}
    mov dword ptr [edi], edx
    mov dword ptr [edi+4], ecx
    movzx ebx, word ptr [ecx+0xc]
    mov dword ptr [edi+8], ebx
    mov eax, dword ptr [0x9de880]
    mov dword ptr [edi+0xc], eax
    mov eax, dword ptr [0x9de884]
    mov dword ptr [edi+0x10], eax
    mov eax, dword ptr [0x9de888]
    mov dword ptr [edi+0x14], eax
    mov eax, dword ptr [0x9de88c]
    mov dword ptr [edi+0x18], eax
    shl ebx, 6
    mov eax, dword ptr [ebx+0x9456c8]
    mov dword ptr [edi+0x1c], eax
    mov eax, dword ptr [ebx+0x9456cc]
    mov dword ptr [edi+0x20], eax
    mov esi, dword ptr [ecx]
    mov dword ptr [edi+0x24], esi
    test esi, esi
    jz tick
    mov eax, dword ptr [esi]
    mov dword ptr [edi+0x28], eax
tick:
    rdtsc
    shrd eax, edx, 20
    mov dword ptr [edi+0x4c], eax
out:
    popad
    jmp {tgt}
"""
code = bytes(Ks(KS_ARCH_X86, KS_MODE_32).asm(src, CAVE)[0])
mem.write(CAVE, code)
secs = float(sys.argv[1]); out = sys.argv[2]; shots = sys.argv[3] if len(sys.argv) > 3 else None
if shots: os.makedirs(shots, exist_ok=True)
mem.write(SITE, b'\xe9' + struct.pack('<i', CAVE - (SITE + 5)) + b'\x90')
marks = []; t0 = time.time(); i = 0; meshes = {}; done = 0
def poll():
    global done
    c = mem.u(CNT)
    if c > done:
        raw = mem.read(ARR + done * ST, (c - done) * ST)
        for k in range(c - done):
            mesh, vt = struct.unpack_from('<2I', raw, k * ST + 0x24)
            if mesh in meshes or vt != 0x69d690: continue
            try:
                va = mem.u(mesh + 0x28); v = mem.read(va, 0x18 * 4) if va else b''
                meshes[mesh] = (va, [struct.unpack_from('<3f', v, j * 0x18) for j in range(len(v) // 0x18)])
            except OSError: meshes[mesh] = None
        done = c
    return c
try:
    while time.time() - t0 < secs and mem.u(CNT) < N:
        c = poll()
        if shots and i % 5 == 0:
            try: mem.shot2(os.path.join(shots, f'{i:03d}_{c}.png'))
            except Exception: pass
        marks.append((time.time() - t0, c)); i += 1
        time.sleep(0.05)
finally:
    mem.write(SITE, cur)
time.sleep(0.1)
n = mem.u(CNT); raw = mem.read(ARR, ST * n)
items = [struct.unpack_from('<11I8fI', raw, k * ST) for k in range(n)]
pickle.dump((items, marks, meshes), open(out, 'wb'))
print('entries', n, 'shots', len(marks))
