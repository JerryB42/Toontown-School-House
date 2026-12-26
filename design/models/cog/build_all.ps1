$d = Split-Path -Parent $MyInvocation.MyCommand.Path
$bl = "C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe"
$py = "C:\OtherProjects\ToonTownTesting\venv\Scripts\python.exe"
& $bl --background --factory-startup --python "$d\build_model.py" 2>&1 | Select-String 'TRIS|Error'
& C:\Python314\python.exe "$d\paint.py"
cmd /c "$py $d\assemble.py 2>&1" | Select-String 'Error:'
& $bl --background --factory-startup --python "$d\build_model.py" 2>&1 | Select-String 'Error|Saved'
cmd /c "$py $d\preview.py 2>&1" | Select-String 'Error:|height|tris'

& C:\Python314\python.exe "$d\make_egg.py"
