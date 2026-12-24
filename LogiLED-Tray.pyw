# -*- coding: utf-8 -*-
"""LogiLED 4.0 | Windows, Python 3.10+ and Tk. No external packages.
HID++ reference: https://openlogi.org/hidpp/features/x2202-extended-adjustable-dpi
Reads only the specified model. Output limited to showSensorDpiStatus and
temporary host control with user permission. No flash, DPI or button writes.
"""
import random, json
import ctypes as C
import sys, os, time, threading, queue, subprocess
from pathlib import Path
import tkinter as tk
from tkinter import messagebox

MODEL = 'PRO X SUPERLIGHT 2 SE'
PORTS = {0xc09b: 255, 0xc547: 1}
HANDLE, DWORD, WORD, PTR = C.c_void_p, C.c_uint32, C.c_uint16, C.c_void_p

class Overlap(C.Structure):
    _fields_ = [('internal', C.c_size_t), ('count', C.c_size_t), ('off', DWORD),
                ('hi', DWORD), ('event', HANDLE)]

class Attributes(C.Structure):
    _fields_ = [('size', DWORD), ('vid', WORD), ('pid', WORD), ('ver', WORD)]

def bind(dll, name, result, *args):
    f = getattr(dll, name)
    f.restype, f.argtypes = result, list(args)
    return f

if sys.platform == 'win32':
    import winreg
    k = C.WinDLL('kernel32.dll', use_last_error=True)
    h = C.WinDLL('hid.dll', use_last_error=True)
    cm = C.WinDLL('cfgmgr32.dll', use_last_error=True)
    getGuid = bind(h,'HidD_GetHidGuid',None,PTR)
    getSize = bind(cm,'CM_Get_Device_Interface_List_SizeW',DWORD,PTR,PTR,PTR,DWORD)
    getList = bind(cm,'CM_Get_Device_Interface_ListW',DWORD,PTR,PTR,PTR,DWORD,DWORD)
    getAttr = bind(h,'HidD_GetAttributes',C.c_ubyte,HANDLE,PTR)
    getPD = bind(h,'HidD_GetPreparsedData',C.c_ubyte,HANDLE,PTR)
    freePD = bind(h,'HidD_FreePreparsedData',C.c_ubyte,PTR)
    getCaps = bind(h,'HidP_GetCaps',DWORD,PTR,PTR)
    openFile = bind(k,'CreateFileW',HANDLE,C.c_wchar_p,DWORD,DWORD,PTR,DWORD,DWORD,HANDLE)
    closeHandle = bind(k,'CloseHandle',C.c_int,HANDLE)
    newEvent = bind(k,'CreateEventW',HANDLE,PTR,C.c_int,C.c_int,PTR)
    readFile = bind(k,'ReadFile',C.c_int,HANDLE,PTR,DWORD,PTR,PTR)
    writeFile = bind(k,'WriteFile',C.c_int,HANDLE,PTR,DWORD,PTR,PTR)
    cancelIO = bind(k,'CancelIoEx',C.c_int,HANDLE,PTR)
    resultIO = bind(k,'GetOverlappedResult',C.c_int,HANDLE,PTR,PTR,C.c_int)
    waitFor = bind(k,'WaitForSingleObject',DWORD,HANDLE,DWORD)
    makeMutex = bind(k,'CreateMutexW',HANDLE,PTR,C.c_int,C.c_wchar_p)

def paths():
    guid, n = C.create_string_buffer(16), DWORD()
    getGuid(guid)
    for _ in range(3):
        if getSize(C.byref(n),guid,None,0) or not 1 <= n.value <= 4000000:
            break
        buf = C.create_unicode_buffer(n.value)
        if not getList(guid,None,buf,n,0):
            return [x for x in buf[:].split(chr(0)) if x]
    raise OSError('Windows nie zwrócił listy urządzeń HID.')

def suitable(handle, pid):
    a = Attributes()
    a.size = C.sizeof(a)
    if not getAttr(handle,C.byref(a)) or (a.vid,a.pid)!=(0x046d,pid):
        return False
    pd = PTR()
    if not getPD(handle,C.byref(pd)):
        return False
    try:
        # HIDP_CAPS begins with usage, page, input and output lengths.
        caps = (WORD*64)()
        return (getCaps(pd,caps)==0x110000 and caps[1] in (0xff00,0xff43)
                and caps[2]==20 and caps[3]==20)
    finally:
        freePD(pd)

