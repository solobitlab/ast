#
# install.ps1 - automated installer for aisessiontool on Windows (PowerShell)
# Installs from aisessiontool.zip (default) or in development mode (-Dev) with a venv,
# without Administrator privileges.
# Messages shown to the user are in Portuguese (interface text).
#
# Examples:
#   .\src\install.ps1
#   .\src\install.ps1 -Tool agy
#   .\src\install.ps1 -Tool gemini
#   .\src\install.ps1 -Tool claude
#   .\src\install.ps1 -Dev
#

param(
    [ValidateSet("agy", "gemini", "claude", "auto", "")]
    [string]$Tool = "",
    [switch]$Dev
)

$ErrorActionPreference = "Stop"

Write-Host "======================================================" -ForegroundColor Cyan
Write-Host "         Instalador do aisessiontool (Windows)        " -ForegroundColor Cyan
Write-Host "======================================================" -ForegroundColor Cyan
Write-Host ""

# 1. Find a real Python 3 executable (skipping the empty Microsoft Store stub)
$pyExe = $null
foreach ($candidate in @("python", "py", "python3")) {
    $cmdInfo = Get-Command $candidate -ErrorAction SilentlyContinue
    if ($cmdInfo -and $cmdInfo.Source -notlike "*\WindowsApps\*") {
        try {
            $verOut = & $cmdInfo.Source -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')" 2>$null
            if ($LASTEXITCODE -eq 0 -and $verOut) {
                $pyExe = $cmdInfo.Source
                Write-Host "✓ Python encontrado: v$verOut ($pyExe)" -ForegroundColor Green
                break
            }
        } catch {
            continue
        }
    }
}

if (-not $pyExe) {
    Write-Host "Erro: Python 3.9+ não foi encontrado no PATH do Windows." -ForegroundColor Red
    Write-Host "Por favor, instale o Python em https://www.python.org/ e marque 'Add python.exe to PATH'."
    exit 1
}

# 2. Install directories
$installDir = Join-Path $env:USERPROFILE ".aisessiontool"
$venvDir = Join-Path $installDir "venv"
$binDir = Join-Path $env:USERPROFILE ".local\bin"

if (-not (Test-Path $installDir)) { New-Item -ItemType Directory -Path $installDir -Force | Out-Null }
if (-not (Test-Path $binDir)) { New-Item -ItemType Directory -Path $binDir -Force | Out-Null }

$zipCandidate1 = Join-Path (Split-Path -Parent $PSScriptRoot) "aisessiontool.zip"
$zipCandidate2 = Join-Path $PSScriptRoot "aisessiontool.zip"
$zipSource = if (Test-Path $zipCandidate1) { $zipCandidate1 } elseif (Test-Path $zipCandidate2) { $zipCandidate2 } else { $null }

