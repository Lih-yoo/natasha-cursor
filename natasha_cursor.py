# -*- coding: utf-8 -*-
"""
娜塔莎 Q 版鼠标指针
- 默认:玩偶跟随鼠标,轻微呼吸动画
- 左键:么么哒(粉红爱心 + 弹跳)
- 右键:哼哼(左右抖动 + 生气符号)
- 侧键 X1:冲鸭(蹦跳 + 星星)
- 侧键 X2:好耶(蹦跳 + 彩色星星)

退出: Ctrl + Shift + Q ,或双击 退出指针.bat
"""
import ctypes
from ctypes import wintypes as wt
import threading, time, math, os, sys

from PIL import Image, ImageDraw, ImageFont
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS   = os.path.join(BASE_DIR, "assets")
IMG_PATH = os.path.join(ASSETS, "chibi_base.png")

# ---------- 可调参数 ----------
BASE_H      = 94      # 玩偶默认高度(像素) —— 原 118 缩小 20%
WIN_W, WIN_H = 460, 430
HOT_X, HOT_Y = 150, 330   # 热点:真实鼠标所在位置
DUR         = 0.95    # 反馈动画时长(秒)
FPS         = 60
BUB_X, BUB_Y = 232, 175  # 气泡左上角
CLASS_NAME  = "NatashaCursorClass"
HOTKEY_ID   = 1
MOD_CONTROL, MOD_SHIFT = 0x0002, 0x0004
VK_Q = 0x51

# ---------- Win32 类型 ----------
LRESULT = ctypes.c_ssize_t
WPARAM  = wt.WPARAM
LPARAM  = wt.LPARAM
HOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, WPARAM, LPARAM)
WNDPROC  = ctypes.WINFUNCTYPE(LRESULT, wt.HWND, wt.UINT, WPARAM, LPARAM)

class POINT(ctypes.Structure):
    _fields_ = [("x", wt.LONG), ("y", wt.LONG)]
class SIZE(ctypes.Structure):
    _fields_ = [("cx", wt.LONG), ("cy", wt.LONG)]
class MSG(ctypes.Structure):
    _fields_ = [("hwnd", wt.HWND), ("message", wt.UINT), ("wParam", WPARAM),
                ("lParam", LPARAM), ("time", wt.DWORD), ("pt", POINT)]
class BLENDFUNCTION(ctypes.Structure):
    _fields_ = [("BlendOp", wt.BYTE), ("BlendFlags", wt.BYTE),
                ("SourceConstantAlpha", wt.BYTE), ("AlphaFormat", wt.BYTE)]
class RGBQUAD(ctypes.Structure):
    _fields_ = [("rgbBlue", wt.BYTE), ("rgbGreen", wt.BYTE),
                ("rgbRed", wt.BYTE), ("rgbReserved", wt.BYTE)]
class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wt.DWORD), ("biWidth", wt.LONG), ("biHeight", wt.LONG),
                ("biPlanes", wt.WORD), ("biBitCount", wt.WORD),
                ("biCompression", wt.DWORD), ("biSizeImage", wt.DWORD),
                ("biXPelsPerMeter", wt.LONG), ("biYPelsPerMeter", wt.LONG),
                ("biClrUsed", wt.DWORD), ("biClrImportant", wt.DWORD)]
class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", RGBQUAD * 1)]
class MSLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [("pt", POINT), ("mouseData", wt.DWORD), ("flags", wt.DWORD),
                ("time", wt.DWORD), ("dwExtraInfo", ctypes.c_void_p)]
class WNDCLASSEXW(ctypes.Structure):
    _fields_ = [("cbSize", wt.UINT), ("style", wt.UINT), ("lpfnWndProc", WNDPROC),
                ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int),
                ("hInstance", wt.HINSTANCE), ("hIcon", wt.HICON),
                ("hCursor", wt.HICON), ("hbrBackground", wt.HBRUSH),
                ("lpszMenuName", wt.LPCWSTR), ("lpszClassName", wt.LPCWSTR),
                ("hIconSm", wt.HICON)]