class Port:
    def __init__(self, handle, pid):
        self.h, self.pid, self.addr, self.tag = handle, pid, PORTS[pid], 8

    def close(self):
        if self.h:
            closeHandle(self.h)
            self.h = None

    def io(self, data, ms):
        ov, n = Overlap(), DWORD()
        ov.event = newEvent(None,1,0,None)
        if not ov.event:
            raise C.WinError(C.get_last_error())
        buf = C.create_string_buffer(20)
        if data is not None:
            buf.raw = data
        try:
            op = readFile if data is None else writeFile
            if not op(self.h,buf,20,C.byref(n),C.byref(ov)):
                err = C.get_last_error()
                if err!=997:
                    raise C.WinError(err)
                if waitFor(ov.event,ms)!=0:
                    cancelIO(self.h,C.byref(ov))
                    resultIO(self.h,C.byref(ov),C.byref(n),1)
                    raise TimeoutError('Brak odpowiedzi USB.')
            if not resultIO(self.h,C.byref(ov),C.byref(n),1):
                raise C.WinError(C.get_last_error())
            if n.value!=20:
                raise OSError('Niepełny raport HID.')
            return buf.raw
        finally:
            closeHandle(ov.event)

    def call(self, idx, fn, *args):
        self.tag = self.tag%15 + 1
        code = (fn<<4) | self.tag
        data = bytes([17,self.addr,idx,code,*args]).ljust(20,b'\0')
        self.io(data,850)
        end = time.monotonic()+1.0
        while time.monotonic()<end:
            a = self.io(None,max(1,int((end-time.monotonic())*1000)))
            if a[0]!=17 or (a[1]!=self.addr and not (self.addr==255 and a[1]==0)):
                continue
            if a[2] in (255,143) and a[3:5]==bytes([idx,code]):
                if a[2]==143 and a[5] in (7,8,9):
                    raise OSError('Odbiornik czeka na mysz.')
                raise RuntimeError(f'HID++ 0x{a[5]:02X} przy {idx:02X}/{fn}. Mysz odrzuciła komendę.')
            if a[2:4]==bytes([idx,code]):
                if idx==0 and fn==1 and a[6]!=90:
                    continue
                return a[4:]
        raise TimeoutError('Brak pasującej odpowiedzi HID++.')

def require(cond, msg):
    if not cond:
        raise RuntimeError(msg)

class Session:
    def __init__(self, port):
        self.p = port
        self.ask = port.call
        self.switched = self.sent = False

    def identify(self):
        q = self.ask
        require(q(0,1,0,0,90)[:3]==bytes([4,2,90]),'Inna wersja HID++.')
        def index(id):
            return q(0,0,id>>8,id&255)[0]
        require(index(5)==3 and q(3,2)[0]==3,'Nie rozpoznano myszy.')
        n = q(3,0)[0]
        require(0<n<=64,'Nieznana długość nazwy.')
        name = b''.join(q(3,1,i) for i in range(0,n,16))[:n].rstrip(b'\0 ').decode('ascii','replace')
        require(name==MODEL,'Nie pasuje model myszy.')
        require(index(0x2202)==9 and index(0x8100)==13,'Inny układ funkcji myszy.')

    def mode(self):
        m = self.ask(13,2)[0]
        require(m in (1,2),'Nieznany tryb pracy.')
        return m

    def dpi(self):
        a = self.ask(9,5,0)
        require(len(a)>=10 and a[0]==0 and any(a[1:3]),'Nie udało się potwierdzić DPI.')
        return (int.from_bytes(a[1:3],'big'),int.from_bytes(a[5:7],'big'))

    def start(self, allow_host, level):
        self.identify()
        m = self.mode()
        caps = self.ask(9,1,0)
        require(caps[0]==0 and caps[1]>=5,f'Liczba zgłoszonych poziomów DPI: {caps[1]}. Brak potwierdzenia poziomu 5.')
        self.orig = self.dpi()
        if m==1:
            require(allow_host,'Mysz korzysta z pamięci wewnętrznej. Aby przetestować przełączenie, zaznacz zgodę na tryb komputera.')
            self.switched = True
            self.ask(13,1,2)
            time.sleep(.15)
        self.refresh(level)

    def refresh(self, level, on=True):
        require(type(level) is int and 1 <= level <= 5, "Niepoprawny kolor.")
        require(self.mode()==2,'Zmienił się tryb pracy myszy. Sprawdź, czy G HUB jest zamknięty.')
        require(self.dpi()==self.orig,'Zmieniła się czułość. Przerywam.')
        self.last = level
        self.sent = True
        require(self.ask(9,7,0,level,2 if on else 3,1)[0]==0,'Nie potwierdzono polecenia LED.')
        require(self.dpi()==self.orig,'Zmiana DPI podczas pracy. Zatrzymano.')

    def restore(self):
        issues = []
        if self.sent:
            try:
                self.ask(9,7,0,self.last,3,1)
            except Exception:
                issues.append('Nie potwierdzono zgaszenia.')
        if self.switched:
            try:
                self.ask(13,1,1)
                time.sleep(.15)
                require(self.mode()==1 and self.dpi()==self.orig,'Tryb lub DPI.')
            except Exception:
                issues.append('Nie potwierdzono powrotu do profilu myszy.')
        self.p.close()
        if issues:
            raise RuntimeError(' '.join(issues)+' Wyłącz i włącz mysz, sprawdź profil.')

