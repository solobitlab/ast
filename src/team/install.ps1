#
# install.ps1 — installs ast (aisessiontool) from this package (Windows).
# Easiest: double-click install.cmd.
#
# The package ships a clone of the repository (repo\ folder). The installer copies it to
# %USERPROFILE%\.aisessiontool\repo, creates the 'ast' command and turns on auto-update:
# on every run, 'ast' fetches the latest version from its origin and updates itself.
#
# Option: -Tool gemini|claude|agy  (default tool, optional)
#
# Messages shown to the user are in Portuguese (interface text).
#
param(
    [ValidateSet("agy", "gemini", "claude", "")]
    [string]$Tool = ""
)

$here = $PSScriptRoot
$repoDir = if ($env:AST_REPO_DIR) { $env:AST_REPO_DIR } else { Join-Path $env:USERPROFILE ".aisessiontool\repo" }

Write-Host "== Instalador do ast (aisessiontool) ==" -ForegroundColor Cyan
Write-Host ""

if (Test-Path (Join-Path $repoDir ".git")) {
    Write-Host "→ Já existe uma instalação em $repoDir; atualizando..."
    if (Get-Command git -ErrorAction SilentlyContinue) {
        git -C $repoDir pull --ff-only -q 2>$null
        if ($LASTEXITCODE -ne 0) { Write-Host "! Não foi possível atualizar agora; segue com a versão local." -ForegroundColor Yellow }
    }
} else {
    Write-Host "→ Copiando o repositório para $repoDir..."
    $repoDir = $repoDir.TrimEnd('\', '/')
    $parent = Split-Path -Parent $repoDir
    if (-not (Test-Path $parent)) { New-Item -ItemType Directory -Path $parent -Force | Out-Null }
    # Leftover of an interrupted install (folder without .git): replace it instead of copying into it
    if (Test-Path $repoDir) { Remove-Item -Recurse -Force $repoDir }
    Copy-Item -Recurse -Force (Join-Path $here "repo") $repoDir
}

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Host "! git não encontrado: o ast funciona, mas só se atualiza depois que o Git for Windows for instalado." -ForegroundColor Yellow
}

$installer = Join-Path $repoDir "src\install.ps1"
if ($Tool) {
    & powershell -NoProfile -ExecutionPolicy Bypass -File $installer -Tool $Tool
} else {
    & powershell -NoProfile -ExecutionPolicy Bypass -File $installer
}
$installExit = $LASTEXITCODE

# Reset the update channel to automatic (follows the branch of this package's clone),
# even if an older install saved another channel.
$astCmd = Join-Path $env:USERPROFILE ".local\bin\ast.cmd"
if (Test-Path $astCmd) {
    $env:AST_NO_UPDATE = "1"
    & $astCmd config --channel auto | Out-Null
    Remove-Item Env:\AST_NO_UPDATE -ErrorAction SilentlyContinue
}
# Optional package defaults (e.g. bot workspaces), added by build_team_package.py --defaults.
# Only keys the user has not set yet are written.
$defaultsFile = Join-Path $here "settings-defaults.json"
if (Test-Path $defaultsFile) {
    $settingsPath = Join-Path $env:USERPROFILE ".aisessiontool\settings.json"
    $py = @'
import json, os, sys
path, src = sys.argv[1], sys.argv[2]
try:
    with open(path, encoding="utf-8") as f:
        current = json.load(f)
except Exception:
    current = {}
with open(src, encoding="utf-8") as f:
    defaults = json.load(f)
for key, value in defaults.items():
    if isinstance(value, list):
        merged = list(current.get(key) or [])
        merged += [v for v in value if v not in merged]
        current[key] = merged
    else:
        current.setdefault(key, value)
os.makedirs(os.path.dirname(path), exist_ok=True)
with open(path, "w", encoding="utf-8") as f:
    json.dump(current, f, indent=2, ensure_ascii=False)
'@
    foreach ($cand in @("python", "py", "python3")) {
        if (Get-Command $cand -ErrorAction SilentlyContinue) {
            $py | & $cand - $settingsPath $defaultsFile 2>$null
            break
        }
    }
}
exit $installExit
