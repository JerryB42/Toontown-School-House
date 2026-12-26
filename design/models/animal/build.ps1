$d = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $d
& C:\Python314\python.exe paint_textures.py
& 'C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe' --background --factory-startup --python build_owl.py | Select-String 'owl-|Error|Trace|line'
$b = 'C:\OtherProjects\ToonTownTesting\venv\Scripts\egg2bam.exe'
foreach ($n in 'owl-heads-1000','owl-heads-500','owl-heads-250','owl-lashes') { & $b -ps rel -o "_$n.bam" "$n.egg"; & C:\OtherProjects\ToonTownTesting\venv\Scripts\python.exe finish_bam.py "_$n.bam" "$n.bam"; Remove-Item "_$n.bam" }
