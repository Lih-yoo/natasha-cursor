@echo off
chcp 65001 >nul
echo 正在关闭娜塔莎指针并恢复系统光标...
"C:\Users\Administrator\.workbuddy\binaries\python\versions\3.13.12\python.exe" -c "import ctypes; u=ctypes.windll.user32; h=u.FindWindowW('NatashaCursorClass',None); print('found:',bool(h)); u.PostMessageW(h,0x0010,0,0) if h else None"
timeout /t 2 >nul
"C:\Users\Administrator\.workbuddy\binaries\python\versions\3.13.12\python.exe" -c "import ctypes; u=ctypes.windll.user32; [u.ShowCursor(1) for _ in range(3)]"
echo 已恢复系统光标。
timeout /t 1 >nul
