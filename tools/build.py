from re_lib import *
import struct, hashlib
def rel32(src_next, dst): return struct.pack('<i', dst-src_next)
def cave(at, other_reg_byte, skip, unbind):
    # other_reg_byte: ModRM for 'mov bh, <reg8>' : al->0xc7, dl->0xd7
    c=bytearray()
    c+=b'\x53'                              # push ebx
    c+=b'\x8b\x1c\x8d'+struct.pack('<I',0x6d6c54)  # mov ebx,[ecx*4+tbl]  (current row's action)
    c+=b'\x80\xe3\xfb'                      # and bl,0xfb
    c+=b'\x80\xfb\x01'                      # cmp bl,1
    c+=b'\x0f\x94\xc3'                      # sete bl   (cur is CANCEL/INTERACT)
    c+=b'\x88'+bytes([other_reg_byte])      # mov bh, al/dl  (other action)
    c+=b'\x80\xe7\xfb'                      # and bh,0xfb
    c+=b'\x80\xff\x01'                      # cmp bh,1
    c+=b'\x0f\x94\xc7'                      # sete bh   (other is CANCEL/INTERACT)
    c+=b'\x30\xfb'                          # xor bl,bh  -> ZF=0 when exactly one is a menu action
    c+=b'\x5b'                              # pop ebx (flags kept)
    c+=b'\x0f\x85'; c+=rel32(at+len(c)+4, skip)    # jnz skip_unbind
    c+=b'\xe9';     c+=rel32(at+len(c)+4, unbind)  # jmp unbind
    return bytes(c)
CAVE_PAD=0x664860; CAVE_KB=0x6648a0
patches=[]
# gamepad: 0x44413c..0x44414b (15 bytes)
site=0x44413c; patches.append((site, b'\xe9'+rel32(site+5,CAVE_PAD)+b'\x90'*10))
patches.append((CAVE_PAD, cave(CAVE_PAD,0xc7,0x444199,0x44414b)))
# keyboard: 0x443f3d..0x443f4c
site=0x443f3d; patches.append((site, b'\xe9'+rel32(site+5,CAVE_KB)+b'\x90'*10))
patches.append((CAVE_KB, cave(CAVE_KB,0xd7,0x443f9b,0x443f4c)))
for va,b in patches:
    off=va2off(va) if va<0x664860 else TOFF+(va-TVA)
    orig=data[off:off+len(b)]
    print(f'va {va:#x} off {off:#x} len {len(b)} orig {orig.hex()}')
    for ins in md.disasm(b,va): print(f'    {ins.address:08x}: {ins.mnemonic} {ins.op_str}')
print('text section header off', hex(text.get_file_offset()), 'vsize field off', hex(text.get_file_offset()+8))
print('dllchar off', hex(pe.OPTIONAL_HEADER.get_file_offset()+70), hex(pe.OPTIONAL_HEADER.DllCharacteristics))
print('sha256', hashlib.sha256(data).hexdigest(), len(data))
