@echo off
cd /d "%~dp0"
where node >nul 2>nul
if errorlevel 1 (
  echo Please install Node.js 22+ and run this file again.
  pause
  exit /b 1
)
echo Open http://127.0.0.1:4173 in your web browser. Press Ctrl+C to stop.
node scripts\preview.mjs
pause
