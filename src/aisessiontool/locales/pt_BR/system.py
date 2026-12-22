"""pt-BR translations (system: config, launcher, updater)."""

MESSAGES = {
    # config.py
    "Failed to save sessions to {path}: {error}": "Falha ao salvar sessões em {path}: {error}",
    # launcher.py
    "Warning: this session was created by {orig_tool}, but it will be opened with "
    "{tool}. Each tool uses its own history format; if it does not open, run it "
    "without forcing the tool.":
        "Aviso: esta sessão foi criada pelo {orig_tool}, mas será aberta com "
        "{tool}. Cada ferramenta usa um formato de "
        "histórico próprio; se ela não abrir, execute sem forçar a ferramenta.",
    "parent folder '{path}' does not exist either": "pasta pai '{path}' também não existe",
    "Note: The project directory '{path}' was recreated to preserve the session scope.":
        "Nota: O diretório do projeto '{path}' foi recriado para preservar o escopo da sessão.",
    "Warning: Could not recreate '{path}': {error}": "Aviso: Não foi possível recriar '{path}': {error}",
    "Falling back to '{path}'": "Usando fallback para '{path}'",
    "Warning: this session was made on branch '{branch}', but the project is "
    "on '{current}'. If you need the same code: git checkout {branch}":
        "Aviso: esta sessão foi feita na branch '{branch}', mas o projeto está "
        "em '{current}'. Se precisar do mesmo código: git checkout {branch}",
    "Error: Executable '{name}' not found in PATH.": "Erro: Executável '{name}' não encontrado no PATH.",
    "Please check the installation of '{tool}' on the system.":
        "Por favor, verifique a instalação de '{tool}' no sistema.",
    "[Dry-run] Directory: {path}": "[Dry-run] Diretório: {path}",
    "[Dry-run] Command: {command}": "[Dry-run] Comando: {command}",
    " Resuming Session with {tool}": " Retomando Sessão com {tool}",
    " Directory: {path}": " Diretório: {path}",
    "Failed to enter directory {path}: {error}": "Falha ao entrar no diretório {path}: {error}",
    "os.execvp failed: {error}. Trying fallback via subprocess...":
        "Falha em os.execvp: {error}. Tentando fallback via subprocess...",
    "Error running on Windows: {error}": "Erro ao executar no Windows: {error}",
    # updater.py
    "Git not available on the system.": "Git não disponível no sistema.",
    "Update channel disabled or no Git remote configured.":
        "Canal de atualizações desabilitado ou sem remote Git configurado.",
    "{count} new update(s) on channel {channel} ({branch}).":
        "{count} nova(s) atualização(ões) no canal {channel} ({branch}).",
    "Channel {channel} server ({remote}) did not respond within {seconds}s.":
        "Servidor do canal {channel} ({remote}) não respondeu em {seconds}s.",
    "Channel {channel} server ({remote}) unavailable (offline mode or no access).":
        "Servidor do canal {channel} ({remote}) indisponível (modo offline ou sem acesso).",
    "Already on the latest version of channel {channel} ({branch}).":
        "Já está na versão mais recente do canal {channel} ({branch}).",
    "Error checking for updates: {error}": "Erro ao verificar atualizações: {error}",
    "Git not found.": "Git não encontrado.",
    "Update channel disabled.": "Canal de atualizações desativado.",
    "Branch {target} does not contain aisessiontool; update skipped. "
    "Check the channel with 'ast update' or go back to automatic: ast config --channel auto":
        "O ramo {target} não contém o aisessiontool; atualização ignorada. "
        "Confira o canal com 'ast update' ou volte ao automático: ast config --channel auto",
    "Managed clone updated via channel {channel} ({branch}).":
        "Clone gerenciado atualizado via canal {channel} ({branch}).",
    "Failed to update managed clone: {error}": "Falha ao atualizar clone gerenciado: {error}",
    "Local changes in the repository. Commit or stash before updating.":
        "Modificações locais no repositório. Faça commit ou stash antes de atualizar.",
    "You are on branch '{current}', but the active channel is {channel} ({branch}).\n"
    "Switch to '{branch}' ('git checkout {branch}') before updating.":
        "Você está na branch '{current}', mas o canal ativo é {channel} ({branch}).\n"
        "Alterne para '{branch}' ('git checkout {branch}') antes de atualizar.",
    "aisessiontool updated via channel {channel} ({branch}).":
        "aisessiontool atualizado via canal {channel} ({branch}).",
    "Fast-forward failed: {error}": "Falha no fast-forward: {error}",
    "Error during update: {error}": "Erro durante atualização: {error}",
    "ast: new version installed, restarting...": "ast: nova versão instalada, reiniciando...",
    " Checking for aisessiontool updates...": " Verificando atualizações do aisessiontool...",
    "Warning: aisessiontool Git repository not found on this machine.":
        "Aviso: repositório Git do aisessiontool não encontrado nesta máquina.",
    "Clone the repository (GitHub or Gerrit) and run the installer, or set the path:":
        "Clone o repositório (GitHub ou Gerrit) e rode o instalador, ou informe o caminho:",
    "  ast config --repo /path/to/clone": "  ast config --repo /caminho/do/clone",
    "Repository:     {path}": "Repositório:          {path}",
    "Update channel: {channel} (remote: {remote}, branch: {branch})":
        "Canal de atualização: {channel} (remote: {remote}, branch: {branch})",
    "→ Querying remote server (fetch)...": "→ Consultando servidor remoto (fetch)...",
    "Error: {message}": "Erro: {message}",
    "✓ Executable updated: {path}": "✓ Executável atualizado: {path}",
}
