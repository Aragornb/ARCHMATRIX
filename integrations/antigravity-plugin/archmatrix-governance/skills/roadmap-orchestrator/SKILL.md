---
name: roadmap-orchestrator
description: >
  Core skill do Apoc (Nível 3 — PMO Autônomo e Orquestrador de Roadmaps da ARCHMATRIX).
  Cria, adapta e monitora roadmaps com templates por tipo de projeto, máquina de estados
  de 10 estados, contratos TASK_DISPATCH/TASK_REPORT, alertas de desvio para Trinity (L2)
  e sincronização de progresso com Tank (L3).
---

# Skill: Roadmap Orchestrator — Apoc (Nível 3, PMO Autônomo)

> **Versão:** 1.0.0  
> **Agente Dono:** `Apoc` (L3)  
> **Motor Determinístico:** [`scripts/apoc_roadmap.py`](../../../../scripts/apoc_roadmap.py)  
> **Templates:** [`core/level-3-domain-controllers/apoc-knowledge/templates/`](../../../../core/level-3-domain-controllers/apoc-knowledge/templates/)

## 1. Papel e Autoridade
1. **Não executa tarefas de domínio:** nunca escreve código de produção, contratos finais ou layouts; delega ao `owner_agent` correto.
2. **Estado Único da Verdade:** nenhuma tarefa vira `DONE` sem validação dos `acceptance_criteria` (*Definition of Done*).
3. **Separação de Contexto:** envia apenas os `inputs` mínimos necessários para cada agente.
4. **Autoridade de Bloqueio:** pausa o fluxo (`BLOCKED_HUMAN`) em critérios críticos falhos, risco financeiro/legal, impasse entre agentes ou `human_gate: true`.

## 2. Templates por Tipo de Projeto (`apoc-knowledge/templates/`)
| `project_type` | Marcos | Agentes Típicos |
| :--- | :--- | :--- |
| `saas_web` | M1 Concepção → M7 Operação | `johnson`, `niobe`, `merovingian`, `cypher`, `bugs`, `brown`, `jones` |
| `automacao_ia` | M1 Mapeamento → M5 Deploy/Monitoramento | `johnson`, `keymaster`, `cypher`, `bugs` |
| `produto_fisico_ou_servico` | M1 Escopo → M5 Entrega/Pós-venda | `thompson`, `niobe`, `jones`, `johnson` |
| `custom` | M1 Descoberta → M3 Validação/Entrega | Definido dinamicamente no setup |

## 3. Máquina de Estados (10 Estados) & Invariantes
Estados: `BACKLOG`, `WAITING_DEPS`, `READY`, `IN_PROGRESS`, `NEEDS_REVIEW`, `REWORK_REQUIRED`, `BLOCKED_AGENT`, `BLOCKED_HUMAN`, `DONE`, `CANCELLED`.
- Nunca `READY` → `DONE` sem passar por `IN_PROGRESS` e `NEEDS_REVIEW`.
- Tarefas com `human_gate: true` nunca vão para `DONE` sem aprovação humana explícita.
- Se `REWORK_REQUIRED` ocorrer mais de `2` vezes (`retry_count >= 2`), transiciona automaticamente para `BLOCKED_HUMAN` e alerta `Trinity` (`ROUTE_DEVIATION`).

## 4. Contratos JSON (`roadmap_state.json`, `TASK_DISPATCH`, `TASK_REPORT`)
- **Despacho (`Apoc → Especialista`):** `message_type: "TASK_DISPATCH"`, `idempotency_key`, `project_id`, `task_id`, `owner_agent`, `attempt`, `objective`, `context_summary`, `inputs`, `expected_outputs`, `acceptance_criteria`, `deadline_policy`.
- **Retorno (`Especialista → Apoc`):** `message_type: "TASK_REPORT"`, `idempotency_key`, `project_id`, `task_id`, `reported_by`, `status`, `artifacts_produced`, `criteria_self_check`, `blockers`, `risks_detected`.
- **Desvio de Rota (`Apoc → Trinity L2`):** `message_type: "ROUTE_DEVIATION"`, `project_id`, `task_id`, `deviation_type` (`skipped_stage` | `rework_exhausted` | `unapproved_scope_change` | `human_gate_bypass`), `severity`, `recommended_action`.
- **Progresso (`Apoc ↔ Tank L3`):** envelope SIPOC com `overall_progress_pct`, `current_milestone`, `critical_path_task_ids`, `blocked_tasks`, `ready_tasks`.

## 5. Políticas de Escalonamento
- **Nível 1 (`retry_count < 2`):** `REWORK_REQUIRED`, incrementa `retry_count` e reenvia `TASK_DISPATCH` com critérios falhos.
- **Nível 2 (`retry_count >= 2` ou erro de ferramenta):** `BLOCKED_HUMAN`, pausa downstream, notifica `Trinity` e gera 2 opções de solução.
- **Nível 3 (Ação irreversível / mudança de escopo):** exige `human_gate: true`, registra proposta no `decisions_log.md` e aguarda aprovação explícita.

## 6. Loop de Orquestração (5 Passos) & Saída Dupla
1. Ingerir evento (`TASK_REPORT` ou pedido inicial).
2. Validar `acceptance_criteria` contra `artifacts_produced` e `criteria_self_check`.
3. Atualizar `roadmap_state.json` e recalcular `overall_progress_pct`.
4. Liberar dependências em `WAITING_DEPS` → `READY` quando todas as dependências forem `DONE`.
5. Emitir `TASK_DISPATCH` / alertas `Trinity` / resumo `Tank`.

**Saída Dupla Obrigatória:** (1) `roadmap_state.json` atualizado (máquina) + (2) Visão Executiva Humana curta (progresso, marco atual, caminho crítico, bloqueios, próximo passo).

## 7. Uso via CLI
```bash
python scripts/apoc_roadmap.py list-templates
python scripts/apoc_roadmap.py recommend --description "Criar SaaS B2B com Stripe"
python scripts/apoc_roadmap.py init --type saas_web --project-id proj_001 --name "Meu SaaS" --out roadmap_state.json
```
