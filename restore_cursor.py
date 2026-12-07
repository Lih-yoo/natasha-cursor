# -*- coding: utf-8 -*-
"""应急工具:关闭娜塔莎指针并恢复系统光标(用于 exe 免安装版)。"""
import ctypes
import time

u = ctypes.windll.user32
k = ctypes.windll.kernel32

# 1) 结束指针进程(按窗口类名找窗口 -> 取 PID -> TerminateProcess)
h = u.FindWindowW("NatashaCursorClass", None)
if h:
    pid = ctypes.c_ulong()
    u.GetWindowThreadProcessId(h, ctypes.byref(pid))
    if pid.value:
        PROCESS_TERMINATE = 0x0001
        ph = k.OpenProcess(PROCESS_TERMINATE, False, pid.value)
        if ph:
            k.TerminateProcess(ph, 0)
            k.CloseHandle(ph)
            print("已关闭娜塔莎指针进程 PID:", pid.value)

time.sleep(0.4)

# 2) 恢复系统标准箭头(SetSystemCursor 是全局资源,进程被 kill 不会自动还原)
#    直接从系统自带的 aero_arrow.cur 加载真正的原版箭头
import os
u.LoadCursorFromFileW.argtypes = [ctypes.c_wchar_p]
u.LoadCursorFromFileW.restype = ctypes.c_void_p
u.SetSystemCursor.argtypes = [ctypes.c_void_p, ctypes.c_uint]
u.SetSystemCursor.restype = ctypes.c_int
u.CopyIcon.argtypes = [ctypes.c_void_p]
u.CopyIcon.restype = ctypes.c_void_p
OCR_NORMAL = 32512
arrow_file = r"C:\Windows\Cursors\aero_arrow.cur"
arrow = None
if os.path.exists(arrow_file):
    arrow = u.LoadCursorFromFileW(arrow_file)
if arrow:
    dup = u.CopyIcon(arrow)
    if dup:
        u.SetSystemCursor(dup, OCR_NORMAL)
    print("系统箭头已恢复。")
else:
    print("未找到系统箭头文件,请注销或重启以恢复默认光标。")

# 3) 确保光标显示计数 >= 0
while u.ShowCursor(True) < 0:
    pass
time.sleep(1.2)
