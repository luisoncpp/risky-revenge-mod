# for each address: find function start, list strings referenced in the function
from re_lib import *
import sys,re as _re,bisect,io
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8',errors='replace')
L=open('full.asm').read().splitlines()
addrs=[int(l[:8],16) for l in L]
def fstart(a):
    i=bisect.bisect_left(addrs,a)
    while i>0:
        if L[i].endswith('push ebp') and 'mov ebp, esp' in L[i+1]: return i
        if 'int3' in L[i-1] and 'int3' not in L[i]: return i
        i-=1
def fend(i):
    j=i+1
    while j<len(L) and not ('int3' in L[j] ): j+=1
    return j
for a in sys.argv[1:]:
    a=int(a,16); i=fstart(a); j=fend(bisect.bisect_left(addrs,a))
    strs=[]
    for l in L[i:j]:
        for m in _re.findall(r'0x(6[6-9a-b][0-9a-f]{4})\b',l):
            try:
                s=cstr(int(m,16))
                if len(s)>=4 and s.isprintable(): strs.append(s[:40])
            except: pass
        for m in _re.findall(r'\[0x(6[c-f][0-9a-f]{4})\]',l):
            try:
                p=u32(int(m,16))
                if 0x665000<=p<0x6c8000:
                    s=cstr(p)
                    if len(s)>=4 and s.isprintable(): strs.append('*'+s[:40])
            except: pass
    print(f'{a:#x} in func {L[i][:8]}..{L[j-1][:8]} ({j-i} ins): {sorted(set(strs))[:12]}')
