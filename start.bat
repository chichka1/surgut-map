@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "PATH=%SystemRoot%\System32;%SystemRoot%;%SystemRoot%\System32\Wbem"
set "digest=d38c7f741c1196ee0f3007228787c6694c5e364ab5c101437b784dfc1226f50f"
if not exist "scripts\launch.py" goto incomplete
if exist ".local\runtime\%digest%.ready" goto launch
if exist ".local\runtime" (
    echo Different runtime found. Extract this ZIP to a new empty folder.
    goto failed
)
if not exist "offline\runtime.001" goto incomplete
echo Preparing offline files. No downloads required ...
if not exist ".local" mkdir ".local"
set "stage=.local\unpack-%RANDOM%-%RANDOM%"
mkdir "%stage%" || goto failed
copy /b offline\runtime.001+offline\runtime.002+offline\runtime.003+offline\runtime.004+offline\runtime.005+offline\runtime.006+offline\runtime.007+offline\runtime.008+offline\runtime.009+offline\runtime.010+offline\runtime.011+offline\runtime.012+offline\runtime.013+offline\runtime.014+offline\runtime.015+offline\runtime.016 "%stage%\runtime.tar.xz" >nul || goto incomplete
certutil.exe -hashfile "%stage%\runtime.tar.xz" SHA256 | findstr.exe /i /c:"%digest%" >nul || goto incomplete
mkdir "%stage%\runtime" || goto failed
tar.exe -xf "%stage%\runtime.tar.xz" -C "%stage%\runtime" || goto incomplete
del "%stage%\runtime.tar.xz"
rem Keep the final backslash so Windows resolves the project root correctly.
(
    echo python312.zip
    echo .
    echo packages
    echo ..\..\..\
    echo ..\..\..\scripts
) >"%stage%\runtime\python\python312._pth" || goto failed
echo OK>"%stage%\runtime\%digest%.ready"
move "%stage%\runtime" ".local\runtime" >nul || goto failed
rmdir "%stage%"
:launch
".local\runtime\python\python.exe" -B scripts\launch.py
if not errorlevel 1 exit /b 0
goto failed
:incomplete
echo Missing or damaged files. Extract the complete GitHub ZIP and check tar.exe and certutil.exe.
:failed
echo See the error above and README.md.
pause
exit /b 1
