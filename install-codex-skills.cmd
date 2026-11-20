@echo off
setlocal EnableExtensions
set "target=%USERPROFILE%\.codex\skills"
if defined CODEX_HOME set "target=%CODEX_HOME%\skills"
if not "%~1"=="" set "target=%~f1"

for %%S in (web-build web-design web-decorate web-motion web-seo web-traffic blender-model adobe-graphic-design ffmpeg-video) do (
    if not exist "%~dp0%%S\SKILL.md" goto :failed
    robocopy "%~dp0%%S" "%target%\%%S" /E /R:1 /W:1 /NFL /NDL /NJH /NJS /NP
    if errorlevel 8 goto :failed
    if not exist "%target%\%%S\SKILL.md" goto :failed
    echo Installed %%S
)
echo All skills are installed in "%target%".
if "%~1"=="" pause
exit /b 0

:failed
echo Installation stopped. See the error above and run this file again.
if "%~1"=="" pause
exit /b 1
