@echo off
set "GODOT="
for /d %%D in ("%LOCALAPPDATA%\Microsoft\WinGet\Packages\GodotEngine.GodotEngine_*") do for %%F in ("%%D\Godot_v*_win64.exe") do set "GODOT=%%F"
if not defined GODOT (echo No encuentro Godot. Instalalo con: winget install GodotEngine.GodotEngine & pause & exit /b 1)
if not exist "%~dp0prototipos\arte\.godot" "%GODOT%" --headless --path "%~dp0prototipos\arte" --import
start "" "%GODOT%" --path "%~dp0prototipos\arte"
