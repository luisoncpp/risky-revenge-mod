"""
Risky's Revenge PC Fixes - patcher for Shantae: Risky's Revenge - Director's Cut (Steam, PC).

Changes your own copy of RiskysRevenge.exe. No game files are included.
The original exe is kept as RiskysRevenge.exe.bak and can be put back at any time.

Fixes
  1. Jump on the Accept button: the Controls menu lets JUMP share a button with
     INTERACT (menu Accept). Set JUMP = A, INTERACT = A, CANCEL = B.
  2. Map button: one button opens the map directly (RT on a gamepad, M on the keyboard).
  3. Widescreen: the "Stretch" screen mode becomes real widescreen (more of the level
     visible, nothing stretched, HUD at the screen edges, narrow rooms centred).
  4. Quick transform: hold DANCE and press a d-pad direction to transform at once
     (Up = Monkey, Down = Elephant, Left/Right = Mermaid; unlocked forms only).

Usage
  Double-click (or run with no arguments) for a menu, or:
    rr_fixes.py --install [--no-widescreen] [--map-button RT] [--map-key M] [--exe PATH]
    rr_fixes.py --uninstall [--exe PATH]
  You can also drag RiskysRevenge.exe onto the patcher.
"""
import argparse, hashlib, os, re, shutil, struct, sys

ORIGINAL_SHA256 = "e64931436ee3ae10316fb70f4bd3dc30c68733451b87c0d917384b73a9aab8f9"
VERSION = "1.2"

TEXT_VA, TEXT_RAW = 0x401000, 0x400
ROW_TO_ACTION = 0x6D6C54          # config-menu row -> action id table
PAD_PRESSED = 0x60                # controller: float per pad button, "pressed"
KB_PRESSED = 0x280                # controller: byte per virtual-key, "pressed"
INVENTORY_BIT = 0x800
BUTTON_MASK_COPY = 0x702A0C
MAP_FLAG = 0x952AD0               # new byte in .data slack

# Pad button numbering used by the game.
PAD_BUTTONS = ["UP", "RIGHT", "DOWN", "LEFT", "Y", "B", "A", "X", "LB", "LT",
               "LS", "RB", "RT", "RS", "START", "BACK"]
KEYS = {"TAB": 0x09, "SPACE": 0x20, "SHIFT": 0x10, "CTRL": 0x11, "ENTER": 0x0D}


def off(va):
    return va - TEXT_VA + TEXT_RAW


def rel32(next_ip, dst):
    return struct.pack("<i", dst - next_ip)


def u32(v):
    return struct.pack("<I", v)


class Asm:
    """Tiny helper: append bytes, resolve short jumps to labels."""
    def __init__(self, at):
        self.at, self.b, self.labels, self.fix = at, bytearray(), {}, []

    def __call__(self, raw):
        self.b += raw
        return self

    def label(self, name):
        self.labels[name] = len(self.b)

    def jshort(self, opcode, name):
        self.b += bytes([opcode, 0])
        self.fix.append((len(self.b) - 1, name))

    def jmp(self, dst):
        self.b += b"\xe9" + rel32(self.at + len(self.b) + 5, dst)

    def call(self, dst):
        self.b += b"\xe8" + rel32(self.at + len(self.b) + 5, dst)

    def done(self):
        for pos, name in self.fix:
            d = self.labels[name] - (pos + 1)
            assert -128 <= d <= 127
            self.b[pos] = d & 0xFF
        return bytes(self.b)


# ---------- patch 1: jump / accept sharing in the Controls menu ----------
def rebind_cave(at, mov_bh_modrm, skip_unbind, do_unbind):
    # Unbind the clashing action unless exactly one of the two is CANCEL(1)/INTERACT(5).
    # (x & ~4) == 1 is true only for 1 and 5.
    a = Asm(at)
    a(b"\x53")                                         # push ebx
    a(b"\x8b\x1c\x8d" + u32(ROW_TO_ACTION))            # mov ebx,[ecx*4+table]
    a(b"\x80\xe3\xfb\x80\xfb\x01\x0f\x94\xc3")         # and bl,0xFB / cmp bl,1 / sete bl
    a(b"\x88" + bytes([mov_bh_modrm]))                 # mov bh, al|dl (other action)
    a(b"\x80\xe7\xfb\x80\xff\x01\x0f\x94\xc7")         # and bh,0xFB / cmp bh,1 / sete bh
    a(b"\x30\xfb\x5b")                                 # xor bl,bh / pop ebx
    a(b"\x0f\x85" + rel32(at + len(a.b) + 6, skip_unbind))  # jnz keep both
    a.jmp(do_unbind)
    return a.done()


