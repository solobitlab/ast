"""pt-BR translations (docs: quick start, TUI help, release notes)."""

MESSAGES = {
    """\
aisessiontool (ast) — find, resume and organize your AI conversations
=====================================================================

ast gathers the sessions from Gemini CLI, Claude Code and Antigravity (agy)
in one place and reopens each conversation IN THE ORIGINAL project folder,
from any directory in the terminal.

GETTING STARTED
  ast                         Opens the visual panel (arrows to move, Enter resumes).
  ast list                    Lists recent sessions, numbered.
  ast resume 3                Resumes session #3 from the list, in the right folder.
  ast save "nice name"        Bookmarks the latest session in the current folder with a nickname.

FIND A CONVERSATION
  ast list webapp             Filters by nickname, project, tag, model or ID.
  ast grep "error 503"        Searches the CONTENT of all conversations and shows the excerpt.
  ast info 3                  Details: model, tokens, cost, branch, changed files.

UNDERSTAND YOUR USAGE
  ast stats                   Last 30 days at a glance: tokens, estimated cost, models, projects.
  ast stats --days 7          Just the last week  (--all for the whole history).
  ast list --sort cost        Most expensive sessions first  (--sort tokens | date).

TAKE THE CONVERSATION FURTHER
  ast export 3                Writes the conversation as Markdown (for a ticket, wiki or review).
  ast handoff 3 --to claude   Continues the session in ANOTHER tool: ast builds a summary
                              (goal, files, last messages) and opens the chosen tool
                              in the project folder with that context already loaded.

ORGANIZE AND CLEAN UP
  ast hide 3                  Hides it from the list (without deleting).   ast unhide 3  undoes it.
  ast delete 3 --purge        Deletes it from disk — it goes to the TRASH for 30 days.
  ast trash                   Shows the trash.   ast trash restore <id>  undoes the deletion.
  ast prune --older-than 90d  Preview of what would be cleaned; confirm to move it to the trash.

UPDATES
  ast updates itself on every run.
  ast release-notes           What changed in this version  (--all: full history).
  ast update                  Forces a check for a new version and shows the channel.

TIPS
  • Numbers (#) always refer to the `ast list` list (without filters).
  • You can also use the ID (or just its beginning, e.g. 3fa2c1) or the nickname.
  • Costs are ESTIMATES based on public API prices. Subscriptions (Claude Pro/Max,
    Gemini Code Assist) are not billed per token. To add or adjust prices, edit
    ~/.aisessiontool/settings.json, key "pricing", for example:
        "pricing": {"gemini-3.8-flash": {"input": 1.5, "output": 9.0, "cache_read": 0.15}}
    (US$ per 1 million tokens; the key matches the beginning of the model name).
  • ast updates itself on every run (GitHub or Gerrit). To turn it off: ast config --auto-update off
  • Interface language: ast config --language pt-BR   (en | pt-BR | auto)
  • Help for any command: ast <command> -h   (e.g. ast prune -h)
""":
        """\
aisessiontool (ast) — encontre, retome e organize suas conversas de IA
======================================================================

O ast reúne as sessões do Gemini CLI, do Claude Code e do Antigravity (agy)
em um só lugar e reabre cada conversa NA PASTA ORIGINAL do projeto, de qualquer
diretório do terminal.

PRIMEIROS PASSOS
  ast                         Abre o painel visual (setas para navegar, Enter retoma).
  ast list                    Lista as sessões recentes, numeradas.
  ast resume 3                Retoma a sessão nº 3 da lista, na pasta certa.
  ast save "nome legal"       Favorita a sessão mais recente da pasta atual com um apelido.

ACHAR UMA CONVERSA
  ast list webapp             Filtra por apelido, projeto, tag, modelo ou ID.
  ast grep "erro 503"         Procura no CONTEÚDO de todas as conversas e mostra o trecho.
  ast info 3                  Detalhes: modelo, tokens, custo, branch, arquivos alterados.

ENTENDER O USO
  ast stats                   Painel dos últimos 30 dias: tokens, custo estimado, modelos, projetos.
  ast stats --days 7          Só a última semana  (--all para todo o histórico).
  ast list --sort cost        Sessões mais caras primeiro  (--sort tokens | date).

LEVAR A CONVERSA ADIANTE
  ast export 3                Gera um Markdown da conversa (para ticket, wiki ou revisão).
  ast handoff 3 --to claude   Continua a sessão em OUTRA ferramenta: o ast monta um resumo
                              (objetivo, arquivos, últimas mensagens) e abre a ferramenta
                              escolhida na pasta do projeto já com esse contexto.

ORGANIZAR E LIMPAR
  ast hide 3                  Esconde da lista (sem apagar).   ast unhide 3  desfaz.
  ast delete 3 --purge        Exclui do disco — vai para a LIXEIRA por 30 dias.
  ast trash                   Mostra a lixeira.   ast trash restore <id>  desfaz a exclusão.
  ast prune --older-than 90d  Prévia do que seria limpo; confirme para mover à lixeira.

ATUALIZAÇÕES
  O ast se atualiza sozinho a cada execução.
  ast release-notes           O que mudou nesta versão  (--all: histórico completo).
  ast update                  Força a busca por versão nova e mostra o canal.

DICAS
  • Números (#) sempre se referem à lista do `ast list` (sem filtros).
  • Você também pode usar o ID (ou só o começo dele, ex.: 3fa2c1) ou o apelido.
  • Custos são ESTIMATIVAS pelo preço público de API. Assinaturas (Claude Pro/Max,
    Gemini Code Assist) não cobram por token. Para cadastrar/ajustar preços, edite
    ~/.aisessiontool/settings.json, chave "pricing", por exemplo:
        "pricing": {"gemini-3.8-flash": {"input": 1.5, "output": 9.0, "cache_read": 0.15}}
    (US$ por 1 milhão de tokens; a chave casa pelo começo do nome do modelo).
  • O ast se atualiza sozinho a cada execução (GitHub ou Gerrit). Desligar: ast config --auto-update off
  • Idioma da interface: ast config --language en   (pt-BR | en | auto)
  • Ajuda de qualquer comando: ast <comando> -h   (ex.: ast prune -h)
""",
    """\
[b]Navigation[/b]
  [b]↑ ↓[/b]        Move in the list          [b]Tab[/b] / [b]↓[/b]  Leave the search for the list
  [b]Enter[/b]      Resume the session in the original project folder
  [b]Typing[/b]     Filters by nickname, project, tag, model or ID (with focus on the search)
  [b]Ctrl+F[/b]     Search the CONTENT of conversations (shows the matching excerpt)

[b]Selected session[/b]
  [b]s[/b]  Bookmark / edit nickname, tags and notes          [b]d[/b]  Remove bookmark
  [b]e[/b]  Export to Markdown                                [b]c[/b]  Copy the ID
  [b]o[/b]  Continue in another tool (Gemini ↔ Claude ↔ agy)
  [b]t[/b]  Change the tool used to resume
  [b]h[/b]  Hide / show again                                 [b]w[/b]  Hide / show the workspace
  [b]x[/b]  Delete from disk (goes to the trash for 30 days; undo: ast trash restore <id>)

[b]Overview[/b]
  [b]S[/b]  Usage statistics (tokens, estimated cost, models, projects)
  [b]F2[/b] or [b]n[/b]  Release notes (what changed) — available at any time
  [b]f[/b]  Filter by tool (All → Claude → Gemini → agy)
  [b]b[/b]  Show / hide sessions from bots and automations
  [b]H[/b]  Show only hidden sessions                         [b]r[/b]  Reload from disk
  [b]?[/b] or [b]F1[/b]  This help                                   [b]q[/b] / [b]Esc[/b]  Quit

[dim]Letter shortcuts work with focus on the LIST (Tab or ↓ leave the search).
With focus on the search, Esc clears the text; with a content filter active, Esc removes the filter.
Costs are estimates based on public API prices. Full guide in the terminal: ast guide[/dim]
""":
        """\
[b]Navegação[/b]
  [b]↑ ↓[/b]        Mover na lista            [b]Tab[/b] / [b]↓[/b]  Sai da busca para a lista
  [b]Enter[/b]      Retomar a sessão na pasta original do projeto
  [b]Digitar[/b]    Filtra por apelido, projeto, tag, modelo ou ID (com o foco na busca)
  [b]Ctrl+F[/b]     Buscar no CONTEÚDO das conversas (mostra o trecho encontrado)

[b]Sessão selecionada[/b]
  [b]s[/b]  Favoritar / editar apelido, tags e anotações     [b]d[/b]  Desfavoritar
  [b]e[/b]  Exportar para Markdown                            [b]c[/b]  Copiar o ID
  [b]o[/b]  Continuar em outra ferramenta (Gemini ↔ Claude ↔ agy)
  [b]t[/b]  Trocar a ferramenta usada para retomar
  [b]h[/b]  Ocultar / mostrar de volta                         [b]w[/b]  Ocultar / mostrar o workspace
  [b]x[/b]  Excluir do disco (vai para a lixeira por 30 dias; desfazer: ast trash restore <id>)

[b]Visão geral[/b]
  [b]S[/b]  Estatísticas de uso (tokens, custo estimado, modelos, projetos)
  [b]F2[/b] ou [b]n[/b]  Novidades da versão (o que mudou) — disponível a qualquer momento
  [b]f[/b]  Filtrar por ferramenta (Todas → Claude → Gemini → agy)
  [b]b[/b]  Mostrar / esconder sessões de bots e automações
  [b]H[/b]  Ver só as sessões ocultas                           [b]r[/b]  Recarregar do disco
  [b]?[/b] ou [b]F1[/b]  Esta ajuda                                  [b]q[/b] / [b]Esc[/b]  Sair

[dim]Atalhos de letra funcionam com o foco na LISTA (Tab ou ↓ saem da busca).
Com o foco na busca, Esc limpa o texto; com filtro de conteúdo ativo, Esc remove o filtro.
Custos são estimativas pelo preço público de API. Guia completo no terminal: ast guide[/dim]
""",
    'v{version}  ·  {date}':
        'v{version}  ·  {date}',
    '✨ New':
        '✨ Novidades',
    '🔧 Improvements':
        '🔧 Melhorias',
    '🐛 Fixes':
        '🐛 Correções',
    'Upgrading old installs with the team package is now safe.':
        'Atualizar instalações antigas com o pacote do time ficou seguro.',
    'Installing the package over an old version sets the update channel back to automatic (Gerrit), even if the old version had saved another channel.':
        'Instalar o pacote por cima de uma versão antiga volta o canal de atualização para o automático (Gerrit), mesmo que a versão antiga tivesse gravado outro canal.',
    'Automatic update never switches ast to a branch that does not contain it; it warns and keeps the current version.':
        'A atualização automática nunca troca o ast por um ramo que não o contém; ela avisa e mantém a versão atual.',
    'All commands in English.':
        'Todos os comandos em inglês.',
    'Commands standardized in English: `ast guide` (was `ast guia`) and `ast release-notes` (was `ast novidades`), with `--all` and `--version`. The old names still work.':
        'Comandos padronizados em inglês: `ast guide` (era `ast guia`) e `ast release-notes` (era `ast novidades`), com `--all` e `--version`. Os nomes antigos continuam funcionando.',
    'Release notes inside ast itself.':
        'Notas de versão dentro do próprio ast.',
    'Release notes: `ast release-notes` in the terminal or F2 in the panel (at any time) shows what changed; `ast release-notes --all` shows the full history.':
        'Novidades da versão: `ast release-notes` no terminal ou F2 no painel (a qualquer momento) mostra o que mudou; `ast release-notes --all` mostra o histórico completo.',
    'After an automatic update, the panel shows the release notes once, on its own.':
        'Depois de uma atualização automática, o painel mostra as novidades uma vez, sozinho.',
    'In the terminal, a discreet line tells you when ast was updated to a new version.':
        'No terminal, uma linha discreta avisa quando o ast foi atualizado para uma versão nova.',
    'Installation package for the team and reliable updates on slow networks.':
        'Pacote de instalação para o time e atualização confiável em redes lentas.',
    'Installation package for the team (ast-instalador): unzip it, run the installer and you are done — from then on every `ast` updates itself from Gerrit.':
        'Pacote de instalação para o time (ast-instalador): descompacte, rode o instalador e pronto — daí em diante cada `ast` se atualiza sozinho pelo Gerrit.',
    'On slow networks, the check for a new version continues in the background without delaying ast; the new version takes effect on the next run.':
        'Em redes lentas, a busca por versão nova continua em segundo plano sem atrasar o ast; a versão nova entra na execução seguinte.',
    'Immediate network or access failures no longer trigger background checks.':
        'Falhas imediatas de rede ou de acesso não disparam mais buscas em segundo plano.',
    'The installer handles folders left by interrupted installs.':
        'O instalador lida com pastas de instalações interrompidas.',
    'Claude Code, usage and cost per session, content search, trash and automatic update.':
        'Claude Code, uso e custo por sessão, busca no conteúdo, lixeira e atualização automática.',
    'Support for Claude Code, in addition to Gemini CLI and Antigravity (agy).':
        'Suporte ao Claude Code, além do Gemini CLI e do Antigravity (agy).',
    'Model, tokens and estimated cost per session (`ast list`, `ast info`, panel); `--model` and `--sort cost|tokens`.':
        'Modelo, tokens e custo estimado por sessão (`ast list`, `ast info`, painel); `--model` e `--sort cost|tokens`.',
    '`ast stats`: usage by tool, model, project and day (S key).':
        '`ast stats`: consumo por ferramenta, modelo, projeto e dia (tecla S).',
    '`ast grep`: searches the content of all conversations (Ctrl+F).':
        '`ast grep`: busca no conteúdo de todas as conversas (Ctrl+F).',
    '`ast export`: exports the conversation to Markdown (e key).':
        '`ast export`: exporta a conversa para Markdown (tecla e).',
    '`ast handoff --to <tool>`: continues the session in another AI with a context summary (o key).':
        '`ast handoff --to <ferramenta>`: continua a sessão em outra IA com um resumo de contexto (tecla o).',
    'Session git branch vs. current branch (warning when resuming), changed files and lines.':
        'Branch git da sessão x branch atual (aviso ao retomar), arquivos e linhas alterados.',
    'Trash: deletions are kept for 30 days and can be undone (`ast trash restore`); `ast prune` cleans up in bulk with a preview.':
        'Lixeira: exclusões ficam 30 dias e podem ser desfeitas (`ast trash restore`); `ast prune` limpa em lote com prévia.',
    'Automatic update on every run (GitHub or Gerrit).':
        'Atualização automática a cada execução (GitHub ou Gerrit).',
    '`ast guide`: quick guide; shortcuts screen in the panel (F1).':
        '`ast guide`: guia rápido; tela de atalhos no painel (F1).',
    'Help with examples for every command (`ast <command> -h`).':
        'Ajuda com exemplos em todos os comandos (`ast <comando> -h`).',
    'Panel with details organized into Usage, Code, Conversation and What to do; leaner footer.':
        'Painel com detalhes organizados em Uso, Código, Conversa e O que fazer; rodapé mais enxuto.',
    'List numbers (#) work in every command.':
        'Números da lista (#) funcionam em todos os comandos.',
    'Enter on the deletion prompt resumed the session instead of deleting it.':
        'Enter no aviso de exclusão retomava a sessão em vez de excluir.',
    'Some sessions could not be deleted.':
        'Algumas sessões não podiam ser excluídas.',
    'Bookmarks hidden by a workspace rule did not come back with h.':
        'Favoritas ocultas por regra de workspace não voltavam com h.',
    'Hide sessions and workspaces, bot filter and update.':
        'Ocultar sessões e workspaces, filtro de bots e atualização.',
    'Hide/show sessions (h, H) and whole workspaces (w).':
        'Ocultar/mostrar sessões (h, H) e workspaces inteiros (w).',
    'Filter for sessions from bots and automations (b).':
        'Filtro de sessões de bots e automações (b).',
    'Delete from disk with confirmation (x) and `ast update`.':
        'Exclusão do disco com confirmação (x) e `ast update`.',
    'Faster startup with a session cache and faster installation on shared build servers.':
        'Abertura mais rápida com cache de sessões e instalação acelerada em servidores de build compartilhados.',
    "Language support, improvements and bug fixes.": "Suporte a idiomas, melhorias e correção de bugs.",
    "Language support: the interface can be in English or Portuguese (`ast config --language`).":
        "Suporte a idiomas: a interface pode ser em português ou inglês (`ast config --language`).",
    "General improvements.": "Melhorias gerais.",
    "Bug fixes.": "Correção de bugs.",
    "Installation and update improvements.": "Melhorias na instalação e na atualização.",
    "Installation package improvements.": "Melhorias no pacote de instalação.",
}