def connect():
    all_paths = paths()
    last = 'Nie wykryto myszy. Podłącz ją kablem lub wybudź i sprawdź odbiornik.'
    for pid in PORTS:
        for path in all_paths:
            if f'vid_046d&pid_{pid:04x}' not in path.lower():
                continue
            f = openFile(path,0xc0000000,3,None,3,0x40000000,None)
            if f in (None,HANDLE(-1).value):
                continue
            p = Port(f,pid)
            try:
                if suitable(f,pid):
                    s = Session(p)
                    s.identify()
                    return s
            except (RuntimeError,OSError) as exc:
                last = str(exc)
            p.close()
    raise OSError(last)

# Optional login launch for this Windows user, only through the explicit UI button.
RUNKEY = r'Software\Microsoft\Windows\CurrentVersion\Run'
APP = 'LogiLED-Superlight2SE'
def start_command(host):
    exe = Path(sys.executable).with_name('pythonw.exe')
    require(exe.exists(),'Potrzebny jest pythonw.exe z instalacji Pythona dla Windows.')
    cmd = subprocess.list2cmdline([str(exe),str(Path(__file__).resolve()),'--start']+(['--host'] if host else []))
    require(len(cmd)<260,'Przenieś plik do folderu o krótszej ścieżce i spróbuj ponownie.')
    return cmd

def startup_value():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,RUNKEY) as key:
            return winreg.QueryValueEx(key,APP)[0]
    except FileNotFoundError:
        return None

# The hidden, unowned native window receives notification area events even
# while the Tk panel is withdrawn. Tk already runs the Windows message pump.
import struct
from pathlib import PureWindowsPath
TRAY_CLASS='LogiLED.Superlight2SE.Palette4'
CALLBACK=0x8000+41
OPEN_PANEL=CALLBACK+1

def known_startup(value,cmd):
    if not value:return 'off'
    if value==cmd:return 'on'
    # Accept a legacy launch only if it matches this app's exact command format.
    import re
    pat=r'(?:"([^"]+)"|([^" ]+)) (?:"([^"]+)"|([^" ]+)) --start( --host)?'
    m=re.fullmatch(pat,value) if isinstance(value,str) else None
    if not m:return 'unknown'
    exe=PureWindowsPath(m[1] or m[2])
    path=PureWindowsPath(m[3] or m[4])
    if not exe.is_absolute() or not path.is_absolute() or exe.name.lower()!='pythonw.exe':
        return 'unknown'
    if path.name.lower() in ('logiled-paleta.pyw','logiled.pyw','logiled-tray.pyw'):
        return 'old'
    return 'unknown'

def startup_status():
    old=startup_value()
    return known_startup(old,start_command(True)) if old else 'off'

def set_login(expected,enable):
    require(startup_status()==expected and expected in ('on','off','old'),
            'Wpis Autostartu zmienił się. Sprawdź ustawienia ponownie.')
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER,RUNKEY,0,winreg.KEY_SET_VALUE) as key:
        if enable:
            winreg.SetValueEx(key,APP,0,winreg.REG_SZ,start_command(True))
        elif expected=='on':
            winreg.DeleteValue(key,APP)

def icon_bytes():
    # 32-bit DIB in native icon resource format. The purple ring stays visible
    # against both the light and dark Windows taskbar.
    n=32
    pixels=bytearray()
    for y in range(n):
        for x in range(n):
            radius=((x-15.5)**2+(y-15.5)**2)**.5
            if radius>15: c=(0,0,0,0)
            elif radius>12: c=(215,183,255,255)
            elif radius>8: c=(40,21,63,255)
            elif radius>4: c=(170,74,249,255)
            else: c=(249,228,255,255)
            r,g,b,a=c
            pixels.extend((b,g,r,a))
    return struct.pack('<IiiHHIIiiII',40,n,n*2,1,32,0,len(pixels),0,0,0,0)+bytes(pixels)+bytes(4*n)

INT=C.c_int32
UP=C.c_size_t
IP=C.c_ssize_t
WIDE=C.c_wchar_p

