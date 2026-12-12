# usage: hwbp.py ADDR [hits]  - record EIPs that write ADDR (4 bytes) using a WOW64 hw breakpoint
import ctypes, ctypes.wintypes as W, sys, mem, collections, time
k=ctypes.WinDLL('kernel32',use_last_error=True)
class WOW64_CONTEXT(ctypes.Structure):
    _fields_=[('ContextFlags',W.DWORD),('Dr0',W.DWORD),('Dr1',W.DWORD),('Dr2',W.DWORD),('Dr3',W.DWORD),('Dr6',W.DWORD),('Dr7',W.DWORD),
              ('Float',ctypes.c_byte*112),('SegGs',W.DWORD),('SegFs',W.DWORD),('SegEs',W.DWORD),('SegDs',W.DWORD),
              ('Edi',W.DWORD),('Esi',W.DWORD),('Ebx',W.DWORD),('Edx',W.DWORD),('Ecx',W.DWORD),('Eax',W.DWORD),
              ('Ebp',W.DWORD),('Eip',W.DWORD),('SegCs',W.DWORD),('EFlags',W.DWORD),('Esp',W.DWORD),('SegSs',W.DWORD),('Ext',ctypes.c_byte*512)]
CTX_DBG=0x10010; CTX_ALL=0x1003f
class EXCREC(ctypes.Structure):
    _fields_=[('Code',W.DWORD),('Flags',W.DWORD),('Rec',ctypes.c_void_p),('Addr',ctypes.c_void_p),('N',W.DWORD),('Info',ctypes.c_ulonglong*15)]
class DEBUG_EVENT(ctypes.Structure):
    _fields_=[('Code',W.DWORD),('Pid',W.DWORD),('Tid',W.DWORD),('pad',W.DWORD),('u',ctypes.c_byte*160)]
addr=int(sys.argv[1],16); want=int(sys.argv[2]) if len(sys.argv)>2 else 20; MODE=sys.argv[3] if len(sys.argv)>3 else 'w'
pid=mem.pid()
assert k.DebugActiveProcess(pid), ctypes.get_last_error()
k.DebugSetProcessKillOnExit(False)
threads={}
def setdr(th,on):
    c=WOW64_CONTEXT(); c.ContextFlags=CTX_DBG
    k.Wow64GetThreadContext(th,ctypes.byref(c))
    c.Dr0=addr if on else 0; c.Dr7=((1|(1<<16)|(3<<18)) if MODE=='w' else 1) if on else 0; c.Dr6=0
    k.Wow64SetThreadContext(th,ctypes.byref(c))
hits=collections.Counter(); regs={}
ev=DEBUG_EVENT(); armed=False; t0=time.time()
k.OpenThread.restype=W.HANDLE
try:
  while time.time()-t0<5 and sum(hits.values())<want:
    if not k.WaitForDebugEvent(ctypes.byref(ev),200): 
        continue
    cont=0x10002  # DBG_CONTINUE
    if ev.Code in (2,):  # CREATE_THREAD
        threads[ev.Tid]=k.OpenThread(0x1F03FF,False,ev.Tid)
        if armed: setdr(threads[ev.Tid],True)
    elif ev.Code==3:     # CREATE_PROCESS
        threads[ev.Tid]=k.OpenThread(0x1F03FF,False,ev.Tid)
    elif ev.Code==1:     # EXCEPTION
        er=EXCREC.from_buffer_copy(bytes(ev.u)[:ctypes.sizeof(EXCREC)])
        if er.Code in (0x80000003,0x4000001F) and not armed:
            for th in threads.values(): setdr(th,True)
            armed=True
        elif er.Code in (0x80000004,0x4000001E):
            th=threads.get(ev.Tid) or k.OpenThread(0x1F03FF,False,ev.Tid)
            c=WOW64_CONTEXT(); c.ContextFlags=CTX_ALL; k.Wow64GetThreadContext(th,ctypes.byref(c))
            hits[c.Eip]+=1
            try:
                import struct as S
                pp=mem.u(c.Esp+8); x,y=S.unpack('<ii',mem.read(pp,8))
                tr=[mem.u(c.Esp)]; bp=c.Ebp
                for _ in range(6):
                    tr.append(mem.u(bp+4)); bp=mem.u(bp)
                print('pos %.1f %.1f'%(x/4096,y/4096),' '.join('%x'%t for t in tr),flush=True)
            except Exception as e: print('err',e,flush=True)
            regs[c.Eip]=dict(eax=c.Eax,ebx=c.Ebx,ecx=c.Ecx,edx=c.Edx,esi=c.Esi,edi=c.Edi,ebp=c.Ebp,esp=c.Esp)
            c.Dr6=0
            if MODE=='x': c.EFlags|=0x10000
            k.Wow64SetThreadContext(th,ctypes.byref(c))
        else:
            cont=0x80010001  # not handled
    k.ContinueDebugEvent(ev.Pid,ev.Tid,cont)
finally:
    for th in threads.values(): setdr(th,False)
    # drain pending events briefly
    t1=time.time()
    while time.time()-t1<2 and k.WaitForDebugEvent(ctypes.byref(ev),50):
        if ev.Code==1:
            th=threads.get(ev.Tid)
            if th: setdr(th,False)
        k.ContinueDebugEvent(ev.Pid,ev.Tid,0x10002)
    k.DebugActiveProcessStop(pid)
print('detached',flush=True)
for e,n in hits.most_common(): print(hex(e),n,{a:hex(b) for a,b in regs[e].items()})
