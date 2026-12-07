# -*- coding: utf-8 -*-
"""
娜塔莎 Q 版鼠标指针
- 默认:玩偶跟随鼠标,轻微呼吸动画
- 左键:么么哒(粉红爱心 + 弹跳)
- 右键:哼哼(左右抖动 + 生气符号)
- 侧键 X1:冲鸭(蹦跳 + 星星)
- 侧键 X2:好耶(蹦跳 + 彩色星星)

退出: 右键托盘图标 -> 退出并恢复光标
"""
import ctypes
from ctypes import wintypes as wt
import threading, time, math, os, sys, random
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont
import numpy as np

# 兼容源码运行与 PyInstaller 打包运行
if getattr(sys, "frozen", False):
    BASE_DIR = sys._MEIPASS          # 打包后解压到的临时目录
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS   = os.path.join(BASE_DIR, "assets")
IMG_PATH = os.path.join(ASSETS, "chibi_base.png")
CUR_PATH = os.path.join(ASSETS, "natasha.cur")
# 场景化姿势图(AI 生成 + 抠背景)
POSE_PATHS = {
    "point":  os.path.join(ASSETS, "pose_point.png"),   # 指向(右键菜单)
    "sit":    os.path.join(ASSETS, "pose_sit.png"),     # 坐下休息
    "eat":    os.path.join(ASSETS, "pose_eat.png"),     # 张嘴吃东西
    "butt":   os.path.join(ASSETS, "pose_butt.png"),    # 撅屁股回头
    "ball":   os.path.join(ASSETS, "pose_ball.png"),    # 玩球(待机随机)
    "snack":  os.path.join(ASSETS, "pose_snack.png"),   # 吃零食(待机随机)
    "punch":  os.path.join(ASSETS, "pose_punch.png"),   # 出拳打飞(删除)
    "cheer":  os.path.join(ASSETS, "pose_cheer.png"),   # 欢呼(双击)
    "watch":  os.path.join(ASSETS, "pose_watch.png"),   # 趴着围观(打字)
}

# ---------- 可调参数 ----------
BASE_H      = 94      # 玩偶默认高度(像素) —— 原 118 缩小 20%
WIN_W, WIN_H = 480, 400
HOT_X, HOT_Y = 110, 70    # 热点:真实鼠标所在位置(窗口偏左上,给右下留空间)
DOLL_DX, DOLL_DY = 18, 12  # 玩偶相对热点的偏移:放在指针右下
DUR         = 0.95    # 反馈动画时长(秒)
FPS         = 60
BUB_X, BUB_Y = 205, 92   # 气泡左上角(玩偶右侧)
CLASS_NAME  = "NatashaCursorClass"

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
class KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [("vkCode", wt.DWORD), ("scanCode", wt.DWORD), ("flags", wt.DWORD),
                ("time", wt.DWORD), ("dwExtraInfo", ctypes.c_void_p)]
class WNDCLASSEXW(ctypes.Structure):
    _fields_ = [("cbSize", wt.UINT), ("style", wt.UINT), ("lpfnWndProc", WNDPROC),
                ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int),
                ("hInstance", wt.HINSTANCE), ("hIcon", wt.HICON),
                ("hCursor", wt.HICON), ("hbrBackground", wt.HBRUSH),
                ("lpszMenuName", wt.LPCWSTR), ("lpszClassName", wt.LPCWSTR),
                ("hIconSm", wt.HICON)]
class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", wt.UINT), ("dwTime", wt.DWORD)]
class RECT(ctypes.Structure):
    _fields_ = [("left", wt.LONG), ("top", wt.LONG),
                ("right", wt.LONG), ("bottom", wt.LONG)]
class GUITHREADINFO(ctypes.Structure):
    """前台线程的输入焦点 / 文本插入符(caret)信息。"""
    _fields_ = [("cbSize", wt.DWORD), ("flags", wt.DWORD),
                ("hwndActive", wt.HWND), ("hwndFocus", wt.HWND),
                ("hwndCapture", wt.HWND), ("hwndMenuOwner", wt.HWND),
                ("hwndMoveSize", wt.HWND), ("hwndCaret", wt.HWND),
                ("rcCaret", RECT)]
class SHQUERYRBINFO(ctypes.Structure):
    """回收站查询结构(SHQueryRecycleBinW)。"""
    _fields_ = [("cbSize", wt.DWORD),
                ("i64Size", ctypes.c_longlong),
                ("i64NumItems", ctypes.c_longlong)]
class CURSORINFO(ctypes.Structure):
    _fields_ = [("cbSize", wt.DWORD), ("flags", wt.DWORD),
                ("hCursor", wt.HICON), ("ptScreenPos", POINT)]
class SHChangeNotifyEntry(ctypes.Structure):
    _fields_ = [("pidl", ctypes.c_void_p), ("fRecursive", wt.BOOL)]

# ---------- 常量 ----------
WM_LBUTTONDOWN, WM_RBUTTONDOWN, WM_XBUTTONDOWN = 0x0201, 0x0204, 0x020B
WM_CLOSE, WM_DESTROY, WM_TIMER = 0x0010, 0x0002, 0x0113
WH_MOUSE_LL = 14
WH_KEYBOARD_LL = 13
HC_ACTION = 0
VK_DELETE = 0x2E
WM_KEYDOWN = 0x0100
WM_SYSKEYDOWN = 0x0104
# 右键菜单窗口类名
MENU_CLASS = "#32768"
# 右键菜单:默认智能跟随 —— 菜单紧贴所点文件的右侧,右边到屏幕边缘就自动翻到文件左侧,
# 下方放不下也会翻到上方。不用记坐标、不用长途找菜单,位置随文件走,更灵动也更省事。
# 兼容:exe 同目录 menu_pos.txt 写 "x,y" 仍可强制固定坐标;写 auto 恢复智能跟随。
MENU_FIX_SCREEN = None
MENU_GAP_X, MENU_GAP_Y = 14, 6   # 菜单相对右键点的间距:紧贴文件右侧,不远跑
MENU_EDGE = 8                    # 屏幕安全边距(贴边判定用)
# 菜单期间玩偶窗口左上角相对菜单左上角(负值=站在菜单左侧,不压住菜单)
MENU_WIN_DX, MENU_WIN_DY = -156, 18
MENU_EASE = 0.15                 # 玩偶"小跑"到菜单旁的缓动系数(比默认更柔)
MENU_POINT_DUR = 0.42            # 一次性弹性指向时长,之后完全静止(不抽搐)
MENU_POS_FILE = "menu_pos.txt"
IDLE_FADE = 0.62        # 待机进出/姿势切换的交叉淡入时长(秒),过渡更自然
# SetWindowPos 标志 & 屏幕尺寸索引
SWP_NOSIZE, SWP_NOZORDER, SWP_NOACTIVATE, SWP_NOMOVE = 0x0001, 0x0004, 0x0010, 0x0002
SM_CXSCREEN, SM_CYSCREEN = 0, 1
HWND_TOPMOST = -1
RECYCLE_POLL = 0.9        # 回收站兜底查询间隔(秒),降低 Shell API 争用
# 被视为"文件/程序"的窗口类(点这些时撅屁股)
FILE_CLASSES = ("SysListView32", "CabinetWClass", "DirectUIHWND", "WorkerW",
                "Progman", "SysTreeView32", "Shell_TrayWnd", "ExploreWClass")
IDLE_SEC = 2.5          # 静止 2~3 秒就进入待机小动作
IDLE_SWITCH = 3.2       # 待机动画每隔多久随机换一个
DBLCLICK_GAP = 0.36     # 双击判定间隔(秒)
PUNCH_DUR = 1.25        # 打飞动画单独时长(看得更清楚)
# 打字围观:走到文字编辑栏后面,每敲一个字往后挪一步
WATCH_STEP = 12          # 每字后退像素
WATCH_MAX_STEPS = 12     # 最多退到窗口边缘(留够空间放气泡)
WATCH_GRACE = 2.0        # 离开输入区后多久结束围观
WATCH_EASE = 0.20        # 窗口"走过去"的缓动系数(越小越慢)
WATCH_ANCHOR_X, WATCH_ANCHOR_Y = 110, 70  # 插入符在窗口内的锚点
# 真正可输入文字的控件类名(聚焦这些时,思考中也保持趴着围观)
EDIT_CLASSES = ("Edit", "RichEdit", "RICHEDIT", "Scintilla", "ATL:",
                "Chrome_RenderWidgetHostHWND", "MozillaWindowClass",
                "_WwG", "EXCEL7", "TextBox", "TEdit", "TMemo",
                "EditControl", "ConsoleWindowClass")
# 删除检测:回收站项目数量增加 = 有东西被删进回收站
GUI_CARETBLINKING = 0x00000001
# 9 种待机动画(复用已有姿势图 + 各自的动作曲线与粒子特效)
IDLE_POSES = ("sit", "ball", "snack", "stretch", "star",
              "drink", "boxing", "dance", "peek")
# 待机动画 -> 姿势图
IDLE_IMG = {"sit": "sit", "ball": "ball", "snack": "snack",
            "stretch": "cheer", "star": "watch", "drink": "eat",
            "boxing": "punch", "dance": "butt", "peek": "point"}
# 待机动画台词
IDLE_LINE = {"sit": "呼~ 休息下", "ball": "拍拍球~", "snack": "嗯~ 好吃",
             "stretch": "嗯~ 伸个懒腰", "star": "1、2、3…数星星",
             "drink": "咕噜咕噜~", "boxing": "哈! 哈!", "dance": "♪ 摇一摇~",
             "peek": "在干嘛呀?"}
