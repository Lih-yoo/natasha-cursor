@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo 正在启动娜塔莎指针...
echo 左键=么么哒  右键=哼哼  侧键=冲鸭/好耶
echo 退出请按 Ctrl+Shift+Q 或双击「退出并恢复光标.bat」
echo.

set "PYEXE="
where pythonw >nul 2>nul
if %errorlevel%==0 set "PYEXE=pythonw"
if not defined PYEXE (
    where python >nul 2>nul
    if %errorlevel%==0 set "PYEXE=python"
)
if not defined PYEXE (
    echo [错误] 未找到 Python。请先安装 Python 3.8+ 并勾选 Add Python to PATH。
    pause
    exit /b 1
)

"%PYEXE%" -c "import PIL, numpy" >nul 2>nul
if errorlevel 1 (
    echo 首次运行，正在安装依赖 Pillow / numpy ...
    "%PYEXE%" -m pip install Pillow numpy
    if errorlevel 1 (
        echo [错误] 依赖安装失败，请检查网络或手动执行：
        echo   python -m pip install Pillow numpy
        pause
        exit /b 1
    )
)

start "" "%PYEXE%" "%~dp0natasha_cursor.py"
timeout /t 2 >nul
