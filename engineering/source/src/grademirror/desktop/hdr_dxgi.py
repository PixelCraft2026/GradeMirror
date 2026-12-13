"""Windows HDR presentation for a native Qt child window. GUI thread only."""
import ctypes as C
from ctypes import wintypes as W
from dataclasses import dataclass
from itertools import count
from uuid import UUID

U = C.c_uint32
P = C.c_void_p
F = C.c_float
I = C.c_int32
def system_dll(name):
    return C.WinDLL(name, winmode=0x800)  # LOAD_LIBRARY_SEARCH_SYSTEM32


dxgi = system_dll("dxgi.dll")
d3d = system_dll("d3d11.dll")
user = system_dll("user32.dll")
user.MonitorFromWindow.argtypes = [P, U]
user.MonitorFromWindow.restype = P

DXGI_ERROR_NOT_FOUND = 0x887A0002
DXGI_FORMAT_RGBA16_FLOAT = 10
DXGI_COLOR_SPACE_SCRGB = 1
DXGI_COLOR_SPACE_HDR10 = 12


def set_hdr_window_transitions(hwnd, presenting):
    # DWM otherwise animates a snapshot of the SDR backing store during restore.
    dwm = system_dll("dwmapi.dll")
    disabled = W.BOOL(presenting)
    checked(dwm.DwmSetWindowAttribute(P(hwnd), 3, C.byref(disabled), C.sizeof(disabled)))


def guid(s):
    return (C.c_ubyte * 16).from_buffer_copy(UUID(s).bytes_le)


def checked(hr):
    if hr < 0:
        raise OSError(f"DXGI HRESULT 0x{hr & 0xffffffff:08X}")


class Com:
    def __init__(self):
        self.ptr = P()

    def invoke(self, slot, types, *args, result=I):
        table = C.cast(self.ptr, C.POINTER(C.POINTER(P)))[0]
        return C.WINFUNCTYPE(result, P, *types)(table[slot])(self.ptr, *args)

    def query(self, iid):
        obj = Com()
        checked(self.invoke(0, [P,P], guid(iid), C.byref(obj.ptr)))
        return obj

    def close(self):
        if self.ptr:
            self.invoke(2, [], result=U)
            self.ptr = P()


class OutputDesc(C.Structure):
    _fields_ = [("name", W.WCHAR*32), ("bounds", W.RECT), ("attached", I),
                ("rotation", U), ("monitor", P), ("bits", U), ("color", U),
                ("primaries", F*8), ("minimum", F), ("peak", F), ("full", F)]


# DISPLAYCONFIG_DEVICE_INFO_HEADER has 4-byte alignment (LUID is two DWORDs).
class DeviceInfo(C.Structure):
    _fields_ = [("kind", U), ("size", U), ("adapter", U*2), ("id", U)]


class SourceName(C.Structure):
    _fields_ = [("header", DeviceInfo), ("name", W.WCHAR*32)]


class WhiteLevel(C.Structure):
    _fields_ = [("header", DeviceInfo), ("level", U)]


def white_level(name):
    import struct
    for _ in range(3):
        n, m = U(), U()
        if user.GetDisplayConfigBufferSizes(2,C.byref(n),C.byref(m)) or not n.value:
            break
        paths = C.create_string_buffer(72*n.value)
        modes = C.create_string_buffer(64*m.value)
        err = user.QueryDisplayConfig(2,C.byref(n),paths,C.byref(m),modes,None)
        if err == 122:
            continue
        if err:
            break
        values = []
        for i in range(n.value):
            def header(kind, cls, offset):
                lo, hi, target = struct.unpack_from("<III", paths, i*72+offset)
                return DeviceInfo(kind,C.sizeof(cls),(U*2)(lo,hi),target)
            src = SourceName(header(1,SourceName,0))
            if user.DisplayConfigGetDeviceInfo(C.byref(src)) or src.name != name:
                continue
            white = WhiteLevel(header(11,WhiteLevel,20))
            if not user.DisplayConfigGetDeviceInfo(C.byref(white)) and white.level:
                values.append(80.0*white.level/1000)
        if values:
            return min(values)
        break
    raise OSError("DISPLAYCONFIG_SDR_WHITE_UNAVAILABLE")


@dataclass(frozen=True)
class Display:
    name: str
    hdr: bool
    peak: float
    white: float
    bits: int
    width: int = 0
    height: int = 0

    @property
    def headroom(self):
        return max(1., self.peak/self.white)


