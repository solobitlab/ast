"""pt-BR translations (cli)."""

# argparse's own messages (argparse looks them up through its module-global `_`,
# which cli.build_parser routes to our catalog). They keep argparse's %-placeholders.
_ARGPARSE = {
    "usage: ": "uso: ",
    "positional arguments": "argumentos posicionais",
    "options": "opções",
    "optional arguments": "argumentos opcionais",
    "show this help message and exit": "mostra esta ajuda e sai",
    "%(prog)s: error: %(message)s\n": "%(prog)s: erro: %(message)s\n",
    "invalid choice: %(value)r (choose from %(choices)s)": "opção inválida: %(value)r (escolha entre %(choices)s)",
    "the following arguments are required: %s": "os seguintes argumentos são obrigatórios: %s",
    "unrecognized arguments: %s": "argumentos não reconhecidos: %s",
    "expected one argument": "esperado um argumento",
    "expected at most one argument": "esperado no máximo um argumento",
    "expected at least one argument": "esperado pelo menos um argumento",
    "invalid %(type)s value: %(value)r": "valor %(type)s inválido: %(value)r",
    "ambiguous option: %(option)s could match %(matches)s": "opção ambígua: %(option)s pode corresponder a %(matches)s",
    "not allowed with argument %s": "não permitido com o argumento %s",
    "one of the arguments %s is required": "um dos argumentos %s é obrigatório",
    "ignored explicit argument %r": "argumento explícito ignorado %r",
}

