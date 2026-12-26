# Called by on_at_start.cmd. As the local service, which may do little on this computer.
$here = $PSScriptRoot
$who = "NT AUTHORITY\LOCAL SERVICE"
icacls $here /grant "*S-1-5-19:(OI)(CI)M" /T /Q | Out-Null
$start = New-ScheduledTaskTrigger -AtStartup
$run = New-ScheduledTaskAction -Execute "$here\ff-server.exe" -Argument "keep ." -WorkingDirectory $here
$as = New-ScheduledTaskPrincipal -UserId $who -LogonType ServiceAccount
# No time limit, also on battery, and again after a minute if it ever ends by a mistake.
$how = New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([TimeSpan]::Zero) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1)
Register-ScheduledTask -Force -TaskName "Factory fighter server" -Trigger $start -Action $run -Principal $as -Settings $how | Out-Null
Start-ScheduledTask -TaskName "Factory fighter server"
Write-Host "It runs, and will start with this computer. The line for friends is in invitation.txt."
