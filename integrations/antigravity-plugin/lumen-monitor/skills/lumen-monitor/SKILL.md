---
name: lumen-monitor
description: Abre o visualizador optico interativo Lumen Monitor para acompanhar atividades, agentes e plugins do Antigravity como pontos de luz e faixos identificados pelo nome.
---

# Lumen Monitor

Quando o usuario pedir para abrir, visualizar ou monitorar agentes, plugins ou atividades em andamento no Antigravity:

1. Chame a ferramenta MCP `open_lumen_monitor` (do servidor `lumen-monitor_monitor`) com `{}` (ou passe `windowMinutes` / `focusActivityId` se o usuario especificar uma janela ou atividade).
2. A ferramenta renderiza o visualizador interativo diretamente na interface do Antigravity (`aux_pane` ou `global`).
3. Nao replique grandes payloads manualmente na resposta; apenas confirme que o monitor foi aberto ou atualizado e destaque o resumo essencial se solicitado.