WS_EX_LAYERED, WS_EX_TRANSPARENT, WS_EX_TOOLWINDOW, WS_EX_NOACTIVATE, WS_EX_TOPMOST = (
    0x00080000, 0x00000020, 0x00000080, 0x08000000, 0x00000008)
WS_POPUP = 0x80000000
AC_SRC_OVER, AC_SRC_ALPHA, ULW_ALPHA = 0, 1, 0x02
BI_RGB, DIB_RGB_COLORS = 0, 0
OCR_NORMAL = 32512          # 标准箭头光标
LOAD_CURSOR_ALPHA = 0x00000010
IMAGE_CURSOR = 2

u32 = ctypes.WinDLL("user32", use_last_error=True)
g32 = ctypes.WinDLL("gdi32", use_last_error=True)
k32 = ctypes.WinDLL("kernel32", use_last_error=True)
sh32 = ctypes.WinDLL("shell32", use_last_error=True)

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
# 系统光标替换相关
u32.LoadCursorFromFileW.argtypes = [wt.LPCWSTR]
u32.LoadCursorFromFileW.restype = wt.HICON
u32.LoadCursorW.argtypes = [wt.HINSTANCE, ctypes.c_void_p]
u32.LoadCursorW.restype = wt.HICON
u32.SetSystemCursor.argtypes = [wt.HICON, wt.UINT]
u32.SetSystemCursor.restype = wt.BOOL
u32.CopyIcon.argtypes = [wt.HICON]
u32.CopyIcon.restype = wt.HICON
u32.DestroyIcon.argtypes = [wt.HICON]
u32.DestroyIcon.restype = wt.BOOL
# 场景感知相关
u32.GetLastInputInfo.argtypes = [ctypes.POINTER(LASTINPUTINFO)]
u32.GetLastInputInfo.restype = wt.BOOL
k32.GetTickCount.argtypes = []
k32.GetTickCount.restype = wt.DWORD
u32.WindowFromPoint.argtypes = [POINT]
u32.WindowFromPoint.restype = wt.HWND
u32.GetClassNameW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
u32.GetClassNameW.restype = ctypes.c_int
u32.GetForegroundWindow.argtypes = []
u32.GetForegroundWindow.restype = wt.HWND
u32.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(RECT)]
u32.GetWindowRect.restype = wt.BOOL
u32.EnumWindows.argtypes = [ctypes.c_void_p, wt.LPARAM]
u32.EnumWindows.restype = wt.BOOL
u32.IsWindowVisible.argtypes = [wt.HWND]
u32.IsWindowVisible.restype = wt.BOOL
u32.SetWindowPos.argtypes = [wt.HWND, wt.HWND, ctypes.c_int, ctypes.c_int,
    ctypes.c_int, ctypes.c_int, wt.UINT]
u32.SetWindowPos.restype = wt.BOOL
u32.GetSystemMetrics.argtypes = [ctypes.c_int]
u32.GetSystemMetrics.restype = ctypes.c_int
# 文本插入符 / 焦点控件(用于打字围观定位)
u32.GetGUIThreadInfo.argtypes = [wt.DWORD, ctypes.POINTER(GUITHREADINFO)]
u32.GetGUIThreadInfo.restype = wt.BOOL
u32.ClientToScreen.argtypes = [wt.HWND, ctypes.POINTER(POINT)]
u32.ClientToScreen.restype = wt.BOOL
u32.GetWindowThreadProcessId.argtypes = [wt.HWND, ctypes.POINTER(wt.DWORD)]
u32.GetWindowThreadProcessId.restype = wt.DWORD
# 回收站查询(用于全通道删除检测)
sh32.SHQueryRecycleBinW.argtypes = [wt.LPCWSTR, ctypes.POINTER(SHQUERYRBINFO)]
sh32.SHQueryRecycleBinW.restype = ctypes.c_long
# 当前鼠标光标:识别"文字选择 I 型光标"(思考时仍停在打字界面)
u32.GetCursorInfo.argtypes = [ctypes.POINTER(CURSORINFO)]
u32.GetCursorInfo.restype = wt.BOOL
OCR_IBEAM = 32513
# Shell 文件变更通知:任何程序删除文件(含永久删除)都能收到
sh32.SHChangeNotifyRegister.argtypes = [wt.HWND, ctypes.c_int, ctypes.c_long,
    wt.UINT, ctypes.c_int, ctypes.POINTER(SHChangeNotifyEntry)]
sh32.SHChangeNotifyRegister.restype = wt.DWORD
sh32.SHChangeNotifyDeregister.argtypes = [wt.DWORD]
sh32.SHChangeNotifyDeregister.restype = wt.BOOL
# 托盘图标 / 弹出菜单
class NOTIFYICONDATAW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wt.DWORD),
        ("hWnd", wt.HWND),
        ("uID", wt.UINT),
        ("uFlags", wt.UINT),
        ("uCallbackMessage", wt.UINT),
        ("hIcon", ctypes.c_void_p),
        ("szTip", wt.WCHAR * 128),
        ("dwState", wt.DWORD),
        ("dwStateMask", wt.DWORD),
        ("szInfo", wt.WCHAR * 256),
        ("uVersion", wt.UINT),
        ("szInfoTitle", wt.WCHAR * 64),
        ("dwInfoFlags", wt.DWORD),
        ("guidItem", ctypes.c_ubyte * 16),
        ("hBalloonIcon", ctypes.c_void_p),
    ]
sh32.Shell_NotifyIconW.argtypes = [wt.DWORD, ctypes.POINTER(NOTIFYICONDATAW)]
sh32.Shell_NotifyIconW.restype = wt.BOOL
u32.SetForegroundWindow.argtypes = [wt.HWND]
u32.CreatePopupMenu.argtypes = []
u32.CreatePopupMenu.restype = wt.HMENU
u32.AppendMenuW.argtypes = [wt.HMENU, wt.UINT, ctypes.c_size_t, wt.LPCWSTR]
u32.TrackPopupMenuEx.argtypes = [wt.HMENU, wt.UINT, ctypes.c_int, ctypes.c_int, wt.HWND, ctypes.c_void_p]
u32.TrackPopupMenuEx.restype = ctypes.c_int
u32.DestroyMenu.argtypes = [wt.HMENU]
WM_SHNOTIFY = 0x0400 + 0x0100        # WM_USER + 256
SHCNE_DELETE, SHCNE_RMDIR = 0x00000004, 0x00000010
SHCNRF_SHELLLEVEL, SHCNRF_INTERRUPTLEVEL = 0x0002, 0x0001
_shell_notify_id = 0

# ---------- 托盘图标 / 退出 ----------
WM_TRAYICON = 0x0400 + 0x0200
NIM_ADD, NIM_MODIFY, NIM_DELETE = 0, 1, 2
NIF_MESSAGE, NIF_ICON, NIF_TIP = 0x1, 0x2, 0x4
WM_LBUTTONUP, WM_RBUTTONUP = 0x0202, 0x0205
TPM_RIGHTBUTTON, TPM_RETURNCMD, TPM_NONOTIFY = 0x0002, 0x0100, 0x0080
MF_STRING = 0x00000000
TRAY_EXIT_ID = 1000

# ---------- 资源 ----------
@lru_cache(maxsize=64)
def load_font(size, bold=True):
    path = r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc"
    if not os.path.exists(path):
        path = r"C:\Windows\Fonts\simhei.ttf"
    return ImageFont.truetype(path, size, index=0)

CHIBI = Image.open(IMG_PATH).convert("RGBA")
POSES = {}
for _k, _p in POSE_PATHS.items():
    if os.path.exists(_p):
        POSES[_k] = Image.open(_p).convert("RGBA")
    else:
        POSES[_k] = CHIBI   # 缺图时降级为默认姿势
FONT_BUB = load_font(29, True)
FONT_SMALL = load_font(17, False)

# action: 一次性反馈动画; idle: 是否待机; idle_pose: 待机随机姿势
# typing: 是否在打字围观; menu_rect: 右键菜单屏幕位置(供箭头指向)
state = {"action": None, "time": 0.0, "idle": False, "idle_pose": "sit",
         "last_input": time.time(), "idle_since": 0.0,
         "typing": False, "last_key": 0.0, "menu_rect": None,
         "menu_hwnd": None,          # 当前已挪动过的菜单窗口句柄
         "typing_steps": 0,          # 本次围观已后退的步数
         "caret_xy": None,           # 文本插入符屏幕坐标(编辑栏位置)
         "edit_focus": False,        # 焦点是否仍在可编辑控件上
         "punch_count": 0,           # 打飞动画触发计数(供测试/调试)
         "last_punch": 0.0,          # 上次打飞时间(去重)
         "recycle_items": None,      # 回收站项目数快照
         "watch_hwnd": None,         # 开始打字时的前台窗口(判断是否还在输入界面)
         "watch_anchor": None,       # 编辑栏锚点(打字期间固定,玩偶在其后一步步退)
         "menu_anchor": None,        # 菜单期间窗口锁定的位置(只算一次,不再追光标)
         "menu_side": None,          # 菜单落在文件哪一侧:right / left / fixed(供调试)
         "idle_pose_since": 0.0,     # 当前待机姿势开始时间(交叉淡入用)
         "idle_prev_pose": None,     # 上一个待机姿势(None=从站姿淡入)
         "idle_exit_pose": None,     # 刚离开待机时的姿势(柔和淡出用)
         "idle_exit_since": 0.0,
         "win_x": None, "win_y": None}  # 窗口当前位置(缓动用)
