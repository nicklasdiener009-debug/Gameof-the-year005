# Sets up a Windows computer that builds, films and measures the game by itself. Run it once, by a person at the computer:
#
#     powershell -ExecutionPolicy Bypass -File setup.ps1 [-Folder C:\FactoryFighter] [-Engine "D:\Epic\UE_5.9"] [-LimitGB 120]
#
# It says what it installs and changes, and asks before it begins. Running it again only does what is missing.
# The one thing it can't do is to sign in at Epic: Unreal itself is installed with Epic's own launcher.
param([string]$Folder = "C:\FactoryFighter", [string]$Engine = "", [int]$LimitGB = 120)
$ErrorActionPreference = "Stop"
$Unreal = "5.9"
$Repository = "https://github.com/nicklasdiener009-debug/bbachjumper.git"
$Programs = @(
    @{ Id = "Git.Git"; Has = { Get-Command git -ErrorAction SilentlyContinue } },
    @{ Id = "Python.Python.3.13"; Has = { Find-Python } },
    @{ Id = "Rustlang.Rustup"; Has = { Get-Command rustup -ErrorAction SilentlyContinue } },
    @{ Id = "EpicGames.EpicGamesLauncher"; Has = { (Find-Engine) -or (Test-Path "${env:ProgramFiles(x86)}\Epic Games\Launcher") -or (Test-Path "$env:ProgramFiles\Epic Games\Launcher") } }
)
# What Unreal 5.9 asks for in Engine/Config/Windows/Windows_SDK.json; the compiler 14.44 is the one that comes with 17.14.
$Parts = "Microsoft.VisualStudio.Workload.NativeDesktop", "Microsoft.VisualStudio.Workload.NativeGame",
    "Microsoft.VisualStudio.Workload.ManagedDesktop", "Microsoft.VisualStudio.Component.VC.14.44.17.14.x86.x64",
    "Microsoft.VisualStudio.Component.Windows11SDK.26100", "Microsoft.Net.Component.4.8.TargetingPack"

function Say($text) { Write-Host ""; Write-Host $text -ForegroundColor Cyan }

function Update-Path {
    $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")
}

function Find-Python {
    foreach ($place in "$env:LocalAppData\Programs\Python\Python313\python.exe", "$env:ProgramFiles\Python313\python.exe") {
        if (Test-Path $place) { return $place }
    }
}

function Find-Engine {
    if ($Engine) { return $Engine }
    foreach ($disk in [IO.DriveInfo]::GetDrives() | Where-Object { $_.DriveType -eq "Fixed" }) {
        foreach ($place in "Program Files\Epic Games", "Epic Games", "Epic", "Games", "") {
            $there = [IO.Path]::Combine($disk.Name, $place, "UE_$Unreal")
            if (Test-Path "$there\Engine\Binaries\Win64\UnrealEditor-Cmd.exe") { return $there }
        }
    }
}

function Test-VisualStudio {
    $where = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
    if (-not (Test-Path $where)) { return $false }
    [bool](& $where -version "[17.14,18.0)" -products * -requires $Parts -property installationPath)
}

function Install-VisualStudio {
    $add = ($Parts | ForEach-Object { "--add $_" }) -join " "
    $installer = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer"
    $old = if (Test-Path "$installer\vswhere.exe") { & "$installer\vswhere.exe" -version "[17.0,18.0)" -products * -property installationPath | Select-Object -First 1 }
    if ($old) {
        # There already, but without some parts, or too old.
        foreach ($what in "update --installPath `"$old`" --passive --norestart", "modify --installPath `"$old`" $add --passive --norestart") {
            $done = Start-Process "$installer\setup.exe" $what -Verb RunAs -Wait -PassThru
            if ($done.ExitCode -notin 0, 3010) { throw "Visual Studio: ended with $($done.ExitCode)" }
        }
    } else {
        winget install --exact --id Microsoft.VisualStudio.2022.Community --source winget --accept-source-agreements --accept-package-agreements --override "--passive --wait --norestart $add --includeRecommended"
    }
}

function Invoke-Checked([string]$program, [string[]]$words) {
    & $program @words
    if ($LASTEXITCODE) { throw "$program ended with $LASTEXITCODE" }
}

