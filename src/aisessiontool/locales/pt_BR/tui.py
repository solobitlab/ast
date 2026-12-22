"""pt-BR translations (tui)."""

MESSAGES = {
    # --- tui/app.py: relative time ---
    "now": "agora",
    "{n}s ago": "há {n}s",
    "{n}m ago": "há {n}m",
    "{n}h ago": "há {n}h",
    "{n}d ago": "há {n}d",
    "yesterday": "ontem",
    "today": "hoje",
    "%Y-%m-%d": "%d/%m/%Y",
    # --- tui/app.py: footer bindings ---
    "Resume": "Retomar",
    "Favorite": "Favoritar",
    "Other AI": "Outra IA",
    "Search content": "Buscar conteúdo",
    "Stats": "Stats",
    "Delete": "Excluir",
    "Help": "Ajuda",
    "What's new": "Novidades",
    "Export": "Exportar",
    "Hide": "Ocultar",
    "Hide WS": "Ocultar WS",
    "Show Hidden": "Ver Ocultas",
    "Unfavorite": "Desfavoritar",
    "Tool Filter": "Filtro Tool",
    "Bots": "Bots",
    "Copy ID": "Copiar ID",
    "Reload": "Recarregar",
    "Focus": "Foco",
    "Quit": "Sair",
    # --- tui/app.py: main screen ---
    "🔍 Filter by name, project, tag, model or ID   •   ↓ goes to the list   •   Ctrl+F content   •   F1 help":
        "🔍 Filtrar por nome, projeto, tag, modelo ou ID   •   ↓ vai para a lista   •   Ctrl+F conteúdo   •   F1 ajuda",
    "[#60a5fa]All[/#60a5fa]": "[#60a5fa]Todas[/#60a5fa]",
    "[#22c55e]Bots: Hidden[/#22c55e]": "[#22c55e]Bots: Ocultos[/#22c55e]",
    "[#94a3b8]Bots: Visible[/#94a3b8]": "[#94a3b8]Bots: Visíveis[/#94a3b8]",
    " • [#ef4444]Hidden[/#ef4444]": " • [#ef4444]Ocultas[/#ef4444]",
    ' • [#fbbf24]Content: "{query}"[/#fbbf24]': ' • [#fbbf24]Conteúdo: "{query}"[/#fbbf24]',
    "[dim italic]No hidden sessions. Press H to go back to the normal list.[/dim italic]":
        "[dim italic]Nenhuma sessão oculta. Pressione H para voltar à lista normal.[/dim italic]",
    '[dim italic]Nothing found in the content for "{query}". Ctrl+F to search again; empty Ctrl+F clears.[/dim italic]':
        '[dim italic]Nada encontrado no conteúdo para "{query}". Ctrl+F para buscar de novo; Ctrl+F vazio limpa.[/dim italic]',
    "[dim italic]No session matches the filter. Clear the text or try Ctrl+F (content search).[/dim italic]":
        "[dim italic]Nenhuma sessão casa com o filtro. Apague o texto ou tente Ctrl+F (busca no conteúdo).[/dim italic]",
    "[dim italic]No {tool} sessions. Press f to change the tool filter.[/dim italic]":
        "[dim italic]Nenhuma sessão do {tool}. Pressione f para trocar o filtro de ferramenta.[/dim italic]",
    "[dim italic]No sessions found. Use Gemini CLI, Claude Code or agy in some project and come back here.[/dim italic]":
        "[dim italic]Nenhuma sessão encontrada. Use o Gemini CLI, Claude Code ou agy em algum projeto e volte aqui.[/dim italic]",
    " [bold red][HIDDEN][/bold red]": " [bold red][OCULTA][/bold red]",
    # --- tui/app.py: details card ---
    "[dim italic]Select a session to see its details.[/dim italic]\n\n"
    "[dim]Press [b]?[/b] to see all shortcuts.[/dim]":
        "[dim italic]Selecione uma sessão para ver os detalhes.[/dim italic]\n\n"
        "[dim]Pressione [b]?[/b] para ver todos os atalhos.[/dim]",
    "★ Favorite": "★ Favorita",
    "⚡ Recent": "⚡ Recente",
    " [bold red](HIDDEN)[/bold red]": " [bold red](OCULTA)[/bold red]",
    "[dim]no tags[/dim]": "[dim]sem tags[/dim]",
    "[dim]• updated {when}[/dim]": "[dim]• atualizada {when}[/dim]",
    "[bold red]⚠ Hidden from the active list — press h to show it again.[/bold red]":
        "[bold red]⚠ Oculta da lista ativa — pressione h para mostrá-la de volta.[/bold red]",
    "[b #60a5fa]Usage[/b #60a5fa]": "[b #60a5fa]Uso[/b #60a5fa]",
    "  Model:  [white]{model}[/white]": "  Modelo:  [white]{model}[/white]",
    "  Tokens:  [white]{total}[/white] [dim](input {input} · output {output} · cache {cache})[/dim]":
        "  Tokens:  [white]{total}[/white] [dim](entrada {input} · saída {output} · cache {cache})[/dim]",
    "  Cost*:  [#a3e635]{cost}[/#a3e635] [dim](estimate from API pricing)[/dim]":
        "  Custo*:  [#a3e635]{cost}[/#a3e635] [dim](estimativa pelo preço de API)[/dim]",
    "  [dim]No model/token data for this session (agy does not record tokens).[/dim]":
        "  [dim]Sem dados de modelo/tokens para esta sessão (o agy não registra tokens).[/dim]",
    "[b #60a5fa]Code[/b #60a5fa]": "[b #60a5fa]Código[/b #60a5fa]",
    "  Folder:   [cyan]{path}[/cyan]": "  Pasta:   [cyan]{path}[/cyan]",
    "  Branch:  session [white]{branch}[/white]": "  Branch:  sessão [white]{branch}[/white]",
    " · current [white]{branch}[/white]": " · atual [white]{branch}[/white]",
    "  [bold yellow]⚠ different[/bold yellow]": "  [bold yellow]⚠ diferente[/bold yellow]",
    "  Files: [white]{count}[/white] changed, [green]+{added}[/green] / [red]-{removed}[/red] lines":
        "  Arquivos: [white]{count}[/white] alterado(s), [green]+{added}[/green] / [red]-{removed}[/red] linhas",
    "    [dim]… and {count} more (see with: ast info {short_id})[/dim]":
        "    [dim]… e mais {count} (veja com: ast info {short_id})[/dim]",
    "[b #60a5fa]Conversation[/b #60a5fa]": "[b #60a5fa]Conversa[/b #60a5fa]",
    "  Your messages: {count}   Tags: {tags}": "  Mensagens suas: {count}   Tags: {tags}",
    "(no message recorded)": "(nenhuma mensagem registrada)",
    "  [dim]First:[/dim] {text}": "  [dim]Primeira:[/dim] {text}",
    "  [dim]Last:[/dim]   {text}": "  [dim]Última:[/dim]   {text}",
    "  [dim]Notes:[/dim] {text}": "  [dim]Anotações:[/dim] {text}",
    "[b #60a5fa]What to do[/b #60a5fa]": "[b #60a5fa]O que fazer[/b #60a5fa]",
    "  [b]Enter[/b] resume  [dim]({command})[/dim]": "  [b]Enter[/b] retomar  [dim]({command})[/dim]",
    "  [b]o[/b] continue in another AI · [b]e[/b] export .md · [b]s[/b] favorite · [b]x[/b] delete":
        "  [b]o[/b] continuar em outra IA · [b]e[/b] exportar .md · [b]s[/b] favoritar · [b]x[/b] excluir",
    # --- tui/app.py: notifications ---
    "Session '{name}' saved to favorites successfully!": "Sessão '{name}' salva nos favoritos com sucesso!",
    "Saved": "Salvo",
    "Session tool changed to {tool}": "Ferramenta da sessão alterada para {tool}",
    "Antigravity (AGY) only": "Apenas Antigravity (AGY)",
    "Gemini CLI only": "Apenas Gemini CLI",
    "Claude Code only": "Apenas Claude Code",
    "All (Gemini + Claude + AGY)": "Todas (Gemini + Claude + AGY)",
    "Showing: {label}": "Exibindo: {label}",
    "Tool filter": "Filtro de Ferramenta",
    "ID {short_id} copied!": "ID {short_id} copiado!",
    "This session is not in the favorites.": "Esta sessão não está nos favoritos.",
    "Session '{name}' removed from favorites.": "Sessão '{name}' removida dos favoritos.",
    "Removed": "Removido",
    " (exception to the hidden workspace '{rules}'; use 'w' to show the whole workspace again)":
        " (exceção ao workspace oculto '{rules}'; use 'w' para reexibir o workspace inteiro)",
    "Session '{name}' restored to the active list{extra}.": "Sessão '{name}' restaurada para a lista ativa{extra}.",
    "Unhidden": "Desocultada",
    "Session '{name}' HIDDEN from the list. (Press H to see hidden ones)":
        "Sessão '{name}' OCULTADA da lista. (Pressione H para ver ocultas)",
    "Hidden": "Ocultada",
    "This session has no associated workspace.": "Esta sessão não possui workspace associado.",
    "Workspace(s) {rules} restored to the active list.": "Workspace(s) {rules} restaurado(s) para a lista ativa.",
    "Workspace Unhidden": "Workspace Desocultado",
    "All sessions of workspace '{name}' were hidden.": "Todas as sessões do workspace '{name}' foram ocultadas.",
    "Workspace Hidden": "Workspace Ocultado",
    "Showing only HIDDEN sessions. Press 'h' to restore one or 'H' to go back.":
        "Exibindo apenas sessões OCULTADAS. Pressione 'h' para restaurar alguma ou 'H' para voltar.",
    "Hidden Mode": "Modo Ocultas",
    "Showing the normal list of active sessions.": "Exibindo lista normal de sessões ativas.",
    "Normal Mode": "Modo Normal",
    "Deletion Complete": "Exclusão Concluída",
    "Deletion Error": "Erro na Exclusão",
    "Bots and automations were HIDDEN from the list.": "Bots e automações foram OCULTADOS da lista.",
    "Bots and automations are now VISIBLE in the list.": "Bots e automações agora estão VISÍVEIS na lista.",
    "Bot Filter": "Filtro de Bots",
    "Sessions reloaded from disk successfully!": "Sessões recarregadas do disco com sucesso!",
    "Updated": "Atualizado",
    # --- tui/app.py: help, release notes, stats, search, export ---
    "Welcome to ast — panel shortcuts": "Bem-vindo ao ast — atalhos do painel",
    "Panel shortcuts": "Atalhos do painel",
    "[b]This screen only shows the first time.[/b] Reopen it any time with [b]?[/b] or [b]F1[/b].\n\n":
        "[b]Esta tela aparece só na primeira vez.[/b] Reabra quando quiser com [b]?[/b] ou [b]F1[/b].\n\n",
    "No notes for v{version}.": "Sem notas para a v{version}.",
    "\n\n[dim]Full history in the terminal: ast release-notes --all[/dim]":
        "\n\n[dim]Histórico completo no terminal: ast release-notes --all[/dim]",
    "ast updated to v{version} — what's new": "ast atualizado para v{version} — novidades",
    "What's new in v{version}": "Novidades da v{version}",
    "Calculating statistics...": "Calculando estatísticas...",
    "\n\nIn the terminal: ast stats --days 7 | --all | --json": "\n\nNo terminal: ast stats --days 7 | --all | --json",
    "Could not compute the statistics: {error}": "Não foi possível calcular as estatísticas: {error}",
    "Usage over the last 30 days": "Uso dos últimos 30 dias",
    "Content filter removed.": "Filtro de conteúdo removido.",
    "Search": "Busca",
    '{count} session(s) mention "{query}". Esc clears the filter.':
        '{count} sessão(ões) mencionam "{query}". Esc limpa o filtro.',
    "Content search": "Busca no conteúdo",
    "Exported to {path}": "Exportada para {path}",
    "Export failed: {error}": "Falha ao exportar: {error}",
    # --- tui/widgets.py ---
    "Cancel": "Cancelar",
    "Next": "Próximo",
    "Previous": "Anterior",
    "Close": "Fechar",
    "Save": "Salvar",
    "★ Save Session to Favorites": "★ Salvar Sessão nos Favoritos",
    "Alias / Friendly Name:": "Apelido / Nome Amigável:",
    "e.g. RCA for bug IKSWW-1234, Pipeline refactoring...": "Ex: RCA do Bug IKSWW-1234, Refatoração Pipeline...",
    "Tags (comma-separated):": "Tags (separadas por vírgula):",
    "e.g. #bug, #camera, #release": "Ex: #bug, #camera, #release",
    "Default Tool (gemini, claude or agy):": "Ferramenta Padrão (gemini, claude ou agy):",
    "gemini, claude or agy": "gemini, claude ou agy",
    "Description / Notes:": "Descrição / Anotações:",
    "Short summary of what was done in this session...": "Breve resumo do que foi feito nesta sessão...",
    "🗑  Delete Session from Disk": "🗑  Excluir Sessão do Disco",
    "Session: [bold white]{name}[/bold white] ({short_id}) \\[{tool}]":
        "Sessão: [bold white]{name}[/bold white] ({short_id}) \\[{tool}]",
    "Project: [cyan]{project}[/cyan]": "Projeto: [cyan]{project}[/cyan]",
    "This conversation's history leaves Gemini/Claude/agy and goes to the [bold]ast trash[/bold],\n"
    "where it stays for 30 days. To undo: [bold]ast trash restore {short_id}[/bold]\n"
    "[dim]Tab/←/→ switch buttons • Enter confirms • Esc cancels[/dim]":
        "O histórico desta conversa sai do Gemini/Claude/agy e vai para a [bold]lixeira do ast[/bold],\n"
        "onde fica por 30 dias. Para desfazer: [bold]ast trash restore {short_id}[/bold]\n"
        "[dim]Tab/←/→ alterna os botões • Enter confirma • Esc cancela[/dim]",
    "Move to trash": "Mover para a lixeira",
    "📁 Hide Workspace / Folder": "📁 Ocultar Workspace / Pasta",
    "Workspace: [bold cyan]{name}[/bold cyan]": "Workspace: [bold cyan]{name}[/bold cyan]",
    "Path: [dim]{path}[/dim]": "Caminho: [dim]{path}[/dim]",
    "\nAll sessions belonging to this workspace will be [bold yellow]hidden from the main list[/bold yellow].\n"
    "You can view or restore them at any time in Hidden Mode ('H') or via the CLI.":
        "\nTodas as sessões pertencentes a este workspace serão [bold yellow]ocultadas da lista principal[/bold yellow].\n"
        "Você poderá visualizá-las ou restaurá-las a qualquer momento no Modo Ocultas ('H') ou via CLI.",
    "Hide Workspace": "Ocultar Workspace",
    "↑/↓ scroll • Esc closes": "↑/↓ rolam • Esc fecha",
    "🔎 Search conversation content": "🔎 Buscar no conteúdo das conversas",
    "Searches ALL messages (yours and the AI's), not just the name/first message.\n"
    "[dim]Enter searches • Esc cancels • empty search clears the filter[/dim]":
        "Procura em TODAS as mensagens (suas e da IA), não só no nome/primeira mensagem.\n"
        "[dim]Enter busca • Esc cancela • busca vazia limpa o filtro[/dim]",
    "e.g. timeout 503, function name, ticket...": "Ex.: timeout 503, nome de função, ticket...",
    "↪ Continue in another tool": "↪ Continuar em outra ferramenta",
    "Session: [bold white]{name}[/bold white] \\[{tool}]": "Sessão: [bold white]{name}[/bold white] \\[{tool}]",
    "ast builds a summary (goal, changed files, last messages), saves it to\n"
    "~/.aisessiontool/handoff/ and opens the chosen tool in the project folder,\n"
    "already asking it to read that context. The original session is not changed.\n"
    "[dim]Tab/←/→ switch • Enter picks • Esc cancels[/dim]":
        "O ast monta um resumo (objetivo, arquivos alterados, últimas mensagens), salva em\n"
        "~/.aisessiontool/handoff/ e abre a ferramenta escolhida na pasta do projeto,\n"
        "já pedindo para ela ler esse contexto. A sessão original não é alterada.\n"
        "[dim]Tab/←/→ alterna • Enter escolhe • Esc cancela[/dim]",
    " (not installed)": " (não instalado)",
}
