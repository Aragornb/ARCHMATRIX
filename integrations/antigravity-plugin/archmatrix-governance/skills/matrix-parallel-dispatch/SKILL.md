---
name: matrix-parallel-dispatch
description: Executa delegação paralela (Fan-Out / Fan-In) na ARCHMATRIX para agentes e skills (plugins) atuarem simultaneamente em subtarefas independentes de uma mesma solicitação, sob governança L0-L4 (Neo -> Oracle -> Tank + Keymaster -> Nível 4 -> Neo).
---

# ARCHMATRIX Parallel Dispatch (`Oracle` + `Tank` + `Keymaster`)

Use esta skill quando uma solicitação contiver **2 ou mais subtarefas independentes** (domínios distintos, seções distintas ou múltiplas frentes paralelizáveis) ou quando o hook `PreInvocation` emitir `[ARCHMATRIX PARALLEL DISPATCH]`.

## 1. Critérios de Ativação (Gate `Neo` + `Oracle`)
- **Só paralelizar se:** `L0 Neo(Entrada)=OK` (sem alerta crítico de segurança/injeção) e as subtarefas puderem avançar sem dependência sequencial estrita entre si.
- **Não paralelizar se:** a etapa B depender diretamente da saída da etapa A, houver alerta de segurança do `Neo`, ou duas trilhas precisarem editar o mesmo arquivo sem isolamento.

## 2. Escolha do Mecanismo de Fan-Out (Menor Complexidade Completa)
1. **2 a 4 trilhas heterogêneas (padrão):** dispare chamadas simultâneas de subagentes no **mesmo turno** usando o tier rápido/econômico da IDE (**Hydrogen**) com loop de verificação (máximo 3 ciclos *Executar → Verificar → Corrigir*), mantendo o orquestrador em **Carbon** para consolidar e arbitrar conflitos.
2. **Fan-out em lote (>4 alvos independentes ou pipeline em estágios):** use `run_workflow` com `parallel(...)` / `phase(...)` (skill nativa da IDE; consulte a documentação do seu ambiente de desenvolvimento).
3. **Leituras/consultas rápidas no mesmo domínio:** dispare múltiplas chamadas de ferramentas somente leitura em paralelo no mesmo turno sem overhead de subagente.

## 3. Isolamento de Escrita e Clearance (`Keymaster` + `Tank`)
- **Trilhas somente leitura (análise, pesquisa, auditoria, revisão):** use `Workspace: "inherit"`.
- **Trilhas com edição de arquivos:**
  - Defina **propriedade disjunta de arquivos** explicitamente no prompt de cada trilha (nenhum arquivo pode pertencer a duas trilhas simultâneas); ou
  - Use `Workspace: "share"` (ou `"branch"`) para isolar alterações concorrentes e integre no `Fan-In`.
- **Envelope enxuto (`Tank`):** envie a cada trilha apenas o objetivo da subtarefa, os arquivos/escopo exatos, o controlador de domínio e o formato de saída esperado (sem despejar todo o histórico).

## 4. Agentes L4 de Coleta Paralela Gerenciados pelo `Tank` (*Tank Collector Scouts*)
Quando o projeto for médio/grande, houver múltiplos *handoffs* ou o hook emitir `[TANK L3 — L4 COLLECTOR SCOUTS]`, alivie o `Tank` criando de **2 a 4 agentes L4 efêmeros somente leitura** em paralelo:
- **Mecanismo:** dispare `invoke_subagent` (`TypeName: "research"` ou `define_subagent` com `EnableWriteTools: false`, `Workspace: "inherit"`) — ou `run_workflow` `parallel(...)` em projetos extensos.
- **Fatias disjuntas de coleta:** (1) pasta/arquivos do projeto do usuário, (2) skills/plugins relevantes, (3) contratos/estado de agentes e `Handoff.md`, (4) testes/configurações.
- **Retorno e limpeza:** cada coletor retorna um pacote compacto SIPOC (fatos, caminhos e linhas exatas, sem ruído) ao `Tank`, que transfere o contexto consolidado aos executores L3/L4 sem precisar catalogar coletores efêmeros em `agents/_registry.json`.

## 5. Barreira de Consolidação (`Tank` Fan-In) e Portão de Saída (`Neo`)
1. Aguarde o retorno de todas as trilhas disparadas (sem polling em loop — o sistema notifica reativamente).
2. **Normalização sem distorção:** consolide os achados/entregas por trilha; se duas trilhas divergirem, **exponha o conflito explicitamente** em vez de fazer média.
3. **Falhas isoladas (`Bugs`):** se uma trilha falhar, reporte o erro exato dela sem descartar os resultados válidos das demais e acione `Morpheus` se houver correção estrutural.
4. **Validação e Saída (`Neo` Nível 0):** se alguma trilha editou código/catálogo, rode a validação (`python scripts/validate_matrix.py` ou testes do projeto) e passe a síntese final pelo portão único de saída do `Neo`.