# The folder in full, so that everything below knows its drive. The free space is only said: not finding it stops nothing.
if (-not $Folder) { $Folder = "C:\FactoryFighter" }
$Folder = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Folder)
$free = $null
try { $free = [math]::Round([IO.DriveInfo]::new([IO.Path]::GetPathRoot($Folder)).AvailableFreeSpace / 1e9) }
catch { Write-Warning "Free space on the disk of '$Folder' unknown: $($_.Exception.Message)" }
Say "This sets up the computer to build Factory fighter by itself."
Write-Host "  Installs, where missing: Git, Python 3.13, Rust, Visual Studio 2022 Community, Epic's launcher."
Write-Host "  Installing them means accepting the makers' terms of use."
Write-Host "  Makes the folder $Folder, which never takes more than $LimitGB GB. $(if ($null -ne $free) { "$free GB are free now." })"
Write-Host "  Turns off sleep while plugged in. The screen may still turn off."
Write-Host "  Touches no other files. To get rid of it: delete the folder, and uninstall the programs."
$need = $LimitGB + 60
if ($null -ne $free -and $free -lt $need) { Write-Host "  $need GB should be free on that disk, and 80 more for Unreal and Visual Studio. Less may work with a smaller -LimitGB." -ForegroundColor Yellow }
if ((Read-Host "Go on? (y/n)") -ne "y") { exit 1 }
if (-not (Get-Command winget -ErrorAction SilentlyContinue)) { throw "winget is missing: install 'App Installer' from the Microsoft Store, then start this again" }

foreach ($program in $Programs) {
    if (& $program.Has) { Write-Host "$($program.Id): there already"; continue }
    Say "Installing $($program.Id)"
    winget install --exact --id $program.Id --source winget --accept-source-agreements --accept-package-agreements
    Update-Path
}
if (Test-VisualStudio) { Write-Host "Visual Studio: there already" } else { Say "Installing Visual Studio, this takes a while"; Install-VisualStudio }
if (-not (Test-VisualStudio)) { throw "Visual Studio 2022 17.14 with all parts is not there. Restart the computer and start this again." }

Say "Getting the game"
New-Item -ItemType Directory -Force $Folder | Out-Null
if (-not (Test-Path "$Folder\tool\.git")) {
    Invoke-Checked git @("clone", "--quiet", "-c", "core.autocrlf=false", "-c", "core.longpaths=true", $Repository, "$Folder\tool")
}
Invoke-Checked git @("-C", "$Folder\tool", "fetch", "--quiet", "origin", "main")
Invoke-Checked git @("-C", "$Folder\tool", "checkout", "--quiet", "--force", "--detach", "FETCH_HEAD")
if (-not (Test-Path "$Folder\python\Scripts\python.exe")) { Invoke-Checked (Find-Python) @("-m", "venv", "$Folder\python") }
Invoke-Checked "$Folder\python\Scripts\python.exe" @("-m", "pip", "install", "--quiet", "--disable-pip-version-check", "-r", "$Folder\tool\tools\unreal\requirements.txt")
Copy-Item "$Folder\tool\tools\unreal\windows\start.cmd" "$Folder\start.cmd" -Force
Copy-Item "$Folder\tool\tools\unreal\windows\play.cmd" "$Folder\play.cmd" -Force

powercfg /change standby-timeout-ac 0
powercfg /change hibernate-timeout-ac 0

$found = Find-Engine
if (-not $found) {
    $found = "$env:ProgramFiles\Epic Games\UE_$Unreal"
    Say "Now Unreal: Epic's launcher opens. Sign in, choose Unreal Engine, Library, and install version $Unreal in the folder it proposes."
    Write-Host "  Under Options everything for other systems can go: Android, iOS, Linux, TVs."
    Write-Host "  The first build begins by itself when Unreal is there. Another folder? Start this again with -Engine."
    Start-Process "com.epicgames.launcher://ue/library"
}
[IO.File]::WriteAllText("$Folder\engine.txt", "$found`r`n")
[IO.File]::WriteAllText("$Folder\limit.txt", "$LimitGB`r`n")

$startup = [Environment]::GetFolderPath("Startup")
if ((Read-Host "Start by itself whenever you sign in to Windows? (y/n)") -eq "y") {
    $link = (New-Object -ComObject WScript.Shell).CreateShortcut("$startup\Factory fighter.lnk")
    $link.TargetPath = "$Folder\start.cmd"
    $link.WorkingDirectory = $Folder
    $link.WindowStyle = 7
    $link.Save()
} elseif (Test-Path "$startup\Factory fighter.lnk") { Remove-Item "$startup\Factory fighter.lnk" }
Say "Ready. It starts now, in a window of its own; closing that window ends it."
Start-Process "$Folder\start.cmd" -WorkingDirectory $Folder
