@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================
echo   娜塔莎 Q 版鼠标指针
echo ============================================
echo.
echo 反馈说明:
echo   左键   - 么么哒 (爱心)
echo   右键   - 哼!不理你 (生气)
echo   侧键1  - 冲鸭! (星星)
echo   侧键2  - 好耶~ (彩色星星)
echo.
echo 退出: Ctrl + Shift + Q  或双击 退出指针.bat
echo.

where pythonw >nul 2>nul
if %errorlevel%==0 (
    set PYEXE=pythonw
) else (
    where python >nul 2>nul
    if %errorlevel%==0 (
        set PYEXE=python
    ) else (
        echo [错误] 未找到 Python,请先安装 Python 3.8+
        pause
        exit /b 1
    )
)

%PYEXE% -c "import PIL" >nul 2>nul
if errorlevel 1 (
    echo 首次运行,正在安装依赖 Pillow / numpy ...
    python -m pip install Pillow numpy -q
)

start "" %PYEXE% "%~dp0natasha_cursor.py"
timeout /t 2 >nul
