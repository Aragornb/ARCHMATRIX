---
name: handoff
description: Analisa a conversa anterior ao iniciar, criar ou abrir um projeto (folder), gera ou atualiza Handoff.md com os 6 itens obrigatórios (Objetivo, Onde paramos, Arquivos utilizados, O que mudou, O que falhou e porque, Qual o próximo passo), limpa a conversa e carrega o contexto atualizado.
---

# ARCHMATRIX Handoff (`Handoff.md` — `Tank` L3)

Use esta skill **sempre que iniciar, criar ou abrir um projeto (folder)** — ou quando o hook `SessionStart` / `PreInvocation` emitir `[ARCHMATRIX HANDOFF]` — para consolidar a continuidade entre sessões sem acumular histórico obsoleto.

## 1. Estrutura Obrigatória de `Handoff.md` (na raiz do projeto)

Crie ou atualize o arquivo `Handoff.md` na raiz do folder aberto contendo exatamente os **6 itens abaixo**, de forma objetiva, verificável e sem vazar segredos/tokens (`Neo` L0):

```markdown
# Handoff — <Nome do Projeto>

> Atualizado em: <YYYY-MM-DD HH:MM> | Conversa de origem: `<conversation_id ou nova-sessao>`

## 1. Objetivo
<O que está sendo construído ou resolvido neste projeto e o critério de pronto.>

## 2. Onde paramos
<Estado exato atual: tarefas concluídas, tarefa em andamento e pendências abertas.>

## 3. Arquivos utilizados
- `<caminho/relativo/arquivo>` — <papel do arquivo no contexto atual>

## 4. O que mudou
- <Alterações efetivas de código, configuração, schema, dependências ou decisões tomadas na conversa anterior.>

## 5. O que falhou e porque
- <Erros, testes falhos, bloqueios ou abordagens descartadas e sua causa raiz; registrar "Nenhuma falha registrada" se aplicável.>

## 6. Qual o próximo passo
1. <Ação imediata e acionável para retomar o trabalho.>
```

## 2. Procedimento de Execução (Ciclo Fechado `Tank`)

1. **Coletar contexto anterior do folder:**
   - Verifique se já existe `Handoff.md` na raiz do projeto aberto.
   - Localize a conversa anterior associada a este folder (via `conversationId` informado pelo hook `[ARCHMATRIX HANDOFF]`, `transcript.jsonl` correspondente ou estado atual do repositório via `git status` / `git log -n 5` se existir).
   - Se o projeto for recém-criado sem conversa anterior, inicialize `Handoff.md` com o objetivo do pedido atual, estado inicial e próximo passo.
2. **Gerar/Atualizar `Handoff.md`:**
   - Escreva os **6 itens obrigatórios** em `<workspace>/Handoff.md` com fatos verificados (nunca invente arquivos ou falhas; nunca grave credenciais/chaves).
3. **Compactar ou iniciar sessão limpa e carregar o contexto atualizado (qualquer IDE):**
   - **Se a conversa atual já possui histórico acumulado** (ou veio de continuidade anterior): após salvar `Handoff.md`, compacte/limpe a conversa usando o mecanismo nativo da sua IDE (`/compact` em Claude Code/Antigravity/Codex, `/compress` em Gemini CLI, ou novo chat/sessão limpa carregando `@Handoff.md`/`Handoff.md` em Cursor, Windsurf, Copilot e demais IDEs).
   - **Na conversa limpa:** utilize **exclusivamente** o `Handoff.md` recém-gerado como contexto atualizado de trabalho e prossiga diretamente a partir do item **6. Qual o próximo passo**.
