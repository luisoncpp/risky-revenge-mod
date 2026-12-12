# Log draw items (chains in front of the widescreen item hook). Restores the site afterwards.
import mem,struct,time,pickle,sys
SITE=0x4a03c0; cur=mem.read(SITE,6); assert cur[0]==0xe9,cur.hex()
tgt=SITE+5+struct.unpack('<i',cur[1:5])[0]
B=mem.alloc(0x40000); CAVE=B; CNT=B+0x1000; ARR=B+0x1010; N=3000; ST=24
def rel(n,d): return struct.pack('<i',d-n)
c=b'\x50\x53'                                    # push eax; push ebx
c+=b'\xa1'+struct.pack('<I',CNT)+b'\x3d'+struct.pack('<I',N)+b'\x73\x00'
j=len(c)-1
c+=b'\x6b\xc0'+bytes([ST])+b'\x05'+struct.pack('<I',ARR)   # imul eax,eax,24; add eax,ARR
c+=b'\x89\x10\x89\x48\x04'                       # [eax]=edx [eax+4]=ecx
c+=b'\x0f\xb7\x59\x0c\x89\x58\x08'               # movzx ebx,word[ecx+c]; [eax+8]=ebx
c+=b'\x8b\x1d'+struct.pack('<I',0x9de880)+b'\x89\x58\x0c'  # S0
c+=b'\x8b\x1d'+struct.pack('<I',0x9de884)+b'\x89\x58\x10'  # S1
c+=b'\x8b\x1d'+struct.pack('<I',0x9de888)+b'\x89\x58\x14'  # H0
c+=b'\xff\x05'+struct.pack('<I',CNT)
c=bytearray(c); c[j]=len(c)-j-1
c+=b'\x5b\x58'+b'\xe9'+rel(CAVE+len(c)+2+5,tgt)
mem.write(CAVE,bytes(c))
mem.write(SITE,b'\xe9'+rel(SITE+5,CAVE)+b'\x90')
time.sleep(0.1)
mem.write(SITE,cur)
n=mem.u(CNT); raw=mem.read(ARR,ST*n)
items=[struct.unpack_from('<6I',raw,i*ST) for i in range(n)]
info={}
for k,it,sl,s0,s1,h0 in items:
    if it in info: continue
    try:
        mesh=mem.u(it); vt=mem.u(mesh); va=mem.u(mesh+0x28) if vt==0x69d690 else 0
        nv=0; xs=[]
        if va:
            v=mem.read(va,0x18*4); xs=[struct.unpack_from('<3f',v,i*0x18) for i in range(4)]
        tx=mem.f(0x945698+sl*0x40+0x30); ty=mem.f(0x945698+sl*0x40+0x34)
        info[it]=(mesh,vt,xs,tx,ty,mem.read(it,0x20).hex())
    except OSError as e: info[it]=None
pickle.dump((items,info),open(sys.argv[1] if len(sys.argv)>1 else 'items.pkl','wb'))
print('calls',n)
