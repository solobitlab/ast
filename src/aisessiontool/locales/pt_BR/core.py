"""pt-BR translations (core): features, scanner, transcript, legacy, pricing."""

MESSAGES = {
    # --- features.py: utilities ---
    "Invalid age: '{text}'. Use, for example, 90d, 12w, 6m, 1y or 48h.":
        "Idade inválida: '{text}'. Use, por exemplo, 90d, 12w, 6m, 1y ou 48h.",

    # --- features.py: stats panel ---
    "last {days} days": "últimos {days} dias",
    "full history": "todo o histórico",
    "aisessiontool usage — {period}": "Uso do aisessiontool — {period}",
    "Sessions: {sessions}   Your messages: {messages}   Tokens: {tokens} (output {output}, cache {cache})":
        "Sessões: {sessions}   Mensagens suas: {messages}   Tokens: {tokens} (saída {output}, cache {cache})",
    "Estimated cost (API price): US$ {cost}": "Custo estimado (preço de API): US$ {cost}",
    "{tokens} tokens from models with no registered price": "{tokens} tokens de modelos sem preço cadastrado",
    "no price": "sem preço",
    "By tool": "Por ferramenta",
    "By model": "Por modelo",
    "By project (top 10)": "Por projeto (top 10)",
    "By day (last 14 with activity)": "Por dia (últimos 14 com atividade)",
    "Sessions that consumed the most (tokens)": "Sessões que mais consumiram (tokens)",
    "Costs are estimates based on public API prices (subscription plans are not charged per token).":
        "Custos são estimativas pelo preço público de API (planos por assinatura não cobram por token).",
    "Adjust/add prices in ~/.aisessiontool/settings.json, key \"pricing\" (see: ast guide).":
        "Ajuste/adicione preços em ~/.aisessiontool/settings.json, chave \"pricing\" (veja: ast guide).",

    # --- features.py: Markdown export ---
    "Field": "Campo",
    "Value": "Valor",
    "Tool": "Ferramenta",
    "Session ID": "Session ID",
    "Project": "Projeto",
    "Git branch": "Branch git",
    "Created at": "Criada em",
    "Updated at": "Atualizada em",
    "Your messages": "Mensagens suas",
    "Model": "Modelo",
    "input {input} · output {output} · cache {cache} · reasoning {reasoning}":
        "entrada {input} · saída {output} · cache {cache} · raciocínio {reasoning}",
    "Estimated cost": "Custo estimado",
    "Files changed": "Arquivos alterados",
    "{count} (+{added} / -{removed} lines)": "{count} (+{added} / -{removed} linhas)",
    "Notes": "Anotações",
    "Conversation": "Conversa",
    "{count} tool action(s)": "{count} ação(ões) de ferramenta",
    "…[truncated]": "…[truncado]",
    "You": "Você",
    "Exported by aisessiontool on {date}.": "Exportado pelo aisessiontool em {date}.",

    # --- features.py: handoff ---
    "I am continuing work started in another AI tool ({source}). "
    "Read the context file at {file} (goal, decisions, changed files and the latest messages). "
    "Then summarize the current state and the next step in up to 5 lines, and ask whether you may proceed before changing files.":
        "Estou continuando um trabalho iniciado em outra ferramenta de IA ({source}). "
        "Leia o arquivo de contexto em {file} (objetivo, decisões, arquivos alterados e as últimas mensagens). "
        "Depois, resuma em até 5 linhas o estado atual e o próximo passo, e pergunte se pode seguir antes de alterar arquivos.",
    "Context to continue the session: {name}": "Contexto para continuar a sessão: {name}",
    "Original session in **{source}** (`{session_id}`), continuing in **{target}**.":
        "Sessão original no **{source}** (`{session_id}`), continuando no **{target}**.",
    "Initial goal (first message)": "Objetivo inicial (primeira mensagem)",
    "Files changed in the original session": "Arquivos alterados na sessão original",
    "Last {count} messages": "Últimas {count} mensagens",
    "User": "Usuário",
    "AI ({tool})": "IA ({tool})",
    "Instructions": "Instruções",
    "- The project files are in the current directory; check their actual state before acting "
    "(the conversation above may be out of date).":
        "- Os arquivos do projeto estão no diretório atual; confira o estado real deles antes de agir "
        "(a conversa acima pode estar desatualizada).",
    "- Do not repeat work that is already done; continue from the last message.":
        "- Não repita trabalho já concluído; continue a partir da última mensagem.",

    # --- features.py: trash ---
    "Error moving {path} to the trash: {error}": "Erro ao mover {path} para a lixeira: {error}",
    "Already exists: {path}": "Já existe: {path}",
    "Session '{name}' ({short_id}) restored ({count} item(s)).":
        "Sessão '{name}' ({short_id}) restaurada ({count} item(ns)).",
    "Warnings:": "Avisos:",
    "Nothing in the trash matches '{query}'. See with: ast trash":
        "Nada na lixeira corresponde a '{query}'. Veja com: ast trash",

    # --- scanner.py ---
    "Error removing {path}: {error}": "Erro ao remover {path}: {error}",
    "Invalid session ID for deletion: '{sid}'": "ID de sessão inválido para exclusão: '{sid}'",
    "Session {short_id}: no file found on disk (removed from favorites/hidden).":
        "Sessão {short_id}: nenhum arquivo encontrado no disco (removida dos favoritos/ocultas).",
    "Session {short_id} permanently deleted ({count} item(s) removed).":
        "Sessão {short_id} excluída permanentemente ({count} item(ns) removido(s)).",
    "Session {short_id} moved to the trash ({count} item(s)). To undo: ast trash restore {short_id}":
        "Sessão {short_id} movida para a lixeira ({count} item(ns)). Para desfazer: ast trash restore {short_id}",

    # --- transcript.py ---
    "AI": "IA",

    # --- legacy.py ---
    "Error importing legacy sessions: {error}": "Erro ao importar sessões legadas: {error}",
}
