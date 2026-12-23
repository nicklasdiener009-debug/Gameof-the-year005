# Sets up the night worker on a Windows computer with an Nvidia card (8 GB or more) and 64 GB memory. Run it once, by a person:
#
#     powershell -ExecutionPolicy Bypass -File setup.ps1 [-Folder C:\FactoryFighter]
#
# It says what it installs, asks before it begins, and ends by asking to sign in at GitHub.
# Running it again only does what is missing, and brings llama.cpp up to date.
param([string]$Folder = "C:\FactoryFighter")
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
$Repository = "https://github.com/nicklasdiener009-debug/bbachjumper.git"
$OpenCode = "1.19.6"
$OpenCodeSha256 = "193569560a6e3fbb2977737ac3a7b7a05b7f262dec9bef29974967ffdacb1d7a"
$Ai = "$Folder\ai"

function Say($text) { Write-Host ""; Write-Host $text -ForegroundColor Cyan }
function Update-Path {
    $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User") + ";$env:USERPROFILE\.cargo\bin"
}
function Invoke-Checked([string]$program, [string[]]$words) {
    & $program @words
    if ($LASTEXITCODE) { throw "$program ended with $LASTEXITCODE" }
}
function Find-Python {
    foreach ($place in "$env:LocalAppData\Programs\Python\Python313\python.exe", "$env:ProgramFiles\Python313\python.exe") {
        if (Test-Path $place) { return $place }
    }
}
function Test-Compiler {
    $where = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
    (Test-Path $where) -and [bool](& $where -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath)
}

Say "This sets up a free AI on this computer that writes tests for Factory fighter overnight."
Write-Host "  Installs, where missing: Git, Python 3.13, Rust, the Microsoft C++ build tools, GitHub's command line tool."
Write-Host "  Installing them means accepting the makers' terms of use."
Write-Host "  Downloads into ${Ai}: llama.cpp, OpenCode $OpenCode and, at the first night, the model Qwen4-35B (about 34 GB)."
Write-Host "  About 60 GB should be free. To get rid of it: delete $Ai and uninstall the programs."
if ((Read-Host "Go on? (y/n)") -ne "y") { exit 1 }
if (-not (Get-Command winget -ErrorAction SilentlyContinue)) { throw "winget is missing: install 'App Installer' from the Microsoft Store, then start this again" }

Update-Path
$programs = @(
    @{ Id = "Git.Git"; There = [bool](Get-Command git -ErrorAction SilentlyContinue) },
    @{ Id = "Python.Python.3.13"; There = [bool](Find-Python) },
    @{ Id = "Rustlang.Rustup"; There = [bool](Get-Command rustup -ErrorAction SilentlyContinue) },
    @{ Id = "GitHub.cli"; There = [bool](Get-Command gh -ErrorAction SilentlyContinue) }
)
foreach ($program in $programs) {
    if ($program.There) { Write-Host "$($program.Id): there already"; continue }
    Say "Installing $($program.Id)"
    winget install --exact --id $program.Id --source winget --accept-source-agreements --accept-package-agreements
}
if (-not (Test-Compiler)) {
    Say "Installing the C++ build tools, this takes a while"
    winget install --exact --id Microsoft.VisualStudio.2022.BuildTools --source winget --accept-source-agreements --accept-package-agreements --override "--passive --wait --norestart --add Microsoft.VisualStudio.Workload.VCTools --includeRecommended"
}
Update-Path
if (-not (Test-Compiler)) { throw "The C++ build tools are not there. Restart the computer and start this again." }

Say "Getting the game"
New-Item -ItemType Directory -Force "$Ai\bin\llama", "$Ai\bin\opencode" | Out-Null
if (-not (Test-Path "$Ai\tool\.git")) {
    Invoke-Checked git @("clone", "--quiet", "-c", "core.autocrlf=false", "-c", "core.longpaths=true", $Repository, "$Ai\tool")
}
Invoke-Checked git @("-C", "$Ai\tool", "fetch", "--quiet", "origin", "main")
Invoke-Checked git @("-C", "$Ai\tool", "checkout", "--quiet", "--force", "--detach", "FETCH_HEAD")
if (-not (Test-Path "$Ai\python\Scripts\python.exe")) { Invoke-Checked (Find-Python) @("-m", "venv", "$Ai\python") }

Say "Getting llama.cpp, which runs the model"
$release = Invoke-RestMethod "https://api.github.com/repos/ggml-org/llama.cpp/releases/latest"
$wanted = $release.assets | Where-Object { $_.name -match "-win-cuda-12[\d.]*-x64\.zip$" }
if ($wanted.Count -lt 2) { throw "llama.cpp $($release.tag_name) has no build for CUDA 12: see https://github.com/ggml-org/llama.cpp/releases" }
foreach ($asset in $wanted) {
    Invoke-WebRequest -UseBasicParsing $asset.browser_download_url -OutFile "$Ai\$($asset.name)"
    if ($asset.digest -and "sha256:$((Get-FileHash "$Ai\$($asset.name)").Hash)" -ne $asset.digest) { throw "$($asset.name) arrived damaged" }
    Expand-Archive "$Ai\$($asset.name)" "$Ai\bin\llama" -Force
    Remove-Item "$Ai\$($asset.name)"
}

Say "Getting OpenCode $OpenCode, which lets the model read and edit files"
$package = "$Ai\opencode.tgz"
Invoke-WebRequest -UseBasicParsing "https://registry.npmjs.org/opencode-windows-x64/-/opencode-windows-x64-$OpenCode.tgz" -OutFile $package
if ((Get-FileHash $package).Hash -ne $OpenCodeSha256) { throw "OpenCode arrived damaged or is not the file we tried" }
Invoke-Checked tar @("-xzf", $package, "-C", "$Ai\bin\opencode", "--strip-components=2", "package/bin")
Remove-Item $package
Copy-Item "$Ai\tool\tools\local-ai\night.cmd" "$Folder\night.cmd" -Force

cmd /c "gh auth status >nul 2>&1"
if ($LASTEXITCODE) {
    Say "Sign in at GitHub: a browser opens; type there the code shown here."
    Invoke-Checked gh @("auth", "login", "--web", "--git-protocol", "https", "--hostname", "github.com")
}
Invoke-Checked gh @("auth", "setup-git")

powercfg /change standby-timeout-ac 0
powercfg /change hibernate-timeout-ac 0
Say "Ready. Double-click $Folder\night.cmd in the evening; it works until 07:00."