# ---------- 常量 ----------
WM_LBUTTONDOWN, WM_RBUTTONDOWN, WM_XBUTTONDOWN = 0x0201, 0x0204, 0x020B
WM_HOTKEY, WM_CLOSE, WM_DESTROY, WM_TIMER = 0x0312, 0x0010, 0x0002, 0x0113
WH_MOUSE_LL = 14
HC_ACTION = 0
WS_EX_LAYERED, WS_EX_TRANSPARENT, WS_EX_TOOLWINDOW, WS_EX_NOACTIVATE, WS_EX_TOPMOST = (
    0x00080000, 0x00000020, 0x00000080, 0x08000000, 0x00000008)
WS_POPUP = 0x80000000
AC_SRC_OVER, AC_SRC_ALPHA, ULW_ALPHA = 0, 1, 0x02
BI_RGB, DIB_RGB_COLORS = 0, 0

u32 = ctypes.WinDLL("user32", use_last_error=True)
g32 = ctypes.WinDLL("gdi32", use_last_error=True)
k32 = ctypes.WinDLL("kernel32", use_last_error=True)

u32.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC, wt.HINSTANCE, wt.DWORD]
u32.SetWindowsHookExW.restype = wt.HHOOK
u32.CallNextHookEx.argtypes = [wt.HHOOK, ctypes.c_int, WPARAM, LPARAM]
u32.CallNextHookEx.restype = LRESULT
u32.UnhookWindowsHookEx.argtypes = [wt.HHOOK]
u32.UnhookWindowsHookEx.restype = wt.BOOL
u32.GetCursorPos.argtypes = [ctypes.POINTER(POINT)]
u32.GetCursorPos.restype = wt.BOOL
u32.RegisterClassExW.argtypes = [ctypes.POINTER(WNDCLASSEXW)]
u32.RegisterClassExW.restype = wt.ATOM
u32.CreateWindowExW.argtypes = [wt.DWORD, wt.LPCWSTR, wt.LPCWSTR, wt.DWORD,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
    wt.HWND, wt.HMENU, wt.HINSTANCE, wt.LPVOID]
u32.CreateWindowExW.restype = wt.HWND
u32.UpdateLayeredWindow.argtypes = [wt.HWND, wt.HDC, ctypes.POINTER(POINT),
    ctypes.POINTER(SIZE), wt.HDC, ctypes.POINTER(POINT), wt.DWORD,
    ctypes.POINTER(BLENDFUNCTION), wt.DWORD]
u32.UpdateLayeredWindow.restype = wt.BOOL
u32.GetMessageW.argtypes = [ctypes.POINTER(MSG), wt.HWND, wt.UINT, wt.UINT]
u32.GetMessageW.restype = ctypes.c_int
u32.TranslateMessage.argtypes = [ctypes.POINTER(MSG)]
u32.DispatchMessageW.argtypes = [ctypes.POINTER(MSG)]
u32.DefWindowProcW.argtypes = [wt.HWND, wt.UINT, WPARAM, LPARAM]
u32.DefWindowProcW.restype = LRESULT
u32.ShowCursor.argtypes = [wt.BOOL]
u32.ShowCursor.restype = ctypes.c_int
u32.RegisterHotKey.argtypes = [wt.HWND, ctypes.c_int, wt.UINT, wt.UINT]
u32.RegisterHotKey.restype = wt.BOOL
u32.UnregisterHotKey.argtypes = [wt.HWND, ctypes.c_int]
u32.FindWindowW.argtypes = [wt.LPCWSTR, wt.LPCWSTR]
u32.FindWindowW.restype = wt.HWND
g32.CreateCompatibleDC.argtypes = [wt.HDC]
g32.CreateCompatibleDC.restype = wt.HDC
g32.CreateDIBSection.argtypes = [wt.HDC, ctypes.POINTER(BITMAPINFO), wt.UINT,
    ctypes.POINTER(ctypes.c_void_p), wt.HANDLE, wt.DWORD]
g32.CreateDIBSection.restype = wt.HBITMAP
g32.SelectObject.argtypes = [wt.HDC, wt.HGDIOBJ]
g32.SelectObject.restype = wt.HGDIOBJ
g32.DeleteDC.argtypes = [wt.HDC]
g32.DeleteObject.argtypes = [wt.HGDIOBJ]
k32.GetModuleHandleW.argtypes = [wt.LPCWSTR]
k32.GetModuleHandleW.restype = wt.HINSTANCE
# 其余函数签名(64 位句柄必须声明,否则被截断)
u32.GetDC.argtypes = [wt.HWND]
u32.GetDC.restype = wt.HDC
u32.ReleaseDC.argtypes = [wt.HWND, wt.HDC]
u32.ReleaseDC.restype = ctypes.c_int
u32.ShowWindow.argtypes = [wt.HWND, ctypes.c_int]
u32.ShowWindow.restype = wt.BOOL
u32.DestroyWindow.argtypes = [wt.HWND]
u32.DestroyWindow.restype = wt.BOOL
u32.PostQuitMessage.argtypes = [ctypes.c_int]
u32.SetProcessDPIAware.argtypes = []
u32.SetProcessDPIAware.restype = wt.BOOL