# 3. Install (self-contained .zip by default, or venv with -Dev)
if ($zipSource -and (-not $Dev)) {
    Write-Host "→ Instalando pacote portátil autossuficiente em $binDir..." -ForegroundColor Cyan
    $targetZip = Join-Path $binDir "ast.zip"
    Copy-Item -Path $zipSource -Destination $targetZip -Force

    $cmdWrapper = "@echo off`r`n`"$pyExe`" `"%~dp0ast.zip`" %*`r`n"
    $ps1Wrapper = "& `"$pyExe`" (Join-Path `$PSScriptRoot `"ast.zip`") @args`r`nexit `$LASTEXITCODE`r`n"
} else {
    if (-not (Test-Path $venvDir)) {
        Write-Host "→ Criando ambiente isolado em $venvDir..." -ForegroundColor Cyan
        & $pyExe -m venv $venvDir
    }
    $venvPip = Join-Path $venvDir "Scripts\pip.exe"
    $venvPython = Join-Path $venvDir "Scripts\python.exe"

    Write-Host "→ Instalando dependências e registrando aisessiontool..." -ForegroundColor Cyan
    & $venvPip install --upgrade pip --quiet
    & $venvPip install -e $PSScriptRoot --quiet

    $cmdWrapper = "@echo off`r`n`"$venvPython`" -m aisessiontool %*`r`n"
    $ps1Wrapper = "& `"$venvPython`" -m aisessiontool @args`r`nexit `$LASTEXITCODE`r`n"
}

# 4. Create .cmd (CMD) and .ps1 (PowerShell) wrappers for aisessiontool and ast
$astCmd = Join-Path $binDir "ast.cmd"
$aisessiontoolCmd = Join-Path $binDir "aisessiontool.cmd"
$astPs1 = Join-Path $binDir "ast.ps1"
$aisessiontoolPs1 = Join-Path $binDir "aisessiontool.ps1"

Set-Content -Path $astCmd -Value $cmdWrapper -Encoding UTF8
Set-Content -Path $aisessiontoolCmd -Value $cmdWrapper -Encoding UTF8
Set-Content -Path $astPs1 -Value $ps1Wrapper -Encoding UTF8
Set-Content -Path $aisessiontoolPs1 -Value $ps1Wrapper -Encoding UTF8

Write-Host "✓ Comandos 'ast' e 'aisessiontool' (.cmd e .ps1) criados em $binDir" -ForegroundColor Green

# 5. Update the user PATH if needed
$userPath = [Environment]::GetEnvironmentVariable("Path", "User")
if (-not $userPath) { $userPath = "" }
if ($userPath.ToLower() -notlike "*$($binDir.ToLower())*") {
    Write-Host "→ Adicionando $binDir ao PATH do usuário..." -ForegroundColor Cyan
    $newPath = if ($userPath) { "$userPath;$binDir" } else { "$binDir" }
    [Environment]::SetEnvironmentVariable("Path", $newPath, "User")
    Write-Host "✓ PATH permanente do usuário atualizado." -ForegroundColor Green
}
if ($env:Path.ToLower() -notlike "*$($binDir.ToLower())*") {
    $env:Path = "$env:Path;$binDir"
}

# 5.1 Bind auto-update to this clone (GitHub or Gerrit)
$repoRoot = Split-Path -Parent $PSScriptRoot
$env:AST_NO_UPDATE = "1"
if (Test-Path (Join-Path $repoRoot ".git")) {
    & $astCmd config --repo $repoRoot | Out-Null
    Write-Host "✓ Auto-update vinculado ao repositório $repoRoot" -ForegroundColor Green
}

# 6. Set the default tool if given
if ($Tool) {
    Write-Host "→ Configurando ferramenta padrão para: $($Tool.ToUpper())..." -ForegroundColor Cyan
    & $astCmd config --tool $Tool | Out-Null
    Write-Host "✓ Ferramenta padrão definida para $($Tool.ToUpper())." -ForegroundColor Green
}

# 7. Import legacy sessions if they exist
$legacyFile = Join-Path $env:USERPROFILE ".gemini-sessions"
if (Test-Path $legacyFile) {
    Write-Host "→ Importando sessões legadas de .gemini-sessions..." -ForegroundColor Cyan
    & $astCmd import-legacy
}
Remove-Item Env:\AST_NO_UPDATE -ErrorAction SilentlyContinue

Write-Host ""
Write-Host "======================================================" -ForegroundColor Green
Write-Host "      Instalação concluída com sucesso! 🎉           " -ForegroundColor Green
Write-Host "======================================================" -ForegroundColor Green
Write-Host ""
Write-Host "Como usar no PowerShell ou Prompt de Comando:"
Write-Host "  ast                        -> Abre o painel visual TUI" -ForegroundColor Cyan
Write-Host "  ast list                   -> Lista sessões salvas e recentes" -ForegroundColor Cyan
Write-Host "  ast resume 1               -> Retoma a sessão #1 no diretório correto" -ForegroundColor Cyan
Write-Host "  ast config --agy           -> Define Antigravity (agy) como padrão" -ForegroundColor Cyan
Write-Host "  ast config --gemini        -> Define Gemini CLI como padrão" -ForegroundColor Cyan
Write-Host "  ast config --claude        -> Define Claude Code como padrão" -ForegroundColor Cyan
Write-Host "  ast config --auto          -> Mostra todas as ferramentas" -ForegroundColor Cyan
Write-Host ""