# ---------- patch 2: map button ----------
def input_cave(at, pad_btn, vk):
    # Runs at the end of the per-frame button builder (edx = controller,
    # esi = 1 pad / 0 keyboard, ecx = new mask, edi = previous mask).
    a = Asm(at)
    a(b"\x50\x31\xc0")                                 # push eax / xor eax,eax
    a(b"\x83\xfe\x01"); a.jshort(0x75, "kb")           # cmp esi,1 / jne kb
    a(b"\x83\xba" + u32(PAD_PRESSED + pad_btn * 4) + b"\x00")  # cmp dword [edx+pad],0
    a(b"\x0f\x95\xc0"); a.jshort(0xEB, "store")        # setne al / jmp store
    a.label("kb")
    a(b"\x85\xf6"); a.jshort(0x75, "store")            # test esi,esi / jne store
    a(b"\x80\xba" + u32(KB_PRESSED + vk) + b"\x00")    # cmp byte [edx+key],0
    a(b"\x0f\x95\xc0")                                 # setne al
    a.label("store")
    # The inventory opens a few frames after the press, so the flag is sticky:
    # set by the map button, cleared by a plain INVENTORY press, used up on open.
    a(b"\x84\xc0"); a.jshort(0x74, "nohot")            # test al,al / je nohot
    a(b"\xc6\x05" + u32(MAP_FLAG) + b"\x01")           # mov byte [MAP_FLAG],1
    a(b"\x81\xc9" + u32(INVENTORY_BIT))                # or ecx,0x800 (also toggles inventory)
    a(b"\x89\x0d" + u32(BUTTON_MASK_COPY))             # mov [mask copy],ecx
    a.jshort(0xEB, "out")
    a.label("nohot")
    a(b"\xf7\xc1" + u32(INVENTORY_BIT)); a.jshort(0x74, "out")  # plain INVENTORY press?
    a(b"\xc6\x05" + u32(MAP_FLAG) + b"\x00")           # mov byte [MAP_FLAG],0
    a.label("out")
    a(b"\x58")                                         # pop eax
    a(b"\x8b\xc1\x33\xc7\x23\xc1")                     # original: mov eax,ecx / xor eax,edi / and eax,ecx
    a.jmp(0x49C9D3)
    return a.done()


def open_cave(at):
    # Replaces the tail-jump that opens the inventory screen: open it, then
    # if the map button was the trigger and it's on the item view, switch to map.
    a = Asm(at)
    a(b"\x8b\x4f\x10\x5f\x5e\x5b")                     # original: mov ecx,[edi+0x10] / pop edi,esi,ebx
    a(b"\x51"); a.call(0x488BB0); a(b"\x59")           # push ecx / open inventory / pop ecx
    a(b"\x80\x3d" + u32(MAP_FLAG) + b"\x00"); a.jshort(0x74, "ret")   # flag set?
    a(b"\xc6\x05" + u32(MAP_FLAG) + b"\x00")                          # use it up
    a(b"\x80\xb9\x74\x02\x00\x00\x00"); a.jshort(0x75, "ret")        # on item view (mode 0)?
    a.jmp(0x48AE10)                                    # toggle to map (returns to our caller)
    a.label("ret")
    a(b"\xc3")
    return a.done()

# ---------- patch 4: quick transform ----------
# Forms: 1 Monkey, 2 Elephant, 3 Mermaid (0 = nothing). Order: UP, DOWN, LEFT, RIGHT.
TRANSFORM_DIRS = bytes([1, 2, 3, 3])
TRANSFORM_CAVE = 0x664970


