$s = Split-Path $MyInvocation.MyCommand.Path
$n = foreach($z in 's','m','l'){foreach($l in 1000,500,250){"tt_m_chr_avt_acc_sho_raccoonSlippers_${z}_$l"}}
& "$s\go.ps1" make_shoes.py ($n -join ',')
Push-Location $s
cmd /c "C:\OtherProjects\ToonTownTesting\venv\Scripts\python.exe make_legs.py 2>&1" | Select-String 'slippers|rror'
cmd /c "C:\OtherProjects\ToonTownTesting\venv\Scripts\python.exe look_shoes.py 2>&1" | Select-String 'line|Error'
Pop-Location
