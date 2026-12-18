# Instalador de Chorus para Windows (PowerShell).
#   powershell -ExecutionPolicy Bypass -c "irm https://raw.githubusercontent.com/aurora33labs/chorus-ai-ears/main/scripts/install.ps1 | iex"
# Opciones (variables de entorno): CHORUS_DIR, CHORUS_REPO, CHORUS_MODEL (rapido | preciso | ligero), CHORUS_NO_START=1
# Los nombres anteriores VOXLOCAL_* también funcionan.
$ErrorActionPreference = "Stop"

function Opt($name) { $v = [Environment]::GetEnvironmentVariable("CHORUS_$name"); if (-not $v) { $v = [Environment]::GetEnvironmentVariable("VOXLOCAL_$name") }; $v }

$Repo  = if (Opt "REPO") { Opt "REPO" } else { "https://github.com/aurora33labs/chorus-ai-ears.git" }
$Dir   = if (Opt "DIR")  { Opt "DIR" }  else { Join-Path $HOME "Chorus" }
$ModelArgs = @()
if (Opt "MODEL") { $ModelArgs = @("--model", (Opt "MODEL")) }

function Say($msg) { Write-Host "`n-> $msg" -ForegroundColor Cyan }

# Si se ejecuta desde dentro del repo, instala ahí mismo
if ($PSScriptRoot -and (Test-Path (Join-Path $PSScriptRoot "..\pyproject.toml"))) {
  $Dir = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
}

if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
  Say "Instalando uv (gestor de Python)..."
  powershell -ExecutionPolicy Bypass -c "irm https://astral.sh/uv/install.ps1 | iex"
  $env:Path = "$HOME\.local\bin;$env:Path"
}

if (-not (Test-Path (Join-Path $Dir "pyproject.toml"))) {
  Say "Descargando Chorus en $Dir..."
  if (Get-Command git -ErrorAction SilentlyContinue) {
    git clone --depth 1 $Repo $Dir
  } else {
    $zip = Join-Path $env:TEMP "chorus.zip"
    Invoke-WebRequest "$($Repo -replace '\.git$','')/archive/refs/heads/main.zip" -OutFile $zip
    $tmp = Join-Path $env:TEMP "chorus-src"
    if (Test-Path $tmp) { Remove-Item $tmp -Recurse -Force }
    Expand-Archive $zip $tmp
    Move-Item (Get-ChildItem $tmp | Select-Object -First 1).FullName $Dir
  }
}
Set-Location $Dir

Say "Instalando dependencias (Python 3.12 incluido)..."
$Extras = @()
$HasGpu = $false
try {
  # PowerShell 5.1 con ErrorAction=Stop convierte el stderr de un programa en error: se aísla
  $prev = $ErrorActionPreference; $ErrorActionPreference = "Continue"
  if (Get-Command nvidia-smi -ErrorAction SilentlyContinue) {
    $null = nvidia-smi -L 2>$null
    $HasGpu = ($LASTEXITCODE -eq 0)
  }
} catch { $HasGpu = $false } finally { $ErrorActionPreference = $prev }
if ($HasGpu) {
  Say "GPU NVIDIA detectada: se instalan sus librerias CUDA (~550 MB, unas 10 veces mas rapido)..."
  $Extras = @("--extra", "gpu")
}
uv sync --no-dev @Extras

Say "Descargando el modelo de Whisper (solo la primera vez)..."
uv run chorus @ModelArgs setup

Say "Verificando..."
uv run chorus @ModelArgs doctor

Say "Creando acceso directo en el Escritorio..."
uv run chorus @ModelArgs install-launcher

if (-not (Opt "NO_START")) {
  Say "Abriendo Chorus en el navegador (Ctrl+C para cerrar)..."
  uv run chorus @ModelArgs serve --open
}