def transform_cave(at, dirs):
    # Runs every frame while DANCE is held in the dance state (edi = player).
    # A d-pad press picks a form; if it's unlocked, transform right away using
    # the game's own release-the-dance code. Otherwise keep dancing as normal.
    a = Asm(at)
    a(bytes(dirs))                                     # table: form per direction
    a(b"\xa1" + u32(0x703B48))                         # mov eax,[pressed buttons]
    a(b"\xba" + u32(at))                               # mov edx,table
    a(b"\xa8\x80"); a.jshort(0x75, "have")             # test al,0x80 (UP)
    a(b"\x42\xf6\xc4\x04"); a.jshort(0x75, "have")     # inc edx / test ah,4 (DOWN)
    a(b"\x42\xf6\xc4\x01"); a.jshort(0x75, "have")     # inc edx / test ah,1 (LEFT)
    a(b"\x42\xf6\xc4\x02"); a.jshort(0x75, "have")     # inc edx / test ah,2 (RIGHT)
    a.jshort(0xEB, "orig")
    a.label("have")
    a(b"\x0f\xb6\x32\x85\xf6"); a.jshort(0x74, "orig")  # movzx esi,byte [edx] / test esi,esi / jz
    a(b"\x8d\x46\x10\x50")                            # lea eax,[esi+0x10] / push eax (unlock flag 0x11-0x13)
    a(b"\x8b\x0d" + u32(0x951C3C)); a.call(0x41BF30)   # mov ecx,[flags] / call has_flag
    a(b"\x84\xc0"); a.jshort(0x74, "orig")             # test al,al / jz (not unlocked)
    a(b"\x83\xfe\x02"); a.jshort(0x75, "go")          # cmp esi,2 (Elephant needs room)
    a(b"\x8b\xcf"); a.call(0x47D220)                   # mov ecx,edi / call no_room
    a(b"\x84\xc0\x0f\x85" + rel32(at + len(a.b) + 8, 0x47CB12))  # test al,al / jnz game's "no room"
    a.label("go")
    a(b"\xc6\x87\x35\x02\x00\x00\x00")               # mov byte [edi+0x235],0
    a(b"\xc7\x87\xd0\x01\x00\x00" + u32(0))          # mov dword [edi+0x1d0],0
    a(b"\x8b\xcf"); a.call(0x47F0E0)                   # mov ecx,edi / call end_dance
    a(b"\x51\x56")                                     # push ecx / push esi (form)
    a.jmp(0x47CB68)                                     # game: start transform, return
    a.label("orig")
    a(b"\x8b\x87\xd0\x01\x00\x00")                    # original: mov eax,[edi+0x1d0]
    a.jmp(0x47CA6D)
    return a.done()


def build_patches(pad_btn, vk):
    P = []  # (file offset, original bytes, new bytes, description)
    # headers
    P.append((0x238, u32(0x26385B), u32(0x263A00), ".text size"))
    P.append((0x196, struct.pack("<H", 0x8140), struct.pack("<H", 0x8100), "ASLR off"))
    P.append((0x288, u32(0x28AACC), u32(0x28AB00), ".data size"))
    # 1: rebinding rules (gamepad + keyboard)
    P.append((off(0x44413C), bytes.fromhex("833c8d546c6d0001750583f805754e"),
              b"\xe9" + rel32(0x44413C + 5, 0x664860) + b"\x90" * 10, "rebind pad"))
    P.append((off(0x664860), b"\0" * 42, rebind_cave(0x664860, 0xC7, 0x444199, 0x44414B), "rebind pad cave"))
    P.append((off(0x443F3D), bytes.fromhex("833c8d546c6d0001750583fa05754f"),
              b"\xe9" + rel32(0x443F3D + 5, 0x6648A0) + b"\x90" * 10, "rebind kb"))
    P.append((off(0x6648A0), b"\0" * 42, rebind_cave(0x6648A0, 0xD7, 0x443F9B, 0x443F4C), "rebind kb cave"))
    # 2: map button
    ic = input_cave(0x6648E0, pad_btn, vk)
    P.append((off(0x49C9CD), bytes.fromhex("8bc133c723c1"),
              b"\xe9" + rel32(0x49C9CD + 5, 0x6648E0) + b"\x90", "map input hook"))
    P.append((off(0x6648E0), b"\0" * len(ic), ic, "map input cave"))
    oc = open_cave(0x664940)
    P.append((off(0x48FB53), bytes.fromhex("8b4f105f5e5b") + b"\xe9" + rel32(0x48FB5E, 0x488BB0),
              b"\xe9" + rel32(0x48FB53 + 5, 0x664940) + b"\x90" * 6, "map open hook"))
    P.append((off(0x664940), b"\0" * len(oc), oc, "map open cave"))
    assert 0x6648E0 + len(ic) <= 0x664940 and 0x664940 + len(oc) <= 0x664A00
    # 4: quick transform (hold DANCE + d-pad)
    tc = transform_cave(TRANSFORM_CAVE, TRANSFORM_DIRS)
    P.append((off(0x47CA67), bytes.fromhex("8b87d0010000"),
              b"\xe9" + rel32(0x47CA67 + 5, TRANSFORM_CAVE + 4) + b"\x90", "transform hook"))
    P.append((off(TRANSFORM_CAVE), b"\0" * len(tc), tc, "transform cave"))
    assert 0x664940 + len(oc) <= TRANSFORM_CAVE and TRANSFORM_CAVE + len(tc) <= 0x664A00
    return P


