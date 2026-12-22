# ast — instalação para o time

O **ast** (aisessiontool) reúne as conversas do **Gemini CLI**, **Claude Code** e **Antigravity (agy)**
e reabre cada uma **na pasta original do projeto**, de qualquer lugar do terminal. Também mostra
modelo, tokens e custo estimado, busca no conteúdo das conversas, exporta para Markdown e
continua uma conversa em outra IA.

## Instalar (uma vez só)

Pré-requisitos: **Python 3.9+** e **git** (com acesso ao repositório de onde o ast se atualiza).

**Linux / macOS:** descompacte e rode:

```bash
bash ast-installer/install.sh
```

**Windows:** descompacte e dê **dois cliques em `install.cmd`**.

Depois, **abra um terminal novo** e digite `ast`. Pronto.

As próximas versões chegam sozinhas: toda vez que você roda o `ast`, ele confere o repositório
de origem e, se houver novidade, se atualiza e reinicia já na versão nova.

## Já tenho o ast instalado

Rode `ast --version`:

- **v1.2.0 ou mais nova:** não precisa fazer nada; ela já se atualiza sozinha.
- **v1.1.0, mais antiga, ou se não tiver certeza:** rode o instalador deste pacote uma vez,
  exatamente como numa instalação nova. Favoritos, apelidos, tags, sessões ocultas e preferências
  são mantidos. Depois, `ast --version` deve mostrar a versão nova.

Se você tinha clonado o repositório à mão para instalar a versão antiga, essa pasta deixa de ser
usada pelo ast e pode ser apagada.

## Primeiros passos

```bash
ast guide                    # guia rápido no terminal
ast                          # painel visual (F1 mostra os atalhos)
ast list                     # lista numerada das sessões
ast resume 2                 # retoma a sessão nº 2 na pasta certa
ast grep "erro 503"          # procura no conteúdo das conversas
ast stats                    # tokens e custo estimado dos últimos 30 dias
ast release-notes            # o que mudou na versão instalada
ast config --language en     # interface em inglês (pt-BR | en | auto)
```

## Se algo der errado

| Situação | O que fazer |
| :--- | :--- |
| `ast: command not found` | Abra um terminal novo. No Linux: `source ~/.bashrc`. |
| Ver ou forçar a atualização | `ast update` |
| Sem git instalado | O `ast` funciona, mas só se atualiza depois que o git for instalado. |
| Sem acesso ao repositório | O `ast` funciona normalmente; só não recebe versões novas (nunca trava pedindo senha). |

Nada precisa de sudo/administrador. O repositório fica em `~/.aisessiontool/repo`.
