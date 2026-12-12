from re_lib import *
code=data[TOFF:TOFF+TSZ]
out=open('full.asm','w')
va=TVA; off=0
md.skipdata=True
for ins in md.disasm(code,TVA):
    out.write(f'{ins.address:08x}: {ins.mnemonic} {ins.op_str}\n')
