import mem,struct,sys,capstone
SITES=[0x4aa51c,0x4aa549]; TGT=0x4ae150
def rel(n,d): return struct.pack('<i',d-n)
def build(C):
    c=bytearray()
    c+=b'\x51\xff\x74\x24\x08'; c+=b'\xe8'+rel(C+len(c)+5,TGT); c+=b'\x59'   # push ecx; push [esp+8]; call clamp; pop ecx
    c+=b'\x8b\x54\x24\x04\x56'                     # mov edx,[esp+4]; push esi
    c+=b'\x8b\x41\x08\x2b\x01'                     # mov eax,[ecx+8]; sub eax,[ecx]
    c+=b'\x8b\x72\x08\x2b\x32'                     # mov esi,[edx+8]; sub esi,[edx]
    c+=b'\x39\xf0\x7d\x12'                         # cmp eax,esi; jge out(+18)
    c+=b'\x29\xf0\xd1\xf8\x03\x01'                 # sub eax,esi; sar eax,1; add eax,[ecx]
    c+=b'\x25\x00\xf0\xff\xff'                     # and eax,0xfffff000
    c+=b'\x89\x02\x01\xf0\x89\x42\x08'             # mov [edx],eax; add eax,esi; mov [edx+8],eax
    c+=b'\x5e\xc2\x04\x00'                         # out: pop esi; ret 4
    return bytes(c)
if sys.argv[1]=='dis':
    for i in capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_32).disasm(build(0x10000000),0x10000000): print('%x: %s %s'%(i.address,i.mnemonic,i.op_str))
elif sys.argv[1]=='on':
    for s in SITES: assert mem.read(s,5)==b'\xe8'+rel(s+5,TGT)
    C=mem.alloc(0x100); mem.write(C,build(C))
    for s in SITES: mem.write(s+1,rel(s+5,C))
    print('on')
elif sys.argv[1]=='off':
    for s in SITES: mem.write(s+1,rel(s+5,TGT))
    print('off')