MESSAGES = {
    **_ARGPARSE,
    # --- session table ---
    "No sessions found.": "Nenhuma sessão encontrada.",
    "Tip: ast looks in ~/.gemini/tmp, ~/.claude/projects and in the agy data.":
        "Dica: o ast procura em ~/.gemini/tmp, ~/.claude/projects e nos dados do agy.",
    "      Use 'ast list -a' to include bots, or 'ast list --hidden' for the hidden ones.":
        "      Use 'ast list -a' para incluir bots, ou 'ast list --hidden' para as ocultas.",
    "TOOL": "TOOL",
    "NAME / ALIAS": "NOME / ALIAS",
    "PROJECT": "PROJETO",
    "DATE": "DATA",
    "MODEL": "MODELO",
    "COST*": "CUSTO*",
    "[HIDDEN]": "[OCULTA]",
    "n/a": "s/ preço",
    "* Cost estimated from public API prices (subscriptions are not billed per token). Details: ast info <#>":
        "* Custo estimado pelo preço público de API (assinaturas não cobram por token). Detalhes: ast info <#>",
    # --- interactive fallback / ui ---
    " aisessiontool - Interactive Terminal Mode": " aisessiontool - Modo Interativo de Terminal",
    "Type the session number [#] or ID/Alias to resume (or Enter to quit): ":
        "Digite o número [#] ou ID/Alias da sessão para retomar (ou Enter para sair): ",
    "Operation cancelled.": "Operação cancelada.",
    "Error: Session '{target}' not found.": "Erro: Sessão '{target}' não encontrada.",
    "Starting aisessiontool...": "Iniciando aisessiontool...",
    "Loading Textual environment...": "Carregando ambiente Textual...",
    "Indexing active sessions...": "Indexando sessões ativas...",
    "Ready!": "Pronto!",
    "Warning: Textual library not available in the current environment ({error}).":
        "Aviso: Biblioteca Textual não disponível no ambiente atual ({error}).",
    "Starting native interactive mode...": "Iniciando modo interativo nativo...",
    "Loading...": "Carregando...",
    # --- resume / save ---
    "Error: Session '{target}' not found in the catalog or on disk.":
        "Erro: Sessão '{target}' não encontrada no catálogo ou no disco.",
    "Error: No recent session found on the system to save.":
        "Erro: Nenhuma sessão recente encontrada no sistema para salvar.",
    "Specify the ID manually with --id <session_id>.": "Especifique o ID manualmente com --id <session_id>.",
    "Recent sessions found:": "Sessões recentes encontradas:",
    "Select the number of the session to save [1-{max}] (Default: 1): ":
        "Selecione o número da sessão para salvar [1-{max}] (Padrão: 1): ",
    "Error: Session ID is required.": "Erro: ID da sessão obrigatório.",
    " Session Saved to Favorites Successfully!": " Sessão Salva com Sucesso nos Favoritos!",
    " Name/Alias: {name}": " Nome/Alias: {name}",
    " Tool:       {tool}": " Ferramenta: {tool}",
    " Directory:  {path}": " Diretório:  {path}",
    # --- hide / unhide ---
    "✓ Workspace/Folder '{workspace}' added to the hidden list.":
        "✓ Workspace/Pasta '{workspace}' adicionado à lista de ocultados.",
    "All sessions of this workspace will be hidden by default.":
        "Todas as sessões deste workspace serão ocultadas por padrão.",
    "Tip: Use 'ast list --hidden' to see them or 'ast unhide --workspace {workspace}' to restore.":
        "Dica: Use 'ast list --hidden' para visualizá-las ou 'ast unhide --workspace {workspace}' para restaurar.",
    "Warning: The workspace '{workspace}' was already in the hidden list.":
        "Aviso: O workspace '{workspace}' já estava na lista de ocultados.",
    "Error: Specify the ID/Alias of the session to hide or use --workspace <name>.":
        "Erro: Especifique o ID/Alias da sessão a ocultar ou use --workspace <nome>.",
    "✓ Session '{name}' ({short_id}) hidden successfully.":
        "✓ Sessão '{name}' ({short_id}) ocultada com sucesso.",
    "Tip: Use 'ast list --hidden' to list hidden sessions or 'ast unhide' to restore.":
        "Dica: Use 'ast list --hidden' para listar sessões ocultadas ou 'ast unhide' para restaurar.",
    "✓ All sessions and workspaces were unhidden successfully ({sessions} sessions and {workspaces} workspaces restored).":
        "✓ Todas as sessões e workspaces foram desocultados com sucesso ({sessions} sessões e {workspaces} workspaces restaurados).",
    "✓ Workspace/Folder '{workspace}' restored to the active list successfully.":
        "✓ Workspace/Pasta '{workspace}' restaurado para a lista ativa com sucesso.",
    "Warning: No hidden workspace found matching '{workspace}'.":
        "Aviso: Nenhum workspace oculto encontrado com o termo '{workspace}'.",
    "Error: Specify the ID/Alias of the session to restore, --workspace <name> or --all.":
        "Erro: Especifique o ID/Alias da sessão a restaurar, --workspace <nome> ou --all.",
    "✓ Session '{name}' ({short_id}) restored to the active list.":
        "✓ Sessão '{name}' ({short_id}) restaurada para a lista ativa.",
    "  (exception to the hidden workspace: {rules}; to show the whole workspace again: ast unhide --workspace {workspace})":
        "  (exceção ao workspace oculto: {rules}; para reexibir o workspace inteiro: ast unhide --workspace {workspace})",
    "Warning: the session '{name}' was not hidden.": "Aviso: a sessão '{name}' não estava oculta.",
    "✓ Session '{target}' restored to the active list.": "✓ Sessão '{target}' restaurada para a lista ativa.",
    "Warning: No hidden session found with identifier '{target}'.":
        "Aviso: Nenhuma sessão oculta encontrada com identificador '{target}'.",
    # --- delete ---
    "Session '{name}' removed from favorites successfully.": "Sessão '{name}' removida dos favoritos com sucesso.",
    "Error: No session found with identifier '{target}'.":
        "Erro: Nenhuma sessão encontrada com identificador '{target}'.",
    "PERMANENTLY DELETE": "APAGAR DEFINITIVAMENTE",
    "move to the trash (restorable for 30 days)": "mover para a lixeira (restaurável por 30 dias)",
    "You are about to {action} the history of session [{tool}] '{name}' ({session_id}) from project {project} — {size}.":
        "Você vai {action} o histórico da sessão [{tool}] '{name}' ({session_id}) do projeto {project} — {size}.",
    "Do you really want to continue? [y/N]: ": "Deseja realmente continuar? [s/N]: ",
    "Error while deleting: {msg}": "Erro ao excluir: {msg}",
    "Note: The files on disk are still preserved. To delete them from disk use: ast delete <id> --purge":
        "Nota: Os arquivos no disco continuam preservados. Para apagar do disco use: ast delete <id> --purge",
    "Warning: The session '{name}' was not saved in favorites.":
        "Aviso: A sessão '{name}' não estava salva nos favoritos.",
    # --- config ---
    "Error: '{path}' is not a Git clone of aisessiontool (expected .git and src/aisessiontool).":
        "Erro: '{path}' não é um clone Git do aisessiontool (esperado .git e src/aisessiontool).",
    "Error: unknown language '{value}'. Use one of: {choices}.":
        "Erro: idioma desconhecido '{value}'. Use um destes: {choices}.",
    "✓ Interface language set to: {language}": "✓ Idioma da interface definido para: {language}",
    "Note: the AST_LANG environment variable ({value}) overrides this setting while it is set.":
        "Nota: a variável de ambiente AST_LANG ({value}) tem prioridade sobre esta configuração enquanto estiver definida.",
    "Not found in PATH": "Não encontrado no PATH",
    " Configuration Updated Successfully!": " Configuração Atualizada com Sucesso!",
    " aisessiontool v{version} (ast) configuration": " Configuração do aisessiontool v{version} (ast)",
    " File:                {path}": " Arquivo:             {path}",
    " Current Version:     v{version}": " Versão Atual:        v{version}",
    " Default Tool:        {tool}": " Ferramenta Padrão:   {tool}",
    " Display Filter:      {filter}": " Filtro de Exibição:  {filter}",
    " Update Channel:      {channel}": " Canal de Atualização:{channel}",
    " Hide Bots/Crons:     {value}": " Ocultar Bots/Crons:  {value}",
    "YES (active)": "SIM (ativo)",
    "NO (showing everything)": "NÃO (exibindo tudo)",
    " Git Auto-Update:     {value}": " Auto-Update Git:     {value}",
    "ON (every run)": "ATIVO (a cada execução)",
    "OFF": "DESATIVADO",
    " Repository:          {path}": " Repositório:         {path}",
    "not found": "não localizado",
    " Interface Language:  {language}": " Idioma da Interface: {language}",
    " Hidden Sessions:     {count}": " Sessões Ocultadas:   {count}",
    " Hidden Workspaces:   {workspaces}": " Workspaces Ocultos:  {workspaces}",
    " Bot Workspaces:      {workspaces}": " Workspaces de Bot:   {workspaces}",
    " Executables Detected on the System:": " Executáveis Detectados no Sistema:",
    " Usage tips:": " Dicas de uso:",
    "Sets the update channel to Gerrit": "Define canal de atualização via Gerrit",
    "Sets the update channel to GitHub": "Define canal de atualização via GitHub",
    "Hides every session of workspace/folder W": "Oculta todas as sessões do workspace/pasta W",
    "Restores every hidden session and folder": "Restaura todas as sessões e pastas ocultadas",
    "Hides bot/subagent sessions": "Oculta sessões de bots/subagents",
    "Sets Claude Code as the default tool": "Define Claude Code como ferramenta padrão",
    "Sets the Git clone used for auto-update": "Informa o clone Git usado para auto-update",
    "Turns off automatic updates": "Desativa a atualização automática",
    "Sets the interface language (auto, en, pt-BR)": "Define o idioma da interface (auto, en, pt-BR)",
    "Updates the repository now via git": "Atualiza o repositório agora via git",
    # --- install ---
    "          aisessiontool Automatic Installer      ": "          Instalador Automático do aisessiontool      ",
    "✓ Commands 'ast' and 'aisessiontool' (.cmd and .ps1) registered in {path}":
        "✓ Comandos 'ast' e 'aisessiontool' (.cmd e .ps1) registrados em {path}",
    "✓ User PATH updated on Windows.": "✓ PATH do usuário atualizado no Windows.",
    'PowerShell tip: To use it in this window now, run: $env:Path += ";{path}"':
        'Dica PowerShell: Para usar nesta janela agora, rode: $env:Path += ";{path}"',
    "✓ Added export PATH to your {file}": "✓ Adicionado export PATH ao seu {file}",
    "✓ Executables 'ast' and 'aisessiontool' installed in {path}/":
        "✓ Executáveis 'ast' e 'aisessiontool' instalados em {path}/",
    "✓ Auto-update linked to the repository {path}": "✓ Auto-update vinculado ao repositório {path}",
    "✓ Default tool set to: {tool}": "✓ Ferramenta padrão configurada para: {tool}",
    "✓ {tool} automatically detected as the default tool!":
        "✓ {tool} detectado automaticamente como ferramenta padrão!",
    "✓ {count} legacy sessions imported automatically!": "✓ {count} sessões legadas importadas automaticamente!",
    "        Installation completed successfully! 🎉          ": "        Instalação concluída com sucesso! 🎉          ",
    "You can now run 'ast' from any folder in the terminal!":
        "Agora você pode rodar 'ast' de qualquer pasta no terminal!",
    "Tip: To enable it in this window now, run: source ~/{file}":
        "Dica: Para ativar nesta janela agora, execute: source ~/{file}",
    "Import completed: {imported} sessions imported, {skipped} existing ones updated.":
        "Importação concluída: {imported} sessões importadas, {skipped} já existentes atualizadas.",
    # --- info ---
    "Error: session '{target}' not found.": "Erro: sessão '{target}' não encontrada.",
    "Tip: see the numbers with 'ast list' or search the content with 'ast grep <text>'.":
        "Dica: veja os números com 'ast list' ou procure pelo conteúdo com 'ast grep <texto>'.",
    "★ Favorite": "★ Favorita",
    " Tool:           {tool}   {favorite}{hidden}": " Ferramenta:     {tool}   {favorite}{hidden}",
    " Resume with:    ast resume {short_id}   ({command})": " Retomar com:    ast resume {short_id}   ({command})",
    " Project:        {path}": " Projeto:        {path}",
    "  ⚠ differs from the current one": "  ⚠ diferente da atual",
    " Branch:         session: {session_branch} · current: {current_branch}{warn}":
        " Branch:         sessão: {session_branch} · atual: {current_branch}{warn}",
    " Created at:     {date}": " Criada em:      {date}",
    " Updated at:     {date}": " Atualizada em:  {date}",
    " Your messages:  {count}": " Mensagens suas: {count}",
    " Model:          {model}{others}": " Modelo:         {model}{others}",
    " Tokens:         {total} = input {input} · output {output} · cache read {cache_read} · cache written {cache_write} · reasoning {reasoning}":
        " Tokens:         {total} = entrada {input} · saída {output} · cache lido {cache_read} · cache gravado {cache_write} · raciocínio {reasoning}",
    " Estimated cost: {cost}  (public API price)": " Custo estimado: {cost}  (preço público de API)",
    " Files:          {count} changed, +{added} / -{removed} lines":
        " Arquivos:       {count} alterado(s), +{added} / -{removed} linhas",
    "                 … and {count} more (see them with: ast export {short_id})":
        "                 … e mais {count} (veja com: ast export {short_id})",
    " Disk usage:     {size}": " Espaço em disco: {size}",
    " Notes:          {text}": " Anotações:      {text}",
    " First message:\n > {text}": " Primeira mensagem:\n > {text}",
    " Last message:\n > {text}": " Última mensagem:\n > {text}",
    " Next steps: ast resume {short_id} · ast export {short_id} · ast handoff {short_id} --to <tool>":
        " Próximos passos: ast resume {short_id} · ast export {short_id} · ast handoff {short_id} --to <ferramenta>",
    # --- grep / export / handoff ---
    "Error: invalid regular expression: {error}": "Erro: expressão regular inválida: {error}",
    "Nothing found for '{query}' in {count} sessions.": "Nada encontrado para '{query}' em {count} sessões.",
    "{count} session(s) with results. Open with: ast resume <id>  ·  details: ast info <id>":
        "{count} sessão(ões) com resultado. Abra com: ast resume <id>  ·  detalhes: ast info <id>",
    "✓ Session '{name}' exported to {path}": "✓ Sessão '{name}' exportada para {path}",
    "Warning: the session already belongs to {tool}. To resume it use: ast resume {short_id}":
        "Aviso: a sessão já é do {tool}. Para retomá-la use: ast resume {short_id}",
    "       (use --force to generate the context summary anyway)":
        "       (use --force para gerar o resumo de contexto mesmo assim)",
    "Error: '{tool}' not found in PATH. Install it or use --dry-run to only generate the context.":
        "Erro: '{tool}' não encontrado no PATH. Instale-o ou use --dry-run para só gerar o contexto.",
    " Continuing '{name}' ({source}) in {target}": " Continuando '{name}' ({source}) no {target}",
    " Context:   {path}": " Contexto:  {path}",
    " Directory: {path}": " Diretório: {path}",
    "[Dry-run] Command:": "[Dry-run] Comando:",
    # --- prune / trash ---
    "Error: give at least one criterion: --older-than 90d, --bots, --hidden or --empty.":
        "Erro: informe pelo menos um critério: --older-than 90d, --bots, --hidden ou --empty.",
    "Example: ast prune --older-than 90d --bots   (shows the preview before deleting anything)":
        "Exemplo: ast prune --older-than 90d --bots   (mostra a prévia antes de qualquer exclusão)",
    "Error: {msg}": "Erro: {msg}",
    "No session matches the criteria. Nothing to do.": "Nenhuma sessão atende aos critérios. Nada a fazer.",
    "{count} session(s) selected — {size} on disk:": "{count} sessão(ões) selecionada(s) — {size} no disco:",
    "  … and {count} more": "  … e mais {count}",
    "(Favorites are never included in the cleanup, unless you use --include-saved.)":
        "(Favoritas nunca entram na limpeza, a menos que use --include-saved.)",
    "[Dry-run] Nothing was changed.": "[Dry-run] Nada foi alterado.",
    "No interactive terminal: confirm with --yes to run.": "Sem terminal interativo: confirme com --yes para executar.",
    "Move these {count} sessions to the trash (restorable for 30 days)? [y/N]: ":
        "Mover estas {count} sessões para a lixeira (restauráveis por 30 dias)? [s/N]: ",
    "  Error in {short_id}: {msg}": "  Erro em {short_id}: {msg}",
    ", {count} with errors": ", {count} com erro",
    "✓ {count} session(s) moved to the trash{failed}. Undo: ast trash restore <id>":
        "✓ {count} sessão(ões) movida(s) para a lixeira{failed}. Desfazer: ast trash restore <id>",
    "Error: give the ID (or its beginning) of the session: ast trash restore <id>":
        "Erro: informe o ID (ou começo dele) da sessão: ast trash restore <id>",
    "Empty the trash? This deletes PERMANENTLY. [y/N]: ": "Esvaziar a lixeira? Isto apaga DEFINITIVAMENTE. [s/N]: ",
    "✓ Trash emptied: {count} session(s), {size} freed.": "✓ Lixeira esvaziada: {count} sessão(ões), {size} liberados.",
    "The trash is empty. (Deleted sessions stay here for 30 days.)":
        "A lixeira está vazia. (Sessões excluídas ficam aqui por 30 dias.)",
    "Trash ({count} sessions, {size}) — items older than 30 days are deleted automatically.":
        "Lixeira ({count} sessões, {size}) — itens com mais de 30 dias são apagados automaticamente.",
    "Restore: ast trash restore <id>   ·   Empty: ast trash empty":
        "Restaurar: ast trash restore <id>   ·   Esvaziar: ast trash empty",
    # --- release notes / update notice ---
    "Version '{version}' not found. Available: {versions}": "Versão '{version}' não encontrada. Disponíveis: {versions}",
    "Full history: ast release-notes --all": "Histórico completo: ast release-notes --all",
    "ast updated to v{version} — see what's new: ast release-notes":
        "ast atualizado para v{version} — veja as novidades: ast release-notes",
    # --- parser: global ---
    "{verb} (gemini, claude or agy).": "{verb} (gemini, claude ou agy).",
    "Shortcut for --tool gemini.": "Atalho para --tool gemini.",
    "Shortcut for --tool claude.": "Atalho para --tool claude.",
    "Shortcut for --tool agy.": "Atalho para --tool agy.",
    "visual panel": "painel visual",
    "numbered list of sessions": "lista numerada das sessões",
    "resumes session #2 in the right folder": "retoma a sessão nº 2 na pasta certa",
    "searches the content of the conversations": "procura no conteúdo das conversas",
    "tokens and estimated cost for the last 30 days": "tokens e custo estimado dos últimos 30 dias",
    "continues session #2 in Claude Code": "continua a sessão nº 2 no Claude Code",
    "what changed in this version": "o que mudou nesta versão",
    "aisessiontool (ast) — gathers the sessions of Gemini CLI, Claude Code and Antigravity (agy)\n"
    "and reopens each conversation in the original project folder.\n\n"
    "Without arguments, opens the visual panel (TUI). First time? Run: ast guide":
        "aisessiontool (ast) — reúne as sessões do Gemini CLI, Claude Code e Antigravity (agy)\n"
        "e reabre cada conversa na pasta original do projeto.\n\n"
        "Sem argumentos, abre o painel visual (TUI). Primeira vez? Rode: ast guide",
    "examples:": "exemplos:",
    "Help for a command: ast <command> -h": "Ajuda de um comando: ast <comando> -h",
    "show program's version number and exit": "mostra a versão do programa e sai",
    "<command>": "<comando>",
    "commands": "comandos",
    # --- parser: guide / release-notes / ui ---
    "Quick usage guide (start here).": "Guia rápido de uso (comece por aqui).",
    "Shows a quick guide with the most common flows.": "Mostra um guia rápido com os fluxos mais comuns.",
    "What changed in this version: new features, improvements and fixes.":
        "O que mudou nesta versão: novidades, melhorias e correções.",
    "New features, improvements and fixes of the installed version. ast updates itself;\n"
    "use this command to see what arrived.":
        "Novidades, melhorias e correções da versão instalada. O ast se atualiza sozinho;\n"
        "use este comando para ver o que chegou.",
    "History of every version.": "Histórico de todas as versões.",
    "Notes of a specific version.": "Notas de uma versão específica.",
    "Opens the visual panel (the same as running just 'ast').": "Abre o painel visual (o mesmo que rodar só 'ast').",
    "Panel with search, preview and keyboard shortcuts. Press ? inside it to see the shortcuts.":
        "Painel com busca, prévia e atalhos de teclado. Pressione ? dentro dele para ver os atalhos.",
    "opens already filtering by 'webapp'": "já abre filtrando por 'webapp'",
    "Initial search filter.": "Filtro inicial da busca.",
    # --- parser: list ---
    "Lists the sessions (numbered) with model, tokens and cost.":
        "Lista as sessões (numeradas) com modelo, tokens e custo.",
    "Lists favorite and recent sessions. The number (#) works with resume, info, export, hide, delete...":
        "Lista sessões favoritas e recentes. O número (#) serve para resume, info, export, hide, delete...",
    "filters by name, project, tag, model or ID": "filtra por nome, projeto, tag, modelo ou ID",
    "only the hidden ones": "só as ocultas",
    "Filter (alias, project, tag, model, ID or text of the 1st message).":
        "Filtro (apelido, projeto, tag, modelo, ID ou texto da 1ª mensagem).",
    "Only the favorites.": "Só as favoritas.",
    "Includes bot/automation sessions.": "Inclui sessões de bots/automações.",
    "Lists only the hidden sessions.": "Lista apenas as sessões ocultas.",
    "Filters by tool": "Filtra por ferramenta",
    "Filters by model (part of the name, e.g. opus, flash).": "Filtra por modelo (parte do nome, ex.: opus, flash).",
    "Sort order (default: date).": "Ordenação (padrão: date).",
    "Maximum number of sessions (default: 50).": "Máximo de sessões (padrão: 50).",
    "JSON output.": "Saída em JSON.",
    # --- parser: resume / info / save ---
    "Resumes a session in the original project folder.": "Retoma uma sessão na pasta original do projeto.",
    "Enters the project folder and opens the right tool (gemini -r / claude --resume / agy --conversation).\n"
    "Without an argument, opens the visual panel.":
        "Entra na pasta do projeto e abre a ferramenta certa (gemini -r / claude --resume / agy --conversation).\n"
        "Sem argumento, abre o painel visual.",
    "by alias": "pelo apelido",
    "by the beginning of the ID": "pelo começo do ID",
    "only shows the command": "só mostra o comando",
    "Number (#), alias or ID of the session.": "Número (#), apelido ou ID da sessão.",
    "Forces the tool used to open it": "Força a ferramenta usada para abrir",
    "Shows folder and command without running.": "Mostra pasta e comando sem executar.",
    "Initial panel filter (when there is no target).": "Filtro inicial do painel (quando não há alvo).",
    "Details of a session: model, tokens, cost, branch, files.":
        "Detalhes de uma sessão: modelo, tokens, custo, branch, arquivos.",
    "Shows everything ast knows about the session.": "Mostra tudo o que o ast sabe sobre a sessão.",
    "Adds a session to favorites with alias, tags and notes.": "Favorita uma sessão com apelido, tags e anotações.",
    "Without --id, uses the most recent session of the current folder (asks if there are several).":
        "Sem --id, usa a sessão mais recente da pasta atual (pergunta se houver várias).",
    "Friendly alias.": "Apelido amigável.",
    "Number (#), ID or alias of the session (default: the most recent).":
        "Número (#), ID ou apelido da sessão (padrão: a mais recente).",
    "Project folder (if you want to fix it).": "Pasta do projeto (se quiser corrigir).",
    "Comma-separated tags (e.g. bug,camera).": "Tags separadas por vírgula (ex.: bug,camera).",
    "Free-form notes.": "Anotações livres.",
    "Tool used to resume": "Ferramenta usada para retomar",
    # --- parser: grep / stats / export / handoff ---
    "Searches for a text in the content of every conversation.": "Procura um texto no conteúdo de todas as conversas.",
    "Searches your messages and the AI's (not only the first one) and shows the matching excerpt.":
        "Busca nas mensagens suas e da IA (não só na primeira) e mostra o trecho encontrado.",
    "Text (or regular expression with -r).": "Texto (ou expressão regular com -r).",
    "Interprets the search as a regular expression.": "Interpreta a busca como expressão regular.",
    "Case sensitive.": "Diferencia maiúsculas/minúsculas.",
    "Excerpts per session (default: 2).": "Trechos por sessão (padrão: 2).",
    "Maximum number of sessions in the result (default: 30).": "Máximo de sessões no resultado (padrão: 30).",
    "Searches only one tool": "Busca só em uma ferramenta",
    "Usage panel: tokens, estimated cost, models, projects and days.":
        "Painel de uso: tokens, custo estimado, modelos, projetos e dias.",
    "Consumption summary. Costs are estimates based on public API prices.":
        "Resumo do consumo. Custos são estimativas pelo preço público de API.",
    "Window in days (default: 30).": "Janela em dias (padrão: 30).",
    "The whole history.": "Todo o histórico.",
    "Ignores bot/automation sessions.": "Ignora sessões de bots/automações.",
    "Only one tool": "Só uma ferramenta",
    "Exports a session to Markdown.": "Exporta uma sessão para Markdown.",
    "Creates a .md with metadata (model, tokens, cost, files) and the full conversation.":
        "Gera um .md com metadados (modelo, tokens, custo, arquivos) e a conversa completa.",
    "writes <alias>-<id>.md in the current folder": "grava <apelido>-<id>.md na pasta atual",
    "Output file or folder ('-' to print).": "Arquivo ou pasta de saída ('-' para imprimir).",
    "Omits the list of tool actions.": "Omite a lista de ações de ferramentas.",
    "Continues a session in ANOTHER tool (e.g. Gemini → Claude).":
        "Continua uma sessão em OUTRA ferramenta (ex.: Gemini → Claude).",
    "Builds a context summary (goal, changed files, last messages), saves it in\n"
    "~/.aisessiontool/handoff/ and opens the chosen tool in the project folder with that context.":
        "Monta um resumo de contexto (objetivo, arquivos alterados, últimas mensagens), salva em\n"
        "~/.aisessiontool/handoff/ e abre a ferramenta escolhida na pasta do projeto já com esse contexto.",
    "only generates the context file": "só gera o arquivo de contexto",
    "Destination tool.": "Ferramenta de destino.",
    "Only generates the context and shows the command.": "Só gera o contexto e mostra o comando.",
    "Allows a destination equal to the source tool.": "Permite destino igual à ferramenta de origem.",
    # --- parser: hide / unhide / delete / prune / trash ---
    "Hides a session (or a whole workspace) without deleting it.":
        "Esconde uma sessão (ou um workspace inteiro) sem apagar.",
    "Hidden sessions disappear from the list; see them with 'ast list --hidden'.":
        "Sessões ocultas somem da lista; veja-as com 'ast list --hidden'.",
    "Folder/project name or path to hide.": "Nome de pasta/projeto ou caminho a esconder.",
    "Shows a hidden session or workspace again.": "Mostra de volta uma sessão ou workspace oculto.",
    "Also works for sessions hidden by a workspace rule.":
        "Funciona também para sessões escondidas por uma regra de workspace.",
    "ID or alias of the session.": "ID ou apelido da sessão.",
    "Workspace to show again.": "Workspace a reexibir.",
    "Shows everything again.": "Reexibe tudo.",
    "Removes a session from favorites or deletes it from disk (via the trash).":
        "Desfavorita ou exclui uma sessão do disco (via lixeira).",
    "Without options: only removes it from favorites.\n--purge: moves the history to the trash (restorable for 30 days).\n"
    "--permanent: deletes it permanently.":
        "Sem opções: só remove dos favoritos.\n--purge: move o histórico para a lixeira (restaurável por 30 dias).\n"
        "--permanent: apaga definitivamente.",
    "only removes it from favorites": "só desfavorita",
    "goes to the trash": "vai para a lixeira",
    "undoes it": "desfaz",
    "Deletes from disk (goes to the trash).": "Exclui do disco (vai para a lixeira).",
    "Deletes permanently, without the trash.": "Apaga definitivamente, sem lixeira.",
    "Does not ask for confirmation.": "Não pede confirmação.",
    "Batch cleanup with preview (goes to the trash).": "Limpeza em lote com prévia (vai para a lixeira).",
    "Selects sessions that match ALL the given criteria, shows the preview with the disk space\n"
    "used and asks for confirmation. Favorites are never included (unless you use --include-saved).":
        "Seleciona sessões que atendem a TODOS os critérios informados, mostra a prévia com o espaço\n"
        "ocupado e pede confirmação. Favoritas nunca entram (a menos que use --include-saved).",
    "Older than (e.g. 90d, 12w, 6m, 1y).": "Mais antigas que (ex.: 90d, 12w, 6m, 1y).",
    "Bot/automation sessions.": "Sessões de bots/automações.",
    "Hidden sessions.": "Sessões ocultas.",
    "Sessions with at most 1 message of yours.": "Sessões com no máximo 1 mensagem sua.",
    "Only this project/folder.": "Só deste projeto/pasta.",
    "Includes favorites.": "Inclui favoritas.",
    "Only shows the preview.": "Só mostra a prévia.",
    "Trash: lists, restores or empties deleted sessions.": "Lixeira: lista, restaura ou esvazia sessões excluídas.",
    "Deleted sessions stay in the trash for 30 days before being deleted for good.":
        "Sessões excluídas ficam 30 dias na lixeira antes de serem apagadas de vez.",
    "Action (default: list).": "Ação (padrão: list).",
    "ID (or its beginning) to restore.": "ID (ou começo) para restaurar.",
    "Does not ask for confirmation when emptying.": "Não pede confirmação ao esvaziar.",
    # --- parser: config / update / install / import-legacy ---
    "Shows/changes preferences (default tool, bots, auto-update, language...).":
        "Mostra/altera preferências (ferramenta padrão, bots, auto-update, idioma...).",
    "Without options, shows the current configuration and the detected tools.":
        "Sem opções, mostra a configuração atual e as ferramentas detectadas.",
    "The interface language can also be chosen per run with the AST_LANG environment variable\n"
    "(e.g. AST_LANG=en ast list), which takes precedence over the saved setting.":
        "O idioma da interface também pode ser escolhido a cada execução com a variável de ambiente AST_LANG\n"
        "(ex.: AST_LANG=en ast list), que tem prioridade sobre a configuração salva.",
    "Sets the default tool": "Define a ferramenta padrão",
    "Automatic mode (shows every tool).": "Modo automático (mostra todas as ferramentas).",
    "Keeps every tool in the list even when setting a default one.":
        "Mantém todas as ferramentas na lista mesmo definindo uma padrão.",
    "Path of the Git clone (GitHub or Gerrit) used by auto-update.":
        "Caminho do clone Git (GitHub ou Gerrit) usado pelo auto-update.",
    "Update channel.": "Canal de atualização.",
    "Hides a workspace/folder.": "Esconde um workspace/pasta.",
    "Shows a workspace/folder again.": "Reexibe um workspace/pasta.",
    "Shows every session and workspace again.": "Reexibe todas as sessões e workspaces.",
    "on = hides bots/automations; off = shows them.": "on = esconde bots/automações; off = mostra.",
    "Automatic update on every run.": "Atualização automática a cada execução.",
    "Treats a workspace as a bot.": "Trata um workspace como bot.",
    "Interface language (auto = follows the system). The AST_LANG environment variable overrides it.":
        "Idioma da interface (auto = segue o sistema). A variável de ambiente AST_LANG tem prioridade.",
    "Updates ast now (git) and shows the active channel.": "Atualiza o ast agora (git) e mostra o canal ativo.",
    "ast already updates itself on every run; use this to force it and see details.":
        "O ast já se atualiza sozinho a cada execução; use isto para forçar e ver detalhes.",
    "Forces a channel.": "Força um canal.",
    "Installs the 'ast' and 'aisessiontool' commands in the PATH.":
        "Instala os comandos 'ast' e 'aisessiontool' no PATH.",
    "Use it from the zip: python3 aisessiontool.zip install": "Use a partir do zip: python3 aisessiontool.zip install",
    "Default tool": "Ferramenta padrão",
    "Imports old sessions from ~/.gemini-sessions.": "Importa sessões antigas de ~/.gemini-sessions.",
    "Migration from the old format.": "Migração do formato antigo.",
}
