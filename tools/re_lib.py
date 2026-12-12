import pefile, capstone, struct, pickle, os, re
EXE='E:/SteamLibrary/steamapps/common/RiskysRevenge/executable/RiskysRevenge.exe.bak'
pe=pefile.PE(EXE, fast_load=True)
BASE=pe.OPTIONAL_HEADER.ImageBase
data=open(EXE,'rb').read()
secs={s.Name.rstrip(b'\0').decode():s for s in pe.sections}
def va2off(va):
    return pe.get_offset_from_rva(va-BASE)
def off2va(off):
    return pe.get_rva_from_offset(off)+BASE
def rd(va,n): o=va2off(va); return data[o:o+n]
def u32(va): return struct.unpack('<I',rd(va,4))[0]
def cstr(va):
    o=va2off(va); e=data.index(b'\0',o); return data[o:e].decode('latin1')
md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_32); md.detail=False
text=secs['.text']; TVA=BASE+text.VirtualAddress; TOFF=text.PointerToRawData; TSZ=text.Misc_VirtualSize
def dis(va,n=40):
    o=va2off(va)
    out=[]
    for i,ins in enumerate(md.disasm(data[o:o+n*8],va)):
        if i>=n: break
        out.append(ins)
    return out
def show(va,n=40):
    for i in dis(va,n): print(f'{i.address:08x}: {i.bytes.hex():<20} {i.mnemonic} {i.op_str}')
def find_str(s):
    return [off2va(m.start()) for m in re.finditer(re.escape(s.encode())+b'\0',data)]
def find_dword(v):
    b=struct.pack('<I',v); res=[];i=data.find(b)
    while i!=-1:
        try: res.append(off2va(i))
        except: pass
        i=data.find(b,i+1)
    return res
