#!/usr/bin/env bash
#
# install.sh - automated installer for aisessiontool (Linux & macOS)
# Installs the 'ast' and 'aisessiontool' commands in ~/.local/bin and sets up PATH.
# Messages shown to the user are in Portuguese (interface text).
#

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
INSTALL_DIR="$HOME/.aisessiontool"
BIN_DIR="$HOME/.local/bin"

if [[ -f "$SCRIPT_DIR/../aisessiontool.zip" ]]; then
    ZIP_SOURCE="$SCRIPT_DIR/../aisessiontool.zip"
else
    ZIP_SOURCE="$SCRIPT_DIR/aisessiontool.zip"
fi

COLOR_RESET="\033[0m"
COLOR_BOLD="\033[1m"
COLOR_GREEN="\033[0;32m"
COLOR_CYAN="\033[0;36m"
COLOR_YELLOW="\033[0;33m"
COLOR_RED="\033[0;31m"

echo -e "${COLOR_BOLD}${COLOR_CYAN}======================================================${COLOR_RESET}"
echo -e "${COLOR_BOLD}${COLOR_CYAN}         Instalador do aisessiontool (Linux & Mac)    ${COLOR_RESET}"
echo -e "${COLOR_BOLD}${COLOR_CYAN}======================================================${COLOR_RESET}"
echo ""

# 1. Check for Python 3
if ! command -v python3 &>/dev/null; then
    echo -e "${COLOR_RED}Erro: python3 não encontrado no seu sistema.${COLOR_RESET}"
    echo "Por favor, instale o Python 3.9+ e tente novamente."
    exit 1
fi

PY_VERSION=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
echo -e "✓ Python encontrado: ${COLOR_GREEN}v${PY_VERSION}${COLOR_RESET}"

# 2. Make sure the directories exist
mkdir -p "$INSTALL_DIR"
mkdir -p "$BIN_DIR"

# 3. Install: prefer the self-contained zipapp (no external dependencies)
if [[ -f "$ZIP_SOURCE" && "$1" != "--dev" ]]; then
    # Optional: AST_PAYLOAD_DIR points to a faster local disk (e.g. on a shared build server
    # whose home is on network storage). The zip goes there and ~/.local/bin/ast launches it.
    if [[ -n "$AST_PAYLOAD_DIR" ]] && mkdir -p "$AST_PAYLOAD_DIR" 2>/dev/null && [[ -w "$AST_PAYLOAD_DIR" ]]; then
        LOCAL_PAYLOAD_DIR="${AST_PAYLOAD_DIR%/}"
        echo -e "→ Instalando no disco local ${COLOR_CYAN}${LOCAL_PAYLOAD_DIR}/ast.zip${COLOR_RESET}..."
        cp "$ZIP_SOURCE" "$LOCAL_PAYLOAD_DIR/ast.zip"
        chmod +x "$LOCAL_PAYLOAD_DIR/ast.zip"
        printf '#!/usr/bin/env bash\nexec python3 "%s/ast.zip" "$@"\n' "$LOCAL_PAYLOAD_DIR" > "$BIN_DIR/ast"
        chmod +x "$BIN_DIR/ast"
        ln -sf "$BIN_DIR/ast" "$BIN_DIR/aisessiontool"
        echo -e "✓ Executáveis ${COLOR_GREEN}ast${COLOR_RESET} e ${COLOR_GREEN}aisessiontool${COLOR_RESET} instalados (disco local)!"
    else
        echo -e "→ Instalando pacote autossuficiente portátil em ${COLOR_CYAN}${BIN_DIR}/ast${COLOR_RESET}..."
        cp "$ZIP_SOURCE" "$BIN_DIR/ast"
        chmod +x "$BIN_DIR/ast"
        ln -sf "$BIN_DIR/ast" "$BIN_DIR/aisessiontool"
        echo -e "✓ Executáveis ${COLOR_GREEN}ast${COLOR_RESET} e ${COLOR_GREEN}aisessiontool${COLOR_RESET} instalados!"
    fi
else
    # Development mode from source (venv)
    echo -e "→ Instalando a partir do código-fonte em ambiente virtual isolado..."
    VENV_DIR="$INSTALL_DIR/venv"
    if [[ ! -d "$VENV_DIR" ]]; then
        python3 -m venv "$VENV_DIR"
    fi
    "$VENV_DIR/bin/pip" install --upgrade pip --quiet
    "$VENV_DIR/bin/pip" install -e "$SCRIPT_DIR" --quiet

    cat << 'EOF' > "$BIN_DIR/ast"
#!/usr/bin/env bash
exec "$HOME/.aisessiontool/venv/bin/aisessiontool" "$@"
EOF
    chmod +x "$BIN_DIR/ast"
    ln -sf "$BIN_DIR/ast" "$BIN_DIR/aisessiontool"
    echo -e "✓ Executáveis criados via venv!"
