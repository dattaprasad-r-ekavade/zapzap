$ErrorActionPreference = "Stop"

Write-Host "# === Windows Builder ==="

$AppName = "ZapZap"

# Generated Qt Python files now live in zapzap/ui/generated and are committed.
# Keep this list for future .ui sources, but do not point to removed legacy paths.
$UiFiles = @()

$AdditionalData = @(
    @("zapzap/po", "zapzap/po"),
    @("zapzap/assets", "zapzap/assets"),
    @("zapzap/features/browser/web/scripts", "zapzap/features/browser/web/scripts")
)

$IconSvg = "share/icons/com.rtosta.zapzap.svg"
$IconIco = "build/windows/zapzap.ico"

Write-Host "# === Instalando dependências ==="
python -m pip install --upgrade pip
python -m pip install pyinstaller
python -m pip install -r requirements.txt

if ($UiFiles.Count -gt 0) {
    Write-Host "# === Compilando arquivos .ui ==="

    foreach ($item in $UiFiles) {
        $source = $item[0]
        $target = $item[1]

        if (-not (Test-Path $source)) {
            Write-Host "[IGNORADO] $source"
            continue
        }

        Write-Host "$source -> $target"

        python -m PyQt6.uic.pyuic -x $source -o $target
    }
} else {
    Write-Host "# === Nenhum arquivo .ui para compilar ==="
}

Write-Host "# === Limpando builds anteriores ==="

if (Test-Path "dist") {
    Remove-Item "dist" -Recurse -Force
}

if (Test-Path "build") {
    Remove-Item "build" -Recurse -Force
}

Write-Host "# === Gerando ícone Windows ==="

New-Item -ItemType Directory -Force -Path (Split-Path $IconIco) | Out-Null
python .github/packaging/windows/make_icon.py $IconSvg $IconIco

if (-not (Test-Path $IconIco)) {
    throw "Ícone não gerado: $IconIco"
}

Write-Host "# === Executando PyInstaller ==="

# One-folder (onedir) mode is deliberate. In onefile mode the bootloader
# unpacks the whole QtWebEngine payload into a fresh %TEMP%\_MEIxxxxxx
# directory on every launch, and Windows Defender rescans it each time
# because the path keeps changing. That dominates cold start for an app this
# size. The installer built below turns the folder back into a single
# download, and build.ps1 also emits a portable .zip of the same folder.
$Args = @(
    "--name", $AppName,
    "--onedir",
    "--windowed",
    "--noconfirm",
    "--icon", $IconIco
)

foreach ($item in $AdditionalData) {
    $source = $item[0]
    $target = $item[1]

    if (-not (Test-Path $source)) {
        throw "Arquivo ou diretório de dados não encontrado: $source"
    }

    $Args += "--add-data"
    $Args += "$source;$target"
}

$Args += "zapzap/__main__.py"

python -m PyInstaller @Args

$AppDir = "dist/$AppName"
$ExePath = "$AppDir/$AppName.exe"

if (-not (Test-Path $ExePath)) {
    throw "Executável não encontrado: $ExePath"
}

Write-Host "# === Resolvendo versão ==="

$VersionLine = Get-Content "zapzap/__init__.py" | Where-Object {
    $_ -match "^__version__"
} | Select-Object -First 1

if ($VersionLine -match "=\s*['""]([^'""]+)['""]") {
    $Version = $Matches[1]
} else {
    $Version = "dev"
}

Write-Host "Versão: $Version"

Write-Host "# === Gerando pacote portátil ==="

$PortableName = "$AppName-$Version-windows-x86_64-portable.zip"
$PortablePath = Join-Path "dist" $PortableName

# Compress-Archive takes minutes on a tree this size, so use 7-Zip when it is
# available (it ships on GitHub's windows runners) and fall back otherwise.
$SevenZip = Get-Command "7z.exe" -ErrorAction SilentlyContinue

if ($null -ne $SevenZip) {
    & $SevenZip.Source a -tzip -mx=7 -bso0 "$PortablePath" "$AppDir" | Out-Null
    if ($LASTEXITCODE -ne 0) {
        throw "7-Zip falhou com código $LASTEXITCODE"
    }
} else {
    Compress-Archive -Path $AppDir -DestinationPath $PortablePath -CompressionLevel Optimal -Force
}

if (-not (Test-Path $PortablePath)) {
    throw "Pacote portátil não gerado: $PortablePath"
}

Write-Host "Pacote portátil gerado: $PortablePath"

Write-Host "# === Compilando instalador (Inno Setup) ==="

$Iscc = "C:\Program Files (x86)\Inno Setup 6\ISCC.exe"

if (-not (Test-Path $Iscc)) {
    $IsccCommand = Get-Command "iscc.exe" -ErrorAction SilentlyContinue
    if ($null -eq $IsccCommand) {
        throw "Inno Setup (ISCC.exe) não encontrado. Instale o Inno Setup 6."
    }
    $Iscc = $IsccCommand.Source
}

$InstallerBaseName = "$AppName-$Version-windows-x86_64"
$RepoRoot = (Get-Location).Path

& $Iscc `
    "/DMyAppVersion=$Version" `
    "/DMySourceDir=$RepoRoot\dist\$AppName" `
    "/DMyOutputDir=$RepoRoot\dist" `
    "/DMyOutputBaseFilename=$InstallerBaseName" `
    "/DMyIconFile=$RepoRoot\$($IconIco -replace '/', '\')" `
    "/DMyLicenseFile=$RepoRoot\LICENSE" `
    ".github\packaging\windows\installer.iss"

if ($LASTEXITCODE -ne 0) {
    throw "Inno Setup falhou com código $LASTEXITCODE"
}

$InstallerPath = "dist/$InstallerBaseName.exe"

if (-not (Test-Path $InstallerPath)) {
    throw "Instalador não encontrado: $InstallerPath"
}

Write-Host "Instalador gerado: $InstallerPath"
