# Called by on_at_start.cmd. As the local service, which may do little on this computer.
$ErrorActionPreference = "Stop"
$here = $PSScriptRoot
$name = "Factory fighter server"
trap { Write-Host "It did not work: $_"; exit 1 }
function Run-It { $exe, $rest = $args; & $exe $rest | Out-Null; if ($LASTEXITCODE) { throw "$exe $rest" } }

if (Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue) { Stop-ScheduledTask -TaskName $name }
# The server writes the world and its notes here, but never what an administrator starts or it runs itself.
Run-It icacls $here /grant "*S-1-5-19:(OI)(CI)M" /T /Q
foreach ($own in Get-ChildItem $here -File | Where-Object Extension -In ".exe", ".cmd", ".ps1") {
    Run-It icacls $own.FullName /inheritance:d /Q
    Run-It icacls $own.FullName /remove:g "*S-1-5-19" "*S-1-5-11" /Q
    Run-It icacls $own.FullName /grant "*S-1-5-19:RX" /Q
}

# Only for this program, and only in networks that are marked as private. A no to Windows' own question would win.
$exe = "$here\ff-server.exe"
Get-NetFirewallApplicationFilter -Program $exe -ErrorAction SilentlyContinue | Get-NetFirewallRule | Remove-NetFirewallRule
New-NetFirewallRule -DisplayName $name -Direction Inbound -Action Allow -Protocol UDP -Program $exe -Profile Private | Out-Null
if (Get-NetConnectionProfile | Where-Object NetworkCategory -EQ "Public") {
    Write-Host "This computer's network is marked as public, so nobody gets in yet. If it is your own,"
    Write-Host "mark it as private: Settings, Network & internet, the network's properties."
}

# No time limit, also on battery. If it ever ends by a mistake it is started again within five minutes.
$start = New-ScheduledTaskTrigger -AtStartup
$again = New-ScheduledTaskTrigger -Once -At (Get-Date) -RepetitionInterval (New-TimeSpan -Minutes 5)
$run = New-ScheduledTaskAction -Execute $exe -Argument "keep . --stay" -WorkingDirectory $here
$as = New-ScheduledTaskPrincipal -UserId "NT AUTHORITY\LOCAL SERVICE" -LogonType ServiceAccount
$how = New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([TimeSpan]::Zero) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew
Remove-Item "$here\invitation.txt", "$here\problem.txt" -Force -ErrorAction SilentlyContinue
Register-ScheduledTask -Force -TaskName $name -Trigger $start, $again -Action $run -Principal $as -Settings $how | Out-Null
Start-ScheduledTask -TaskName $name

for ($n = 0; $n -lt 60; $n++) {
    Start-Sleep 1
    if (Test-Path "$here\problem.txt") {
        Write-Host "It will start with this computer, but nobody can play yet:"
        Get-Content "$here\problem.txt" | Write-Host
        exit 1
    }
    if (Test-Path "$here\invitation.txt") {
        Write-Host "It runs, and will start with this computer. The line for friends is in invitation.txt."
        exit 0
    }
}
throw "the world is not open after a minute"