class TrayData(C.Structure):
    _fields_=[('size',DWORD),('hwnd',HANDLE),('uid',DWORD),('flags',DWORD),
              ('callback',DWORD),('icon',HANDLE),('tip',C.c_wchar*128),
              ('state',DWORD),('stateMask',DWORD),('info',C.c_wchar*256),
              ('version',DWORD),('infoTitle',C.c_wchar*64),('infoFlags',DWORD),
              ('guid',C.c_ubyte*16),('balloon',HANDLE)]

class WindowClass(C.Structure):
    _fields_=[('style',DWORD),('proc',PTR),('cls',INT),('wnd',INT),('instance',HANDLE),
              ('icon',HANDLE),('cursor',HANDLE),('brush',HANDLE),('menu',WIDE),('name',WIDE)]

if sys.platform=='win32':
    u=C.WinDLL('user32.dll',use_last_error=True)
    shell=C.WinDLL('shell32.dll',use_last_error=True)
    notify=bind(shell,'Shell_NotifyIconW',INT,DWORD,PTR)
    getModule=bind(k,'GetModuleHandleW',HANDLE,WIDE)
    registerClass=bind(u,'RegisterClassW',WORD,PTR)
    unregisterClass=bind(u,'UnregisterClassW',INT,WIDE,HANDLE)
    createWindow=bind(u,'CreateWindowExW',HANDLE,DWORD,WIDE,WIDE,DWORD,INT,INT,INT,INT,HANDLE,HANDLE,HANDLE,PTR)
    destroyWindow=bind(u,'DestroyWindow',INT,HANDLE)
    defaultProc=bind(u,'DefWindowProcW',IP,HANDLE,DWORD,UP,IP)
    registerMessage=bind(u,'RegisterWindowMessageW',DWORD,WIDE)
    post=bind(u,'PostMessageW',INT,HANDLE,DWORD,UP,IP)
    findWindow=bind(u,'FindWindowW',HANDLE,WIDE,WIDE)
    createIcon=bind(u,'CreateIconFromResourceEx',HANDLE,PTR,DWORD,INT,DWORD,INT,INT,DWORD)
    loadIcon=bind(u,'LoadIconW',HANDLE,HANDLE,PTR)
    destroyIcon=bind(u,'DestroyIcon',INT,HANDLE)
    foreground=bind(u,'SetForegroundWindow',INT,HANDLE)
    createPopup=bind(u,'CreatePopupMenu',HANDLE)
    addItem=bind(u,'AppendMenuW',INT,HANDLE,DWORD,UP,WIDE)
    getCursor=bind(u,'GetCursorPos',INT,PTR)
    trackMenu=bind(u,'TrackPopupMenu',INT,HANDLE,DWORD,INT,INT,INT,HANDLE,PTR)
    destroyMenu=bind(u,'DestroyMenu',INT,HANDLE)

class Tray:
    def __init__(self):
        self.actions=queue.SimpleQueue()
        self.installed=False
        self.hwnd=self.owned=None
        self.registered=False
        self.instance=getModule(None)
        self.restarted=registerMessage('TaskbarCreated')
        self.proc=C.WINFUNCTYPE(IP,HANDLE,DWORD,UP,IP)(self.on_message)
        self.wc=WindowClass()
        self.wc.proc=C.cast(self.proc,PTR)
        self.wc.instance=self.instance
        self.wc.name=TRAY_CLASS
        self.data=TrayData()
        try:
            if not registerClass(C.byref(self.wc)):raise C.WinError(C.get_last_error())
            self.registered=True
            self.hwnd=createWindow(0x80,TRAY_CLASS,'LogiLED 4',0x80000000,0,0,0,0,None,None,self.instance,None)
            if not self.hwnd:raise C.WinError(C.get_last_error())
            raw=icon_bytes()
            self.owned=createIcon(C.create_string_buffer(raw),len(raw),1,0x30000,32,32,0)
            d=self.data
            d.size=C.sizeof(d)
            d.hwnd=self.hwnd
            d.uid=1
            d.flags=7
            d.callback=CALLBACK
            d.icon=self.owned or loadIcon(None,32512)
            d.tip='LogiLED  ·  Panel i opcje pod prawym przyciskiem'
            self.add()
        except Exception:
            self.close()
            raise

    def add(self):
        self.installed=bool(notify(0,C.byref(self.data)) or notify(1,C.byref(self.data)))
        return self.installed

    def tip(self,text):
        s=('LogiLED  ·  '+text)[:120]
        if self.data.tip!=s:
            self.data.tip=s
            if self.installed and not notify(1,C.byref(self.data)):
                self.installed=False
                self.actions.put('retry')

    def on_message(self,hwnd,msg,wp,lp):
        if msg==CALLBACK and wp==1:
            if lp in (0x202,0x400,0x401):
                self.actions.put('show')
            elif lp in (0x205,0x7b):
                self.actions.put('menu')
            return 0
        if msg==OPEN_PANEL:
            self.actions.put('show')
            return 0
        if self.restarted and msg==self.restarted:
            self.installed=False
            self.actions.put('retry')
            return 0
        if msg==0x10:
            self.actions.put('quit')
            return 0
        return defaultProc(hwnd,msg,wp,lp)

    def popup(self,running):
        menu=createPopup()
        if not menu:return 'show'
        try:
            addItem(menu,0,1,'Otwórz panel')
            addItem(menu,0,2,'Zatrzymaj światło' if running else 'Włącz światło')
            addItem(menu,0x800,0,None)
            addItem(menu,0,3,'Zakończ LogiLED')
            xy=(INT*2)()
            getCursor(xy)
            foreground(self.hwnd)
            command=trackMenu(menu,0x102,xy[0],xy[1],0,self.hwnd,None)
            post(self.hwnd,0,0,0)
            return {1:'show',2:'toggle',3:'quit'}.get(command)
        finally:
            destroyMenu(menu)

    def close(self):
        if self.hwnd:
            notify(2,C.byref(self.data))
            self.installed=False
            destroyWindow(self.hwnd)
            self.hwnd=None
        if self.owned:
            destroyIcon(self.owned)
            self.owned=None
        if self.registered:
            unregisterClass(TRAY_CLASS,self.instance)
            self.registered=False

