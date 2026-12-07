@echo off
chcp 65001 >nul
echo 正在关闭娜塔莎指针并恢复系统光标...
where python >nul 2>nul
if errorlevel 1 (
    echo [错误] 未找到 Python
    pause
    exit /b 1
)
python -c "import ctypes; u=ctypes.windll.user32; h=u.FindWindowW('NatashaCursorClass',None); u.PostMessageW(h,0x0010,0,0) if h else None; [u.ShowCursor(1) for _ in range(3)]"
echo 已恢复系统光标。
timeout /t 1 >nul
