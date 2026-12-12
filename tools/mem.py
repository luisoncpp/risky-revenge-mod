# Live memory + screenshot helper for RiskysRevenge.exe (32-bit, fixed base 0x400000 after our ASLR patch)
import ctypes, ctypes.wintypes as W, struct, sys, subprocess
k32=ctypes.WinDLL('kernel32',use_last_error=True); u32=ctypes.WinDLL('user32')
PROCESS_ALL=0x1F0FFF
def pid():
    out=subprocess.run(['tasklist','/FI','IMAGENAME eq RiskysRevenge.exe','/FO','CSV','/NH'],capture_output=True,text=True).stdout
    for line in out.splitlines():
        p=line.split('","')
        if len(p)>1 and 'Risky' in p[0]: return int(p[1])
    return None
_h=None
def h():
    global _h
    if _h is None:
        p=pid()
        if not p: sys.exit('game not running')
        _h=k32.OpenProcess(PROCESS_ALL,False,p)
        if not _h: sys.exit('OpenProcess failed %d'%ctypes.get_last_error())
    return _h
def read(addr,n):
    buf=ctypes.create_string_buffer(n); got=ctypes.c_size_t()
    if not k32.ReadProcessMemory(h(),ctypes.c_void_p(addr),buf,n,ctypes.byref(got)): raise OSError('read %x err %d'%(addr,ctypes.get_last_error()))
    return buf.raw
def write(addr,b):
    old=W.DWORD()
    k32.VirtualProtectEx(h(),ctypes.c_void_p(addr),len(b),0x40,ctypes.byref(old))
    got=ctypes.c_size_t()
    ok=k32.WriteProcessMemory(h(),ctypes.c_void_p(addr),b,len(b),ctypes.byref(got))
    k32.VirtualProtectEx(h(),ctypes.c_void_p(addr),len(b),old.value,ctypes.byref(old))
    k32.FlushInstructionCache(h(),ctypes.c_void_p(addr),len(b))
    if not ok: raise OSError('write err %d'%ctypes.get_last_error())
def u(addr): return struct.unpack('<I',read(addr,4))[0]
def f(addr): return struct.unpack('<f',read(addr,4))[0]
def wf(addr,v): write(addr,struct.pack('<f',v))
def wu(addr,v): write(addr,struct.pack('<I',v))
def window():
    p=pid(); found=[]
    @ctypes.WINFUNCTYPE(W.BOOL,W.HWND,W.LPARAM)
    def cb(hwnd,_):
        wp=W.DWORD(); u32.GetWindowThreadProcessId(hwnd,ctypes.byref(wp))
        if wp.value==p and u32.IsWindowVisible(hwnd): found.append(hwnd)
        return True
    u32.EnumWindows(cb,0); return found[0] if found else None
def shot(path):
    from PIL import ImageGrab
    hw=window(); r=W.RECT(); pt=W.POINT(0,0)
    u32.GetClientRect(hw,ctypes.byref(r)); u32.ClientToScreen(hw,ctypes.byref(pt))
    ctypes.windll.user32.SetProcessDPIAware()
    img=ImageGrab.grab(bbox=(pt.x,pt.y,pt.x+r.right,pt.y+r.bottom),all_screens=True)
    img.save(path); return img.size
class MBI(ctypes.Structure):
    _fields_=[('BaseAddress',ctypes.c_void_p),('AllocationBase',ctypes.c_void_p),('AllocationProtect',W.DWORD),('RegionSize',ctypes.c_size_t),('State',W.DWORD),('Protect',W.DWORD),('Type',W.DWORD)]
def regions(writable=True):
    a=0; m=MBI()
    while a<0x7fff0000 and k32.VirtualQueryEx(h(),ctypes.c_void_p(a),ctypes.byref(m),ctypes.sizeof(m)):
        base=m.BaseAddress or 0
        if m.State==0x1000 and (m.Protect & (0x04|0x40 if writable else 0xee)) and not (m.Protect & 0x100):
            yield base,m.RegionSize
        a=base+m.RegionSize
def scan(pattern):
    import re
    res=[]
    for b,s in regions():
        try: d=read(b,s)
        except OSError: continue
        for mm in re.finditer(re.escape(pattern) if isinstance(pattern,bytes) else pattern,d,re.S): res.append(b+mm.start())
    return res
def shot2(path):
    """Capture the whole client area via PrintWindow (works even if partly off-screen)."""
    from PIL import Image
    g=ctypes.windll.gdi32; hw=window(); ctypes.windll.user32.SetProcessDPIAware()
    r=W.RECT(); u32.GetClientRect(hw,ctypes.byref(r)); w,hh=r.right,r.bottom
    hdc=u32.GetDC(hw); mdc=g.CreateCompatibleDC(hdc); bmp=g.CreateCompatibleBitmap(hdc,w,hh); g.SelectObject(mdc,bmp)
    u32.PrintWindow(hw,mdc,3)  # PW_CLIENTONLY|PW_RENDERFULLCONTENT
    class BIH(ctypes.Structure):
        _fields_=[('a',W.DWORD),('w',W.LONG),('h',W.LONG),('p',W.WORD),('b',W.WORD),('c',W.DWORD),('s',W.DWORD),('x',W.LONG),('y',W.LONG),('u',W.DWORD),('i',W.DWORD)]
    bi=BIH(40,w,-hh,1,32,0,0,0,0,0,0); buf=ctypes.create_string_buffer(w*hh*4)
    g.GetDIBits(mdc,bmp,0,hh,buf,ctypes.byref(bi),0)
    g.DeleteObject(bmp); g.DeleteDC(mdc); u32.ReleaseDC(hw,hdc)
    Image.frombuffer('RGBA',(w,hh),buf.raw,'raw','BGRA',0,1).convert('RGB').save(path); return w,hh
def alloc(n):
    k32.VirtualAllocEx.restype=ctypes.c_void_p
    a=k32.VirtualAllocEx(h(),None,n,0x3000,0x40)
    if not a: raise OSError('alloc')
    return a