NAMES = ['Biały','Pomarańcz','Zielony','Żółty','Fuksja']
COLORS = ['#F8FAFF','#FF963D','#70EBAD','#FFDE46','#F358DD']
MODES = ['Stały','Po kolei','Losowo','Miganie','Dwa kolory']
TIMES = [1,2,3,5,10,15,30,60]
DELAYS = [0,5,15,30,60,120]
DEFAULTS = (5,0,3,1,0)
def valid(opt):
    return (len(opt)==5 and all(type(v) is int for v in opt)
            and opt[0] in range(1,6) and opt[1] in range(5) and opt[2] in TIMES
            and opt[3] in range(1,6) and opt[4] in DELAYS)

def prefpath():
    return Path(os.environ.get('LOCALAPPDATA',str(Path.home()))) / 'LogiLED' / 'paleta.json'

def load():
    try:
        vals = json.loads(prefpath().read_text(encoding='utf-8'))
        if isinstance(vals,list) and valid(vals):
            return tuple(vals)
    except (ValueError,OSError,TypeError):
        pass
    return DEFAULTS

def save(vals):
    require(valid(vals),'Sprawdź ustawienia.')
    p = prefpath()
    p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_suffix('.tmp')
    tmp.write_text(json.dumps(vals),encoding='utf-8')
    tmp.replace(p)

def effect(opt,step,prev=None):
    require(valid(opt),'Ustawienia poza zakresem.')
    first,mode,seconds,second,_=opt
    slot,on=first,True
    if mode==1:
        slot=(first-1+step)%5+1
    elif mode==2 and step:
        slot=random.choice([n for n in range(1,6) if n!=prev])
    elif mode==3:
        on=step%2==0
    elif mode==4 and step%2:
        slot=second
    return slot,on,10 if mode==0 else seconds

# All I/O is handled by one worker. UI updates fold into a single new choice.
def worker(events,stop,changes,test,host,opt):
    failure=None
    pending=False
    started=None
    def latest(old):
        while True:
            try: old=changes.get_nowait()
            except queue.Empty: return old
    def stamp(slot,on,detail):
        events.put(('active',(slot,on,detail)))
    while not stop.is_set():
        session=None
        retry=False
        try:
            opt=latest(opt)
            if started is not None and opt[4] and time.monotonic()-started>=opt[4]*60:
                break
            session=connect()
            if stop.is_set():break
            opt=latest(opt)
            step=0
            slot,on,delay=(1,True,2) if test else effect(opt,0)
            if pending and host:session.switched=True
            session.start(host,slot)
            pending=False
            link='USB' if session.p.pid==0xc09b else 'LIGHTSPEED'
            detail=f'{link}    ·    DPI  {session.orig[0]} / {session.orig[1]}'
            if started is None: started=time.monotonic()
            while not stop.is_set():
                stamp(slot,on,detail)
                if test:
                    if stop.wait(2) or slot==5:break
                    slot+=1
                else:
                    due=time.monotonic()+delay
                    new=opt
                    timedout=False
                    while not stop.is_set():
                        wait=due-time.monotonic()
                        if opt[4]:
                            left=started+opt[4]*60-time.monotonic()
                            if left<=0:
                                timedout=True
                                break
                            wait=min(left,wait)
                        if wait<=0:break
                        try:
                            new=latest(changes.get(timeout=min(.25,wait)))
                        except queue.Empty:continue
                        if new!=opt:break
                    if timedout or stop.is_set():break
                    if new[4]!=opt[4]:started=time.monotonic()
                    step=step+1 if new==opt else 0
                    opt=new
                    slot,on,delay=effect(opt,step,slot)
                if stop.is_set():break
                session.refresh(slot,on)
        except OSError as exc:
            if test:
                failure=str(exc)
            else:
                retry=True
                events.put(('status','Wybudź mysz lub podłącz ją ponownie. Kolejna próba za 6 s.'))
        except Exception as exc:
            failure=str(exc)
        finally:
            if session:
                try:session.restore()
                except Exception as exc:
                    if retry:pending=pending or session.switched
                    else:failure=((failure or '')+' '+str(exc)).strip()
        if not retry or failure or stop.wait(6):break
    if pending and not failure:
        failure='Brak potwierdzenia powrotu do profilu. Wyłącz i włącz mysz.'
    if failure:events.put(('error',failure))
    elif test and not stop.is_set():events.put(('done','Koniec testu 1–5. Sprawdź, czy podgląd pasuje do kolorów diody.'))
    else:events.put(('done','Zatrzymano. Autostart można wyłączyć oddzielnie.'))

