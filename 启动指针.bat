@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo 正在启动娜塔莎指针...
echo 左键=么么哒  右键=哼哼  侧键=冲鸭/好耶
echo 退出请按 Ctrl+Shift+Q 或双击「退出指针.bat」
start "" "C:\Users\Administrator\.workbuddy\binaries\python\versions\3.13.12\pythonw.exe" "%~dp0natasha_cursor.py"
timeout /t 2 >nul
