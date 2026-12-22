#!/usr/bin/env bash
#
# install.sh — installs ast (aisessiontool) from this package (Linux and macOS).
#
# The package ships a clone of the repository (repo/ folder). The installer copies it to
# ~/.aisessiontool/repo, creates the 'ast' command and turns on auto-update:
# on every run, 'ast' fetches the latest version from its origin and updates itself.
#
# Options: --gemini | --claude | --agy   (default tool, optional)
#
# Messages shown to the user are in Portuguese (interface text).
#
set -e

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="${AST_REPO_DIR:-$HOME/.aisessiontool/repo}"
REPO_DIR="${REPO_DIR%/}"

G="\033[0;32m"; Y="\033[0;33m"; R="\033[0;31m"; C="\033[0;36m"; N="\033[0m"

echo -e "${C}== Instalador do ast (aisessiontool) ==${N}\n"

# Optional package-specific environment (e.g. AST_PAYLOAD_DIR), added by build_team_package.py --env
if [[ -f "$HERE/install.env" ]]; then
    # shellcheck disable=SC1091
    source "$HERE/install.env"
fi

if ! command -v python3 >/dev/null 2>&1 || ! python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)'; then
    echo -e "${R}Erro:${N} é preciso Python 3.9 ou mais novo (python3)."
    exit 1
fi

if [[ -d "$REPO_DIR/.git" ]]; then
    echo "→ Já existe uma instalação em $REPO_DIR; atualizando..."
    git -C "$REPO_DIR" pull --ff-only -q 2>/dev/null || echo -e "${Y}!${N} Não foi possível atualizar agora; segue com a versão local."
else
    echo "→ Copiando o repositório para $REPO_DIR..."
    mkdir -p "$(dirname "$REPO_DIR")"
    # Leftover of an interrupted install (folder without .git): replace it instead of copying into it
    rm -rf "$REPO_DIR" "$REPO_DIR.tmp"
    cp -R "$HERE/repo" "$REPO_DIR.tmp"
    mv "$REPO_DIR.tmp" "$REPO_DIR"
fi

if ! command -v git >/dev/null 2>&1; then
    echo -e "${Y}!${N} git não encontrado: o ast funciona, mas só se atualiza depois que o git for instalado."
fi

bash "$REPO_DIR/src/install.sh" "$@"

# Reset the update channel to automatic (follows the branch of this package's clone),
# even if an older install saved another channel.
AST_NO_UPDATE=1 python3 "$REPO_DIR/aisessiontool.zip" config --channel auto >/dev/null 2>&1 || true

# Optional package defaults (e.g. bot workspaces), added by build_team_package.py --defaults.
# Only keys the user has not set yet are written.
if [[ -f "$HERE/settings-defaults.json" ]]; then
    python3 - "$HERE/settings-defaults.json" <<'EOF_PY' || true
import json, os, sys
path = os.path.join(os.path.expanduser("~"), ".aisessiontool", "settings.json")
try:
    with open(path, encoding="utf-8") as f:
        current = json.load(f)
except Exception:
    current = {}
with open(sys.argv[1], encoding="utf-8") as f:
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
EOF_PY
fi
