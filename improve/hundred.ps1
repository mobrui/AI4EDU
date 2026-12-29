param([ValidateSet('junyi','assist09')][Parameter(Mandatory=$true)][string]$Dataset)
$ErrorActionPreference='Stop'
Set-Location (Split-Path $PSScriptRoot)
$env:PYTHONHASHSEED='2026'
$env:PYTHONUTF8='1'
foreach ($step in '05','06') {
 if(Test-Path "improve/long_runs/$step/$Dataset/done.json"){continue}
 if(Test-Path "improve/long_runs/$step/$Dataset"){throw 'Unfinished run already present'}
 & .venv-know/Scripts/python.exe -B -u improve/long_engine/KnowLP/DLELP.py $Dataset --tag $step --rounds 100
 if($LASTEXITCODE -ne 0){throw "Failed at $step"}
}
