# Lições Aprendidas — Agentes Core (Níveis 1–3)

Registro compartilhado do **Protocolo de Aprendizado Contínuo (`Morpheus` + `Bugs`)** para os agentes Core de Níveis 1–3 (`Oracle`, `Architect`, `Morpheus`, `Trinity`, `Smith`, `Tank`, `Keymaster`, `Bugs`, `Twins`, `Mouse`, `Swarm`, `Niobe`, `Cypher`, `Merovingian`, `Brown`, `Jones`, `Jackson`, `Johnson`, `Thompson`).
*(O Nível 0 `Neo` mantém registro próprio em `core/level-0-security/neo-knowledge/lessons-learned.md`.)*

## Cobertura Universal do Learning Protocol (Níveis 0–4)
- **Contexto:** Todo agente da ARCHMATRIX (L0–L4), após erro, correção do usuário ou feedback de `Bugs`/`Mouse`/`Swarm`, deve executar o `matrix-learning-protocol` sob supervisão do `Morpheus`, registrando diagnóstico, causa raiz, regra aplicada e evidência verificada.
- **Destinos:** Nível 0 (`Neo`) em `scripts/neo_learning.py` + `core/level-0-security/neo-knowledge/lessons-learned.md`; Níveis 1–3 em `core/governance-knowledge/core-agents-lessons-learned.md`; Nível 4 em `<entity_path>/knowledge/lessons-learned.md` + `manifest.json`.

## [2026-12-19] Framework padece de burocracia desproporcional ao valor executado (avaliação Mouse L3)
- **Origem:** Feedback Mouse (avaliação completa ARCHMATRIX, 12 findings)
- **Contexto / Erro:** 19 controladores L3 + 23 skill packs + 907 linhas de manuais PMBOK/BPM para 6 entidades L4 de exemplo com `lessons_count=0` em todos os manifests; aprendizado L4 nunca executou de fato; "economia de tokens" contradita por ~15k tokens de regras injetados por interação; validação apenas estrutural (nenhuma métrica de eficácia).
- **Causa Raiz:** Governança implementada como documentação extensiva (promessa) em vez de mecanismo automatizado (execução); protocolo de aprendizado dependia de o modelo lembrar de executá-lo manualmente.
- **Regra Aplicada:** (1) Toda regra de governança nova deve nascer com mecanismo de enforcement automatizado (hook/check CI) ou ser considerada aspiracional e marcada como tal; (2) lições exigem Evidência de Contraste (antes vs. depois) e reflection notes em `knowledge/runs.jsonl`; (3) métricas sem pipeline de coleta de dados são literatura, não governança.
- **Evidência (Contraste):** Antes: `lessons_count=0` em 6/6 manifests L4, `runs.jsonl` inexistente, zero métricas de eficácia. Depois: protocolo estendido com campo Evidência obrigatório + `runs.jsonl` + Seção 5 de medição (docs/MORPHEUS_EVOLUTION_PROTOCOL.md); esta é a primeira lição L1-L3 registrada com contraste observável (avaliação Mouse 12 findings vs. 1 entrada genérica anterior).
- **Arquivos/Referências:** docs/MORPHEUS_EVOLUTION_PROTOCOL.md, skills/matrix-learning-protocol/SKILL.md, plugins/example-*/skill-*/manifest.json (lessons_count=0), core/governance-knowledge/process-governance.md (consolidated, F5 2026-12-19).
