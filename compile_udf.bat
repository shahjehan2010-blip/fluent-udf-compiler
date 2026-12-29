@echo off
setlocal EnableDelayedExpansion
title ANSYS Fluent Built-in UDF Compiler (No Visual Studio Needed)

REM ---------------------------------------------------------------------
REM Default ANSYS Fluent 2022 R2 path (edit if you install another version)
REM ---------------------------------------------------------------------
set "FLUENT_EXE=I:\Program Files\ANSYS Inc\v222\fluent\ntbin\win64\fluent.exe"
set "DEFAULT_ARCH=2ddp"
set "DEFAULT_LIB=libudf"

if not exist "%FLUENT_EXE%" (
    echo [ERROR] Fluent not found at: "%FLUENT_EXE%"
    echo Edit FLUENT_EXE at the top of this .bat file.
    pause
    exit /b 1
)

REM Parse optional CLI / drag-and-drop arguments
set "UDF_FILE=%~1"
set "ARCH=%~2"
set "LIBNAME=%~3"

if "%UDF_FILE%"=="" (
    echo ==============================================================
    echo   ANSYS Fluent 2022 R2 Built-in UDF Compiler ^(clang-cl^)
    echo ==============================================================
    echo Tip: You can also drag and drop a .c file onto this .bat file.
    echo.
    set /p "UDF_FILE=Enter path to UDF .c file: "
)

REM Strip surrounding quotes
set "UDF_FILE=%UDF_FILE:"=%"
if not exist "%UDF_FILE%" (
    echo [ERROR] UDF file not found: "%UDF_FILE%"
    pause
    exit /b 1
)

for %%F in ("%UDF_FILE%") do (
    set "WORK_DIR=%%~dpF"
    set "UDF_NAME=%%~nxF"
)
if "%WORK_DIR:~-1%"=="\" set "WORK_DIR=%WORK_DIR:~0,-1%"

if "%ARCH%"=="" (
    set /p "ARCH=Solver version [2ddp / 3ddp / 2d / 3d] (default %DEFAULT_ARCH%): "
)
if "%ARCH%"=="" set "ARCH=%DEFAULT_ARCH%"

if "%LIBNAME%"=="" set "LIBNAME=%DEFAULT_LIB%"

echo.
echo [INFO] Working folder : %WORK_DIR%
echo [INFO] UDF source     : %UDF_NAME%
echo [INFO] Solver version : %ARCH%
echo [INFO] Library name   : %LIBNAME%
echo.

pushd "%WORK_DIR%"

set "TMP_JOU=_compile_udf_tmp.jou"
set "TMP_LOG=_compile_udf_tmp.log"

> "%TMP_JOU%" (
    echo /define/user-defined/use-built-in-compiler? yes
    echo /define/user-defined/compiled-functions compile %LIBNAME% yes %UDF_NAME% "" ""
    echo /exit yes
)

echo [INFO] Running Fluent built-in compiler (this takes ~20-40 seconds)...
"%FLUENT_EXE%" %ARCH% -g -t1 -i "%TMP_JOU%" -hidden > "%TMP_LOG%" 2>&1

set "HOST_DLL=%LIBNAME%\win64\%ARCH%_host\libudf.dll"
set "NODE_DLL=%LIBNAME%\win64\%ARCH%_node\libudf.dll"

echo.
if exist "%HOST_DLL%" if exist "%NODE_DLL%" (
    echo [SUCCESS] Compiled successfully with Fluent built-in clang-cl!
    echo   Host DLL: %WORK_DIR%\%HOST_DLL%
    echo   Node DLL: %WORK_DIR%\%NODE_DLL%
    del /q "%TMP_JOU%" 2>nul
    popd
    if "%~1"=="" pause
    exit /b 0
)

echo [FAILED] One or more DLLs were not created.
echo Check log: %WORK_DIR%\%TMP_LOG%
echo.
powershell -NoProfile -Command "Get-Content '%TMP_LOG%' | Select-String -Pattern 'error:|fatal error:|Error:' | Select-Object -First 20"
popd
pause
exit /b 1
