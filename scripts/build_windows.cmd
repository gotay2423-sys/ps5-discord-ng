@echo off
setlocal
set PATH=C:\Program Files\LLVM\bin;C:\Users\gotay\ps5-payload-sdk\win;%PATH%
set CC=C:\Users\gotay\ps5-payload-sdk\win\prospero-clang.cmd
set CXX=C:\Users\gotay\ps5-payload-sdk\win\prospero-clang++.cmd
if "%DAVE_PREFIX%"=="" set DAVE_PREFIX=%USERPROFILE%\dave-ps5-test\prefix

for /f %%i in ('git rev-parse --short HEAD') do set SHA=%%i

python scripts\build_caves.py "%CC%" ld.lld llvm-objcopy llvm-nm
if errorlevel 1 (echo CAVES BUILD FAILED & exit /b 1)

set "DEF=-DDNG_GIT_SHA=\"%SHA%\""
set "WRAP=-Wl,--wrap=mdbg_copyout -Wl,--wrap=kernel_proc_copyin -Wl,--wrap=kernel_get_vmem_protection -Wl,--wrap=kernel_set_vmem_protection -Wl,--wrap=kernel_mprotect -Wl,--wrap=kernel_dynlib_handle -Wl,--wrap=kernel_dynlib_resolve -Wl,--wrap=kernel_dynlib_mapbase_addr -Wl,--wrap=kernel_get_fw_version -Wl,--wrap=kernel_get_ucred_authid -Wl,--wrap=kernel_set_ucred_authid -Wl,--wrap=kernel_get_ucred_caps -Wl,--wrap=kernel_set_ucred_caps"

if not exist out\obj mkdir out\obj
del out\ps5-discord-ng.elf 2>nul

set "CFLAGS=-Wall -Wextra -O2 %DEF% -I src -I stream"
set "CXXFLAGS=-Wall -Wextra -O2 -std=c++17 %DEF% -I src -I stream"
set "LINK_LIBS="
set "OBJS="

if exist "%DAVE_PREFIX%\lib\libdave.a" (
    echo [build] Full Go Live stream engine enabled ^(DAVE_PREFIX=%DAVE_PREFIX%^)
    set "CFLAGS=%CFLAGS% -I%DAVE_PREFIX%\include"
    set "CXXFLAGS=%CXXFLAGS% -I%DAVE_PREFIX%\include"
    set "LINK_LIBS=%DAVE_PREFIX%\lib\libdave.a %DAVE_PREFIX%\lib\libmlspp.a %DAVE_PREFIX%\lib\libhpke.a %DAVE_PREFIX%\lib\libbytes.a %DAVE_PREFIX%\lib\libtls_syntax.a %DAVE_PREFIX%\lib\libopus.a %DAVE_PREFIX%\lib\libssl.a %DAVE_PREFIX%\lib\libcrypto.a"
) else (
    echo [build] WARNING: libdave.a not found in %DAVE_PREFIX%\lib - building with -DDNG_NO_STREAM
    set "CFLAGS=%CFLAGS% -DDNG_NO_STREAM"
    set "CXXFLAGS=%CXXFLAGS% -DDNG_NO_STREAM"
)

for %%f in (main libressl_dyn vault remote_auth qr_svg setup_http presence hbc_patch hermes_ui syslog_pump kmem_lock) do (
    call "%CC%" %CFLAGS% -c src\%%f.c -o out\obj\%%f.o
    if errorlevel 1 (echo BUILD FAILED on src\%%f.c & exit /b 1)
    call set "OBJS=%%OBJS%% out\obj\%%f.o"
)

call "%CC%" %CFLAGS% -c stream\stream_log.c -o out\obj\stream_log.o
if errorlevel 1 (echo BUILD FAILED on stream\stream_log.c & exit /b 1)
set "OBJS=%OBJS% out\obj\stream_log.o"

if exist "%DAVE_PREFIX%\lib\libdave.a" (
    for %%f in (stream_avcap stream_ws stream_dave stream_rtp stream_http) do (
        call "%CC%" %CFLAGS% -c stream\%%f.c -o out\obj\%%f.o
        if errorlevel 1 (echo BUILD FAILED on stream\%%f.c & exit /b 1)
        call set "OBJS=%%OBJS%% out\obj\%%f.o"
    )
    call "%CXX%" %CXXFLAGS% -c stream\stream_gw.cpp -o out\obj\stream_gw.o
    if errorlevel 1 (echo BUILD FAILED on stream\stream_gw.cpp & exit /b 1)
    call set "OBJS=%%OBJS%% out\obj\stream_gw.o"
)

call "%CXX%" %OBJS% %WRAP% %LINK_LIBS% -lpthread -lkernel_sys -o out\ps5-discord-ng.elf
if errorlevel 1 (echo LINK FAILED & exit /b 1)
for %%F in (out\ps5-discord-ng.elf) do echo BUILD OK %%~zF bytes
