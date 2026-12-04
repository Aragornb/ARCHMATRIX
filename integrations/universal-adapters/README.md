# Adaptadores Universais — Multi-IDE & Multi-LLM

Estes adaptadores permitem usar a arquitetura **ARCHMATRIX** em qualquer IDE ou cliente de IA, independentemente do modelo subjacente (Gemini, Claude, GPT/Codex, modelos locais via Ollama/vLLM, etc.).

## Instalação Automatizada da Autonomia (Níveis 0–3)

Em vez de copiar arquivos manualmente, você pode ativar automaticamente os agentes de hierarquia 0–3, hooks nativos e guardrails de Git com um único comando:

```bash
python scripts/install_archmatrix.py --ide auto   # ou: all | antigravity | claude | cursor | gemini-cli | codex
```

Para pré-visualizar sem gravar arquivos use `--dry-run`, e para já organizar suas skills/agentes em seções adicione `--organize`.

---

## Instalação Manual por IDE

| Ferramenta / IDE | Arquivo Adaptador | Onde colocar no seu projeto ou home |
| :--- | :--- | :--- |
| **Antigravity IDE / CLI** | Plugin [`../antigravity-plugin/archmatrix-governance/`](../antigravity-plugin/archmatrix-governance/) | Execute `python scripts/sync_antigravity_bridge.py` (instala em `~/.gemini/config/plugins/archmatrix-governance/`) |
| **Claude Code** | [`CLAUDE.md`](CLAUDE.md) | Copie para a raiz do workspace (`./CLAUDE.md`) ou `~/.claude/CLAUDE.md` |
| **Cursor / Windsurf** | [`.cursorrules`](.cursorrules) | Copie para a raiz do workspace (`./.cursorrules`) |
| **Gemini CLI** | [`GEMINI.md`](GEMINI.md) | Copie para a raiz do workspace (`./GEMINI.md`) ou `~/.gemini/GEMINI.md` |
| **OpenAI Codex / VS Code Copilot / Agentes Agnósticos** | [`AGENTS.md`](AGENTS.md) | Copie para a raiz do workspace (`./AGENTS.md`) |

## Como usar em qualquer modelo

1. Clone ou use este repositório como template (`git clone <seu-fork>/ARCHMATRIX`).
2. Copie o adaptador da sua IDE (ou execute `python scripts/sync_antigravity_bridge.py` para o Antigravity).
3. Aponte o caminho local do seu clone ou trabalhe dentro da própria pasta do projeto.
4. O modelo passa a seguir a cadeia:
   - **`Neo` (Nível 0):** entrada e saída seguras (sem segredos ou *prompt injection*).
   - **`Oracle` & `Architect` (Nível 1):** triagem econômica em `plugins/_registry.json` e `agents/_registry.json` + alocação em seções temáticas.
   - **`Morpheus`, `Trinity` & `Smith` (Nível 2):** execução correta, evolução em `knowledge/lessons-learned.md` e rollback/quarentena.
   - **Coordenadores Nível 3 (`Niobe`, `Cypher`, `Merovingian`, `Bugs`, `Tank`, `Keymaster`):** coordenação das skills e agentes de Nível 4.
