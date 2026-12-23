@echo off
set GHIDRA_DIR=C:\FFNOVA\ghidra_12.2_PUBLIC
set PROJECT_DIR=C:\FFNOVA\Ghidra_Projects\FFNOVA_1.62.2
set BINARY=C:\FFNOVA\libil2cpp.so

"%GHIDRA_DIR%\support\analyzeHeadless.bat" "%PROJECT_DIR%" FFNOVA_1.62.2 -import "%BINARY%" -processor "AARCH64:LE:64:v8A" > "%PROJECT_DIR%\import.log" 2> "%PROJECT_DIR%\import_err.log"
echo Import completed with exit code %ERRORLEVEL%