state_lock = threading.Lock()
stop_evt = threading.Event()

_ibeam_handle = None   # 系统 I 型文字光标句柄(懒加载)
hwnd_global = None
_shell_delete_flag = False   # Shell 通知收到删除事件(由 scene_loop 消费)
_key_delete_flag = False     # Delete 键标志(低层钩子只置位,不持锁)
_rclick_pos = None           # 右键按下时的光标位置(菜单锚点)
_recycle_busy = False        # 回收站异步查询线程是否在执行
_recycle_cache = None        # 异步查询结果
_menu_scan_found = False     # 本轮菜单扫描是否找到 #32768 窗口
_menu_anchored = False       # 本次右键会话是否已锚定菜单(整段只挪一次)
_menu_anchor_hwnd = None     # 已锚定的菜单窗口句柄
_last_raise = 0.0            # 上次把玩偶置顶的时间(限频,避免菜单重绘抖动)

def wndproc(hwnd, msg, wparam, lparam):
    global _shell_delete_flag
    if msg == WM_SHNOTIFY:
        # 注册时已只订阅 SHCNE_DELETE / SHCNE_RMDIR,收到即是删除;
        # 不去解析通知 payload(不同投递模式结构不同,解错可能读到野指针)
        _shell_delete_flag = True
        return 0
    if msg == WM_TRAYICON:
        # 左键 / 右键点托盘图标都弹同一个菜单，里面只有“退出并恢复光标”
        if lparam in (WM_LBUTTONUP, WM_RBUTTONUP):
            _show_tray_menu(hwnd)
        return 0
    if msg == WM_CLOSE:
        stop_evt.set()
        return 0
    if msg == WM_DESTROY:
        u32.PostQuitMessage(0)
        return 0
    return u32.DefWindowProcW(hwnd, msg, wparam, lparam)

wndproc_ref = WNDPROC(wndproc)

# ---------- 托盘菜单 ----------
_tray_icon = None
_tray_hicon = None
_tray_added = False

def _show_tray_menu(hwnd):
    menu = u32.CreatePopupMenu()
    if not menu:
        return
    try:
        u32.AppendMenuW(menu, MF_STRING, TRAY_EXIT_ID, "退出并恢复光标")
        pt = POINT()
        u32.GetCursorPos(ctypes.byref(pt))
        u32.SetForegroundWindow(hwnd)
        cmd = u32.TrackPopupMenuEx(menu,
                                   TPM_RIGHTBUTTON | TPM_RETURNCMD | TPM_NONOTIFY,
                                   pt.x, pt.y, hwnd, None)
        if cmd == TRAY_EXIT_ID:
            stop_evt.set()
    finally:
        u32.DestroyMenu(menu)

def add_tray_icon(hwnd):
    global _tray_icon, _tray_hicon, _tray_added
    if _tray_added:
        return
    icon = u32.LoadCursorFromFileW(CUR_PATH)
    if not icon:
        return
    nid = NOTIFYICONDATAW()
    nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
    nid.hWnd = hwnd
    nid.uID = 1
    nid.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP
    nid.uCallbackMessage = WM_TRAYICON
    nid.hIcon = icon
    nid.szTip = "娜塔莎指针：点击退出并恢复光标"
    if sh32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(nid)):
        _tray_icon = nid
        _tray_hicon = icon
        _tray_added = True

def remove_tray_icon():
    global _tray_icon, _tray_hicon, _tray_added
    if _tray_icon:
        try:
            sh32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(_tray_icon))
        except Exception:
            pass
        _tray_icon = None
        _tray_hicon = None
        _tray_added = False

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

BUB_GLOBAL = [BUB_X, BUB_Y]   # 气泡位置(可被场景临时改写)

def draw_bubble(img, text, color, outline, alpha_scale=1.0):
    d = ImageDraw.Draw(img, "RGBA")
    bb = d.textbbox((0, 0), text, font=FONT_BUB)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    pad_x, pad_y = 26, 18
    x0, y0 = BUB_GLOBAL[0], BUB_GLOBAL[1]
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

def draw_zzz(d, cx, cy, alpha, scale=1.0):
    """画一串飘起的 Zzz。"""
    for i, (s, dx, dy) in enumerate([("z", 0, 0), ("z", 16, -18), ("Z", 34, -40)]):
        f = load_font(int((16 + i * 6) * scale), True)
        d.text((cx + dx, cy + dy), s, font=f, fill=(120, 150, 210, alpha))

def draw_file_icon(d, cx, cy, alpha, size=30):
    """画一个小文件图标(白纸+折角+蓝线),用于'吃掉文件'动画。"""
    s = size
    d.polygon([(cx - s*0.34, cy - s*0.5), (cx + s*0.14, cy - s*0.5),
               (cx + s*0.40, cy - s*0.24), (cx + s*0.40, cy + s*0.5),
               (cx - s*0.34, cy + s*0.5)],
              fill=(255, 255, 255, alpha), outline=(90, 130, 180, alpha))
    d.line([(cx + s*0.14, cy - s*0.5), (cx + s*0.14, cy - s*0.24),
            (cx + s*0.40, cy - s*0.24)], fill=(90, 130, 180, alpha), width=2)
    for k in range(3):
        yy = cy - s*0.05 + k * s*0.2
        d.line([(cx - s*0.2, yy), (cx + s*0.24, yy)],
               fill=(150, 175, 205, alpha), width=2)

_flying_cache = {}

