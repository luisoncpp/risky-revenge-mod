# live widescreen prototype: python ws_live.py on|off
import mem,struct,sys,time,os
SITE=0x4a03c0; ORIG=bytes.fromhex('558bec83ec0c')
MUL=0x49f816   # operand of mulss xmm0,[0x6bd928] in the main projection (mode 1 path)
STATE='ws_state.txt'
def rel(n,d): return struct.pack('<i',d-n)
def build(B):
    V=B; CAVE=B+0x40
    HUDOFF,NEG128,DX,HALF,THL,THR=V,V+4,V+8,V+12,V+16,V+20
    c=bytearray()
    c+=b'\x50\x51\x52'
    c+=b'\xc7\x05'+struct.pack('<I',HUDOFF)+struct.pack('<f',-128)
    c+=b'\x81\xfa\x00\x10\xfe\xff'          # cmp edx,0xfffe1000
    c+=b'\x0f\x82'+b'\0\0\0\0'; j_done1=len(c)
    c+=b'\x0f\xb7\x41\x0c'                  # movzx eax,word [ecx+0xc]
    c+=b'\x0f\x57\xc0'                      # xorps xmm0,xmm0
    c+=b'\x66\x3d\xff\xff'                  # cmp ax,0xffff
    c+=b'\x74\x0b'                          # je +12
    c+=b'\xc1\xe0\x06'                      # shl eax,6
    c+=b'\xf3\x0f\x10\x80'+struct.pack('<I',0x945698+0x30)  # movss xmm0,[eax+..]  (9 bytes total w/ shl =12)
    c+=b'\x8b\x01'                          # mov eax,[ecx]
    c+=b'\x81\x38'+struct.pack('<I',0x69d690)  # cmp dword [eax],0x69d690
    c+=b'\x75\x1c'                          # jne skip (+28)
    c+=b'\x8b\x40\x28'                      # mov eax,[eax+0x28]
    c+=b'\x85\xc0'                          # test eax,eax
    c+=b'\x74\x15'                          # je skip (+21)
    c+=b'\xf3\x0f\x10\x08'                  # movss xmm1,[eax]
    c+=b'\xf3\x0f\x58\x48\x18'              # addss xmm1,[eax+0x18]
    c+=b'\xf3\x0f\x59\x0d'+struct.pack('<I',HALF)  # mulss xmm1,[HALF]
    c+=b'\xf3\x0f\x58\xc1'                  # addss xmm0,xmm1   (4+5+8+4=21)
    # skip:
    c+=b'\x0f\x2f\x05'+struct.pack('<I',THL)   # comiss xmm0,[THL]
    c+=b'\x72\x0b'                          # jb left (+11)
    c+=b'\x0f\x2f\x05'+struct.pack('<I',THR)   # comiss xmm0,[THR]
    c+=b'\x77\x1c'                          # ja right (+22)
    c+=b'\xeb\x32'                          # jmp done (+38)
    # left:
    c+=b'\xf3\x0f\x10\x05'+struct.pack('<I',NEG128)
    c+=b'\xf3\x0f\x5c\x05'+struct.pack('<I',DX)
    c+=b'\xf3\x0f\x11\x05'+struct.pack('<I',HUDOFF)
    c+=b'\xeb\x18'
    # right:
    c+=b'\xf3\x0f\x10\x05'+struct.pack('<I',NEG128)
    c+=b'\xf3\x0f\x58\x05'+struct.pack('<I',DX)
    c+=b'\xf3\x0f\x11\x05'+struct.pack('<I',HUDOFF)
    done=len(c)
    c[j_done1-4:j_done1]=struct.pack('<i',done-j_done1)
    c+=b'\x5a\x59\x58'+ORIG
    c+=b'\xe9'+rel(CAVE+len(c)+5,SITE+6)
    return bytes(c),V,CAVE
def on():
    assert mem.read(SITE,6)==ORIG and mem.u(MUL)==0x6bd928
    B=mem.alloc(0x1000)
    c,V,CAVE=build(B)
    r=mem.u(0x95182c); w,hh=mem.u(r+8),mem.u(r+0xc); fs=w/hh*0.75
    HUDOFF=V
    mem.write(V,struct.pack('<6f',-128,-128,128*fs-128,0.5,100,156))
    mem.write(CAVE,c)
    open(STATE,'w').write('%d %d %r'%(mem.u(0x702a10),B,mem.f(0x6cb1c4)))
    mem.wu(0x702a10,1); mem.wf(0x6cb1c4,1.0)
    mem.wu(MUL,HUDOFF)
    mem.write(SITE,b'\xe9'+rel(SITE+5,CAVE)+b'\x90')
    print('on, dx=%.2f'%(128*fs-128))
def off():
    m,B,f=open(STATE).read().split(); 
    mem.write(SITE,ORIG); mem.wu(MUL,0x6bd928)
    mem.wu(0x702a10,int(m)); mem.wf(0x6cb1c4,float(f)); os.remove(STATE); print('off')
def dis():
    import capstone
    c,V,CAVE=build(0x10000000)
    for i in capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_32).disasm(c,CAVE): print('%x: %s %s'%(i.address,i.mnemonic,i.op_str))
{'on':on,'off':off,'dis':dis}[sys.argv[1]]()
