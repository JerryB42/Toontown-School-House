# paints, models, converts. Everything stays inside this folder.
param([switch]$NoPaint)
$g = Split-Path $PSScriptRoot -Parent
Set-Location $g
if (-not $NoPaint) { & C:\Python314\python.exe scripts\paint.py | Out-Null }
& 'C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe' --background --factory-startup --python-exit-code 1 --python scripts\model.py | Select-String 'GAG|Error|error|line|assert' | % Line
Remove-Item gags.blend1 -ErrorAction SilentlyContinue
foreach ($e in Get-ChildItem *.egg) {
    & C:\OtherProjects\ToonTownTesting\venv\Scripts\egg2bam.exe -ps rel -pd . -o ($e.BaseName + '.bam') $e.Name
    if ($LASTEXITCODE) { "egg2bam failed: $($e.Name)" }
}
