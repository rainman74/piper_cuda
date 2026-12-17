@echo off
setlocal
cd /d "%~dp0"
set "TEXTJSON=%~dp0_test_text.json"
set "OUT=%~dp0_test_wavs"
set "MULTI=%OUT%\_multispeaker.txt"
if not exist "%TEXTJSON%" (
  echo _test_text.json is missing.
  exit /b 1
)
if not exist "%OUT%" mkdir "%OUT%"
if not exist "%~dp0venv\Scripts\python.exe" (
  echo venv\Scripts\python.exe is missing.
  exit /b 1
)
echo Generating WAVs from _test_text.json in "%OUT%" ...
"%~dp0venv\Scripts\python.exe" "%~dp0_test_speakers.py" --cuda
if errorlevel 1 echo ERROR: multi-speaker voices
if not exist "%MULTI%" (
  echo ERROR: _multispeaker.txt is missing.
  exit /b 1
)
for %%M in ("%~dp0voices\*.onnx") do (
  findstr /i /x /c:"%%~nM" "%MULTI%" >nul || call :speak "%%~fM" "%%~nM"
)
echo Done.
exit /b 0

:speak
set "MODEL=%~1"
set "NAME=%~2"
for /f "tokens=1 delims=-" %%L in ("%NAME%") do set "LANG=%%L"
if /i "%LANG%"=="de_de" set "LANG=de_DE"
if /i "%LANG%"=="en_gb" set "LANG=en_GB"
set "TXT=%OUT%\_text_%LANG%.txt"
if not exist "%TXT%" (
  echo ERROR: no text for %LANG%: %NAME%
  exit /b 0
)
set "NAME=%NAME:de_DE-=%"
set "NAME=%NAME:de_de-=%"
set "NAME=%NAME:en_GB-=%"
set "NAME=%NAME:en_gb-=%"
set "SPK="
if /i "%NAME%"=="thorsten_emotional-medium" set "SPK=-s 4"
"%~dp0piper.exe" --cuda -q -m "%MODEL%" %SPK% -f "%OUT%\%LANG%-%NAME%.wav" < "%TXT%"
if errorlevel 1 (
  echo ERROR: %LANG%-%NAME%
) else (
  echo OK: %LANG%-%NAME%.wav
)
exit /b 0