# ---------- patch 3: widescreen (code lives in a new ".ws" section) ----------
# Assembled from rr_widescreen_asm.py (keystone) for code at 0x9DE000, data at 0x9DE800.
WS_VA, WS_RAW, WS_SIZE = 0x9DE000, 0x388400, 0x1000
WS_CODE = bytes.fromhex(
    "9c50510f110d40e89d00833d102a7000017579f30f10c8f30f590d30e89d00f30f580d38e89d00f30f2cc14083e0fe3d"
    "000100007d05b800010000a300e89d00f30f2ac8f30f590d34e89d00f30f110d04e89d008d8800fffffff30f2ac9f30f"
    "590d14e89d00f30f110d0ce89d00f30f2ac8f30f5e0d30e89d00f30f110df4e89d00f30f10052ce89d00eb1ec70500e8"
    "9d0000010000c70504e89d00000000c3c7050ce89d00000000000f100d40e89d0059589df30f1105c4b16c00e9afb7ab"
    "ff0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
    "0000000000000000000000000000000050a100e89d00a30c4b6d0058e992e0a6ff000000000000000000000000000000"
    "505152c70508e89d00000000c3a1c4b16c00a3f0e89d0081fa0010feff725a813d28e89d000010feff734ea120e89d00"
    "0b0524e89d007441a12c1895008b400469c0901a000005382e91008b50108d4a0c894810c70220000000c7420400e39d"
    "00a120e89d00c1e0100b0524e89d008942088b4c24048b14240fb7410c3b0588e89d0072083b058ce89d0072293b0580"
    "e89d0072123b0584e89d00730aa104e89d00a308e89d0081fa00d0ffff756ee8bc050000eb67c1e006f30f1080c85694"
    "008b01813890d66900751c8b402885c07415f30f1008f30f584818f30f590d14e89d00f30f58c10f2f0518e89d007223"
    "0f2f051ce89d007624f30f100510e89d00f30f58050ce89d00f30f110508e89d00eb0aa104e89d00a308e89d00891528"
    "e89d005a59585589e583ec0ce97521acff00000000000000000000000000000000000000000000000000000000000000"
    "0000000000000000000000000000000051ff742408e8c6feacff598b5424045631c0a320e89d00a324e89d008b41082b"
    "018b72082b3239f07d2c29f0d1f803012500f0ffff890201f08942088b012b02c1f80ca320e89d008b42082b4108c1f8"
    "0ca324e89d005ec204000000000000000000000000000000000000000000000000000000000000000000000000000000"
    "5356578b7c241089fbc1eb1081e7ffff00008b352c189500a100e89d0029d829d80faf460c99b980010000f7f98b4e08"
    "d1e929c17d0231c9890d68e89d00a100e89d0029f829f80faf460c99b980010000f7f98b4e08d1e901c13b4e087e038b"
    "4e08890d70e89d0031c0a360e89d00a364e89d00a374e89d008b460ca36ce89d00a37ce89d008b4608a378e89d008b46"
    "486a00680000803f68000000ff6a016860e89d006a02508b00ff90ac0000005f5e5bc300000000000000000000000000"
    "a1301895008b4008a380e89d008b4e0c8b01ff5034a1301895008b4008a384e89d00e9a417abff000000000000000000"
    "00000000000000000000000000000000a1301895008b4008a388e89d00e82e48abff50a1301895008b4008a38ce89d00"
    "58c300000000000000000000000000000000000000000000000000000000000060803dece89d0000c605ece89d00000f"
    "84bb000000813d00e89d00000100000f8eab0000008b352c1895008b460c01c031d2b903000000f7f18b5e08d1eb89d9"
    "29c17d0231c901c331c0a3a0e89d00a3a4e89d00890da8e89d00891db0e89d00a3b4e89d008b4608a3b8e89d008b460c"
    "a3ace89d00a3bce89d008b7e48c70590e89d00000000006890e89d006a006a006a00578b07ff50488b1d90e89d0085db"
    "742e68000000ff68a0e89d0053578b07ff908c00000068000000ff68b0e89d0053578b07ff908c000000538b03ff5008"
    "615589e583ec0ce90a59b0ff000000000000000000000000000000000000000000000000000000000000000000000000"
    "c605c0e89d0001e8f40100008b4e108b01ff5034e96c16abff0000000000000000000000000000000000000000000000"
    "0000000000000000000000000000000050b8000100002b0500e89d00d1f850db0424d911d95918b800010000030500e8"
    "9d00d1f8890424db0424d95130d959485858f64220040f85050ca5ffe9f70ba5ff000000000000000000000000000000"
    "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
    "f30f1005d4e89d00833d84e89d00007509803de8e89d00007452803dc0e89d00007549f30f2a4908f30f105138f30f59"
    "5124f30f58d10f2f15d8e89d0072130f2f0ddce89d00760af30f58050ce89d00eb1a0f2f0de0e89d0077110f2f15e4e8"
    "9d007308f30f5c050ce89d00f30f1105d0e89d00e80b000000c705d0e89d00000080c3c35589e583e4f8e9a75aa2ff00"
    "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
    "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
    "0000000000000000000000000000000050833d84e89d00000f9505e8e89d0031c0a380e89d00a384e89d00a388e89d00"
    "a38ce89d00a2c0e89d0058e9706fb0ff00000000000000000000000000000000505152a12c1895008b400469c0901a00"
    "0005382e91008b50108d4a0c894810c70220000000c7420480e79d00c74208000000005a5958c3000000000000000000"
    "c605ece89d0001c30000000000000000813d00e89d00000100007e5e0fb7410cc1e00683b8c856940000754e8b018138"
    "90d6690075448b402885c0743df30f10000f57c90f2fc172310f2f05fce89d007728f30f104818f30f5cc80f2e0df8e8"
    "9d007a167514c70508e89d00000000c3a1f4e89d00a3f0e89d00c3"
)
WS_DATA = bytes.fromhex(
    "00010000000000c3000000c300000000000000c30000003f0000c84200001c430000000000000000000000000000803f"
    "00008043000000bf77be7f3f000000000000000000000000000000000000000000000000000000000000000000000000"
    "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
    "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
    "00000000000000000000000000000000000080c3000080c30000bc4300004043000008430000a0430000000000000000"
    "0000803f0000803f0000804200004043"
)