def main():
    root=tk.Tk()
    root.withdraw()
    if sys.platform!='win32':
        messagebox.showinfo('LogiLED','Ta wersja wymaga Windows.')
        return
    mutex=makeMutex(None,0,r'Local\LogiLED_Superlight2SE_2')
    if not mutex or C.get_last_error()==183:
        existing=findWindow(TRAY_CLASS,None)
        if existing:
            if '--start' not in sys.argv:post(existing,OPEN_PANEL,0,0)
        elif '--start' not in sys.argv:
            messagebox.showinfo('LogiLED','Zamknij poprzedni program LogiLED i otwórz tę wersję ponownie.')
        return
    try:
        tray=Tray()
    except Exception as exc:
        tray=None
        tray_error=str(exc)
    root.title('LogiLED   /   Paleta 4.0')
    bg,panel,fg,muted,accent='#111016','#242130','#f7f5ff','#bcb7cc','#ceb0ff'
    root.configure(bg=bg,padx=22,pady=14)
    root.resizable(False,False)
    opt=load()
    first,mode,seconds,second,timer=[tk.IntVar(value=v) for v in opt]
    host=tk.BooleanVar(value='--host' in sys.argv)
    msg=tk.StringVar(value='Zamknij G HUB i kartę testu. Wybudź mysz i wybierz „Test 1–5”.')
    events,changes,stop=queue.Queue(),queue.Queue(),threading.Event()
    running=closing=testing=False
    job=None
    def choice():return tuple(v.get() for v in (first,mode,seconds,second,timer))
    def row(y=4):
        w=tk.Frame(root,bg=bg)
        w.pack(fill='x',pady=y)
        return w
    def label(parent,text='',size=10,col=muted,bold=False,**kw):
        return tk.Label(parent,bg=bg,fg=col,font=('Segoe UI',size,'bold' if bold else 'normal'),text=text,**kw)
    def btn(parent,text,action,primary=False):
        w=tk.Button(parent,text=text,command=action,bg=accent if primary else panel,
                    fg=bg if primary else fg,activebackground='#e8dbff',activeforeground=bg,
                    relief='flat',bd=0,padx=10,pady=7,font=('Segoe UI',10,'bold'),cursor='hand2')
        w.pack(side='left',padx=(0,5))
        return w
    def menu(parent,var,values,fmt):
        w=tk.Menubutton(parent,bg=panel,fg=fg,text=fmt(var.get())+'  ▾',font=('Segoe UI',10),
                        relief='flat',padx=9,pady=5,activebackground=accent,cursor='hand2')
        pick=tk.Menu(w,tearoff=False,bg=panel,fg=fg,activebackground=accent,activeforeground=bg)
        for v in values:
            pick.add_command(label=fmt(v),command=lambda v=v:var.set(v))
        w.configure(menu=pick)
        var.trace_add('write',lambda *_:w.configure(text=fmt(var.get())+'  ▾'))
        w.pack(side='left',padx=(3,10))
        return w
    def flush():
        nonlocal job
        job=None
        try:save(choice())
        except Exception as exc:msg.set('Błąd zapisu ustawień. '+str(exc))
        if running and not testing and not stop.is_set(): changes.put(choice())
    def preview(slot,on=True):
        color=COLORS[slot-1] if on else '#70697a'
        state.configure(text=f'●  {slot}  '+(NAMES[slot-1] if on else 'Przerwa'),fg=color)
    def paint(*args):
        nonlocal job
        if mode.get()==4 and first.get()==second.get():
            second.set(first.get()%5+1)
        for n,b in enumerate(swatches,1):
            hot=first.get()==n
            b.configure(bg=COLORS[n-1] if hot else panel,fg=bg if hot else COLORS[n-1])
        for n,b in enumerate(modes):
            b.configure(bg=accent if mode.get()==n else panel,fg=bg if mode.get()==n else fg)
        speed.configure(state='disabled' if mode.get()==0 else 'normal')
        other.configure(state='normal' if mode.get()==4 else 'disabled')
        if not running:preview(first.get())
        if job:root.after_cancel(job)
        job=root.after(180,flush)
    def launch(test):
        nonlocal running,testing
        if running:return
        if not host.get():
            if not messagebox.askyesno('Tryb komputera','Jeśli mysz używa pamięci wewnętrznej, czy pozwalasz na chwilowe sterowanie z komputera? Może to wpłynąć na działanie przycisków. Stop przywraca poprzedni tryb.'):
                return
            host.set(True)
        running,testing=True,test
        stop.clear()
        while not changes.empty():changes.get_nowait()
        for w in (run,trial,check):w.configure(state='disabled')
        end.configure(state='normal')
        msg.set('Łączę z myszą…')
        threading.Thread(target=worker,args=(events,stop,changes,test,host.get(),choice()),daemon=False).start()
    def halt(*_):
        if running:
            msg.set('Zatrzymuję. Nie odłączaj myszy.')
            stop.set()
    def quit_app():
        nonlocal closing
        if running:
            closing=True
            halt()
        else:
            if job:flush()
            root.destroy()
    def show_panel():
        if closing:return
        root.deiconify()
        root.lift()
        root.after_idle(root.focus_force)

    def hide_panel():
        if closing:return
        if tray and (tray.installed or tray.add()):
            root.withdraw()
        else:
            show_panel()
            msg.set('Brak ikony w zasobniku. Użyj „Zakończ”, aby zamknąć program.')

    def minimize(event):
        if event.widget is root and root.state()=='iconic' and tray and tray.installed:
            root.after_idle(lambda:hide_panel() if root.state()=='iconic' else None)

    def repair(attempt=0):
        if not tray or tray.installed or closing:return
        if tray.add():return
        if attempt<9:root.after(1300,lambda:repair(attempt+1))
        else:
            show_panel()
            msg.set('Windows nie udostępnił ikony. Panel pozostaje otwarty.')

    def change_startup():
        try:
            state0=startup_status()
            if state0=='unknown':
                raise RuntimeError('Wpis innego programu. Wyłącz Autostart w starej wersji LogiLED.')
            enable=state0!='on'
            if enable:
                prompt=('Zastąpić poprzedni wpis LogiLED nową wersją?' if state0=='old'
                        else 'Włączyć LogiLED po zalogowaniu na tym koncie?')
                if not messagebox.askyesno('Start z Windows',prompt+'\n\nProgram uruchomi oświetlenie w tle z ostatnimi ustawieniami i pozwoleniem na tryb komputera. Zachowaj plik w tym folderze.'):return
                save(choice())
            set_login(state0,enable)
            startup_text()
            if enable:
                msg.set('Autostart włączony. Kliknij „Schowaj”, by zostawić światło w tle.')
        except Exception as exc:messagebox.showerror('Autostart',str(exc))

    def startup_text(available=False):
        try:kind=startup_status()
        except Exception:kind='unknown'
        title={'on':'Wyłącz Autostart','old':'Przenieś Autostart','off':'Włącz Autostart','unknown':'Sprawdź Autostart'}[kind]
        desc={'on':'Po zalogowaniu w tle','old':'Wykryto starszą wersję','off':'Po włączeniu światła','unknown':'Sprawdź starą wersję'}[kind]
        auto.configure(text=title,state='normal' if available or kind in ('on','unknown') else 'disabled')
        startup_label.configure(text=desc)

    def poll():
        nonlocal running,closing
        if tray:
            while not tray.actions.empty():
                action=tray.actions.get()
                if closing:continue
                if action=='menu':action=tray.popup(running)
                if action=='show':show_panel()
                elif action=='toggle':
                    if running:halt()
                    else:
                        if not host.get():show_panel()
                        launch(False)
                elif action=='retry':root.after(200,repair)
                elif action=='quit':
                    if not running:
                        quit_app()
                        return
                    quit_app()
        while not events.empty():
            kind,data=events.get()
            if kind=='active':
                slot,on,detail=data
                preview(slot,on)
                msg.set(detail+('   ·   Test '+str(slot)+' / 5' if testing else '    ·    '+MODES[mode.get()]))
                if tray:tray.tip(NAMES[slot-1] if on else 'Przerwa')
                if not testing:auto.configure(state='normal')
            else:
                msg.set(data)
                if tray:tray.tip('Błąd · otwórz panel' if kind=='error' else ('Czekam na mysz' if kind=='status' else 'Zatrzymano'))
                if kind in ('error','done'):
                    running=False
                    for w in (run,trial,check):w.configure(state='normal')
                    end.configure(state='disabled')
                    startup_text()
                    preview(first.get())
                    if kind=='error':
                        if not tray or not tray.installed:root.deiconify()
                        if closing:
                            closing=False
                            show_panel()
                            return root.after(160,poll)
                    if closing:
                        quit_app()
                        return
        root.after(160,poll)
    head=row()
    label(head,'LogiLED',20,fg,True).pack(side='left')
    label(head,'PRO X SUPERLIGHT 2 SE    /    4.0',10,accent,True).pack(side='right')
    line=row()
    label(line,'KOLOR DIODY    /    1 – 5',10,muted,True).pack(side='left')
    state=label(line,'',12,accent,True)
    state.pack(side='right')
    pal=row()
    swatches=[btn(pal,f'{i}  {v}',lambda i=i:first.set(i)) for i,v in enumerate(NAMES,1)]
    for b in swatches:b.pack_configure(fill='x',expand=True)
    label(row(),'EFEKT',10,muted,True).pack(side='left')
    eff=row()
    modes=[btn(eff,v,lambda i=i:mode.set(i)) for i,v in enumerate(MODES)]
    for b in modes:b.pack_configure(fill='x',expand=True)
    sets=row(7)
    label(sets,'Zmiana co').pack(side='left')
    speed=menu(sets,seconds,TIMES,lambda v:f'{v} s')
    label(sets,'Drugi').pack(side='left')
    other=menu(sets,second,range(1,6),lambda v:NAMES[v-1])
    label(sets,'Wyłącz po').pack(side='left')
    menu(sets,timer,DELAYS,lambda v:f'{v} min' if v else 'Nigdy')
    check=tk.Checkbutton(root,text='Pozwól przełączyć mysz na tryb komputera',variable=host,
       font=('Segoe UI',10,'bold'),bg=bg,fg=fg,activebackground=bg,activeforeground=fg,
       selectcolor='#443755',anchor='w')
    check.pack(fill='x',pady=(7,0))
    wrap=int(540*root.winfo_fpixels('1i')/96)
    label(root,'W tym trybie przyciski mogą działać inaczej. Program kontroluje DPI i przy zatrzymaniu próbuje przywrócić poprzedni tryb.',10,muted,wraplength=wrap,justify='left',anchor='w').pack(fill='x',pady=3)
    controls=row(7)
    trial=btn(controls,'Test 1–5',lambda:launch(True))
    run=btn(controls,'Włącz',lambda:launch(False),True)
    end=btn(controls,'Stop  ·  Esc',halt)
    end.configure(state='disabled')
    for b in (trial,run,end):b.pack_configure(fill='x',expand=True)
    label(root,'',10,accent,True,textvariable=msg,justify='left',anchor='w',wraplength=wrap,height=3).pack(fill='x')
    bar=row()
    auto=btn(bar,'Autostart',change_startup)
    startup_label=label(bar)
    startup_label.pack(side='left')
    startup_text()
    nav=row(4)
    if tray:btn(nav,'Schowaj',hide_panel,True)
    btn(nav,'Zakończ',quit_app)
    label(root,'Krzyżyk chowa panel obok zegara. Kliknij ikonę, aby wrócić, lub użyj prawego przycisku, aby zakończyć. Ustawienia zapisują się na komputerze.' if tray else 'Ikona niedostępna. Zamknij aplikację przyciskiem Zakończ.',9,muted,wraplength=wrap,justify='left',anchor='w').pack(fill='x',pady=5)
    for var in (first,mode,seconds,second,timer):var.trace_add('write',paint)
    for n in range(1,6):root.bind(str(n),lambda e,n=n:first.set(n))
    root.bind('<Escape>',halt)
    root.protocol('WM_DELETE_WINDOW',hide_panel if tray else quit_app)
    root.bind('<Unmap>',minimize,add='+')
    paint()
    # Do not map the panel even for one frame during a login launch.
    if tray and not tray.installed:root.after(600,repair)
    if '--start' in sys.argv and host.get():
        if not tray:show_panel()
        root.after(500,lambda:launch(False))
    else:
        show_panel()
        if not tray:msg.set('Błąd ikony. '+tray_error)
    try:
        poll()
        root.mainloop()
    finally:
        stop.set()
        if tray:tray.close()
        closeHandle(mutex)

if __name__=='__main__':main()