def display_for(hwnd, client_rect=None):
    if client_rect is None:
        monitor = user.MonitorFromWindow(P(hwnd), 2)
    else:
        origin = W.POINT()
        if not user.ClientToScreen(P(hwnd), C.byref(origin)):
            raise OSError("HDR_CLIENT_COORDINATES")
        x,y,width,height = client_rect
        rect = W.RECT(origin.x+x,origin.y+y,origin.x+x+width,origin.y+y+height)
        user.MonitorFromRect.restype = P
        monitor = user.MonitorFromRect(C.byref(rect),2)
    factory = Com()
    checked(dxgi.CreateDXGIFactory1(guid("770aae78-f26f-4dba-a829-253c83d1b387"), C.byref(factory.ptr)))
    try:
        for i in count():
            adapter = Com()
            hr = factory.invoke(12,[U,P],i,C.byref(adapter.ptr))
            if hr & 0xffffffff == DXGI_ERROR_NOT_FOUND:
                break
            checked(hr)
            try:
                for j in count():
                    output = Com()
                    hr = adapter.invoke(7,[U,P],j,C.byref(output.ptr))
                    if hr & 0xffffffff == DXGI_ERROR_NOT_FOUND:
                        break
                    checked(hr)
                    try:
                        output6 = output.query("068346e8-aaec-4b84-add7-137f513f77a1")
                        try:
                            desc = OutputDesc()
                            checked(output6.invoke(27,[P],C.byref(desc)))
                            if desc.attached and desc.monitor == monitor:
                                hdr = desc.color == DXGI_COLOR_SPACE_HDR10
                                white = white_level(desc.name) if hdr else 80.
                                bounds = desc.bounds
                                return Display(desc.name, hdr and desc.peak > white, desc.peak, white, desc.bits,
                                               bounds.right-bounds.left,bounds.bottom-bounds.top)
                        finally:
                            output6.close()
                    finally:
                        output.close()
            finally:
                adapter.close()
    finally:
        factory.close()
    raise OSError("DXGI_OUTPUT_NOT_FOUND")


class SwapDesc(C.Structure):
    _fields_ = [("width",U),("height",U),("refresh",U*2),("format",U),
                ("scan",U),("scaling",U),("samples",U*2),("usage",U),
                ("buffers",U),("hwnd",P),("windowed",I),("effect",U),("flags",U)]


class TextureDesc(C.Structure):
    _fields_ = [(name,U) for name in ("width","height","mips","layers","format","samples",
                                      "quality","usage","bind","cpu","misc")]


class InitialData(C.Structure):
    _fields_ = [("data",P),("pitch",U),("slice_pitch",U)]


class Surface:
    """Flip-model RGBA16F swap chain. Its HWND covers only the image rectangle."""
    def __init__(self, hwnd, width, height):
        self.swap, self.device, self.context = Com(), Com(), Com()
        self.image = Com()
        self.size = (width,height)
        # Two flip-sequential buffers. The window compositor scales to the child HWND.
        desc = SwapDesc(width,height,(U*2)(0,1),DXGI_FORMAT_RGBA16_FLOAT,0,0,
                        (U*2)(1,0),32,2,P(hwnd),1,3,0)
        try:
            checked(d3d.D3D11CreateDeviceAndSwapChain(None,1,None,0,None,0,7,C.byref(desc),
                    C.byref(self.swap.ptr),C.byref(self.device.ptr),None,C.byref(self.context.ptr)))
            sc3 = self.swap.query("94d99bdb-f1f8-4ab0-b236-7da0170edab1")
            try:
                flags = U()
                checked(sc3.invoke(37,[U,P],DXGI_COLOR_SPACE_SCRGB,C.byref(flags)))
                if not flags.value & 1:
                    raise OSError("DXGI_SCRGB_PRESENT_UNAVAILABLE")
                checked(sc3.invoke(38,[U],DXGI_COLOR_SPACE_SCRGB))
            finally:
                sc3.close()
        except Exception:
            self.close()
            raise

    def present(self, pixels, width, height):
        if len(pixels) != width*height*8:
            raise ValueError("HDR_FRAME_SIZE")
        if self.size != (width,height):
            checked(self.swap.invoke(13,[U,U,U,U,U],0,width,height,0,0))
            self.size = (width,height)
        desc = TextureDesc(width,height,1,1,DXGI_FORMAT_RGBA16_FLOAT,1,0,0,0,0,0)
        data = InitialData(C.cast(C.c_char_p(pixels),P),width*8,0)
        self.image.close()
        checked(self.device.invoke(5,[P,P,P],C.byref(desc),C.byref(data),C.byref(self.image.ptr)))
        self.repaint()

    def repaint(self):
        if not self.image.ptr:
            return
        texture = Com()
        checked(self.swap.invoke(9,[U,P,P],0,guid("6f15aaf2-d208-4e89-9ab4-489535d34f9c"),C.byref(texture.ptr)))
        try:
            self.context.invoke(47,[P,P],texture.ptr,self.image.ptr,result=None)
        finally:
            texture.close()
        checked(self.swap.invoke(8,[U,U],1,0))

    def close(self):
        for obj in (self.image,self.swap, self.context, self.device):
            obj.close()

