@echo off
REM TimeCapsule - offline build entry (Windows)
REM Usage: build.cmd         build
REM        build.cmd clean   clean then build
REM
REM Note: DevEco Studio's ohpm / hvigor / java are not on PATH. restool also
REM loads libimage_transcoder_shared.dll, which imports libcjson / libhilog /
REM libskia_canvaskit from other SDK folders, so those folders must be on PATH or
REM resource compilation fails with "An Application Control policy has blocked
REM this file".
REM
REM tools\hvigor-nocompress-patch.js additionally blanks the image-compression
REM extension path handed to restool. Required only on machines where
REM Windows Smart App Control blocks the unsigned SDK DLLs
REM (CodeIntegrity event 3077, error 11201001 / 4551); harmless elsewhere.
REM Delete that file if you prefer an unpatched build.

setlocal
set "DEVECO=D:\DevEco Studio"
set "DEVECO_SDK_HOME=%DEVECO%\sdk"
set "PATH=%DEVECO%\tools\node;%DEVECO%\jbr\bin;%DEVECO_SDK_HOME%\default\hms\toolchains\lib;%DEVECO_SDK_HOME%\default\openharmony\previewer\common\bin;%DEVECO_SDK_HOME%\default\openharmony\toolchains;%PATH%"

if exist "%~dp0tools\hvigor-nocompress-patch.js" set "NODE_OPTIONS=--require %~dp0tools\hvigor-nocompress-patch.js"

if not exist "%DEVECO%\tools\hvigor\bin\hvigorw.bat" (
    echo [ERROR] hvigorw not found: %DEVECO%\tools\hvigor\bin\hvigorw.bat
    exit /b 1
)

if /i "%~1"=="clean" (
    echo "==> clean"
    call "%DEVECO%\tools\hvigor\bin\hvigorw.bat" clean --no-daemon
    if errorlevel 1 exit /b 1
)

echo "==> assembleHap"
REM remove stale artifacts first, so a failed build cannot be mistaken for success
if exist "%~dp0entry\build\default\outputs\default\*.hap" del /q "%~dp0entry\build\default\outputs\default\*.hap"
call "%DEVECO%\tools\hvigor\bin\hvigorw.bat" --mode module -p product=default assembleHap --no-daemon
set "HVG_EXIT=%ERRORLEVEL%"

REM hvigor prints an unsigned-hap warning to stderr, so the exit code is not a
REM reliable success signal here; check the artifact instead.
set "HAP="
for /f "delims=" %%f in ('dir /b /s /o-d "%~dp0entry\build\*.hap" 2^>nul') do if not defined HAP set "HAP=%%f"
if not defined HAP (
    echo [ERROR] build failed - no .hap artifact was produced ^(hvigor exit %HVG_EXIT%^)
    exit /b 1
)
echo "==> artifact: %HAP%"
endlocal
