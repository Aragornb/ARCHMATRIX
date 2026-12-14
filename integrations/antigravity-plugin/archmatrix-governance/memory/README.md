# Memory & Auto-Compaction Layer (`Tank` + `Morpheus`, IDE-Agnostic)

1. **Auto-Compactação Universal por Limite de Sessão:**
   - **40%** da janela de contexto em sessões padrão → atualizar `Handoff.md` na raiz do projeto e compactar/reiniciar a sessão na sua IDE.
   - **60%** da janela de contexto em tarefas maiores / multi-trilha (`execution_mode=parallel` ou projetos médios/grandes) → atualizar `Handoff.md` na raiz do projeto e compactar/reiniciar a sessão na sua IDE.
   - **Mecanismo por IDE:** use o recurso nativo da IDE (`/compact` em Claude Code/Antigravity/Codex, `/compress` em Gemini CLI, ou novo chat/sessão limpa carregando `Handoff.md` em Cursor, Windsurf, Copilot e demais IDEs).
2. **Memória Evolutiva Sob Demanda (`Morpheus`):**
   - `knowledge/lessons-learned.md` permanece isolado por entidade e só é aberto quando a própria skill/agente executa o `matrix-learning-protocol` pós-erro.
