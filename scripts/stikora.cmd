@echo off
rem Windows wrapper: scripts\stikora.cmd <command>
where py >nul 2>nul && (py -3 "%~dp0stikora.py" %*) || (python "%~dp0stikora.py" %*)
