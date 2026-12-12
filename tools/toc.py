import struct,sys
d=open(sys.argv[1],'rb').read()
hdr,n=struct.unpack_from('<II',d,0)
print('hdr',hdr,'count',n)
# entries: "FILELINK_____END" then off,size,name\0 padded
i=8; out=[]
import re
for m in re.finditer(rb'FILELINK_____END',d[:hdr+64]):
    p=m.end()
    off,size=struct.unpack_from('<II',d,p)
    name=d[p+8:d.index(b'\0',p+8)].decode('latin1')
    out.append((name,off,size))
for o in out: print(o)
if len(sys.argv)>2:
    for name,off,size in out:
        if sys.argv[2] in name:
            sys.stdout.flush(); sys.stdout.buffer.write(d[hdr+off:hdr+off+size][:3000]); print()
