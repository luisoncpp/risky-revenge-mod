import mem,struct,time,pickle
SITE=0x4a03c0; orig=mem.read(SITE,6); assert orig==bytes.fromhex('558bec83ec0c'),orig.hex()
B=mem.alloc(0x40000); CAVE=B; CNT=B+0x1000; ARR=B+0x1010; N=4000
def rel(n,d): return struct.pack('<i',d-n)
c=b'\x50\xa1'+struct.pack('<I',CNT)+b'\x3d'+struct.pack('<I',N)+b'\x73\x13'   # push eax; mov eax,[CNT]; cmp eax,N; jae +19
c+=b'\x89\x14\xc5'+struct.pack('<I',ARR)+b'\x89\x0c\xc5'+struct.pack('<I',ARR+4)+b'\xff\x05'+struct.pack('<I',CNT)
c+=b'\x58'+orig; c+=b'\xe9'+rel(CAVE+len(c)+5,SITE+6)
mem.write(CAVE,c)
mem.write(SITE,b'\xe9'+rel(SITE+5,CAVE)+b'\x90')
time.sleep(0.25)
mem.write(SITE,orig)
n=mem.u(CNT); arr=struct.unpack('<%dI'%(2*n),mem.read(ARR,8*n))
items=[(arr[2*i],arr[2*i+1]) for i in range(n)]
dump={it:mem.read(it,0x20) for _,it in items[:600] if it}
pickle.dump((items,dump),open('items.pkl','wb'))
print('calls',n)