# ---------- 资源 ----------
def load_font(size, bold=True):
    path = r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc"
    if not os.path.exists(path):
        path = r"C:\Windows\Fonts\simhei.ttf"
    return ImageFont.truetype(path, size, index=0)

CHIBI = Image.open(IMG_PATH).convert("RGBA")
FONT_BUB = load_font(29, True)
FONT_SMALL = load_font(17, False)

state = {"action": None, "time": 0.0}
state_lock = threading.Lock()
stop_evt = threading.Event()

hwnd_global = None

def wndproc(hwnd, msg, wparam, lparam):
    if msg == WM_CLOSE:
        stop_evt.set()
        return 0
    if msg == WM_HOTKEY and wparam == HOTKEY_ID:
        stop_evt.set()
        return 0
    if msg == WM_DESTROY:
        u32.PostQuitMessage(0)
        return 0
    return u32.DefWindowProcW(hwnd, msg, wparam, lparam)

wndproc_ref = WNDPROC(wndproc)

# ---------- 绘图辅助 ----------
def draw_heart(d, cx, cy, r, color, alpha):
    pts = []
    for i in range(36):
        t = 2 * math.pi * i / 36
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2*t) - 2 * math.cos(3*t) - math.cos(4*t)
        pts.append((cx + x * r / 17.0, cy - y * r / 17.0))
    d.polygon(pts, fill=color + (alpha,))

def draw_star(d, cx, cy, r, color, alpha, points=5):
    pts = []
    for i in range(points * 2):
        ang = -math.pi / 2 + math.pi * i / points
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + math.cos(ang) * rr, cy + math.sin(ang) * rr))
    d.polygon(pts, fill=color + (alpha,))

def draw_bubble(img, text, color, outline, alpha_scale=1.0):
    d = ImageDraw.Draw(img, "RGBA")
    bb = d.textbbox((0, 0), text, font=FONT_BUB)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    pad_x, pad_y = 26, 18
    x0, y0 = BUB_X, BUB_Y
    x1, y1 = x0 + tw + pad_x * 2, y0 + th + pad_y * 2 + 6
    a = int(235 * alpha_scale)
    d.rounded_rectangle([x0, y0, x1, y1], radius=26,
                        fill=color + (a,), outline=outline + (int(255*alpha_scale),), width=4)
    # 尾巴
    d.polygon([(x0 + 34, y1 - 6), (x0 + 62, y1 - 6), (x0 + 40, y1 + 26)],
              fill=color + (a,))
    tx = x0 + (x1 - x0 - tw) / 2 - bb[0]
    ty = y0 + (y1 - y0 - th) / 2 - bb[1] - 3
    d.text((tx, ty), text, font=FONT_BUB, fill=(255, 255, 255, int(255*alpha_scale)))

