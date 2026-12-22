# 🚀 aisessiontool (`ast`)

<div align="center">

[![Python](https://img.shields.io/badge/Python-3.9%2B-blue?logo=python&logoColor=white)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/Platform-Linux%20%7C%20macOS%20%7C%20Windows-green?logo=linux&logoColor=white)](https://github.com/)
[![CLI & TUI](https://img.shields.io/badge/Interface-CLI%20%2B%20Textual%20TUI-purple)](https://textual.textualize.io/)

**Gerenciador inteligente, visual e multiplataforma de sessões para Gemini CLI, Claude Code e Antigravity (`agy`).**

[Recursos](#-recursos-principais) •
[Instalação](#-instalação-rápida) •
[Interface Visual (TUI)](#-interface-visual-tui) •
[Guia de Comandos (CLI)](#-guia-de-comandos-cli) •
[Arquitetura](#-como-funciona-por-debaixo-do-capô)

</div>

---

## 🧭 Comece por aqui (1 minuto)

```bash
ast guide                    # guia rápido no terminal (fluxos mais comuns)
ast                          # painel visual — F1 mostra todos os atalhos
ast list                     # lista numerada: modelo, tokens e custo estimado
ast resume 2                 # retoma a sessão nº 2 na pasta original do projeto
ast grep "erro 503"          # procura no CONTEÚDO de todas as conversas
ast stats                    # tokens e custo dos últimos 30 dias
ast handoff 2 --to claude    # continua a sessão nº 2 em outra IA
ast release-notes            # o que mudou nesta versão (--all: histórico)
ast <comando> -h             # ajuda e exemplos de qualquer comando
```

---

## 💡 Por que o `aisessiontool` existe?

Tanto o **Gemini CLI** quanto o **Antigravity (`agy`)** organizam conversas e históricos de chat atrelados ao diretório do projeto onde a sessão foi criada. No dia a dia de engenharia:

1. **Perda de Contexto:** Se você tentar retomar uma sessão de fora da pasta do projeto, o CLI perde referências essenciais como o arquivo de instruções (`GEMINI.md`), memórias privadas (`MEMORY.md`), variáveis de ambiente e o repositório Git associado.
2. **Histórico Disperso:** As sessões ficam salvas em arquivos brutos `.jsonl` em pastas internas com hashes crípticos, tornando difícil lembrar o que foi discutido em cada uma.
3. **Sessões Poluídas por Robôs:** Automações, cron jobs e pipelines de análise de código disparam execuções que poluem o histórico com dezenas de chats gerados por máquina.

O **`aisessiontool` (`ast`)** resolve tudo isso: ele unifica todo o histórico em um painel visual rápido, permite salvar sessões com apelidos e tags, filtra o ruído de bots e **retoma qualquer conversa no diretório exato de onde ela nasceu, a partir de qualquer lugar do terminal**.

---

## ✨ Recursos Principais

* 🖥️ **Interface Visual TUI Rica (Textual):**
  * **Painel Dividido:** Lista de sessões à esquerda com badges coloridos (`[GEMINI]` / `[AGY]`), estrelas de favoritos (`★`), nome do projeto e tempo relativo ("há 2h", "ontem").
  * **Preview em Tempo Real:** Veja no painel direito o caminho do projeto, branch git atual, quantidade de mensagens e o texto das primeiras e últimas interações antes mesmo de abrir.
  * **Busca Fuzzy Instantânea:** Filtre em milissegundos por apelido, ID, tag, pasta ou termo da conversa.
* ⚡ **Modo Linha de Comando Headless (Servidores e Automação):**
  * Comandos diretos e rápidos (`ast list`, `ast resume`, `ast save`, `ast delete`, `ast info`) para uso em scripts, CI ou via SSH remoto sem ambiente gráfico.
* 🔄 **Suporte a Gemini CLI, Claude Code e Antigravity (`agy`):**
  * Lê `~/.gemini/tmp`, `~/.claude/projects` (respeita `CLAUDE_CONFIG_DIR`) e os dados do agy em Linux, macOS e Windows.
  * Retoma com `gemini -r <id>`, `claude --resume <id>` ou `agy --conversation <id>` na pasta original.
  * Alterna a ferramenta com um toque (`t`) ou flag (`--gemini` / `--claude` / `--agy`).
* 📊 **Modelo, tokens e custo por sessão:** colunas `MODELO / TOKENS / CUSTO*` no `ast list`, detalhes no `ast info` e no painel, `--model` e `--sort cost|tokens`. Custos são *estimativas* pelo preço público de API (assinaturas não cobram por token) — veja [Preços](#-preços-e-estimativa-de-custo).
* 📈 **`ast stats`:** consumo por ferramenta, modelo, projeto e dia, e as sessões que mais gastaram (também na TUI, tecla `S`).
* 🔎 **Busca no conteúdo (`ast grep` / `Ctrl+F`):** procura em todas as mensagens, suas e da IA, e mostra o trecho.
* 📝 **`ast export`:** gera um Markdown da conversa com metadados (modelo, custo, arquivos alterados) para ticket, wiki ou revisão.
* ↪️ **`ast handoff`:** continua uma sessão em outra ferramenta (Gemini ↔ Claude ↔ agy) com um resumo de contexto pronto.
* 🌿 **Contexto de código:** branch git da sessão vs. branch atual (avisa ao retomar se mudou), arquivos e linhas alterados.
* 🧹 **Limpeza segura:** `ast prune` com prévia e tamanho em disco; exclusões vão para uma **lixeira** por 30 dias (`ast trash restore`).
* 🌐 **Idioma da interface:** português ou inglês (`ast config --language pt-BR|en|auto`); comandos e arquivos sempre em inglês.
* 📰 **Novidades da versão:** `ast release-notes` (F2 no painel, a qualquer momento) lista novidades, melhorias e correções; depois de uma atualização, o painel mostra as novidades uma vez, sozinho.
* ⬆️ **Atualização automática a cada execução:** atualiza o clone Git (GitHub ou Gerrit), instala o `aisessiontool.zip` novo e reinicia já na versão mais recente.
* 📁 **Restauração Contextual Automática:**
  * Detecta e navega para o diretório de contexto do projeto automaticamente antes de disparar o comando do CLI (`gemini -r <id>` ou `agy --conversation <id>`).
* 🤖 **Filtro Inteligente Anti-Bot:**
  * Oculta automaticamente execuções automáticas de crons/scripts de benchmark, mantendo seu histórico limpo para foco exclusivo no trabalho humano. Alterne a qualquer momento com a tecla `a`.
* 🛡️ **Resiliência Máxima & Portabilidade:**
  * O Core foi construído estritamente com a biblioteca padrão do Python. Se a biblioteca gráfica `textual` não estiver instalada em um servidor restrito, o utilitário ativa um menu interativo de texto limpo em vez de quebrar.
* 📦 **Instalação Descomplicada em 1 Comando (Zero Sudo / Zero Admin):**
  * Scripts prontos para Linux, macOS e Windows que criam um ambiente isolado e registram `aisessiontool` e o atalho `ast` no seu PATH.

---

## 👥 Pacote de Instalação para o Time

Para distribuir para outras pessoas, gere uma pasta zipada com instaladores de 1 clique:

```bash
python3 src/build_zipapp.py          # (se mudou o código) regera o aisessiontool.zip
git fetch github
python3 src/build_team_package.py --remote github --url https://github.com/<org>/<repo>.git
# gera dist/github/ast-installer-v<versão>.zip
```

O pacote traz um clone do ramo publicado (`main` no GitHub, `master` no Gerrit) com `origin` apontando para
a URL informada. Quem recebe só descompacta e roda `bash ast-installer/install.sh` (Linux/macOS) ou dá dois
cliques em `install.cmd` (Windows). O instalador copia o clone para `~/.aisessiontool/repo`, instala o `ast` e
liga o auto-update: daí em diante basta `ast`, que busca a origem a cada execução (em rede lenta, a busca segue
em segundo plano e a versão nova entra na execução seguinte). Sem acesso à origem, o `ast` funciona normalmente
e só não recebe versões novas — nunca trava pedindo senha.

Valores específicos de um ambiente ficam **fora do repositório** e entram no pacote na hora do build:
`--defaults arquivo.json` (configurações aplicadas na instalação, só as que o usuário ainda não definiu, ex.:
`bot_workspaces`) e `--env arquivo.env` (variáveis para o `install.sh`, ex.: `AST_PAYLOAD_DIR` para instalar o
zip num disco local mais rápido). Os fontes dos instaladores ficam em `src/team/`.

---

## ⚡ Modo Portátil: Rodar Imediatamente Sem Instalar (`.zip`)

Se você não quiser instalar dependências ou não puder modificar o sistema (ex: servidores compartilhados ou máquinas de colegas), o repositório já inclui o executável **`aisessiontool.zip`** 100% autossuficiente (todas as dependências como Textual e Rich estão embutidas nele).

Basta ter o **Python 3.9+** instalado na máquina:

### No Linux & macOS:
```bash
# Opção A: Executar diretamente sem instalar nada:
python3 aisessiontool.zip

# Opção B: Instalar permanentemente no PATH em 1 segundo:
python3 aisessiontool.zip install
```

### No Windows (PowerShell ou Prompt de Comando):
```powershell
# Opção A: Executar diretamente sem instalar:
python aisessiontool.zip

# Opção B: Instalar permanentemente no PATH:
python aisessiontool.zip install
```

> **Como compartilhar com um colega:**
> Basta enviar o arquivo `aisessiontool.zip` (por Teams, e-mail, Slack, pen-drive ou scp). Quem receber só precisa rodar `python3 aisessiontool.zip install` para ter o comando `ast` funcionando de qualquer pasta!

---

## 📥 Instalação Definitiva no Sistema (Recomendado)

A instalação definitiva cria os comandos globais **`aisessiontool`** e **`ast`** no seu terminal em um ambiente virtual isolado sem precisar de `sudo` ou privilégios de Administrador.

### Linux & macOS

```bash
# 1. Clone o repositório
git clone https://github.com/bitlabbr/aisessiontool.git ~/aisessiontool
cd ~/aisessiontool

# 2. Execute o instalador automatizado
chmod +x src/install.sh
./src/install.sh
```

O instalador criará um ambiente virtual isolado em `~/.aisessiontool/venv/` e linkará os comandos `aisessiontool` e `ast` em `~/.local/bin/`.

---

### Windows (PowerShell)

Abra o PowerShell (sem necessidade de privilégios de Administrador):

```powershell
# 1. Clone o repositório
git clone https://github.com/bitlabbr/aisessiontool.git $env:USERPROFILE\aisessiontool
cd $env:USERPROFILE\aisessiontool

# 2. Execute o instalador
.\src\install.ps1
```

O script criará o ambiente em `%USERPROFILE%\.aisessiontool\venv\` e registrará os wrappers `ast.cmd` e `aisessiontool.cmd` no PATH do usuário.

---

### Alternativa: Instalação via `pipx` ou `pip`

```bash
pipx install git+https://github.com/bitlabbr/aisessiontool.git
# ou localmente:
pipx install ./src
```

---

## 🖥️ Interface Visual (TUI)

Para abrir o dashboard interativo no terminal, execute sem parâmetros:

```bash
ast
# ou: aisessiontool
```

Na primeira vez, o painel abre com a tela de atalhos. Depois, **F1** (ou `?` com o foco na lista) reabre a ajuda.
O rodapé mostra só o essencial: `Enter Retomar · s Favoritar · o Outra IA · ^f Buscar conteúdo · S Stats · x Excluir · F1 Ajuda · F2 Novidades · q Sair`.

O painel da direita mostra, para a sessão selecionada: **Uso** (modelo, tokens, custo estimado), **Código** (pasta, branch da
sessão vs. atual, arquivos e linhas alterados), **Conversa** (primeira/última mensagem, trecho da busca) e **O que fazer** (atalhos).

### ⌨️ Atalhos de Teclado no Dashboard

> Atalhos de letra funcionam com o foco na **lista**. Da busca, vá para a lista com **↓** ou **Tab**.

| Tecla | Função |
| :---: | :--- |
| **`Enter`** | **Retomar** a sessão na pasta original do projeto (Gemini, Claude ou agy). |
| **`Ctrl+F`** | **Buscar no conteúdo** de todas as conversas; a lista passa a mostrar só as que mencionam o texto. `Esc` remove o filtro. |
| **`o`** | **Continuar em outra IA:** escolhe Gemini/Claude/agy, gera o resumo de contexto e abre a ferramenta na pasta do projeto. |
| **`e`** | **Exportar** para Markdown em `~/.aisessiontool/exports/`. |
| **`S`** | **Estatísticas** de uso dos últimos 30 dias (tokens, custo, modelos, projetos). |
| **`F2`** / **`n`** | **Novidades** da versão instalada, a qualquer momento (`n` com o foco na lista). |
| **`s`** / **`d`** | **Favoritar/editar** (apelido, tags, anotações) / **desfavoritar**. |
| **`h`** / **`w`** | **Ocultar/mostrar** a sessão / o workspace inteiro (sem apagar nada). |
| **`H`** | **Ver só as ocultas.** |
| **`x`** | **Excluir do disco:** move para a lixeira por 30 dias (desfazer: `ast trash restore <id>`). |
| **`t`** / **`f`** | **Trocar a ferramenta** de retomada / **filtrar por ferramenta** (`Todas → Claude → Gemini → agy`). |
| **`b`** | Mostrar/esconder sessões de **bots** e automações. |
| **`c`** / **`r`** | **Copiar o ID** / **recarregar** do disco. |
| **`F1`** / **`?`** | **Ajuda** com todos os atalhos. |
| **`Esc`** | Limpa o filtro de conteúdo/busca; sem filtro, sai. **`q`** sai. |

---

## ⚡ Guia de Comandos (CLI)

Ideal para servidores remotos, sessões SSH rápidas ou automações em shell scripts:

### 1. Listar Sessões
```bash
# Lista todas as sessões recentes e salvas em tabela formatada:
ast list

# Filtra por palavra-chave (projeto, tag, nome, ID):
ast list camera
ast list #bug

# Exibe apenas as sessões salvas nos favoritos:
ast list -s
# ou: ast list --saved-only

# Inclui sessões geradas por robôs/automações:
ast list -a

# Filtra apenas sessões de uma ferramenta específica:
ast list --tool agy

# Exporta em JSON para processamento em scripts:
ast list --json
```

### 2. Retomar Sessões
```bash
# Retoma pelo número da lista (#):
ast resume 1

# Retoma pelo apelido (alias):
ast resume "metricas"

# Retoma por prefixo de ID:
ast resume 0fee0470

# Força inicialização com Antigravity (agy):
ast resume 1 --agy

# Força inicialização com Gemini CLI:
ast resume 1 --gemini

# Modo Dry-Run (apenas exibe o comando e a pasta que seriam usados):
ast resume 1 --dry-run
```

### 3. Salvar Sessão nos Favoritos
```bash
# Salva a sessão mais recente com apelido e tags:
ast save "Análise de Crash da Câmera" --tags bug,camera,android

# Salva especificando o Session ID manualmente:
ast save "Refatoração de Pipeline" --id 0a4f3c14-4c8a-423c-bdb7-062cdf00ce99

# Salva definindo Antigravity como ferramenta padrão:
ast save "Novo Endpoint MCP" --agy
```

### 4. Inspecionar Detalhes de uma Sessão
```bash
# Modelo, tokens, custo estimado, branch (sessão x atual), arquivos alterados, espaço em disco:
ast info 1
ast info 0fee0470
```

### 4.1. Uso, Busca, Exportação e Handoff
```bash
ast list --sort cost              # sessões mais caras primeiro (--sort tokens | date)
ast list --model opus             # só sessões de um modelo
ast stats                         # últimos 30 dias  (--days 7 | --all | --json | --claude)
ast grep "timeout"                # busca no conteúdo  (-r regex, -c diferencia maiúsculas, --hits 5)
ast export 3                      # grava <apelido>-<id>.md na pasta atual
ast export 3 -o - | less          # imprime no terminal  (--no-tools omite as ações de ferramentas)
ast handoff 3 --to claude         # continua a sessão nº 3 no Claude Code
ast handoff 3 --to gemini --dry-run   # só gera ~/.aisessiontool/handoff/<id>-para-gemini.md
```

### 5. Ocultar e Desocultar Sessões da Lista
```bash
# Oculta uma sessão da lista principal sem apagar arquivos:
ast hide 1
ast hide 0fee0470

# Restaura uma sessão previamente ocultada:
ast unhide 0fee0470

# Lista apenas as sessões ocultadas:
ast list --hidden
```

### 6. Remover dos Favoritos, Excluir, Limpar e Lixeira
```bash
# Remove uma sessão dos favoritos (preserva os arquivos de histórico no disco):
ast delete "Análise de Crash da Câmera"
ast delete 0fee0470

# Exclui do disco -> vai para a LIXEIRA (~/.aisessiontool/trash), restaurável por 30 dias:
ast delete 0fee0470 --purge          # --force não pede confirmação
ast delete 0fee0470 --permanent      # apaga de vez, sem lixeira

# Limpeza em lote, com prévia e tamanho (critérios combinados com E; favoritas ficam de fora):
ast prune --older-than 90d --dry-run
ast prune --bots --older-than 14d --yes
ast prune --hidden | --empty | --workspace <nome> | --gemini/--claude/--agy | --include-saved

# Lixeira:
ast trash                     # lista
ast trash restore 0fee0470    # desfaz a exclusão
ast trash empty               # esvazia (itens com mais de 30 dias somem sozinhos)
```

### 7. Atualização Automática (GitHub e Gerrit)

Toda execução do `ast` roda esta rotina (timeout curto, silenciosa se offline):

1. Localiza o clone de distribuição (`ast config --repo`, gravado pelo instalador; ou `~/.aisessiontool/repo`, `~/aisessiontool`).
2. `git fetch` **apenas do canal ativo** e fast-forward (nunca mexe em árvore suja nem em outra branch).
3. Copia o `aisessiontool.zip` do repositório sobre o zip em execução (`~/.local/bin/ast`, `$AST_PAYLOAD_DIR/ast.zip`, `%USERPROFILE%\.local\bin\ast.zip`).
4. Reinicia o processo na versão nova.

| Canal | Onde | Branch | Detecção automática |
| :--- | :--- | :--- | :--- |
| **GITHUB** | distribuição pessoal/externa | `main` | upstream `github/main` ou remote `github.com` |
| **GERRIT** | distribuição via Gerrit | `master` | upstream `*/master`, remote `gerrit`, host `gerrit*` ou porta 29418 — o GitHub nunca é consultado |

```bash
ast update                    # força a verificação agora e mostra o canal
ast config --channel gerrit   # fixa o canal (gerrit | github | auto | disabled)
ast config --repo ~/meu-clone-do-ast   # informa o clone manualmente
ast config --auto-update off  # desliga (ou use AST_NO_UPDATE=1 numa execução)
```

### 8. Configurar Ferramenta Preferida (`gemini`, `claude`, `agy` ou `auto`)
```bash
# Exibe a configuração atual e binários detectados no sistema:
ast config

# Define o Antigravity (agy) como ferramenta padrão e filtro inicial:
ast config --agy

# Define o Gemini CLI como ferramenta padrão e filtro inicial:
ast config --gemini

# Define o Claude Code como ferramenta padrão e filtro inicial:
ast config --claude

# Define modo híbrido automático (exibe sessões de todas as ferramentas):
ast config --auto

# Adiciona um workspace customizado para ser tratado e filtrado como bot:
ast config --add-bot-workspace meu_workspace_bot
```

### 8.1. Idioma da Interface (`pt-BR`, `en` ou `auto`)
A interface (painel, mensagens, ajuda e release notes) pode ser em português ou inglês. Comandos, opções,
arquivos e chaves de configuração são sempre em inglês.
```bash
ast config --language en      # interface em inglês
ast config --language pt-BR   # interface em português (padrão)
ast config --language auto    # segue o idioma do sistema operacional
AST_LANG=en ast list          # só nesta execução (variável de ambiente)
```

### 9. Migrar Histórico Antigo
```bash
# Importa registros antigos do arquivo legado ~/.gemini-sessions:
ast import-legacy
```

---

## 💲 Preços e Estimativa de Custo

O custo é calculado a partir dos tokens registrados nos próprios arquivos de sessão (entrada, saída, cache lido/gravado e
raciocínio) multiplicados pelo preço público de API por milhão de tokens. **É uma estimativa**: planos por assinatura
(Claude Pro/Max, Gemini Code Assist etc.) não cobram por token. O agy não registra tokens.

Modelos sem preço conhecido aparecem como **`sem preço`** (ex.: Gemini 3.8 Flash, sem preço publicado). Para cadastrar ou
ajustar, adicione em `~/.aisessiontool/settings.json` (US$ por milhão de tokens; vale o maior prefixo do nome do modelo):

```json
{
  "pricing": {
    "gemini-3.8-flash": {"input": 1.50, "output": 9.00, "cache_read": 0.15},
    "claude-opus-5-5":  {"input": 4.00, "output": 20.00, "cache_read": 0.20, "cache_write": 5.00}
  }
}
```

Se `cache_read` for omitido, usa 10% do preço de entrada; `cache_write`, 125%. Tokens de raciocínio são cobrados como saída.

---

## 🔍 Como Funciona por Debaixo do Capô?

O `aisessiontool` combina técnicas forenses de resolução de workspace:

```
           ┌──────────────────────────────────────┐
           │        aisessiontool (ast)           │
           └──────────────────┬───────────────────┘
                              │
          ┌───────────────────┴───────────────────┐
          ▼                                       ▼
  Modo Visual (TUI)                       Comandos CLI Diretos
  Textual Reactive Engine                 Biblioteca Padrão Python
          │                                       │
          └───────────────────┬───────────────────┘
                              ▼
                  Motor de Resolução Contextual
     ┌────────────────────────────────────────────────────────┐
     │ 1. Consulta ~/.aisessiontool/sessions.json (Favoritos) │
     │ 2. Consulta ~/.gemini/projects.json (Mapeamento Slugs) │
     │ 3. Gemini: headers de ~/.gemini/tmp/*/chats/*.jsonl    │
     │ 4. Claude: ~/.claude/projects/*/<id>.jsonl (cwd/título)│
     │ 5. Agy: conversation_summaries.db + brain/ + history   │
     └────────────────────────┬───────────────────────────────┘
                              ▼
                Lançador Multiplataforma
   ┌────────────────────────────────────────────────────────────┐
   │ Linux/macOS : chdir(proj_dir) + execvp(gemini/claude/agy)  │
   │ Windows     : subprocess(gemini.cmd / claude.exe / agy)    │
   └────────────────────────────────────────────────────────────┘
```

1. **Descoberta Rápida de Sessões:** Em vez de carregar arquivos de chat inteiros (que podem ter vários megabytes), o scanner lê apenas a linha de cabeçalho (`sessionId`, `startTime`, `kind`) e as primeiras mensagens do usuário de forma assíncrona.
2. **Resolução de Pasta de Projeto:**
   - Primeiro, verifica o mapeamento oficial em `~/.gemini/projects.json`.
   - Se a pasta tiver mudado ou não estiver cadastrada, inspeciona cirurgicamente a tag `<session_context>` gravada pelo CLI no arquivo de chat.
   - Garante que a sessão retome na pasta exata onde os arquivos de código e memórias existem.
3. **Substituição de Processo Limpa (Unix):** No Linux e macOS, o comando de retomada usa `os.execvp`, transferindo todo o controle de sinais de terminal (Ctrl+C, redimensionamento de janela, buffer TTY) diretamente para o Gemini ou Antigravity sem processos zumbis intermediários.

---

## 📁 Estrutura de Arquivos Gerada

O aplicativo mantém todos os seus dados isolados no diretório do usuário:

```
~/.aisessiontool/
├── venv/             # Ambiente virtual Python isolado com Textual e Rich
├── sessions.json     # Banco de dados de sessões salvas, aliases e tags
├── settings.json     # Preferências (ferramenta padrão, auto-update, preços em "pricing")
├── sessions_cache.json  # Cache da varredura (modelo/tokens/branch/arquivos por sessão)
├── exports/          # Markdown gerado pela tecla 'e' da TUI
├── handoff/          # Resumos de contexto do 'ast handoff'
└── trash/            # Lixeira: sessões excluídas (30 dias)
```

---

## 🧪 Testes e Desenvolvimento

### Executando os testes unitários:
```bash
python3 -m unittest discover -s tests
```

### Regerando o executável portátil (`aisessiontool.zip`):
Se você fizer alterações no código-fonte e quiser atualizar o arquivo `.zip` autossuficiente para compartilhamento:
```bash
python3 src/build_zipapp.py
```

---

## 🤝 Contribuições

Contribuições são muito bem-vindas!
1. Faça um Fork do projeto
2. Crie uma branch para sua funcionalidade (`git checkout -b feature/minha-melhoria`)
3. Faça o commit das suas alterações (`git commit -m 'Adiciona novo recurso'`)
4. Faça o push para a branch (`git push origin feature/minha-melhoria`)
5. Abra um Pull Request

