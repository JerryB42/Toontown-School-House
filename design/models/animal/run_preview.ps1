$d = Split-Path -Parent $MyInvocation.MyCommand.Path
& C:\OtherProjects\ToonTownTesting\venv\Scripts\python.exe $d\preview.py 2>&1 | Select-String 'Traceback|Error:' -Context 0,8
& C:\Python314\python.exe $d\preview_compose.py
