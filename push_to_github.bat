@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion
cd /d "%~dp0"

echo ==========================================================
echo   Natasha Cursor - one-click push to GitHub
echo ==========================================================
echo.
echo BEFORE YOU START (do this once, in your browser):
echo   1. Sign in to https://github.com
echo   2. Open https://github.com/new and create an EMPTY repository
echo      - Name it e.g. natasha-cursor
echo      - Do NOT tick "Add a README file" / .gitignore / license
echo   3. Come back here and enter your username below.
echo.
echo NOTE: GitHub no longer accepts account passwords for git push.
echo       A sign-in window will pop up (Git Credential Manager), or
echo       use a Personal Access Token when asked for a password.
echo.

set "GHUSER="
set /p "GHUSER=GitHub username: "
if "%GHUSER%"=="" (
  echo Cancelled.
  goto :end
)

set "REPO=natasha-cursor"
set "REPOIN="
set /p "REPOIN=Repository name [natasha-cursor]: "
if not "%REPOIN%"=="" set "REPO=%REPOIN%"

echo.
echo Optional: set the author name/email on the initial commit.
echo (Press Enter to keep the placeholder identity already in the repo.)
set "GHMAIL="
set /p "GHMAIL=Your GitHub email (Enter = keep): "
if not "%GHMAIL%"=="" (
  git config user.name "%GHUSER%"
  git config user.email "%GHMAIL%"
  git commit --amend --reset-author --no-edit >nul 2>&1
  echo Commit author updated to %GHUSER% / %GHMAIL%.
)

git remote remove origin >nul 2>&1
git remote add origin "https://github.com/%GHUSER%/%REPO%.git"

echo.
echo Remote : https://github.com/%GHUSER%/%REPO%.git
echo Branch : main
echo Pushing now - a sign-in window may appear, please complete it there...
echo.
git push -u origin main

echo.
if errorlevel 1 (
  echo ----------------------------------------------------------
  echo PUSH FAILED. Common causes:
  echo   - The remote repo does not exist or is not empty.
  echo   - Authentication failed. Use Git Credential Manager sign-in,
  echo     a Personal Access Token, or GitHub Desktop instead.
  echo   - Network is slow / blocked. github.com can take 10+ seconds
  echo     to respond from some regions; retry or use a proxy.
  echo ----------------------------------------------------------
) else (
  echo ----------------------------------------------------------
  echo SUCCESS!  https://github.com/%GHUSER%/%REPO%
  echo.
  echo Next: open the repo's Releases page and attach the two EXE
  echo files to distribute the ready-to-run build.
  echo ----------------------------------------------------------
)

:end
echo.
pause