def compose_frame(now):
    img = Image.new("RGBA", (WIN_W, WIN_H), (0, 0, 0, 0))
    with state_lock:
        act = state["action"]
        st = state["time"]
    elapsed = now - st if act else 0.0
    if act and elapsed >= DUR:
        act = None

    scale, dx, dy, angle = 1.0, 0.0, 0.0, 0.0
    if act is None:
        scale = 1.0 + 0.022 * math.sin(now * 3.2)
    elif act == "left":
        t = elapsed / DUR
        scale = 1.0 + 0.19 * math.sin(math.pi * min(1.0, t * 1.5)) * (1 - t * 0.25)
        dy = -7 * math.sin(math.pi * t)
    elif act == "right":
        t = elapsed / DUR
        dx = 11 * math.sin(t * math.pi * 9) * (1 - t)
        scale = 1.0 + 0.05 * math.sin(t * math.pi * 7) * (1 - t)
    elif act in ("side", "side2"):
        t = elapsed / DUR
        dy = -30 * math.sin(math.pi * t)
        angle = 13 * math.sin(t * math.pi * 4) * (1 - t)
        scale = 1.0 + 0.07 * math.sin(t * math.pi * 2)

    tw = max(1, int(CHIBI.width * BASE_H / CHIBI.height * scale))
    th = max(1, int(BASE_H * scale))
    spr = CHIBI.resize((tw, th), Image.LANCZOS)
    if abs(angle) > 0.2:
        spr = spr.rotate(angle, resample=Image.BICUBIC, expand=True)
    px = HOT_X - spr.width / 2 + dx
    py = HOT_Y - spr.height + 12 + dy
    img.alpha_composite(spr, (int(px), int(py)))

    if act:
        t = elapsed / DUR
        fade = 1.0 if t < 0.72 else max(0.0, (1.0 - t) / 0.28)
        d = ImageDraw.Draw(img, "RGBA")
        if act == "left":
            draw_bubble(img, "么么哒~", (238, 96, 150), (255, 190, 220), fade)
            for i in range(6):
                p = (t * 1.15 + i / 6.0) % 1.0
                hx = HOT_X - 46 + i * 18 + 9 * math.sin(p * 6.0 + i)
                hy = HOT_Y - 66 - p * 96
                rr = 8 + 5 * math.sin(math.pi * p)
                draw_heart(d, hx, hy, rr, (255, 92, 150), int(235 * (1 - p) * fade))
        elif act == "right":
            draw_bubble(img, "哼! 不理你", (226, 92, 74), (255, 170, 140), fade)
            # 生气十字
            for i in range(3):
                p = (t * 1.3 + i / 3.0) % 1.0
                ax = HOT_X - 34 + i * 30
                ay = HOT_Y - 104 - p * 54
                al = int(230 * (1 - p) * fade)
                d.line([(ax-9, ay-9), (ax+9, ay+9)], fill=(226, 62, 52, al), width=5)
                d.line([(ax+9, ay-9), (ax-9, ay+9)], fill=(226, 62, 52, al), width=5)
        elif act == "side":
            draw_bubble(img, "冲鸭!!", (240, 176, 56), (255, 224, 140), fade)
            for i in range(7):
                p = (t * 1.1 + i / 7.0) % 1.0
                sx = HOT_X - 60 + i * 20 + 14 * math.sin(p * 5 + i)
                sy = HOT_Y - 74 - p * 110
                draw_star(d, sx, sy, 7 + 5 * math.sin(math.pi * p),
                          (255, 214 - (i*12) % 90, 70), int(245 * (1 - p) * fade))
        elif act == "side2":
            draw_bubble(img, "好耶~", (156, 106, 222), (210, 180, 255), fade)
            cols = [(255,110,130), (255,196,72), (110,206,140), (110,170,255), (206,130,240)]
            for i in range(8):
                p = (t * 1.2 + i / 8.0) % 1.0
                sx = HOT_X - 66 + i * 19 + 16 * math.sin(p * 5.5 + i)
                sy = HOT_Y - 78 - p * 118
                draw_star(d, sx, sy, 7 + 4 * math.sin(math.pi * p), cols[i % 5],
                          int(240 * (1 - p) * fade))
    return img

# ---------- 渲染线程 ----------
def render_loop(hwnd, hdc_screen, hdc_mem, bits, blend):
    pt_dst, pt_src = POINT(), POINT(0, 0)
    sz = SIZE(WIN_W, WIN_H)
    while not stop_evt.is_set():
        now = time.time()
        pos = POINT()
        if u32.GetCursorPos(ctypes.byref(pos)):
            pt_dst.x, pt_dst.y = pos.x - HOT_X, pos.y - HOT_Y
        frame = compose_frame(now)
        arr = np.array(frame)
        bgra = np.ascontiguousarray(arr[:, :, [2, 1, 0, 3]])
        ctypes.memmove(bits, bgra.ctypes.data, WIN_W * WIN_H * 4)
        u32.UpdateLayeredWindow(hwnd, hdc_screen, ctypes.byref(pt_dst), ctypes.byref(sz),
                                hdc_mem, ctypes.byref(pt_src), 0, ctypes.byref(blend), ULW_ALPHA)
        time.sleep(1.0 / FPS)

# ---------- 钩子 ----------
hook_ref = None
hhook = None

