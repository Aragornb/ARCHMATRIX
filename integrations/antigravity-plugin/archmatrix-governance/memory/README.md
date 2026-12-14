# Memory & Auto-Compaction Layer (`Tank` + `Morpheus`)

1. **Auto-Compactação por Limite de Sessão:**
   - **40%** da janela de contexto em sessões padrão → atualizar `Handoff.md` e executar `/compact`.
   - **60%** da janela de contexto em tarefas maiores / multi-trilha (`execution_mode=parallel` ou projetos médios/grandes) → atualizar `Handoff.md` e executar `/compact`.
2. **Memória Evolutiva Sob Demanda (`Morpheus`):**
   - `knowledge/lessons-learned.md` permanece isolado por entidade e só é aberto quando a própria skill/agente executa o `matrix-learning-protocol` pós-erro.