fi

# 4. Add to PATH in the shell profile (.bashrc / .zshrc)
SHELL_RC=""
if [[ "$SHELL" == *"zsh"* || "$(uname -s)" == "Darwin" ]]; then
    SHELL_RC="$HOME/.zshrc"
    [[ ! -f "$SHELL_RC" ]] && touch "$SHELL_RC"
elif [[ -f "$HOME/.bashrc" ]]; then
    SHELL_RC="$HOME/.bashrc"
else
    SHELL_RC="$HOME/.profile"
    [[ ! -f "$SHELL_RC" ]] && touch "$SHELL_RC"
fi

PATH_CONFIGURED=false
if [[ ":$PATH:" == *":$BIN_DIR:"* ]]; then
    PATH_CONFIGURED=true
fi

if [[ "$PATH_CONFIGURED" == false && -n "$SHELL_RC" && -f "$SHELL_RC" ]]; then
    if ! grep -q 'HOME/.local/bin' "$SHELL_RC" && ! grep -q '\$HOME/\.local/bin' "$SHELL_RC"; then
        echo -e "→ Adicionando ${BIN_DIR} ao seu ${SHELL_RC}..."
        echo '' >> "$SHELL_RC"
        echo '# aisessiontool PATH' >> "$SHELL_RC"
        echo 'export PATH="$HOME/.local/bin:$PATH"' >> "$SHELL_RC"
    fi
fi

# Export for the installer's current session
export PATH="$BIN_DIR:$PATH"

# 4.1 Set the default tool if given (--agy / --gemini / --claude)
for arg in "$@"; do
    if [[ "$arg" == "--agy" ]]; then
        AST_NO_UPDATE=1 "$BIN_DIR/ast" config --agy >/dev/null 2>&1 || true
        echo -e "✓ Ferramenta padrão configurada para: ${COLOR_GREEN}AGY${COLOR_RESET}"
    elif [[ "$arg" == "--gemini" ]]; then
        AST_NO_UPDATE=1 "$BIN_DIR/ast" config --gemini >/dev/null 2>&1 || true
        echo -e "✓ Ferramenta padrão configurada para: ${COLOR_GREEN}GEMINI${COLOR_RESET}"
    elif [[ "$arg" == "--claude" ]]; then
        AST_NO_UPDATE=1 "$BIN_DIR/ast" config --claude >/dev/null 2>&1 || true
        echo -e "✓ Ferramenta padrão configurada para: ${COLOR_GREEN}CLAUDE${COLOR_RESET}"
    elif [[ "$arg" == "--auto" ]]; then
        AST_NO_UPDATE=1 "$BIN_DIR/ast" config --auto >/dev/null 2>&1 || true
    fi
done

# 4.2 Bind auto-update to this clone (GitHub or Gerrit): on every run 'ast'
#     fetches/fast-forwards this repository and switches to the latest zip.
if [[ -d "$REPO_ROOT/.git" ]]; then
    AST_NO_UPDATE=1 "$BIN_DIR/ast" config --repo "$REPO_ROOT" >/dev/null 2>&1 || true
    echo -e "✓ Auto-update vinculado ao repositório ${COLOR_CYAN}${REPO_ROOT}${COLOR_RESET}"
fi

# 5. Import legacy sessions automatically if they exist
if [[ -f "$HOME/.gemini-sessions" ]]; then
    echo -e "→ Importando sessões legadas de ~/.gemini-sessions..."
    AST_NO_UPDATE=1 "$BIN_DIR/ast" import-legacy || true
fi

echo ""
echo -e "${COLOR_BOLD}${COLOR_GREEN}======================================================${COLOR_RESET}"
echo -e "${COLOR_BOLD}${COLOR_GREEN}      Instalação concluída com sucesso! 🎉           ${COLOR_RESET}"
echo -e "${COLOR_BOLD}${COLOR_GREEN}======================================================${COLOR_RESET}"
echo ""
echo -e "Como usar:"
echo -e "  ${COLOR_CYAN}ast${COLOR_RESET}                               -> Abre o painel visual TUI"
echo -e "  ${COLOR_CYAN}ast list${COLOR_RESET}                          -> Lista sessões salvas e recentes"
echo -e "  ${COLOR_CYAN}ast resume 1${COLOR_RESET}                      -> Retoma a sessão #1 no diretório correto"
echo -e "  ${COLOR_CYAN}ast save \"Meu Alias\"${COLOR_RESET}              -> Salva a sessão mais recente nos favoritos"
echo ""
if [[ "$PATH_CONFIGURED" == false ]]; then
    echo -e "${COLOR_YELLOW}Dica:${COLOR_RESET} Para usar o comando agora nesta janela, execute: ${COLOR_CYAN}source ${SHELL_RC}${COLOR_RESET}"
fi
echo ""