WS_SITES = [  # (va, original, new)
    (0x499868, "f30f1105c4b16c00", "e993475400909090"),  # on resize: compute logical width
    (0x44C199, "c7050c4b6d0000010000", "e9621f59009090909090"),  # per frame: logical width 256 -> wide
    (0x4A03C0, "558bec83ec0c", "e95bdd530090"),  # per draw item: placement (world / HUD edges / centred menus) + bar clear
    (0x49F816, "28d96b00", "08e89d00"),  # projection x offset -> per-item variable
    (0x4AA51C, "e82f3c0000", "e85f3d5300"),  # camera clamp: centre narrow rooms
    (0x4AA549, "e8023c0000", "e8323d5300"),  # camera clamp (second call)
    (0x48FB83, "8b4e0c8b01ff5034", "e938e85400909090"),  # gameplay scene draw: note its matrix slots
    (0x430C64, "e8d71f0600", "e897d75a00"),  # HUD draw: note its matrix slots
    (0x4E3E20, "558bec83ec0c", "e91ba64f0090"),  # before Present: 4:3 bars for menus
    (0x404304, "8b0d0c4b6d00", "b90001000090"),  # GUI centre+x keeps the 256 centre
    (0x48FBBD, "8b4e108b01ff5034", "e97ee95400909090"),  # inventory/map overlay drawn: 4:3 bars this frame
    (0x42F1B2, "f64220047509", "e9c9f35a0090"),  # full-screen tint quad (fog, fades): full wide width
    (0x40195D, "34d96b00", "d0e89d00"),  # HD GUI x offset -256 -> per-element variable
    (0x404130, "558bec83e4f8", "e9cba45d0090"),  # HD GUI element draw: portraits follow the wide screen edge
    (0x49F7E0, "c4b16c00", "f0e89d00"),  # projection x factor -> per-item variable (cutscene letterbox full width)
    (0x4B2062, "e839360300", "e899c65200"),  # end of game frame: reset per-frame state (game thread)
    (0x4B2074, "e827360300", "e887c65200"),  # end of game frame (no-draw path)
    (0x4B2178, "e823350300", "e883c55200"),  # end of game frame: reset per-frame state, then hand list to render thread
]


