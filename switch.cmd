@echo off
rem 切换 GitHub 账号，例如：switch u3
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\switch-account.ps1" %*