def draw_flying_file(img, cx, cy, size, angle, alpha):
    """画旋转文件图标;旋转帧按角度/尺寸量化缓存,避免每帧做双三次旋转。"""
    s = max(8, int(size) // 2 * 2)
    ang = int(angle // 20 * 20) % 360
    key = (s, ang)
    rot = _flying_cache.get(key)
    if rot is None:
        tile = Image.new("RGBA", (s + 16, s + 16), (0, 0, 0, 0))
        td = ImageDraw.Draw(tile, "RGBA")
        draw_file_icon(td, (s + 16) / 2, (s + 16) / 2, 255, s * 0.86)
        rot = tile.rotate(ang, resample=Image.BICUBIC, expand=True)
        if len(_flying_cache) > 96:
            _flying_cache.clear()
        _flying_cache[key] = rot
    if alpha < 255:
        rot = rot.copy()
        rot.putalpha(rot.getchannel("A").point(lambda v: v * alpha // 255))
    img.alpha_composite(rot, (int(cx - rot.width / 2), int(cy - rot.height / 2)))

def _smooth(x):
    """smoothstep:过渡先慢→中快→后慢,避免生硬跳变。"""
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)

def idle_motion(pose, now):
    """9 种待机姿势各自的连续动作曲线,返回 (scale, dx, dy, angle)。"""
    if pose == "sit":
        return (1.0 + 0.012 * math.sin(now * 1.6), 0.0,
                1.5 * math.sin(now * 1.2), 0.0)
    if pose == "ball":
        return (1.0 + 0.02 * math.sin(now * 3.2), 0.0,
                -3 * abs(math.sin(now * 2.4)), 0.0)
    if pose == "snack":
        return (1.0 + 0.03 * abs(math.sin(now * 6.0)), 0.0, 1.0, 0.0)
    if pose == "stretch":
        return (1.0 + 0.09 * max(0.0, math.sin(now * 1.1)), 0.0,
                -5 * max(0.0, math.sin(now * 1.1)), 0.0)
    if pose == "star":
        return (1.0 + 0.008 * math.sin(now * 1.0), 0.0, 0.0,
                3 * math.sin(now * 0.8))
    if pose == "drink":
        return (1.0 + 0.01 * math.sin(now * 2.0), 0.0, 0.0,
                -7 + 2 * math.sin(now * 1.5))
    if pose == "boxing":
        return (1.0 + 0.02 * math.sin(now * 8.0),
                7 * math.sin(now * 8.0), 0.0, 5 * math.sin(now * 8.0))
    if pose == "dance":
        return (1.0, 12 * math.sin(now * 3.0),
                -6 * abs(math.sin(now * 3.0)), 10 * math.sin(now * 3.0))
    if pose == "peek":
        return (1.0 + 0.01 * math.sin(now * 2.0),
                9 * math.sin(now * 1.3), 0.0, 4 * math.sin(now * 1.3))
    # None / 未知 → 默认站姿的呼吸曲线
    return (1.0 + 0.022 * math.sin(now * 3.2), 0.0, 0.0, 0.0)

def load_menu_pos():
    """读取 exe 同目录 menu_pos.txt:默认智能跟随(菜单贴文件右侧、贴边翻左);
    写 "x,y" 才强制固定到该绝对坐标,写 auto / follow / 0 恢复智能跟随。"""
    global MENU_FIX_SCREEN
    try:
        d = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else BASE_DIR
        f = os.path.join(d, MENU_POS_FILE)
        if not os.path.exists(f):
            return
        s = open(f, "r", encoding="utf-8-sig").read().strip()
        if not s:
            return
        if s.lower() in ("auto", "none", "follow", "0"):
            MENU_FIX_SCREEN = None
            return
        nums = [x.strip() for x in s.replace("(", "").replace(")", "").split(",")]
        MENU_FIX_SCREEN = (int(float(nums[0])), int(float(nums[1])))
    except Exception:
        pass

def draw_idle_fx(pose, now, doll_cx, doll_cy, spr):
    """把某种待机姿势的粒子/台词画到独立图层,便于交叉淡入淡出。"""
    fx = Image.new("RGBA", (WIN_W, WIN_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(fx, "RGBA")
    line = IDLE_LINE.get(pose, "")
    if pose == "sit":
        draw_zzz(d, doll_cx + spr.width * 0.34, doll_cy - spr.height * 0.42, 190, 0.9)
    elif pose == "ball":
        bp = abs(math.sin(now * 2.4))
        bcx, bcy = doll_cx, doll_cy + spr.height * 0.34 - bp * 18
        r = 10
        d.ellipse([bcx-r, bcy-r, bcx+r, bcy+r], fill=(250, 196, 72, 235),
                  outline=(210, 140, 50, 255), width=2)
        d.arc([bcx-r, bcy-r, bcx+r, bcy+r], 20, 160, fill=(255, 120, 110, 240), width=4)
    elif pose == "snack":
        for k in range(3):
            p = (now * 0.6 + k/3.0) % 1.0
            sx = doll_cx + 14 + k * 5 + 4 * math.sin(p * 5 + k)
            sy = doll_cy - 8 + p * 34
            d.ellipse([sx-2, sy-2, sx+2, sy+2], fill=(200, 160, 110, int(200 * (1-p))))
    elif pose == "stretch":
        # 伸懒腰:头顶星光 + 拉伸线
        for i in range(5):
            q = (now * 0.8 + i/5.0) % 1.0
            sx = doll_cx + (i-2) * 15
            sy = doll_cy - spr.height*0.5 - q * 30
            draw_star(d, sx, sy, 4+2*q, (255, 226, 130), int(210*(1-q)), 4)
        for k in range(3):
            yy = doll_cy - spr.height*0.34 + k*9
            d.line([(doll_cx-30, yy), (doll_cx+30, yy)],
                   fill=(255, 214, 150, int(120*(1-k/3.0))), width=2)
    elif pose == "star":
        # 数星星:头顶缓缓升起的小星星
        for i in range(6):
            q = (now * 0.5 + i/6.0) % 1.0
            sx = doll_cx - 34 + i*13 + 6*math.sin(q*4+i)
            sy = doll_cy - spr.height*0.42 - q*54
            draw_star(d, sx, sy, 5, (255, 232, 150), int(225*(1-q)), 4)
    elif pose == "drink":
        # 喝饮料:杯子 + 咕噜噜上升的气泡
        cx, cy = doll_cx + spr.width*0.36, doll_cy - spr.height*0.10
        d.rounded_rectangle([cx-11, cy-14, cx+11, cy+12], radius=3,
                            fill=(150, 205, 240, 210), outline=(90, 150, 200, 240), width=2)
        d.rectangle([cx-9, cy-10, cx+9, cy-4], fill=(170, 220, 150, 220))
        for k in range(4):
            q = (now*0.9 + k/4.0) % 1.0
            d.ellipse([cx-6+k*3-2, cy-18-q*28-2, cx-6+k*3+2, cy-18-q*28+2],
                      fill=(210, 235, 255, int(200*(1-q))))
    elif pose == "boxing":
        # 练拳:挥拳残影 + 汗滴
        for i in range(3):
            q = (now*2.2 + i/3.0) % 1.0
            sx = doll_cx + spr.width*0.30 + q*26
            sy = doll_cy - spr.height*0.16 - i*7
            d.line([(sx-12, sy), (sx+8, sy)],
                   fill=(255, 190, 110, int(200*(1-q))), width=4)
        for k in range(2):
            q = (now*1.3 + k/2.0) % 1.0
            d.ellipse([doll_cx+18+k*9-2, doll_cy-30-q*16-3,
                       doll_cx+18+k*9+2, doll_cy-30-q*16+1],
                      fill=(140, 200, 240, int(210*(1-q))))
    elif pose == "dance":
        # 跳舞:飘起的音符 + 彩点
        for i in range(5):
            q = (now*0.7 + i/5.0) % 1.0
            sx = doll_cx - 40 + i*20 + 10*math.sin(q*6+i)
            sy = doll_cy - spr.height*0.35 - q*72
            f = load_font(int(14 + 8*(1-q)), True)
            d.text((sx, sy), "♪" if i % 2 == 0 else "♫", font=f,
                   fill=(236, 130, 190, int(225*(1-q))))
    elif pose == "peek":
        # 探头张望:问号冒出
        for i in range(3):
            q = (now*0.65 + i/3.0) % 1.0
            f = load_font(int(14 + 6*(1-q)), True)
            d.text((doll_cx + 18 + i*12, doll_cy - spr.height*0.42 - q*30), "?",
                   font=f, fill=(150, 180, 225, int(215*(1-q))))
    if line and math.sin(now * 0.75) > -0.55:
        d.text((BUB_X, BUB_Y + 8), line, font=FONT_SMALL,
               fill=(120, 150, 200, 215))
    return fx

def compose_frame(now, win_origin=(0, 0)):
    img = Image.new("RGBA", (WIN_W, WIN_H), (0, 0, 0, 0))
    with state_lock:
        act = state["action"]
        st = state["time"]
        idle = state["idle"]
        idle_pose = state["idle_pose"]
        typing = state["typing"]
        menu_rect = state["menu_rect"]
        typing_steps = state["typing_steps"]
        caret_xy = state["caret_xy"]
        last_key = state["last_key"]
        idle_pose_since = state["idle_pose_since"]
        idle_prev_pose = state["idle_prev_pose"]
        idle_exit_pose = state["idle_exit_pose"]
        idle_exit_since = state["idle_exit_since"]
    # 待机过渡:进/出待机以及姿势之间都做交叉淡入,不再生硬跳帧
    fade_from = None      # 需要淡出的旧图
    mix = 1.0             # 新图权重
    if idle:
        if idle_pose_since:
            mix = _smooth((now - idle_pose_since) / IDLE_FADE)
        if mix < 1.0:
            fade_from = (CHIBI if idle_prev_pose is None else
                         POSES.get(IDLE_IMG.get(idle_prev_pose, "sit"), CHIBI))
    elif (act is None and not typing and idle_exit_pose and
          0.0 <= now - idle_exit_since < IDLE_FADE):
        fade_from = POSES.get(IDLE_IMG.get(idle_exit_pose, "sit"), CHIBI)
        mix = _smooth((now - idle_exit_since) / IDLE_FADE)
    # 打飞动画单独延长,看得清楚
    dur = PUNCH_DUR if act == "punch" else DUR
    elapsed = now - st if act else 0.0
    # point 是菜单期间的常驻状态,不按时间过期(菜单关闭时由 scene_loop 清掉)
    if act and act != "point" and elapsed >= dur:
        act = None
        with state_lock:
            state["action"] = None   # 过期后清空,让空闲检测能触发

    # 场景动作使用对应姿势图;其余用默认图
    POSE_FOR = {"butt": "butt", "point": "point", "eat": "eat",
                "punch": "punch", "dleft": "cheer"}
    if act in POSE_FOR:
        base_img = POSES[POSE_FOR[act]]
    elif typing and act is None:
        base_img = POSES["watch"]       # 打字围观:趴着看
    elif idle:
        base_img = POSES.get(IDLE_IMG.get(idle_pose, "sit"), POSES["sit"])
    else:
        base_img = CHIBI

    scale, dx, dy, angle = 1.0, 0.0, 0.0, 0.0
    if act is None:
        if typing:
            # 每敲一个字,踩着小碎步往后挪一下
            since = max(0.0, now - last_key)
            hop = math.sin(math.pi * min(1.0, since / 0.24)) if since < 0.24 else 0.0
            scale = 1.0 + 0.015 * math.sin(now * 2.3) + 0.03 * hop
            dy = -6 * hop
        elif idle:
            cur = idle_motion(idle_pose, now)
            if fade_from is not None:
                prv = (idle_motion(idle_prev_pose, now) if idle_prev_pose
                       else (1.0 + 0.022 * math.sin(now * 3.2), 0.0, 0.0, 0.0))
                scale = prv[0] * (1 - mix) + cur[0] * mix
                dx = prv[1] * (1 - mix) + cur[1] * mix
                dy = prv[2] * (1 - mix) + cur[2] * mix
                angle = prv[3] * (1 - mix) + cur[3] * mix
                # 换姿势时轻微"鼓一下",像真的换个动作而不是两张图溶解
                scale += 0.016 * math.sin(math.pi * mix)
            else:
                scale, dx, dy, angle = cur
        else:
            scale = 1.0 + 0.022 * math.sin(now * 3.2)
    elif act == "left":
        t = elapsed / dur
        scale = 1.0 + 0.19 * math.sin(math.pi * min(1.0, t * 1.5)) * (1 - t * 0.25)
        dy = -7 * math.sin(math.pi * t)
    elif act == "right":
        t = elapsed / dur
        dx = 11 * math.sin(t * math.pi * 9) * (1 - t)
        scale = 1.0 + 0.05 * math.sin(t * math.pi * 7) * (1 - t)
    elif act in ("side", "side2"):
        t = elapsed / dur
        dy = -30 * math.sin(math.pi * t)
        angle = 13 * math.sin(t * math.pi * 4) * (1 - t)
        scale = 1.0 + 0.07 * math.sin(t * math.pi * 2)
    elif act == "butt":
        # 撅屁股:前倾扭动 + 小跳
        t = elapsed / dur
        angle = 6 * math.sin(t * math.pi * 5) * (1 - t)
        dy = -9 * math.sin(math.pi * t)
        scale = 1.0 + 0.06 * math.sin(math.pi * t)
    elif act == "point":
        # 一次性弹性指向(easeOutBack):轻快探出 → 一点点过冲回弹 → 稳稳停在指向姿态。
        # q 到 1 后是恒定值,没有任何随时间反复摆动的项,所以不会"抽搐"。
        q = min(1.0, elapsed / MENU_POINT_DUR)
        u = q - 1.0
        back = 1.0 + 2.9 * u ** 3 + 1.9 * u ** 2   # 0 → 略微过冲(>1) → 1
        dx = 4.0 * back
        dy = -5.0 * back
        angle = -2.5 * back
    elif act == "eat":
        # 吃东西:一张一合咀嚼
        t = elapsed / dur
        chew = abs(math.sin(t * math.pi * 6)) * (1 - t * 0.4)
        scale = 1.0 + 0.09 * chew
        dy = -5 * math.sin(math.pi * t)
    elif act == "punch":
        # 一拳打飞:猛地前冲再收回
        t = elapsed / dur
        punch = math.sin(math.pi * min(1.0, t * 1.7))
        dx = 26 * punch
        scale = 1.0 + 0.11 * punch
        angle = -5 * punch
    elif act == "dleft":
        # 双击:开心蹦跳欢呼
        t = elapsed / dur
        dy = -34 * abs(math.sin(math.pi * t * 2))
        scale = 1.0 + 0.12 * math.sin(math.pi * t)
        angle = 8 * math.sin(t * math.pi * 6) * (1 - t)

    # 玩偶位置:打字围观时窗口会缓动到文字编辑栏,玩偶在其后下方
    if typing and act is None:
        steps = min(typing_steps, WATCH_MAX_STEPS)
        px = WATCH_ANCHOR_X + 60 + steps * WATCH_STEP + dx
        py = WATCH_ANCHOR_Y + 60 + steps * 1.6 + dy
    elif act == "point":
        # 菜单期间只保留"指向"姿势:不画气泡、不画连线,也不压住菜单
        px = HOT_X - 84 + dx
        py = HOT_Y + 18 + dy
    elif act == "punch":
        px = HOT_X + DOLL_DX + dx
        py = HOT_Y + DOLL_DY + dy
    else:
        px = HOT_X + DOLL_DX + dx
        py = HOT_Y + DOLL_DY + dy

    def paste_sprite(base, sc, ang, ox, oy, alpha):
        tw = max(1, int(base.width * BASE_H / base.height * sc))
        th = max(1, int(BASE_H * sc))
        s = base.resize((tw, th), Image.LANCZOS)
        if abs(ang) > 0.2:
            s = s.rotate(ang, resample=Image.BICUBIC, expand=True)
        if alpha < 0.999:
            s = s.copy()
            s.putalpha(s.getchannel("A").point(lambda v: int(v * alpha)))
        img.alpha_composite(s, (int(ox), int(oy)))
        return s

    if fade_from is not None:
        paste_sprite(fade_from, scale, angle, px, py, 1.0 - mix)
    spr = paste_sprite(base_img, scale, angle, px, py, mix)
    doll_cx = px + spr.width / 2
    doll_cy = py + spr.height / 2

    if act:
        t = elapsed / dur
        # 菜单指向常驻显示,不淡入淡出,避免闪烁
        fade = 1.0 if act == "point" else (
            1.0 if t < 0.72 else max(0.0, (1.0 - t) / 0.28))
        d = ImageDraw.Draw(img, "RGBA")
        if act == "left":
            draw_bubble(img, "么么哒~", (238, 96, 150), (255, 190, 220), fade)
            for i in range(6):
                p = (t * 1.15 + i / 6.0) % 1.0
                hx = doll_cx - 46 + i * 18 + 9 * math.sin(p * 6.0 + i)
                hy = doll_cy - 16 - p * 96
                rr = 8 + 5 * math.sin(math.pi * p)
                draw_heart(d, hx, hy, rr, (255, 92, 150), int(235 * (1 - p) * fade))
        elif act == "right":
            draw_bubble(img, "哼! 不理你", (226, 92, 74), (255, 170, 140), fade)
            # 生气十字
            for i in range(3):
                p = (t * 1.3 + i / 3.0) % 1.0
                ax = doll_cx - 34 + i * 30
                ay = doll_cy - 54 - p * 54
                al = int(230 * (1 - p) * fade)
                d.line([(ax-9, ay-9), (ax+9, ay+9)], fill=(226, 62, 52, al), width=5)
                d.line([(ax+9, ay-9), (ax-9, ay+9)], fill=(226, 62, 52, al), width=5)
        elif act == "side":
            draw_bubble(img, "冲鸭!!", (240, 176, 56), (255, 224, 140), fade)
            for i in range(7):
                p = (t * 1.1 + i / 7.0) % 1.0
                sx = doll_cx - 60 + i * 20 + 14 * math.sin(p * 5 + i)
                sy = doll_cy - 20 - p * 110
                draw_star(d, sx, sy, 7 + 5 * math.sin(math.pi * p),
                          (255, 214 - (i*12) % 90, 70), int(245 * (1 - p) * fade))
        elif act == "side2":
            draw_bubble(img, "好耶~", (156, 106, 222), (210, 180, 255), fade)
            cols = [(255,110,130), (255,196,72), (110,206,140), (110,170,255), (206,130,240)]
            for i in range(8):
                p = (t * 1.2 + i / 8.0) % 1.0
                sx = doll_cx - 66 + i * 19 + 16 * math.sin(p * 5.5 + i)
                sy = doll_cy - 24 - p * 118
                draw_star(d, sx, sy, 7 + 4 * math.sin(math.pi * p), cols[i % 5],
                          int(240 * (1 - p) * fade))
        elif act == "butt":
            # 点文件/程序:撅屁股 + 小尘埃 + 坏笑气泡
            draw_bubble(img, "搞定啦~", (250, 168, 72), (255, 214, 150), fade)
            for i in range(5):
                p = (t * 1.2 + i / 5.0) % 1.0
                ax = doll_cx - 30 + i * 15 + 6 * math.sin(p * 5 + i)
                ay = doll_cy + 30 + p * 26
                rr = 3 + 4 * math.sin(math.pi * p)
                d.ellipse([ax-rr, ay-rr, ax+rr, ay+rr],
                          outline=(196, 170, 140, int(180 * (1 - p) * fade)), width=2)
        elif act == "point":
            # 右键:只保留"指向"姿势本身。不画"点这里!"气泡、不画连到菜单的虚线,
            # 免得置顶图层挡住菜单选项;玩偶站在菜单左侧,靠姿势自然指向。
            # 只加一次性的"轻快凑过来"小特效:脚下扬尘 + 头顶闪一下的小星星,
            # 全画在玩偶周围、0.5 秒内淡干净,绝不碰到菜单区域。
            q = min(1.0, elapsed / 0.5)
            if q < 1.0:
                al = int(205 * (1.0 - q))
                for i in range(4):
                    ex = doll_cx - 28 + i * 16 + 5 * math.sin(q * 6 + i)
                    ey = doll_cy + spr.height * 0.40 - q * 18
                    rr = 2.4 + 2.6 * (1 - q)
                    d.ellipse([ex-rr, ey-rr, ex+rr, ey+rr],
                              fill=(220, 198, 176, al),
                              outline=(186, 162, 142, al), width=1)
                draw_star(d, doll_cx - spr.width * 0.20,
                          doll_cy - spr.height * 0.58,
                          6 + 3 * math.sin(math.pi * q), (255, 206, 112), al)
        elif act == "punch":
            # 删除:不管怎么删,都一拳把文件图标打飞出屏幕外
            # 气泡临时挪到玩偶上方,避开图标向右上飞出的轨迹
            _bx, _by = BUB_GLOBAL[0], BUB_GLOBAL[1]
            BUB_GLOBAL[0], BUB_GLOBAL[1] = max(4, int(doll_cx - 92)), max(4, int(doll_cy - 132))
            draw_bubble(img, "删掉啦! 打飞~", (226, 96, 90), (255, 170, 150), fade)
            BUB_GLOBAL[0], BUB_GLOBAL[1] = _bx, _by
            tx, ty = doll_cx + spr.width * 0.34, doll_cy - spr.height * 0.05  # 拳头
            # 命中冲击波(出拳瞬间)
            if t < 0.28:
                q = t / 0.28
                for k in range(3):
                    rr = 12 + q * (26 + k * 12)
                    d.arc([tx-rr, ty-rr, tx+rr, ty+rr], -60, 60,
                          fill=(255, 210, 110, int(220 * (1-q) * fade)), width=4)
                for i in range(6):
                    a2 = -math.pi/3 + i * math.pi/7
                    r0, r1 = 20 + q*14, 34 + q*30
                    d.line([(tx + math.cos(a2)*r0, ty + math.sin(a2)*r0),
                            (tx + math.cos(a2)*r1, ty + math.sin(a2)*r1)],
                           fill=(255, 226, 140, int(235 * (1-q) * fade)), width=4)
            p = min(1.0, t / 0.82)
            # 文件旋转着飞向右上,越飞越快、越飞越小,直到冲出窗口(飞出视野)
            fx = tx + 34 + (p ** 1.7) * (WIN_W + 160)
            fy = ty - 14 - (p ** 1.5) * 260
            if fx < WIN_W + 60 and fy > -80:
                size = 40 * (1 - 0.55 * p)
                draw_flying_file(img, fx, fy, size, p * 920, int(255 * fade))
                # 速度线 + 碎片拖尾
                for k in range(5):
                    off = (k - 2) * 9
                    ln = 26 + k * 9
                    d.line([(fx - ln - k*6, fy + off), (fx - 12 - k*6, fy + off)],
                           fill=(120, 150, 190, int(210 * (1-p) * fade)), width=3)
                for k in range(3):
                    q2 = (p + k/3.0) % 1.0
                    d.rectangle([fx - 30 - q2*70, fy + 14 + k*7,
                                 fx - 26 - q2*70, fy + 18 + k*7],
                                fill=(190, 205, 225, int(150 * (1-q2) * fade)))
            # 飞出后在右上角留一簇爆散金星
            if p > 0.72:
                q = (p - 0.72) / 0.28
                for i in range(7):
                    a2 = -math.pi/2 + i * math.pi/3.5
                    sx = WIN_W - 26 - i * 14 + math.cos(a2) * q * 26
                    sy = 18 + i * 9 + math.sin(a2) * q * 26
                    draw_star(d, sx, sy, 6, (255, 200, 90), int(235 * (1-q) * fade), 4)
        elif act == "dleft":
            # 双击:欢呼 + 彩色纸屑 + 不同文案
            draw_bubble(img, "哇! 双击耶~", (232, 118, 196), (255, 190, 230), fade)
            cols = [(255,110,130), (255,196,72), (110,206,140), (110,170,255), (206,130,240)]
            for i in range(12):
                p = (t * 1.3 + i / 12.0) % 1.0
                sx = doll_cx - 70 + i * 12 + 10 * math.sin(p * 6 + i)
                sy = doll_cy - 30 - p * 120
                d.rectangle([sx-3, sy-4, sx+3, sy+4], fill=cols[i % 5] + (int(240 * (1-p) * fade),))
        elif act == "eat":
            # 删除:文件图标飞向嘴里被吃掉
            draw_bubble(img, "啊呜! 吃掉~", (150, 196, 108), (206, 236, 170), fade)
            tx, ty = doll_cx, doll_cy - spr.height * 0.18   # 嘴部
            p = min(1.0, t / 0.62)
            fx = tx + 120 * (1 - p) ** 1.4
            fy = ty - 80 * (1 - p) ** 1.4 - 20 * math.sin(math.pi * p)
            fsize = 30 * (1 - 0.35 * p)
            if t < 0.66:
                draw_file_icon(d, fx, fy, int(255 * fade), int(fsize))
            else:
                for i in range(4):
                    q = (t - 0.66) / 0.34
                    a2 = -math.pi/2 + i * math.pi/2
                    sx = tx + math.cos(a2) * (14 + q * 26)
                    sy = ty + math.sin(a2) * (14 + q * 26)
                    draw_star(d, sx, sy, 6 * (1 - q) + 2,
                              (255, 214, 90), int(240 * (1 - q) * fade), 4)
    elif typing:
        # 打字围观:趴在编辑栏后面,身后留一串小脚印,每打一字退一步
        d = ImageDraw.Draw(img, "RGBA")
        # 脚印(从初始位置一路退到现在)
        steps = min(typing_steps, WATCH_MAX_STEPS)
        for i in range(max(0, steps - 6), steps):
            fx = WATCH_ANCHOR_X + 60 + (i + 0.5) * WATCH_STEP
            fy = py + spr.height * 0.86
            a = int(120 + 90 * (i - (steps - 6)) / 6.0)
            d.ellipse([fx-3, fy-2, fx+3, fy+2], fill=(150, 175, 215, a))
            d.ellipse([fx-4, fy+4, fx+4, fy+7], fill=(150, 175, 215, a))
        # 常驻围观气泡:没打字时显示"思考中…",打字时显示"认真围观中…"
        thinking = now - last_key > 1.0
        blink = int(215 + 35 * math.sin(now * 2.0))
        txt = "思考中…" if thinking else "认真围观中…"
        tx = max(6, min(WIN_W - 125, px - 6))   # 贴右时把文字拉回窗口内
        ty = py + spr.height + 8                 # 放在玩偶下方:避开中文输入法候选栏
        d.text((tx, ty), txt, font=FONT_SMALL,
               fill=(86, 120, 178, blink))
        if thinking:
            for i in range(3):
                q = (now * 1.1 + i / 3.0) % 1.0
                d.ellipse([tx + 72 + i*11 - 2, ty + 4 - q*16 - 2,
                           tx + 72 + i*11 + 2, ty + 4 - q*16 + 2],
                          fill=(110, 150, 205, int(200 * (1-q))))
    elif idle:
        # 9 种待机动画:新旧姿势的粒子/台词各画一层,交叉淡入淡出,切换瞬间不跳帧
        fx_new = draw_idle_fx(idle_pose, now, doll_cx, doll_cy, spr)
        if mix < 1.0:
            if idle_prev_pose:
                fx_old = draw_idle_fx(idle_prev_pose, now, doll_cx, doll_cy, spr)
                fx_old.putalpha(fx_old.getchannel("A").point(
                    lambda v: int(v * (1.0 - mix))))
                img.alpha_composite(fx_old)
            fx_new.putalpha(fx_new.getchannel("A").point(lambda v: int(v * mix)))
        img.alpha_composite(fx_new)
    elif fade_from is not None and idle_exit_pose:
        # 离开待机:旧姿势的粒子也一起淡出,不突然消失
        fx_old = draw_idle_fx(idle_exit_pose, now, doll_cx, doll_cy, spr)
        fx_old.putalpha(fx_old.getchannel("A").point(
            lambda v: int(v * (1.0 - mix))))
        img.alpha_composite(fx_old)
    return img

# ---------- 渲染线程 ----------
def render_loop(hwnd, hdc_screen, hdc_mem, bits, blend):
    pt_dst, pt_src = POINT(), POINT(0, 0)
    sz = SIZE(WIN_W, WIN_H)
    while not stop_evt.is_set():
        try:
            now = time.time()
            pos = POINT()
            u32.GetCursorPos(ctypes.byref(pos))
            with state_lock:
                typing = state["typing"]
                act = state["action"]
                anchor = state["watch_anchor"]
                wx, wy = state["win_x"], state["win_y"]
                menu_anchor = state["menu_anchor"]
            # 默认窗口跟着鼠标;打字围观时缓动"走"到文字编辑栏后面
            tx, ty = float(pos.x - HOT_X), float(pos.y - HOT_Y)
            if typing and act is None and anchor:
                tx = float(anchor[0] - WATCH_ANCHOR_X)
                ty = float(anchor[1] - WATCH_ANCHOR_Y)
            elif menu_anchor is not None and act in (None, "point"):
                # 菜单期间:目标锁死在菜单旁,完全不追光标(不抖,也不会钻到菜单底下)
                # 但窗口用更柔的缓动"小跑"过去,比瞬间闪现更有活人感
                tx, ty = float(menu_anchor[0]), float(menu_anchor[1])
            easing = MENU_EASE if (menu_anchor is not None and
                                   act in (None, "point")) else WATCH_EASE
            if wx is None:
                wx, wy = tx, ty
            else:
                wx += (tx - wx) * easing
                wy += (ty - wy) * easing
            with state_lock:
                state["win_x"], state["win_y"] = wx, wy
            pt_dst.x, pt_dst.y = int(wx), int(wy)
            frame = compose_frame(now, (int(wx), int(wy)))
            arr = np.array(frame)
            bgra = np.ascontiguousarray(arr[:, :, [2, 1, 0, 3]])
            ctypes.memmove(bits, bgra.ctypes.data, WIN_W * WIN_H * 4)
            u32.UpdateLayeredWindow(hwnd, hdc_screen, ctypes.byref(pt_dst), ctypes.byref(sz),
                                    hdc_mem, ctypes.byref(pt_src), 0, ctypes.byref(blend), ULW_ALPHA)
        except Exception:
            # 单帧异常只跳过这一帧,绝不让渲染线程死掉(否则画面会永久冻结)
            pass
        time.sleep(1.0 / FPS)

# ---------- 钩子 ----------
hook_ref = None
hhook = None
kb_hook_ref = None
kb_hhook = None

def fire(kind):
    """触发一个反馈动作。"""
    with state_lock:
        state["action"] = kind
        state["time"] = time.time()
        state["idle"] = False

_last_click = {"t": 0.0, "x": 0, "y": 0}   # 用于双击判定

def window_class_at(x, y):
    """获取屏幕坐标处窗口的类名(用于判断点到的是不是文件/程序)。"""
    try:
        h = u32.WindowFromPoint(POINT(x, y))
        if not h:
            return ""
        buf = ctypes.create_unicode_buffer(256)
        u32.GetClassNameW(h, buf, 256)
        return buf.value
    except Exception:
        return ""

def mark_input():
    # 低层钩子回调里不获取锁:dict 单键赋值在 GIL 下是原子的,避免钩子被渲染线程拖住
    # idle 交给 scene_loop 统一管理,这样离开待机时也能做柔和淡出
    state["last_input"] = time.time()

def query_recycle_items():
    """查询回收站项目数量(任何删除方式都会让它变化)。"""
    try:
        info = SHQUERYRBINFO()
        info.cbSize = ctypes.sizeof(SHQUERYRBINFO)
        sh32.SHQueryRecycleBinW(None, ctypes.byref(info))
        return int(info.i64NumItems)
    except Exception:
        return None

def _recycle_worker():
    """在独立守护线程里跑 Shell API;它卡住也只卡自己,不影响 UI/钩子/场景线程。"""
    global _recycle_busy, _recycle_cache
    try:
        _recycle_cache = query_recycle_items()
    except Exception:
        _recycle_cache = None
    finally:
        _recycle_busy = False

def poll_recycle_async():
    """低频异步查询回收站,同一时刻只允许一个查询线程。"""
    global _recycle_busy
    if _recycle_busy:
        return
    _recycle_busy = True
    threading.Thread(target=_recycle_worker, daemon=True).start()

def read_foreground_caret():
    """读取前台线程的文本插入符屏幕坐标 + 焦点控件是否可编辑。

    返回 (caret_xy 或 None, 是否处于文字编辑态)。
    很多现代程序(浏览器/VS Code/聊天框)不创建 Win32 caret,
    所以额外用焦点窗口类名兜底判断"还在打字界面"。
    """
    global _ibeam_handle
    caret_xy = None
    cls = ""
    ibeam = False
    ibeam_xy = None
    try:
        ci = CURSORINFO()
        ci.cbSize = ctypes.sizeof(CURSORINFO)
        if u32.GetCursorInfo(ctypes.byref(ci)):
            if _ibeam_handle is None:
                _ibeam_handle = u32.LoadCursorW(None, ctypes.c_void_p(OCR_IBEAM))
            ibeam = bool(_ibeam_handle) and ci.hCursor == _ibeam_handle
            ibeam_xy = (ci.ptScreenPos.x, ci.ptScreenPos.y)
    except Exception:
        pass
    try:
        gti = GUITHREADINFO()
        gti.cbSize = ctypes.sizeof(GUITHREADINFO)
        # idThread=0 → 前台线程
        if u32.GetGUIThreadInfo(0, ctypes.byref(gti)):
            h = gti.hwndCaret or gti.hwndFocus
            if h:
                buf = ctypes.create_unicode_buffer(256)
                u32.GetClassNameW(h, buf, 256)
                cls = buf.value
            if gti.hwndCaret and (gti.flags & GUI_CARETBLINKING):
                p = POINT(gti.rcCaret.left, gti.rcCaret.top)
                if u32.ClientToScreen(gti.hwndCaret, ctypes.byref(p)):
                    if 0 < p.x < 8000 and 0 < p.y < 8000:
                        caret_xy = (p.x, p.y)
    except Exception:
        pass
    edit_focus = any(c in cls for c in EDIT_CLASSES) if cls else False
    # 浏览器/Electron 自绘插入符:用 I 型光标位置当作编辑栏锚点
    if caret_xy is None and ibeam and ibeam_xy:
        caret_xy = ibeam_xy
    return caret_xy, edit_focus or ibeam

def fire_punch():
    """不管用哪种方式删除,都播放打飞动画(带去重,避免一次删除触发多次)。"""
    now = time.time()
    with state_lock:
        if now - state["last_punch"] < 0.45:
            return
        state["last_punch"] = now
        state["punch_count"] += 1
        state["action"] = "punch"
        state["time"] = now
        state["idle"] = False

def mouse_hook(nCode, wParam, lParam):
    global hhook, _rclick_pos, _menu_anchored
    if nCode == HC_ACTION and not stop_evt.is_set():
        kind = None
        if wParam == WM_LBUTTONDOWN:
            ms = ctypes.cast(lParam, ctypes.POINTER(MSLLHOOKSTRUCT)).contents
            now = time.time()
            # 双击判定:两次左键间隔短且位置接近
            dt = now - _last_click["t"]
            dist = abs(ms.pt.x - _last_click["x"]) + abs(ms.pt.y - _last_click["y"])
            if dt < DBLCLICK_GAP and dist < 12:
                kind = "dleft"          # 双击 → 欢呼
                _last_click["t"] = 0.0
            else:
                cls = window_class_at(ms.pt.x, ms.pt.y)
                kind = "butt" if any(c in cls for c in FILE_CLASSES) else "left"
                _last_click["t"], _last_click["x"], _last_click["y"] = now, ms.pt.x, ms.pt.y
        elif wParam == WM_RBUTTONDOWN:
            ms = ctypes.cast(lParam, ctypes.POINTER(MSLLHOOKSTRUCT)).contents
            _rclick_pos = (ms.pt.x, ms.pt.y)   # 锚点锁定:菜单按右键那一刻的位置摆放
            _menu_anchored = False             # 新一次右键,允许重新锚定一次
            kind = "point"      # 右键 → 指向右键菜单
        elif wParam == WM_XBUTTONDOWN:
            ms = ctypes.cast(lParam, ctypes.POINTER(MSLLHOOKSTRUCT)).contents
            xb = (ms.mouseData >> 16) & 0xFFFF
            kind = "side" if xb == 1 else "side2"
        if kind:
            fire(kind)
        mark_input()
    return u32.CallNextHookEx(hhook, nCode, wParam, lParam)

def keyboard_hook(nCode, wParam, lParam):
    """监听按键:Delete → 一拳打飞;文字键 → 进入/保持打字围观并往后挪一步。"""
    global kb_hhook, _key_delete_flag
    if nCode == HC_ACTION and not stop_evt.is_set():
        if wParam in (WM_KEYDOWN, WM_SYSKEYDOWN):
            kb = ctypes.cast(lParam, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
            vk = kb.vkCode
            # 排除修饰键/功能键,只把"正在输入"的键算作打字
            typing_keys = not (vk in (16,17,18,20,27, VK_DELETE) or 112 <= vk <= 123)
            if vk == VK_DELETE:
                # 低层钩子内绝不取锁/不做耗时操作,只置标志交给 scene_loop 消费
                _key_delete_flag = True
            elif typing_keys:
                now = time.time()
                with state_lock:
                    first = not state["typing"]
                    state["last_key"] = now
                    state["typing"] = True
                    state["idle"] = False
                    if first:
                        state["typing_steps"] = 0
                        state["win_x"] = state["win_y"] = None  # 让她重新"走过去"
                        state["watch_hwnd"] = u32.GetForegroundWindow()
                    else:
                        state["typing_steps"] = min(state["typing_steps"] + 1,
                                                    WATCH_MAX_STEPS)
                    # 插入符位置交给 scene_loop 轮询(钩子回调必须尽快返回)
                    if not state["watch_hwnd"]:
                        state["watch_hwnd"] = u32.GetForegroundWindow()
            mark_input()
    return u32.CallNextHookEx(kb_hhook, nCode, wParam, lParam)

# 用于枚举菜单窗口位置
ENUMPROC = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)

def _raise_doll():
    """把玩偶窗口重新提到 Z 序最顶端,压过刚弹出的右键菜单。

    窗口带 WS_EX_TRANSPARENT(鼠标穿透),置顶后依然能正常点菜单项。
    """
    h = hwnd_global
    if not h:
        return
    try:
        u32.SetWindowPos(h, wt.HWND(HWND_TOPMOST), 0, 0, 0, 0,
                         SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)
    except Exception:
        pass

def _menu_target(ax, ay, mw, mh, sw, sh):
    """纯计算菜单位置,不碰 Win32,便于离线验证所有贴边情况。

    返回 (x, y, side):
      right = 菜单在所点文件右侧(默认);left = 右边到屏幕边缘,翻到文件左侧;
      fixed = menu_pos.txt 里写了 x,y,强制固定坐标。
    """
    if MENU_FIX_SCREEN:
        return (max(MENU_EDGE, min(MENU_FIX_SCREEN[0], sw - mw - MENU_EDGE)),
                max(MENU_EDGE, min(MENU_FIX_SCREEN[1], sh - mh - MENU_EDGE)),
                "fixed")
    x, y = ax + MENU_GAP_X, ay + MENU_GAP_Y
    side = "right"
    if x + mw > sw - MENU_EDGE:
        x = ax - mw - MENU_GAP_X     # 右边放不下 → 整块翻到文件左侧
        side = "left"
    if y + mh > sh - MENU_EDGE:
        y = ay - mh - MENU_GAP_Y     # 下边放不下 → 翻到上方
    x = max(MENU_EDGE, min(x, sw - mw - MENU_EDGE))
    y = max(MENU_EDGE, min(y, sh - mh - MENU_EDGE))
    return x, y, side

def _anchor_menu(hwnd):
    """智能落位:菜单紧贴所点文件右侧;右边/下边放不下就自动翻到左侧/上方。

    整段右键会话只 SetWindowPos 一次,避免反复移动造成抖动(v1.7 修过的老问题)。
    玩偶统一站在菜单左侧 —— 无论菜单翻到文件哪一侧,她伸手指的方向都对着菜单。
    """
    global _menu_anchored, _menu_anchor_hwnd
    r = RECT()
    if not u32.GetWindowRect(hwnd, ctypes.byref(r)):
        return
    mw, mh = r.right - r.left, r.bottom - r.top
    sw, sh = u32.GetSystemMetrics(SM_CXSCREEN), u32.GetSystemMetrics(SM_CYSCREEN)
    if _rclick_pos:
        ax, ay = _rclick_pos          # 用右键按下那一刻的位置,不用轮询时的光标
    else:
        pt = POINT()
        u32.GetCursorPos(ctypes.byref(pt))
        ax, ay = pt.x, pt.y

    x, y, side = _menu_target(ax, ay, mw, mh, sw, sh)

    u32.SetWindowPos(hwnd, None, x, y, 0, 0,
                     SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE)
    _menu_anchored = True
    _menu_anchor_hwnd = hwnd
    with state_lock:
        state["menu_hwnd"] = hwnd
        state["menu_rect"] = (x, y, x + mw, y + mh)
        state["menu_side"] = side
        state["menu_anchor"] = (x + MENU_WIN_DX, y + MENU_WIN_DY)

def _find_menu_cb(hwnd, lparam):
    """只报告"菜单在不在";锚定/置顶整段会话只做一次,不再每轮改窗口位置。"""
    global _menu_scan_found
    try:
        buf = ctypes.create_unicode_buffer(64)
        u32.GetClassNameW(hwnd, buf, 64)
        if buf.value == MENU_CLASS and u32.IsWindowVisible(hwnd):
            _menu_scan_found = True
            if not _menu_anchored:
                _anchor_menu(hwnd)   # 整段右键会话只挪一次
                _raise_doll()        # 也只提一次层
            return False   # 找到就停止枚举
    except Exception:
        pass
    return True
_menu_cb_ref = ENUMPROC(_find_menu_cb)

def scene_loop():
    """轮询:删除检测(Shell 通知 + 回收站)/菜单位置/待机动画/打字围观常驻。"""
    global _shell_delete_flag, _key_delete_flag, _recycle_cache, _menu_scan_found
    global _menu_anchored, _last_raise
    last_pose_change = 0.0
    last_recycle_poll = 0.0
    while not stop_evt.wait(0.15):
        now = time.time()
        # ⓪ 删除事件统一在本线程消费:Shell 通知 + Delete 键(低层钩子内不持锁)
        if _shell_delete_flag:
            _shell_delete_flag = False
            fire_punch()
        if _key_delete_flag:
            _key_delete_flag = False
            fire_punch()
        # 系统级静止时间
        try:
            li = LASTINPUTINFO()
            li.cbSize = ctypes.sizeof(LASTINPUTINFO)
            u32.GetLastInputInfo(ctypes.byref(li))
            idle_sec = (k32.GetTickCount() - li.dwTime) / 1000.0
        except Exception:
            with state_lock:
                idle_sec = now - state["last_input"]

        # ① 兜底通道:回收站项目数增加。主通道是 Shell 通知(事件驱动,零轮询开销),
        #    这里改成低频 + 异步,避免 SHQueryRecycleBinW 与 Explorer 争 Shell 锁导致卡顿
        if now - last_recycle_poll >= RECYCLE_POLL:
            last_recycle_poll = now
            poll_recycle_async()
            cnt = _recycle_cache
            _recycle_cache = None
            if cnt is not None:
                with state_lock:
                    prev = state["recycle_items"]
                    state["recycle_items"] = cnt
                    hit = prev is not None and cnt > prev
                if hit:
                    fire_punch()

        # ② 编辑区状态(插入符 / 焦点控件 / I 型光标)
        caret_xy, edit_focus = read_foreground_caret()
        in_edit = edit_focus or caret_xy is not None
        fg_now = u32.GetForegroundWindow()

        # ③ 找右键菜单窗口:整段会话只锚定一次,不再每轮改菜单位置(消除抖动)
        _menu_scan_found = False
        try:
            u32.EnumWindows(_menu_cb_ref, 0)
        except Exception:
            pass
        menu_open = _menu_scan_found
        if not menu_open:
            _menu_anchored = False
            with state_lock:
                state["menu_rect"] = None
                state["menu_hwnd"] = None
                state["menu_side"] = None
        # 子菜单弹出会改变层叠顺序,低频补一次置顶即可;高频调用反而让菜单重绘抖动
        if menu_open and now - _last_raise > 1.2:
            _last_raise = now
            _raise_doll()

        with state_lock:
            state["edit_focus"] = in_edit
            if caret_xy:
                state["caret_xy"] = caret_xy
            elif not in_edit:
                state["caret_xy"] = None

            # 打字围观:思考中(没按键)只要还在同一个输入界面就一直趴着,不结束、不待机
            if state["typing"]:
                still_here = in_edit or (state["watch_hwnd"] and fg_now == state["watch_hwnd"])
                # 编辑栏锚点:打字期间固定一次,避免窗口追着插入符来回抖
                if state["watch_anchor"] is None:
                    anchor = caret_xy
                    if not anchor:
                        cp = POINT()
                        if u32.GetCursorPos(ctypes.byref(cp)):
                            anchor = (cp.x, cp.y)
                    if anchor:
                        state["watch_anchor"] = (anchor[0], anchor[1])
                if not still_here and now - state["last_key"] > WATCH_GRACE:
                    state["typing"] = False
                    state["typing_steps"] = 0
                    state["watch_hwnd"] = None
                    state["watch_anchor"] = None
                    state["win_x"] = state["win_y"] = None

            # 菜单打开:指向动作只触发一次,之后常驻静止(不重置时间 → 不再抽搐)
            punching = (state["action"] == "punch" and
                        now - state["last_punch"] < PUNCH_DUR)
            if menu_open and not punching:
                if state["action"] != "point":
                    state["action"] = "point"
                    state["time"] = now
                state["idle"] = False
            else:
                state["menu_hwnd"] = None
                state["menu_anchor"] = None
                if state["action"] == "point" and not menu_open:
                    state["action"] = None   # 菜单关闭后才结束常驻指向
                # 待机:静止 2.5 秒触发,9 种动画每 3.2 秒换一个;围观中一律不待机
                # 每次换姿势都记下旧姿势 + 起始时间,渲染时做交叉淡入,过渡更自然
                can_idle = (idle_sec >= IDLE_SEC and state["action"] is None
                            and not state["typing"])
                if can_idle:
                    if not state["idle"]:
                        state["idle"] = True
                        state["idle_prev_pose"] = None     # 从站姿柔和淡入
                        state["idle_pose"] = random.choice(IDLE_POSES)
                        state["idle_pose_since"] = now
                        state["idle_exit_pose"] = None
                        last_pose_change = now
                    elif now - last_pose_change > IDLE_SWITCH:
                        old = state["idle_pose"]
                        pool = [q for q in IDLE_POSES if q != old]
                        state["idle_prev_pose"] = old
                        state["idle_pose"] = random.choice(pool)
                        state["idle_pose_since"] = now
                        last_pose_change = now
                else:
                    if state["idle"]:
                        state["idle_exit_pose"] = state["idle_pose"]
                        state["idle_exit_since"] = now
                        state["idle_pose_since"] = 0.0
                    state["idle"] = False

_orig_arrow = None       # 保存原始系统箭头,退出时恢复
_custom_cursor = None

def apply_custom_cursor():
    """把系统标准箭头换成粉色自定义指针。"""
    global _orig_arrow, _custom_cursor
    try:
        # MAKEINTRESOURCE(OCR_NORMAL):把整数当资源 ID 指针传入
        _orig_arrow = u32.CopyIcon(u32.LoadCursorW(None, ctypes.c_void_p(OCR_NORMAL)))
        _custom_cursor = u32.LoadCursorFromFileW(CUR_PATH)
        if _custom_cursor:
            u32.SetSystemCursor(_custom_cursor, OCR_NORMAL)
            print("已应用自定义系统光标")
    except Exception as e:
        print("应用自定义光标失败:", e)

def restore_system_cursor():
    """恢复系统原始箭头(优先用系统自带文件,保证是真原版)。"""
    global _orig_arrow
    try:
        arrow_file = r"C:\Windows\Cursors\aero_arrow.cur"
        restore_h = None
        if os.path.exists(arrow_file):
            restore_h = u32.LoadCursorFromFileW(arrow_file)
            if restore_h:
                restore_h = u32.CopyIcon(restore_h)
        if not restore_h:
            restore_h = _orig_arrow
        if restore_h:
            u32.SetSystemCursor(restore_h, OCR_NORMAL)
        if _orig_arrow and _orig_arrow != restore_h:
            try:
                u32.DestroyIcon(_orig_arrow)
            except Exception:
                pass
    except Exception:
        pass
    _orig_arrow = None

def main():
    global hhook, hook_ref, kb_hhook, kb_hook_ref, hwnd_global, _shell_notify_id
    load_menu_pos()          # 读取 exe 同目录 menu_pos.txt 里用户选的菜单坐标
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

    # 注册 Shell 文件删除通知(整个系统任意位置删文件都会通知到本窗口)
    try:
        entry = SHChangeNotifyEntry(None, True)
        _shell_notify_id = sh32.SHChangeNotifyRegister(
            hwnd, SHCNRF_SHELLLEVEL,     # 异步投递,不会阻塞消息循环
            SHCNE_DELETE | SHCNE_RMDIR, WM_SHNOTIFY, 1,
            ctypes.byref(entry))
    except Exception:
        _shell_notify_id = 0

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
    kb_hook_ref = HOOKPROC(keyboard_hook)
    kb_hhook = u32.SetWindowsHookExW(WH_KEYBOARD_LL, kb_hook_ref, hinst, 0)
    if not kb_hhook:
        print("SetKeyboardHook failed:", ctypes.get_last_error())

    apply_custom_cursor()
    add_tray_icon(hwnd)
    t = threading.Thread(target=render_loop, args=(hwnd, hdc_screen, hdc_mem, bits, blend), daemon=True)
    t.start()
    ts = threading.Thread(target=scene_loop, daemon=True)
    ts.start()

    print("娜塔莎指针已启动。左键/右键/侧键有不同反馈;托盘图标可退出。")
    msg = MSG()
    while not stop_evt.is_set():
        ret = u32.GetMessageW(ctypes.byref(msg), None, 0, 0)
        if ret <= 0:
            break
        u32.TranslateMessage(ctypes.byref(msg))
        u32.DispatchMessageW(ctypes.byref(msg))

    # 清理
    if _shell_notify_id:
        try:
            sh32.SHChangeNotifyDeregister(_shell_notify_id)
        except Exception:
            pass
        _shell_notify_id = 0
    restore_system_cursor()
    stop_evt.set()
    if hhook:
        u32.UnhookWindowsHookEx(hhook)
    if kb_hhook:
        u32.UnhookWindowsHookEx(kb_hhook)
    remove_tray_icon()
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
            restore_system_cursor()
        except Exception:
            pass
        sys.exit(1)
