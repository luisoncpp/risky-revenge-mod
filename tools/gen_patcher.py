# usage: python tools/gen_patcher.py PATCHER.py  - refresh WS_CODE/WS_DATA/WS_SITES from rr_widescreen_asm.py
import sys,os,re,textwrap
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
import rr_widescreen_asm as ws_asm
p=sys.argv[1]
s=open(p,'rb').read().decode('utf-8').replace('\r\n','\n')
code,labels=ws_asm.assemble(0x9DE000,0x9DE800); code=code.rstrip(b'\0'); data=ws_asm.data_init()
assert len(code)<=0x800 and len(data)<=0x800
def blob(name,b):
    return name+' = bytes.fromhex(\n'+''.join('    "%s"\n'%l for l in textwrap.wrap(b.hex(),96))+')\n'
desc={0x499868:'on resize: compute logical width',0x44c199:'per frame: logical width 256 -> wide',
 0x4a03c0:'per draw item: placement (world / HUD edges / centred menus) + bar clear',
 0x49f816:'projection x offset -> per-item variable',0x4aa51c:'camera clamp: centre narrow rooms',
 0x4aa549:'camera clamp (second call)',0x48fb83:'gameplay scene draw: note its matrix slots',
 0x430c64:'HUD draw: note its matrix slots',0x4e3e20:'before Present: 4:3 bars for menus',
 0x404304:'GUI centre+x keeps the 256 centre',
 0x48fbbd:'inventory/map overlay drawn: 4:3 bars this frame',
 0x42f1b2:'full-screen tint quad (fog, fades): full wide width',
 0x40195d:'HD GUI x offset -256 -> per-element variable',
 0x404130:'HD GUI element draw: portraits follow the wide screen edge',
 0x4b2062:'end of game frame: reset per-frame state (game thread)',
 0x4b2074:'end of game frame (no-draw path)',
 0x4b2178:'end of game frame: reset per-frame state, then hand list to render thread',
 0x49f7e0:'projection x factor -> per-item variable (cutscene letterbox full width)'}
sites='WS_SITES = [  # (va, original, new)\n'+''.join('    (0x%X, "%s", "%s"),  # %s\n'%(va,o.hex(),n.hex(),desc[va]) for va,o,n in ws_asm.site_patches(labels,0x9DE800))+']\n'
new=blob('WS_CODE',code)+blob('WS_DATA',data)+'\n'+sites
a=s.index('WS_CODE = bytes.fromhex('); b=s.index(']\n',s.index('WS_SITES = ['))+2
s=s[:a]+new+s[b:]
open(p,'wb').write(s.replace('\n','\r\n').encode('utf-8'))
print('ok code',hex(len(code)))
