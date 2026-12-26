param($maker, $names, $look)
# paint + model -> .blend -> .egg -> .bam -> contact sheet
$env:PYTHONDONTWRITEBYTECODE = 1
$s = Split-Path $MyInvocation.MyCommand.Path
$out = Split-Path $s
Push-Location $s
cmd /c "C:\Python314\python.exe $maker 2>&1"
$list = $names -split ','
cmd /c "`"C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe`" --background --factory-startup --python blender_build.py -- $($list -join ' ') 2>&1" | Select-String 'EXPORTED|Error|error|Traceback|line'
Push-Location $out
foreach ($n in $list) { cmd /c "C:\OtherProjects\ToonTownTesting\venv\Scripts\egg2bam.exe -ps rel -flatten 1 -o $n.bam $n.egg 2>&1" | Select-String 'rror|arning' }
Pop-Location
if ($look) { cmd /c "C:\OtherProjects\ToonTownTesting\venv\Scripts\python.exe look.py $look 2>&1" | Select-String 'Error|line|error' }
Pop-Location
