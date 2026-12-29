param([switch]$Stop,[switch]$NoBrowser)
$ErrorActionPreference='Stop'
[System.Environment]::CurrentDirectory=$PSScriptRoot
Set-Location $PSScriptRoot
$main=if ($env:ZHIJING_PY) {$env:ZHIJING_PY} elseif (Test-Path '..\.venv-web\Scripts\python.exe') {(Resolve-Path '..\.venv-web\Scripts\python.exe').Path} else {'python.exe'}
$url='http://127.0.0.1:8731'
function Test-Zhijing {
 try { return ((Invoke-RestMethod "$url/api/status" -TimeoutSec 2).app -eq 'zhijing') } catch {return $false}
}
if($Stop){
 if(Test-Path server.pid){
    $number=[int](Get-Content server.pid)
    $proc=Get-CimInstance Win32_Process -Filter "ProcessId=$number"
    if ($proc -and $proc.CommandLine.Contains((Join-Path $PSScriptRoot 'server.py'))) {
       Stop-Process -Id $number
    }
 }
 exit
}
if(!(Test-Zhijing)){
 $p=Start-Process -WindowStyle Hidden -FilePath $main -ArgumentList @('-B','-u',('"' + (Join-Path $PSScriptRoot 'server.py') + '"')) -WorkingDirectory $PSScriptRoot -PassThru -RedirectStandardError (Join-Path $PSScriptRoot 'server.err') -RedirectStandardOutput (Join-Path $PSScriptRoot 'server.log')
 $p.Id | Set-Content server.pid
 for($i=0;$i -lt 35;$i++){
    if($p.HasExited){Get-Content server.err;throw 'Startup failed'}
    if(Test-Zhijing){break}
    Start-Sleep -Milliseconds 450
 }
}
if(!(Test-Zhijing)){throw 'Check stage7/server.err'}
for($i=0;$i -lt 150;$i++){
 if((Invoke-RestMethod "$url/api/status" -TimeoutSec 5).ready){break}
 Start-Sleep -Milliseconds 500
}
if($i -ge 150){Get-Content server.err -Tail 15; throw 'Models not ready. Check stage7/server.err'}
Write-Host $url
if(!$NoBrowser){Start-Process $url}