def build_ws_patches():
    P = []
    P.append((0x13E, struct.pack("<H", 6), struct.pack("<H", 7), "section count"))
    P.append((0x188, u32(0x5DE000), u32(0x5DF000), "image size"))
    hdr = (b".ws" + bytes(5) + u32(WS_SIZE) + u32(WS_VA - 0x400000) + u32(WS_SIZE) + u32(WS_RAW)
           + bytes(12) + u32(0xE0000060))
    P.append((0x320, bytes(40), hdr, "section header"))
    for va, old, new in WS_SITES:
        P.append((off(va), bytes.fromhex(old), bytes.fromhex(new), "ws hook %x" % va))
    return P


def ws_section():
    sec = bytearray(WS_SIZE)
    sec[:len(WS_CODE)] = WS_CODE
    sec[0x800:0x800 + len(WS_DATA)] = WS_DATA
    return bytes(sec)


# ---------------------------------------------------------------- finding the game
GAME_SUBPATH = os.path.join("steamapps", "common", "RiskysRevenge", "executable", "RiskysRevenge.exe")


def steam_libraries():
    roots = []
    try:
        import winreg
        for hive, key, val in [(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam", "SteamPath"),
                               (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam", "InstallPath"),
                               (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Valve\Steam", "InstallPath")]:
            try:
                with winreg.OpenKey(hive, key) as k:
                    roots.append(winreg.QueryValueEx(k, val)[0])
            except OSError:
                pass
    except ImportError:
        pass
    roots += [r"C:\Program Files (x86)\Steam", r"C:\Program Files\Steam"]
    libs = []
    for r in roots:
        r = os.path.normpath(r)
        if r not in libs:
            libs.append(r)
        vdf = os.path.join(r, "steamapps", "libraryfolders.vdf")
        try:
            text = open(vdf, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        for p in re.findall(r'"path"\s+"([^"]+)"', text):
            p = os.path.normpath(p.replace("\\\\", "\\"))
            if p not in libs:
                libs.append(p)
    return libs


def find_game():
    here = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))
    candidates = [os.path.join(d, "RiskysRevenge.exe") for d in (os.getcwd(), here, os.path.join(here, "executable"))]
    candidates += [os.path.join(lib, GAME_SUBPATH) for lib in steam_libraries()]
    for c in candidates:
        if os.path.isfile(c):
            return c
    return None


# ---------------------------------------------------------------- install / uninstall
def sha(data):
    return hashlib.sha256(data).hexdigest()


def install(exe, widescreen=True, map_button="RT", map_key="M"):
    bak = exe + ".bak"
    k = map_key.upper()
    vk = KEYS.get(k, ord(k) if len(k) == 1 and k.isalnum() else None)
    if vk is None:
        raise SystemExit("Unsupported map key: " + map_key)
    # Always build from the untouched original, so re-running (or changing options) is safe.
    if os.path.exists(bak):
        src = bytearray(open(bak, "rb").read())
        if sha(src) != ORIGINAL_SHA256:
            raise SystemExit("RiskysRevenge.exe.bak is not the original game exe. "
                             "Use Steam > Properties > Installed Files > Verify, delete the .bak, and try again.")
    else:
        src = bytearray(open(exe, "rb").read())
        if sha(src) != ORIGINAL_SHA256:
            raise SystemExit("This RiskysRevenge.exe is not the version this patch was made for "
                             "(Steam release). If you patched it before with another tool, verify the game "
                             "files in Steam first.")
        shutil.copy2(exe, bak)
        print("Backup of the original saved as", bak)

    patches = build_patches(PAD_BUTTONS.index(map_button), vk)
    if widescreen:
        patches += build_ws_patches()
        src += ws_section()
    for o, old, new, what in patches:
        assert src[o:o + len(old)] == old, "unexpected bytes for " + what
        src[o:o + len(new)] = new
    try:
        open(exe, "wb").write(src)
    except PermissionError:
        raise SystemExit("Could not write RiskysRevenge.exe. Close the game and try again.")
    print("Patched:", exe)
    print("  - Jump can share the Accept button (Options > Control Config: JUMP = A, INTERACT = A, CANCEL = B)")
    print("  - Map button: %s on a gamepad, %s on the keyboard" % (map_button, k))
    print("  - Quick transform: hold DANCE + Up (Monkey), Down (Elephant), Left/Right (Mermaid)")
    if widescreen:
        print("  - Widescreen: in Options set Screen Mode to Stretch")


def uninstall(exe):
    bak = exe + ".bak"
    if not os.path.exists(bak):
        raise SystemExit("No backup found next to the exe; nothing to restore.")
    if sha(open(bak, "rb").read()) != ORIGINAL_SHA256:
        raise SystemExit("The .bak file is not the original exe; not restoring it. Verify the game files in Steam instead.")
    try:
        shutil.copy2(bak, exe)
    except PermissionError:
        raise SystemExit("Could not write RiskysRevenge.exe. Close the game and try again.")
    os.remove(bak)
    print("Original exe restored:", exe)


# ---------------------------------------------------------------- user interface
def menu(exe):
    print("Risky's Revenge PC Fixes", VERSION)
    print("Game found at:", exe)
    print()
    print("  1) Install all fixes (recommended)")
    print("  2) Install without widescreen")
    print("  3) Uninstall (restore the original exe)")
    print("  4) Quit")
    choice = input("Choose 1-4: ").strip()
    if choice == "1":
        install(exe, True)
    elif choice == "2":
        install(exe, False)
    elif choice == "3":
        uninstall(exe)


def main():
    ap = argparse.ArgumentParser(description="Risky's Revenge PC Fixes " + VERSION)
    ap.add_argument("path", nargs="?", help="RiskysRevenge.exe (optional; found automatically)")
    ap.add_argument("--exe", help="RiskysRevenge.exe (optional; found automatically)")
    ap.add_argument("--install", action="store_true", help="apply the fixes")
    ap.add_argument("--uninstall", "--restore", action="store_true", help="put the original exe back")
    ap.add_argument("--no-widescreen", action="store_true", help="leave the screen modes as they were")
    ap.add_argument("--map-button", default="RT", choices=PAD_BUTTONS, help="gamepad button for the map (default RT)")
    ap.add_argument("--map-key", default="M", help="keyboard key for the map: a letter/digit, TAB, SPACE, SHIFT, CTRL or ENTER (default M)")
    a = ap.parse_args()

    exe = a.exe or a.path or find_game()
    if exe and os.path.isdir(exe):
        for c in (os.path.join(exe, "RiskysRevenge.exe"), os.path.join(exe, "executable", "RiskysRevenge.exe")):
            if os.path.isfile(c):
                exe = c
    interactive = not (a.install or a.uninstall)
    try:
        if not exe or not os.path.isfile(exe):
            raise SystemExit("Could not find RiskysRevenge.exe. Drag it onto this patcher, "
                             "or put the patcher in the game's 'executable' folder.")
        if a.uninstall:
            uninstall(exe)
        elif a.install:
            install(exe, not a.no_widescreen, a.map_button, a.map_key)
        else:
            menu(exe)
    except SystemExit as e:
        if e.code not in (None, 0):
            print("Error:", e.code)
        if interactive:
            input("\nPress Enter to close.")
        sys.exit(0 if e.code in (None, 0) else 1)
    if interactive:
        input("\nPress Enter to close.")


if __name__ == "__main__":
    main()