def mouse_hook(nCode, wParam, lParam):
    global hhook
    if nCode == HC_ACTION and not stop_evt.is_set():
        kind = None
        if wParam == WM_LBUTTONDOWN:
            kind = "left"
        elif wParam == WM_RBUTTONDOWN:
            kind = "right"
        elif wParam == WM_XBUTTONDOWN:
            ms = ctypes.cast(lParam, ctypes.POINTER(MSLLHOOKSTRUCT)).contents
            xb = (ms.mouseData >> 16) & 0xFFFF
            kind = "side" if xb == 1 else "side2"
        if kind:
            with state_lock:
                state["action"] = kind
                state["time"] = time.time()
    return u32.CallNextHookEx(hhook, nCode, wParam, lParam)

def hide_cursor():
    while u32.ShowCursor(False) >= 0:
        pass

def show_cursor():
    while u32.ShowCursor(True) < 0:
        pass

def main():
    global hhook, hook_ref, hwnd_global
    try:
        u32.SetProcessDPIAware()
    except Exception:
        pass

    hinst = k32.GetModuleHandleW(None)
    wc = WNDCLASSEXW()
    wc.cbSize = ctypes.sizeof(WNDCLASSEXW)
    wc.style = 0
    wc.lpfnWndProc = wndproc_ref
    wc.hInstance = hinst
    wc.lpszClassName = CLASS_NAME
    if not u32.RegisterClassExW(ctypes.byref(wc)):
        err = ctypes.get_last_error()
        # 类可能已存在(重复启动),忽略
        if err != 1410:
            print("RegisterClassEx failed:", err)

    hwnd = u32.CreateWindowExW(
        WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE | WS_EX_TOPMOST,
        CLASS_NAME, "Natasha Cursor", WS_POPUP,
        0, 0, WIN_W, WIN_H, None, None, hinst, None)
    if not hwnd:
        print("CreateWindowEx failed:", ctypes.get_last_error())
        return 1
    hwnd_global = hwnd
    u32.ShowWindow(hwnd, 5)  # SW_SHOW

    hdc_screen = u32.GetDC(0)
    hdc_mem = g32.CreateCompatibleDC(hdc_screen)
    bi = BITMAPINFO()
    bi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bi.bmiHeader.biWidth = WIN_W
    bi.bmiHeader.biHeight = -WIN_H
    bi.bmiHeader.biPlanes = 1
    bi.bmiHeader.biBitCount = 32
    bi.bmiHeader.biCompression = BI_RGB
    bits = ctypes.c_void_p()
    hbmp = g32.CreateDIBSection(hdc_mem, ctypes.byref(bi), DIB_RGB_COLORS,
                                ctypes.byref(bits), None, 0)
    g32.SelectObject(hdc_mem, hbmp)

    blend = BLENDFUNCTION(AC_SRC_OVER, 0, 255, AC_SRC_ALPHA)

    hook_ref = HOOKPROC(mouse_hook)
    hhook = u32.SetWindowsHookExW(WH_MOUSE_LL, hook_ref, hinst, 0)
    if not hhook:
        print("SetWindowsHookEx failed:", ctypes.get_last_error())

    u32.RegisterHotKey(hwnd, HOTKEY_ID, MOD_CONTROL | MOD_SHIFT, VK_Q)

    hide_cursor()
    t = threading.Thread(target=render_loop, args=(hwnd, hdc_screen, hdc_mem, bits, blend), daemon=True)
    t.start()

    print("娜塔莎指针已启动。左键/右键/侧键有不同反馈;Ctrl+Shift+Q 退出。")
    msg = MSG()
    while not stop_evt.is_set():
        ret = u32.GetMessageW(ctypes.byref(msg), None, 0, 0)
        if ret <= 0:
            break
        u32.TranslateMessage(ctypes.byref(msg))
        u32.DispatchMessageW(ctypes.byref(msg))

    # 清理
    show_cursor()
    stop_evt.set()
    if hhook:
        u32.UnhookWindowsHookEx(hhook)
    u32.UnregisterHotKey(hwnd, HOTKEY_ID)
    u32.DestroyWindow(hwnd)
    g32.DeleteObject(hbmp)
    g32.DeleteDC(hdc_mem)
    u32.ReleaseDC(0, hdc_screen)
    print("已退出,光标恢复。")
    return 0

if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        import traceback
        traceback.print_exc()
        try:
            show_cursor()
        except Exception:
            pass
        sys.exit(1)
