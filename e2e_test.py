# -*- coding: utf-8 -*-
"""端到端验证:2.5秒待机 / 删到回收站打飞 / 打字围观后退 / 思考时常驻围观。"""
import ctypes, time, subprocess, os, tempfile, sys
from ctypes import wintypes as wt
from PIL import ImageGrab

u32 = ctypes.WinDLL("user32", use_last_error=True)
sh32 = ctypes.WinDLL("shell32", use_last_error=True)
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "_e2e")
os.makedirs(OUT, exist_ok=True)


def key(vk, down):
    u32.keybd_event(vk, 0, 0 if down else 0x0002, 0)


def click_right(x, y):
    u32.SetCursorPos(x, y)
    time.sleep(0.15)
    u32.mouse_event(0x0008, 0, 0, 0, 0)
    time.sleep(0.05)
    u32.mouse_event(0x0010, 0, 0, 0, 0)


class SHFILEOPSTRUCTW(ctypes.Structure):
    _fields_ = [("hwnd", wt.HWND), ("wFunc", wt.UINT), ("pFrom", wt.LPCWSTR),
                ("pTo", wt.LPCWSTR), ("fFlags", ctypes.c_uint16),
                ("fAnyOperationsAborted", wt.BOOL), ("hNameMappings", ctypes.c_void_p),
                ("lpszProgressTitle", wt.LPCWSTR)]


def delete_to_recycle(path):
    op = SHFILEOPSTRUCTW()
    op.hwnd = None
    op.wFunc = 3  # FO_DELETE
    op.pFrom = path + "\0\0"
    op.fFlags = 0x0040 | 0x0010 | 0x0004  # ALLOWUNDO | NOCONFIRMATION | SILENT
    return sh32.SHFileOperationW(ctypes.byref(op))


def snap(name):
    ImageGrab.grab().save(os.path.join(OUT, name + ".png"))
    print("  截图", name)


def main():
    exe = os.path.join(BASE, "dist", "娜塔莎鼠标指针.exe")
    p = subprocess.Popen([exe])
    notepad = None
    try:
        time.sleep(4.0)  # 等钩子就绪
        sw = u32.GetSystemMetrics(0)
        sh = u32.GetSystemMetrics(1)

        # ① 静止 3.2 秒 → 应触发待机动画(不是默认站姿)
        u32.SetCursorPos(sw // 2, sh // 2)
        time.sleep(3.4)
        snap("01_idle_2p5s")

        # ② 删除文件到回收站 → 应播放打飞动画
        f = os.path.join(tempfile.gettempdir(), "natasha_e2e_delete.txt")
        open(f, "w", encoding="utf-8").write("delete me")
        delete_to_recycle(f)
        time.sleep(0.45)   # punch 动画 0.45s 左右最清楚
        snap("02_punch_recycle")

        # ③ 打开记事本打字 → 应走到编辑栏后面围观,每字退一步
        tf = os.path.join(tempfile.gettempdir(), "natasha_e2e_type.txt")
        open(tf, "w", encoding="utf-8").write("")
        notepad = subprocess.Popen(["notepad.exe", tf])
        time.sleep(2.5)
        for vk in (0x41, 0x42, 0x43, 0x44, 0x45, 0x46):  # ABCDEF
            key(vk, True); key(vk, False)
            time.sleep(0.12)
        time.sleep(0.35)
        snap("03_watch_typing")

        # ④ 停止打字 4 秒,焦点仍在记事本 → 应保持趴着围观,不回默认待机
        time.sleep(4.0)
        snap("04_watch_thinking")

        print("测试完成")
    finally:
        if notepad and notepad.poll() is None:
            notepad.terminate()
        hwnd = u32.FindWindowW("NatashaCursorClass", None)
        if hwnd:
            u32.PostMessageW(hwnd, 0x0010, 0, 0)  # WM_CLOSE
            try:
                p.wait(timeout=5)
            except Exception:
                pass
        time.sleep(0.6)
        if p.poll() is None:
            p.terminate()
            time.sleep(0.3)
        print("程序已退出,光标已恢复")


if __name__ == "__main__":
    main()
