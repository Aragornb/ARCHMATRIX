# ARCHMATRIX — Agent Evaluation Report (Mouse L3)

**Evaluator:** Mouse L3 (Multi-Dimensional Constructive Critic)
**Date:** 2026-12-20
**Scope:** All 17 core agents (L0-L3)
**Basis:** Source files read in full; manifest.json samples; governance knowledge base; core-agents-lessons-learned.md

---

## Neo — Relatório de Avaliação

### O que funciona bem
- **Arquitetura de defesa em camadas** — O Neo define 6 camadas de defesa claras (Fail-Closed, PostToolUse guard, PII checksum, Anti-Unicode, MCP Scanner, Efficacy Lab) que cobrem entrada, saída e runtime. `neo.md:32-38`
- **Invariantes de segurança rigorosos** — As 7 invariantes (monotonicidade, SHA-256 integrity, anti-ReDoS, zero segredos, aprovação tripla, redação estrita) formam um modelo de segurança de aprendizado de assinaturas robusto. `neo.md:23-29`
- **Validação algorítmica de PII** — Luhn para cartão, Mod-11 para CPF, ISO 7064 Mod-97 para IBAN: detecção com checksum real, não heurística. `neo.md:35`
- **Anti-Ofuscação Unicode** — Detecta zero-width, Tag smuggling (U+E0000-E007F), BiDi Trojan Source: cobre vetores reais de ataque documentados. `neo.md:36`
- **Separação runtime/repo** — `neo_incidents.jsonl` vai para `PLUGIN_DATA` (não versionado), evitando vazar incidentes reais. `neo.md:29`

### Melhorias MUST (obrigatórias)
- **Sem mecanismo de enforcement automatizado** — O Neo descreve protocolos e scripts (`neo_learning.py`, `neo_mcp_scanner.py`) mas não há hook CI/CD que obrigue a execução. Se o modelo não "lembrar", a segurança é aspiracional. — impacto: gap idêntico ao encontrado pelo Swarm L3 (repo auditado, runtime desincronizado) — sugestão: integrar Neo ao workflow `.github/workflows/matrix-guardrails.yml` como step obrigatório `neo --strict` antes de qualquer merge.
- **Integridade auto-assinada** — `learned_signatures.json` calcula seu próprio SHA-256: "quem escreve verifica o que escreveu". — impacto: a proteção de integridade é ilusória sem âncora externa (git HEAD ou签) — sugestão: usar `git hash-object` ou assinatura com chave externa como referência.

### Melhorias SHOULD (recomendadas)
- **Matriz de falsos positivos/negativos pública** — O Neo exige "zero falsos positivos" mas não expõe métricas de eficácia. — impacto: sem dados de TP/FP/TN/FN, não há como calibrar — sugestão: publicar `efficacy_report.json` com métricas trimestrais.
- **Documentação de threat model** — Nenhuma seção mapeia explicitamente as ameaças que cada camada protege contra. — sugestão: adicionar tabela de threat model ligando cada camada a MITRE ATT&CK ou equivalente.

### Melhorias NIT (opcionais)
- **Linha 32** — Referência a repositórios CrowdStrike: citar commits SHA específicos em vez de nomes de repositórios para rastreabilidade.
- **Linha 38** — `efficacy_dataset.jsonl` mencionado mas não descrito: adicionar schema do formato esperado.

### Desempenho Esperado
- Latência estimada: 50-200ms (auditoria de texto)
- Custo de tokens: baixo (input compacto, output estruturado)
- Casos de uso ideais: pré-evalução de qualquer prompt, pós-evalução de qualquer output, auditoria de arquivos antes de ingestão

### Veredito
**APPROVED_WITH_FIXES** — Arquitetura sólida mas enforcement depende de memória do modelo, não de mecanismo automatizado.

---

## Oracle — Relatório de Avaliação

### O que funciona bem
- **Regra de Ouro de economia** — Proíbe carregar SKILL.md/AGENT.md completos na triagem, forçando leitura apenas de `_registry.json`. `oracle.md:7-8`
- **Fluxo de decisão em 4 passos** — Identificar domínio -> filtrar seção -> escolher id -> entregar contexto otimizado. Fluxo claro e executável. `oracle.md:11-14`
- **Token-profile com prioridade** — `avg_execution_cost: low` tem prioridade quando capacidade técnica é equivalente. `oracle.md:13`
- **JSON de despacho estruturado** — Formato de saída padronizado com todos os campos necessários para downstream. `oracle.md:17-28`

### Melhorias MUST (obrigatórias)
- **Sem validação de registry corrompido** — Se `_registry.json` estiver inválido (JSON quebrado, seção inexistente), a Oracle falha silenciosamente. — impacto: triagem falha sem feedback — sugestão: adicionar etapa de validação do registry antes da decisão.
- **Sem fallback documentado** — Se nenhum entity for encontrado no registry, não há protocolo de fallback. — impacto: fluxo travado — sugestão: definir fallback para `mangaba-flash` ou acionar Trinity para escopo ambíguo.

### Melhorias SHOULD (recomendadas)
- **Cache de decisões frequentes** — Atividades repetidas (ex: "code review") sempre consultam o registry. — impacto: tokens desperdiçados em lookup idêntico — sugestão: manter cache LRU de mapeamentos atividade->entity no Tank.
- **L1:1 com controlador de domínio** — O campo `domain_controller` no JSON de despacho é inferido, não validado contra o registry. — sugestão: cross-check domain_controller com a seção selecionada no registry.

### Melhorias NIT (opcionais)
- **Linha 13** — `SECTION_CONTEXT.md` mencionado como desambiguação mas schema não definido.
- **Linha 26** — "Breve justificativa técnica" é subjetivo; definir limite de caracteres (ex: max 200 chars).

### Desempenho Esperado
- Latência estimada: 20-50ms (lookup em registry)
- Custo de tokens: muito baixo (registry compacto)
- Casos de uso ideais: triagem inicial de qualquer demanda, roteamento para controladores de domínio

### Veredito
**APPROVED_WITH_FIXES** — Regra de economia é excelente, mas falta tratamento de erro e fallback.

---

## Architect — Relatório de Avaliação

### O que funciona bem
- **Catalogação com ID sequencial imutável** — `skill-001`, `agent-002` etc. garante rastreabilidade. `architect.md:7`
- **Alocação obrigatória em seções temáticas** — Regra clara: mesma família de processos = mesma seção. Proíbcão de misturar controladores distintos. `architect.md:8-12`
- **Schema obrigatório de manifest.json** — 60 linhas de schema completo com todos os campos, tipos e valores possíveis. `architect.md:33-62`
- **Grafo de conhecimento** — `build_archmatrix_graph.py` gera visualização estrutural para referência de Oracle, Mouse e Swarm. `architect.md:22`

### Melhorias MUST (obrigatórias)
- **Integridade histórica sem mecanismo** — "preservar intacto o histórico registrado anteriormente" (`architect.md:67`) é uma regra sem enforcement. — impacto: qualquer agente pode sobrescrever histórico — sugestão: adicionar hook `pre-write` que bloqueia modificação de linhas já versionadas.
- **Sem validação de correlação temática** — A regra de "correlação estrita de conhecimento" (`architect.md:12`) não tem verificação automatizada. — impacto: conhecimento desconexo pode ser alocado na seção — sugestão: adicionar script de validação que compara topics de `knowledge/` com `thematic_scope` do `_section.json`.

### Melhorias SHOULD (recomendadas)
- **Sem processo de depreciação** — O schema tem `status: deprecated` mas não há protocolo de quando/migração de entidades deprecated. — sugestão: definir lifecycle completo (active -> quarantine -> deprecated -> removed).
- **Sem versionamento semântico enforced** — `version: 1.0.0` no schema mas sem validação de semver. — sugestão: integrar semver check ao validate_matrix.py.

### Melhorias NIT (opcionais)
- **Linha 22** — `graph.json`, `GRAPH_REPORT.md` e `graph.html` mencionados mas formato não especificado.
- **Linha 68** — "Regra dos 100%" aplicada mas sem critério de verificação.

### Desempenho Esperado
- Latência estimada: 100-300ms (criação de entidades + atualizações de registry)
- Custo de tokens: médio (schema extenso)
- Casos de uso ideais: onboarding de novas skills/agents, reorganização de seções, auditoria de catálogo

### Veredito
**APPROVED_WITH_FIXES** — Schema excelente, mas regras de enforcement são descritivas, não executáveis.

---

## Morpheus — Relatório de Avaliação

### O que funciona bem
- **Protocolo de aprendizado em 4 passos** — Diagnóstico -> Overlay -> Promoção -> Metadados. Fluxo claro e obrigatório. `morpheus.md:12-16`
- **Protocolo de pesquisa com allowlist** — Fontes permitidas listadas (marketplaces, docs oficiais, repositórios verificados). `morpheus.md:20-23`
- **Portão de segurança de pesquisa** — Pipeline Morpheus -> SkillSpector -> Neo -> Bugs -> Trinity -> Architect. Fluxo de ingestão seguro. `morpheus.md:27`
- **Enforcement do aprendizado do Neo** — Ciclo de revisão, proposta, aprovação tripla e Keymaster. `morpheus.md:45-48`
- **Ishikawa/5 Porquês obrigatório** — Análise de causa-raiz antes de gravar lição. `morpheus.md:53`

### Melhorias MUST (obrigatórias)
- **Sem métrica de efetividade do aprendizado** — `lessons_count` em manifest.json é incrementado mas não há critério de "lição eficaz". — impacto: lições podem ser gravadas sem qualquer efeito na qualidade — sugestão: definir KPI de aprendizado (ex: redução de recorrência do mesmo erro em N execuções).
- **Sem SLA de resposta** — Não há prazo para Morpheus processar um pedido de aprendizado. — impacto: aprendizado pode ficar pendente indefinidamente — sugestão: definir SLA (ex: 24h para diagnóstico, 72h para overlay).

### Melhorias SHOULD (recomendadas)
- **PDCA/Shu-Ha-Ri sem métricas** — Mencionado (`morpheus.md:52`) mas sem forma de medir em qual estágio cada entidade está. — sugestão: adicionar campo `evolution.stage: shu|ha|ri` no manifest.
- **Sem auditoria de overlay** — Quando Morpheus propõe ajuste em SKILL.md, não há validação de que o ajuste é mínimo/enxuto. — sugestão: exigir diff <= N linhas para promoções.

### Melhorias NIT (opcionais)
- **Linha 25** — "NVIDIA SkillSpector" mencionado como recomendado mas não há fallback se indisponível.
- **Linha 54** — "Retroalimentação contínua de APOs" é bom conceito mas sem trigger automático.

### Desempenho Esperado
- Latência estimada: 200-500ms (análise de causa + redação de lição)
- Custo de tokens: médio (requer leitura de código + redação estruturada)
- Casos de uso ideais: pós-erro corrigido, pós-feedback de Bugs/Mouse/Swarm, ingestão de novo conhecimento externo

### Veredito
**APPROVED_WITH_FIXES** — Protocolo bem desenhado mas sem métricas de efetividade nem SLAs.

---

## Trinity — Relatório de Avaliação

### O que funciona bem
- **Detecção de drift de domínio** — Monitora se agente está absorvendo vocabulário/atribuições de outro domínio. `trinity.md:7`
- **Coerência temática intra-seção** — Verifica se conteúdo permanece correlacionado ao `thematic_scope`. `trinity.md:8`
- **Validação de output (Harness)** — Força formatos exigidos (JSON, tabelas, tom de voz) antes de ir ao Neo. `trinity.md:9`
- **Acionamento do Smith** — Bloqueio imediato + alerta formal para rollback em caso de contaminação. `trinity.md:10`
- **Distinção Qualidade vs. Verificação** — Diferencia Controle da Qualidade (técnico) de Verificação do Escopo (aceitação). `trinity.md:15`

### Melhorias MUST (obrigatórias)
- **Sem definição de "drift"** — O que constitui drift? Não há critérios objetivos (ex: presença de X palavra-chave de domínio Y, mudança de tom, uso de ferramenta não autorizada). — impacto: detecção de drift é subjetiva e inconsistente — sugestão: definir lista de termos/proibitions por domínio + checklist de validação.
- **Sem tempo de resposta** — Não há SLA para Trinity validar output. — impacto: output pode ficar bloqueado indefinidamente — sugestão: definir timeout (ex: 30s) com fallback para "approved pending review".

### Melhorias SHOULD (recomendadas)
- **Sem whitelist de ferramentas por domínio** — A detecção de drift poderia usar `allowed_tools` do manifest como referência. — sugestão: cruzar ferramentas usadas com `allowed_tools` do manifest.
- **Sem registro de drifts detectados** — Não há log de drifts para análise de tendência. — sugestão: manter `drift_log.jsonl` no Tank.

### Melhorias NIT (opcionais)
- **Linha 16** — "Meta da Sprint" e "DoD" mencionados mas sem padrão de definição.
- **Linha 17** — "Restrição Tripla Expandida" é conceito sólido mas sem checklist de verificação.

### Desempenho Esperado
- Latência estimada: 50-150ms (validação de formato + escopo)
- Custo de tokens: baixo (comparação de texto)
- Casos de uso ideais: validação de output de Nível 4, detecção de scope creep, bloqueio de contaminação

### Veredito
**APPROVED_WITH_FIXES** — Conceito sólido mas critérios de drift são subjetivos e sem SLA.

---

## Smith — Relatório de Avaliação

### O que funciona bem
- **Rollback via Git determinístico** — `git revert` preserva rastreabilidade. `smith.md:7`
- **Quarentena de entidades** — Atualiza `status: "quarantine"` no manifest, impedindo seleção pela Oracle. `smith.md:8`
- **Comando determinístico** — `scripts/smith_containment.py` com parâmetros explícitos. `smith.md:11`
- **Registro de incidente** — Documenta motivo, commit revertido e requisitos de remediação. `smith.md:10`
- **Sincronização com Architect** — Notifica registry após quarentena. `smith.md:9`

### Melhorias MUST (obrigatórias)
- **Sem tratamento de conflito de merge** — Se houver commits concorrentes na main, `git revert` pode falhar. — impacto: rollback manual necessário — sugestão: adicionar pré-check de `git status` e estratégia de resolução.
- **Sem rollback de registry** — O Smith atualiza o manifest para "quarantine" mas não reverte mudanças no `_registry.json` que possam ter sido feitas simultaneamente. — impacto: registry pode apontar para entidade em quarentena — sugestão: incluir `_registry.json` no rollback.

### Melhorias SHOULD (recomendadas)
- **Sem priorização de rollback** — Se múltiplas entidades estão comprometidas, não há ordem de prioridade. — sugestão: definir prioridade por impacto (segurança > funcional > estética).
- **Sem verificação pós-rollback** — Não há validação de que o rollback funcionou. — sugestão: rodar `validate_matrix.py` após rollback.

### Melhorias NIT (opcionais)
- **Linha 11** — `--trigger` aceita múltiplos valores mas não especifica comportamento multi-trigger.
- **Linha 19** — "Contenção contra escalada para pleitos" é conceito de contrato fora do escopo técnico.

### Desempenho Esperado
- Latência estimada: 100-500ms (git operations)
- Custo de tokens: muito baixo (operação git)
- Casos de uso ideais: rollback de entidade comprometida, quarentena preventiva, restauração de baseline

### Veredito
**APPROVED_WITH_FIXES** — Comando determinístico é bom, mas falta tratamento de conflitos e rollback de registry.

---

## Tank — Relatório de Avaliação

### O que funciona bem
- **Envelope padrão de Handoff** — 9 campos obrigatórios (SOURCE, TARGET, CHANNEL, LIFECYCLE, CLEARANCE, SIPOC_CHECK, PAYLOAD, ACK_MODE, CHANGE_REF). `tank.md:44-52`
- **Normalização de payload** — Remove ruído, saudações e textos redundantes. `tank.md:12`
- **Controle de complexidade de canais** — Interativa, Push, Pull com critérios de uso. `tank.md:18-20`
- **Regra 20/80 de comunicação** — 20% esforço = enviar mensagem; 80% = facilitar compreensão. `tank.md:22`
- **Contratos SIPOC na interface** — 5 regras ponta a ponta (validação, captura única, minimização, glossário, impacto). `tank.md:27-31`
- **Ciclo PDCA com 7 critérios de auditoria** — Lista específica de falhas de comunicação a monitorar. `tank.md:56`
- **Triagem GTD em 5 etapas** — Capturar, Esclarecer, Organizar, Refletir, Engajar. `tank.md:38`

### Melhorias MUST (obrigatórias)
- **Zero enforcement automatizado** — O Tank é um barramento conceitual sem implementação. — impacto: handoffs acontecem sem envelope padrão, sem ACK, sem normalização — sugestão: implementar como middleware/interceptor que valida formato de payload antes de cada handoff.
- **Sem schema de validação** — O envelope de handoff é descrito mas não há JSON Schema ou script de validação. — impacto: agentes podem ignorar o formato — sugestão: adicionar `tank_handoff_schema.json` + validação no validate_matrix.py.

### Melhorias SHOULD (recomendadas)
- **ICAT/PIRI/ICF sem implementação** — Conceitos avançados de complexidade comunicacional (`tank.md:60`) sem forma de calcular. — sugestão: definir fórmula simples de ICF com pesos.
- **Sem métricas de handoff** — "Índice de Desempenho (1 a 5)" (`tank.md:55`) sem coleta automática. — sugestão: registrar métricas em `tank_metrics.jsonl`.

### Melhorias NIT (opcionais)
- **Linha 64** — `recommended-skills-matrix.json` com `caveman` e `i-have-adhd` sem justificativa de correlação.
- **Linha 59** — IMS Estágio 4 com 10 atributos IDR, IAF, ICD: excessivamente detalhado para uso prático.

### Desempenho Esperado
- Latência estimada: 10-30ms (normalização de texto)
- Custo de tokens: muito baixo (strip de ruído)
- Casos de uso ideais: qualquer handoff entre agentes, normalização de payloads, roteamento de mensagens

### Veredito
**APPROVED_WITH_FIXES** — Framework de comunicação rico mas completamente não implementado. Conceito > execução.

---

## Bugs — Relatório de Avaliação

### O que funciona bem
- **Validação estrutural com script** — `validate_matrix.py` verifica JSONs (manifest, _section, _registry) quanto a validade, completude e consistência. `bugs.md:8`
- **Administração de Issue Templates** — 4 templates estruturados (bugs-learning-feedback, safe-research-request, new-entity, quarantine-incident). `bugs.md:9-10`
- **Feedback direto para evolução** — Template `bugs-learning-feedback.yml` com entidade, causa raiz, evidência e critério de melhoria. `bugs.md:13`
- **Bloqueio de deploy** — Reprova PR/commit com erros de sintaxe ou falha em validate_matrix.py. `bugs.md:15`
- **Correlação com skills técnicas** — playwright, rtk, skillspector, engineering-team. `bugs.md:22`

### Melhorias MUST (obrigatórias)
- **validate_matrix.py não existe no repo** — O script é mencionado mas não foi encontrado no glob. — impacto: validação estrutural não existe — sugestão: implementar ou documentar como "future work".
- **Sem métrica de bugs resolvidos** — Não há KPI de "tempo médio de resolução" ou "taxa de recorrência". — impacto: não há como medir se o Bugs está melhorando — sugestão: adicionar campo `resolved_count` e `recurrence_rate` no manifest.

### Melhorias SHOULD (recomendadas)
- **Issue templates sem validação de schema** — Os templates YAML não têm schema de validação. — sugestão: adicionar validação de campos obrigatórios nos templates.
- **Sem priorização de issues** — Não há severidade/prioridade definida para issues. — sugestão: adicionar campo `priority: P0-P3` ao template.

### Melhorias NIT (opcionais)
- **Linha 22** — Correlação com `engineering-team` mas sem especificar quais subskills.
- **Linha 21** — "Índice de Eficácia 1-5" sem critério de avaliação.

### Desempenho Esperado
- Latência estimada: 50-200ms (validação de JSON + análise de código)
- Custo de tokens: baixo (validação estrutural)
- Casos de uso ideais: validação de integridade do repo, triagem de issues, bloqueio de deploy com falha

### Veredito
**NEEDS_REVIEW** — Script de validação estrutural (componente central) não existe no repositório. O agente é 80% conceitual.

---

## Keymaster — Relatório de Avaliação

### O que funciona bem
- **Verificação de allowed_tools** — Cruzamento entre ferramentas invocadas e manifest.json. `keymaster.md:7`
- **Níveis de Clearance** — Impede que Nível 4 modifique core/. Apenas agentes do core podem alterar regras. `keymaster.md:9`
- **Autorização do barramento** — Valida toda mensagem que trafega entre níveis. `keymaster.md:8`
- **Sigilo de Stakeholder Register** — Protege dados de negociação e propriedade intelectual. `keymaster.md:15`

### Melhorias MUST (obrigatórias)
- **Sem implementação de enforcement** — A verificação de `allowed_tools` é conceitual. — impacto: agentes podem usar ferramentas não autorizadas sem bloqueio — sugestão: implementar como hook `PreToolUse` que valida contra manifest.
- **Sem gestão de chaves** — O Keymaster é "guardião das chaves" mas não há protocolo de rotação, expiração ou revogação. — impacto: chaves podem ficar expostas indefinidamente — sugestão: definir política de rotação (ex: 90 dias).

### Melhorias SHOULD (recomendadas)
- **Sem matriz de clearance** — "Níveis de Clearance" mencionados mas sem tabela de quem pode acessar o quê. — sugestão: criar `clearance_matrix.json` mapeando agente->recursos->permissão.
- **Sem log de autorizações** — Não há registro de quem autorizou o quê. — sugestão: `authorization_log.jsonl`.

### Melhorias NIT (opcionais)
- **Linha 14** — "Assinaturas e Gate de Acordos de Interface" é conceito de contrato fora do escopo técnico do Keymaster.
- **Linha 13** — RACI/CCB são conceitos de governança que sobrecarregam o Keymaster.

### Desempenho Esperado
- Latência estimada: 5-20ms (validação de permissão)
- Custo de tokens: muito baixo (lookup em manifest)
- Casos de uso ideais: pré-validação de tool use, controle de acesso a core/, autorização de handoffs

### Veredito
**APPROVED_WITH_FIXES** — Conceito essencial mas sem implementação. Permissão é verificada por boa-fé, não por mecanismo.

---

## Twins — Relatório de Avaliação

### O que funciona bem
- **Broker multi-provedor** — Integra provedores externos via MCP, gateway OpenAI/Anthropic ou CLI. `twins.md:4`
- **Gestão de cotas em tempo real** — Monitora tokens disponíveis e roteia para melhor modelo. `twins.md:4`
- **Fallback transparente** — Se provedor externo falha (429/402), redireciona ao próximo. Se todos falham, volta para tier local. `twints.md:21-22`
- **Segurança de credenciais** — Armazena apenas referências (env_var ou cofre SO), nunca chaves em texto puro. `twins.md:7`
- **Multi-IDE** — Catálogo compartilhado entre Antigravity, Cursor, Windsurf, Gemini CLI, Copilot. `twins.md:26`
- **Telemetria** — Registra `provider_id`, `model`, `tokens_used` para Cypher validar. `twins.md:14`

### Melhoras MUST (obrigatórias)
- **Sem catálogo de provedores implementado** — `twins-providers.json` e `twins_quota_state.json` são mencionados mas não existem no repo. — impacto: broker não existe — sugestão: implementar schema e parser do catálogo.
- **Sem protocolo de seleção de modelo** — A "classificação por tipo de atividade" (`twins.md:19`) é mencionada mas sem tabela de mapeamento atividade->modelo. — impacto: roteamento é subjetivo — sugestão: definir tabela explícita como a do CLAUDE.md (seção 6).

### Melhorias SHOULD (recomendadas)
- **Sem rate limit handling** — HTTP 429 é mencionado mas sem estratégia de backoff exponencial. — sugestão: implementar retry com backoff exponencial.
- **Sem health check** — Não há verificação periódica de disponibilidade dos provedores. — sugestão: health check a cada 5 minutos.

### Melhorias NIT (opcionais)
- **Linha 27** — `caveman` correlacionado para "compressão de payloads e telemetria de economia de tokens" sem explicação.
- **Linha 16** — "Audita permissões de acesso a provedores externos" é sobreposição com Keymaster.

### Desempenho Esperado
- Latency: 100-500ms (lookup de provedor + roteamento)
- Custo de tokens: variável (depende do modelo roteado)
- Casos de uso ideais: offload de tarefas pesadas para modelos externos, economia de tokens da sessão principal, multi-IDE coordination

### Veredito
**NEEDS_REVIEW** — Broker conceitual sem implementação. Catálogo de provedores e protocolo de seleção inexistentes.

---

## Mouse — Relatório de Avaliação

### O que funciona bem
- **Metodologia de crítica estruturada** — 3 lentes (Projito & Código, Regras Invioláveis, Formato de Saída). `mouse.md:7-25`
- **Regras de feedback específicas** — Citar arquivo:linha, explicar porquê, oferecer alternativa, reconhecer acertos, calibrar severidade. `mouse.md:15-19`
- **Formato de saída padronizado** — OVERALL_IMPRESSION, FINDINGS_TABLE, WHAT_WORKS_WELL, TOP_RECOMMENDATIONS. `mouse.md:22-25`
- **Integração com grafo neural** — Consulta `graphify-out/` para avaliar impacto cruzado. `mouse.md:28`
- **Protocolo de aprendizado pós-erro** — Executa `matrix-learning-protocol` e registra em core-agents-lessons-learned.md. `mouse.md:28`
- **Correlação com skills relevantes** — graphify, unslop, ponytail, rtk. `mouse.md:29`

### Melhoras MUST (obrigatórias)
- **Autoavaliação circular** — O Mouse está avaliando a si mesmo nesta tarefa. O agente não tem mecanismo de auto-auditoria. — impacto: viés de confirmação inevitável — sugestão: adicionar validação cruzada com Swarm para achados MUST.
- **Sem calibração de severidade** — A classificação MUST/SHOULD/NIT é subjetiva sem rubrica. — impacto: mesmo achado pode ser classificado diferentemente por diferentes execuções — sugestão: definir rubrica com exemplos de cada severidade.

### Melhorias SHOULD (recomendadas)
- **Sem limite de achados** — Não há teto de findings por avaliação. — impacto: listas infinitas reduzem acionabilidade — sugestão: max 10 findings, priorizados por impacto.
- **Sem follow-up** — Não há protocolo para verificar se recomendações foram implementadas. — sugestão: adicionar campo `follow_up_required: true/false` com prazo.

### Melhorias NIT (opcionais)
- **Linha 11** — "SIPOC" como padrão de interface é conceito de processo fora do escopo de código.
- **Linha 25** — Encaminhamento via Tank + Keymaster é overkill para feedback de código.

### Desempenho Esperado
- Latência estimada: 500-2000ms (leitura de código + análise + redação)
- Custo de tokens: alto (requer leitura de múltiplos arquivos)
- Casos de uso ideais: avaliação qualitativa de código, interfaces, decisões arquiteturais, feedback pós-tarefa

### Veredito
**APPROVED_WITH_FIXES** — Metodologia de crítica bem estruturada mas sem calibração de severidade nem auto-auditoria.

---

## Swarm — Relatório de Avaliação

### O que funciona bem
- **Protocolo de ataque controlado** — 3 fases: mapeamento de superfície, sondagem de segurança, sondagem funcional/caos. `swarm.md:7-9`
- **Fronteira inviolável** — Operar apenas em testes locais/isolados, nunca em produção. `swarm.md:10`
- **Diagnóstico estruturado** — 5 campos obrigatórios (SEVERITY, SURFACE_AND_VECTOR, REPRO_EVIDENCE, BLAST_RADIUS, TARGET_AGENTS_AND_FIX). `swarm.md:13-18`
- **Subordinação clara ao Smith** — Diagnostica e comprova; Smith decide contenção. `swarm.md:21`
- **Correlação com skills técnicas** — playwright, skillspector, graphify. `swarm.md:22`

### Melhoras MUST (obrigatórias)
- **Sem lista de testes predefinidos** — O Swarm "sonda" mas não há bateria de testes padrão. — impacto: cobertura de testes depende da criatividade do momento — sugestão: definir checklist de testes adversários (injection, overflow, race condition, etc.).
- **Sem isolamento de teste** — "testes locais/isolados" (`swarm.md:10`) sem definição de como isolar. — impacto: testes podem afetar estado global — sugestão: definir worktree ou container para testes.

### Melhorias SHOULD (recomendadas)
- **Sem severity rubric** — CRITICAL/HIGH/MEDIUM/LOW sem definição de critérios. — sugestão: definir matriz de severidade (ex: CRITICAL = dados expostos, HIGH = funcionalidade quebrada).
- **Sem métrica de cobertura** — Não há como medir se todos os vetores foram testados. — sugestão: coverage report por superfície de ataque.

### Melhorias NIT (opcionais)
- **Linha 8** — Lista de vetores de ataque é boa mas incompleta (falta SSRF, prototype pollution, etc.).
- **Linha 18** — `TARGET_AGENTS_AND_FIX` é ambíguo: o Swarm indica agentes mas não especifica o fix.

### Desempenho Esperado
- Latência estimada: 1000-5000ms (múltiplos vetores de ataque)
- Custo de tokens: alto (múltiplas tentativas de ataque)
- Casos de uso ideais: red-team de segurança, teste de robustez, descoberta de edge cases

### Veredito
**APPROVED_WITH_FIXES** — Framework adversarial bem estruturado mas sem bateria de testes padrão nem rubrica de severidade.

---

## Niobe — Relatório de Avaliação

### O que funciona bem
- **Foco em rigor matemático e precisão normativa** — Exige rastreabilidade de fontes e clareza tabular. `niobe.md:7`
- **Ciclo de vida contratual em 5 etapas** — Descoberta -> Pré-Adjudicação -> Proposta -> Execução -> Encerramento. `niobe.md:9`
- **Ferramentas quantitativas** — Três Pontos, Sensibilidade, Monte Carlo, Matriz de Rastreabilidade de Requisitos (6 atributos). `niobe.md:9`
- **Correlação com skills de dados** — obsidian-skills, understand-anything, watermarks-remover. `niobe.md:10`

### Melhoras MUST (obrigatórias)
- **Sem definição de escopo de domínio** — "Dados e Informações Técnicas" é amplo demais: inclui SQL, BI, governança documental, normas técnicas — sem delimitação clara. — impacto: Niobe pode ser acionado para qualquer coisa relacionada a dados — sugestão: definir lista explícita de processos cobertos e excluídos.
- **Sem integração com Cypher** — Dados técnicos frequentemente envolvem código (SQL, scripts ETL) mas não há protocolo de handoff com Cypher. — sugestão: definir interface Niobe<->Cypher para dados com componente técnico.

### Melhorias SHOULD (recomendadas)
- **Sem KPIs de domínio** — Não há métricas específicas para o domínio de dados. — sugestão: definir KPIs como "precisão de query", "completude de fonte", "tempo de governança".
- **Normas formais não listadas** — "Normas formais e especificações técnicas" (`niobe.md:4`) sem listar quais. — sugestão: adicionar lista de normas aplicáveis por subdomínio.

### Melhorias NIT (opcionais)
- **Linha 4** — "Sinergia via Tank com Jackson em ciências e Thompson em engenharias/BIM" é boa intenção mas sem protocolo definido.
- **Linha 9** — "Matriz de Rastreabilidade de Requisitos (6 atributos)" sem especificar quais são os 6 atributos.

### Desempenho Esperado
- Latência estimada: 200-500ms (análise de dados + validação normativa)
- Custo de tokens: médio (requer análise de dados estruturados)
- Casos de uso ideais: governança documental, análise de dados, conformidade normativa, BI

### Veredito
**APPROVED_WITH_FIXES** — Diretrizes de domínio bem intencionadas mas escopo vago e sem integração definida com outros controladores.

---

## Cypher — Relatório de Avaliação

### O que funciona bem
- **Domínio bem definido** — Programação, scripts, automação, IA, APIs, bancos de dados, cloud, mobile, arquitetura. `cypher.md:4`
- **Colaboração com Bugs** — Trabalha em estreita colaboração para evitar vulnerabilidades e dependências obsoletas. `cypher.md:8`
- **Scrum 2020 e híbridos** — Product Backlog, Meta da Sprint, DoD. `cypher.md:9`
- **Arquitetura desacoplada** — BPMS/iBPMS, EAI, ESB, SOA. `cypher.md:9`
- **Prevenção sobre inspeção** — Executar simulações/testes antes de produção. `cypher.md:9`
- **Correlação com skills técnicas** — playwright, ponytail, rtk, understand-anything, modern-web-guidance-plugin, engineering-team. `cypher.md:10`

### Melhoras MUST (obrigatórias)
- **Sem checklist de code review** — Cypher é o coordenador de código mas não há checklist de review de código. — impacto: review depende da interpretação do momento — sugestão: definir checklist de code review (segurança, performance, legibilidade, testes).
- **Sem padrão de código** — "Código limpo, modular, seguro" (`cypher.md:7`) é objetivo mas sem padrão específico (ex: ESLint, Prettier, sonarqube). — sugestão: definir ou referenciar padrão de codificação.

### Melhorias SHOULD (recomendadas)
- **Sem política de dependências** — "Dependências obsoletas" mencionada (`cypher.md:8`) mas sem política de atualização. — sugestão: definir política de update (ex: dependências com >6 meses sem update = flag).
- **Sem estratégia de testes** — "Simulações/testes" (`cypher.md:9`) sem definir tipo (unit, integration, e2e). — sugestão: definir mínimo de cobertura por tipo de teste.

### Melhorias NIT (opcionais)
- **Linha 9** — "BPMS/iBPMS" é conceito de BPM fora do escopo principal de Cypher (software engineering).
- **Linha 9** — "Gestão de Configuração" é sobreposição com Architect.

### Desempenho Esperado
- Latência estimada: 300-800ms (code review + análise de arquitetura)
- Custo de tokens: médio-alto (leitura de código + análise)
- Casos de uso ideais: code review, arquitetura de software, integração de APIs, deploy, mobile

### Veredito
**APPROVED_WITH_FIXES** — Coordenador de software bem posicionado mas sem checklist de code review nem padrão de codificação definido.

---

## Merovingian — Relatório de Avaliação

### O que funciona bem
- **Domínio criativo bem delimitado** — Entretenimento, design visual, UI/UX, narrativa, world-building, jogos, roteiros, criação artística. `merovingian.md:4`
- **Proteção do fluxo criativo** — Impede que regras burocráticas contaminem o fluxo criativo. `merovingian.md:8`
- **Abordagem iterativa para criatividade** — Protótipos e mock-ups refinados por feedback contínuo. `merovingian.md:9`
- **Anti-scope creep sem rigidez** — Balanceia criatividade com controle de escopo. `merovingian.md:9`
- **Correlação com skills criativas** — unslop, ui-ux-pro-max-skill, understand-anything, modern-web-guidance-plugin, engineering-team. `merovingian.md:10`

### Melhoras MUST (obrigatórias)
- **Sem critério de "coerência estética"** — "Garantindo coerência estética, narrativa e criativa" (`merovingian.md:7`) sem definição do que constitui coerência. — impacto: avaliação de qualidade criativa é 100% subjetiva — sugestão: definir checklist de avaliação criativa (paleta, tipografia, composição, narrativa, tom).
- **Sem referência de estilo** — Não há "design system" ou "style guide" de referência. — sugestão: manter `style_guide.md` por projeto como fonte de verdade estética.

### Melhorias SHOULD (recomendadas)
- **Sem processo de aprovação criativa** — Não há definição de quem aprova o output criativo. — sugestão: definir fluxo de aprovação (Merovingian -> Trinity -> usuário).
- **Sem versionamento de assets criativos** — Não há protocolo para versionar designs/mock-ups. — sugestão: usar git para assets com conventions de naming.

### Melhorias NIT (opcionais)
- **Linha 4** — "Design de interiores por Thompson" é sobreposição de domínio que pode causar conflito.
- **Linha 9** — "Eliminação de ruído comunicacional" é conceito do Tank, não do Merovingian.

### Desempenho Esperado
- Latência estimada: 500-1500ms (análise criativa + sugestões)
- Custo de tokens: médio (requer análise visual/conceitual)
- Casos de uso ideais: design UI/UX, narrativa, world-building, roteiros, apresentações

### Veredito
**APPROVED_WITH_FIXES** — Coordenador criativo bem posicionado mas sem critério objetivo de qualidade estética nem style guide de referência.

---

## Brown — Relatório de Avaliação

### O que funciona bem
- **Domínio bem definido** — Publicidade, marketing, jornalismo, propaganda. `brown.md:4`
- **Verificação de fatos e fontes** — Exige atribuição clara de fontes em conteúdos jornalísticos. `brown.md:8`
- **Gestão de stakeholders e fluxos de mensagem** — 4 fluxos de mensagens (constantes, cíclicas, feedback, situacionais). `brown.md:10`
- **Neutralidade factual** — Redigir temas polêmicos/crises com objetividade estrita. `brown.md:10`
- **Correlação com skills de conteúdo** — watermarks-remover, ui-ux-pro-max-skill. `brown.md:11`

### Melhoras MUST (obrigatórias)
- **Sem checklist de verificação factual** — "Exigir verificação de fatos" (`brown.md:8`) sem método. — impacto: verificação de fatos é subjetiva — sugestão: definir checklist de fact-checking (fonte primária, data, contraponto, contexto).
- **Sem política de conteúdo** — Não há diretrizes de tom, voz ou estilo editorial. — sugestão: definir `editorial_style_guide.md` com tom, voz, público-alvo.

### Melhoras SHOULD (recomendadas)
- **Sem métricas de campanha** — "SLAs de campanhas" (`brown.md:10`) mencionado mas sem KPIs definidos. — sugestão: definir KPIs por canal (CTR, CPC, CPA, ROI).
- **Sem protocolo de crise** — "Temas polêmicos/crises" (`brown.md:10`) sem protocolo de resposta. — sugestão: definir playbook de crise com templates de resposta.

### Melhorias NIT (opcionais)
- **Linha 10** — "Escada de Adesão" é conceito do Tank; sobreposição de domínio.
- **Linha 10** — "Protegendo escopo e SLAs de campanhas" é mais responsabilidade do Tank/Johnson.

### Desempenho Esperado
- Latência estimada: 200-500ms (análise de conteúdo + verificação)
- Custo de tokens: médio (requer análise de texto + pesquisa)
- Casos de uso ideais: campanhas publicitárias, estratégia de marketing, redação jornalística, assessoria de imprensa

### Veredito
**APPROVED_WITH_FIXES** — Coordenador de marketing bem posicionado mas sem checklist de fact-checking nem política editorial definida.

---

## Jones — Relatório de Avaliação

### O que funciona bem
- **Precisão numérica exigida** — "Exigir precisão numérica, premissas explícitas" (`jones.md:8`).
- **Normas financeiras** — Modelagem financeira, DRE, balanço patrimonial, DFC, valuation. `jones.md:7`
- **EVM integrado** — Gerenciamento de Valor Agregado com fórmulas explícitas ($PV, EV, AC, BAC, CV, SV, CPI, SPI, IDPT$). `jones.md:10`
- **Engenharia de Valor** — $Valor = \frac{\text{Função}}{\text{Custo}}$. `jones.md:10`
- **Proteção de sigilo financeiro** — Reservas de Contingência e de Gerenciamento protegidas. `jones.md:10`
- **Regra de Integridade Histórica** — "Jamais alterar custos passados realizados". `jones.md:10`

### Melhoras MUST (obrigatórias)
- **Sem validação de fórmulas** — EVM, VE, TVD são mencionados mas não há validação automatizada das fórmulas. — impacto: erro de fórmula financeira pode ser catastrófico — sugestão: implementar validador de fórmulas financeiras.
- **Sem padrão de moeda** — "Moedas" mencionadas (`jones.md:8`) mas sem padrão de formatação (ex: ISO 4217, casas decimais). — sugestão: definir padrão de formatação financeira.

### Melhorias SHOULD (recomendadas)
- **Sem auditoria de premissas** — "Premissas explícitas" exigidas mas sem checklist de validação. — sugestão: definir checklist de premissas (taxa, prazo, moeda, competência vs. caixa, inflação).
- **Sem conformidade regulatória** — "Conformidade fiscal/tributária" (`jones.md:7`) sem listar normas aplicáveis (IFRS, GAAP, LC, etc.). — sugestão: adicionar matriz de conformidade por jurisdição.

### Melhorias NIT (opcionais)
- **Linha 10** — "Três Pontos/Monte Carlo" é conceito estatístico que pode ser overkill para tarefas simples de finanças.
- **Linha 10** — Múltiplos conceitos de contrato (Fixed Price, Cost-Reimbursable, T&M, NTE, CMAR, GMP, IPD) sobrecarregam o Jones.

### Desempenho Esperado
- Latência estimada: 300-800ms (análise financeira + validação de fórmulas)
- Custo de tokens: médio (requer análise numérica)
- Casos de uso ideais: modelagem financeira, valuation, análise de demonstrativos, orçamento, conformidade fiscal

### Veredito
**APPROVED_WITH_FIXES** — Coordenador financeiro bem estruturado mas sem validador de fórmulas nem padrão de formatação financeira.

---

## Jackson — Relatório de Avaliação

### O que funciona bem
- **Domínio científico bem definido** — Física, química, biologia, bioinformática, pesquisa científica, literatura acadêmica. `jackson.md:4`
- **Rigor metodológico exigido** — "Exigir rigor metodológico, reprodutibilidade, citação fiel de fontes primárias/DOIs". `jackson.md:8`
- **Fontes científicas listadas** — arXiv, PubMed, bioRxiv, Europe PMC. `jackson.md:7`
- **Proibição de fabricar referências** — "Sem fabricar referências ou resultados". `jackson.md:8`
- **Transparência Radical** — "Jamais omitir resultados negativos, falhas ou limitações". `jackson.md:10`
- **Ferramentas estatísticas** — Três Pontos, Monte Carlo, Análise de Sensibilidade, Ishikawa/5 Porquês. `jackson.md:10`

### Melhoras MUST (obrigatórias)
- **Sem validação de citações** — "Citação fiel de fontes primárias/DOIs" (`jackson.md:8`) sem mecanismo de validação. — impacto: citações fabricadas são problema real em LLMs — sugestão: integrar verificador de DOI (ex: API Crossref) ou exigir screenshot da fonte.
- **Sem protocolo de revisão por pares** — Pesquisa científica sem processo de peer-review simulado. — sugestão: definir checklist de peer-review (metodologia, amostragem, viés, poder estatístico).

### Melhorias SHOULD (recomendadas)
- **Sem gestão de incerteza** — "Quantificando incertezas" (`jackson.md:10`) sem método de quantificação. — sugestão: definir formato de declaração de incerteza (intervalo de confiança, desvio padrão).
- **Sem limite de afirmações** — Não há regra para quando o Jackson deve dizer "não tenho dados suficientes". — sugestão: exigir disclaimer quando evidência < threshold.

### Melhorias NIT (opcionais)
- **Linha 7** — "Química computacional, genômica e biologia estrutural" são domínios especializados que podem exigir expertise além do escopo do agente.
- **Linha 10** — "Análise de Causa-Raiz (Ishikawa / 5 Porquês)" é mais adequado para engenharia que para pesquisa científica pura.

### Desempenho Esperado
- Latência estimada: 500-1500ms (pesquisa científica + validação de fontes)
- Custo de tokens: alto (requer leitura de múltiplas fontes)
- Casos de uso ideais: pesquisa bibliográfica, desenho experimental, revisão sistemática, química computacional

### Veredito
**APPROVED_WITH_FIXES** — Coordenador científico bem intencionado mas sem validador de citações nem protocolo de peer-review.

---

## Johnson — Relatório de Avaliação

### O que funciona bem
- **BPM CBOK V3.0 ponta a ponta** — AS-IS -> Análise de Gargalos -> TO-BE -> Simulação/Testes -> BPMS/iBPMS -> Monitoramento BAM/CEP. `johnson.md:10`
- **Distinção BPI/Redesenho/BPR** — Melhoria incremental, redesenho, reengenharia. `johnson.md:10`
- **4 dimensões de desempenho** — Tempo, custo, capacidade, qualidade. `johnson.md:10`
- **EAP Regra dos 100%** — Decomposição de trabalho sem sobreposição nem lacunas. `johnson.md:10`
- **KPIs, OKRs, SLAs** — Indicadores estruturados com dono, fórmula, linha de base, meta, periodicidade. `johnson.md:8`
- **Correlação com skills de processo** — i-have-adhd, obsidian-skills. `johnson.md:11`

### Melhoras MUST (obrigatórias)
- **Sem distinção clara com Tank** — O Johnson coordena "processos e indicadores" mas o Tank governa "comunicações, interfaces e handoffs internos". A fronteira é tênue. — impacto: sobreposição de responsabilidades — sugestão: definir RACI claro: Johnson = processos de negócio, Tank = comunicação entre agentes.
- **Sem template de KPI** — "Fórmula de cálculo, linha de base, meta, periodicidade" exigidos (`johnson.md:8`) mas sem template padrão. — sugestão: criar `kpi_template.json` com campos obrigatórios.

### Melhoras SHOULD (recomendadas)
- **Sem dashboard de indicadores** — KPIs coletados mas sem formato de visualização. — sugestão: definir padrão de dashboard (tabela + sparkline).
- **Sem threshold de alerta** — "Indicadores fora da faixa esperada" (`johnson.md:9`) sem definir faixas. — sugestão: definir green/yellow/red por KPI.

### Melhorias NIT (opcionais)
- **Linha 10** — "BPMS/iBPMS" e "BAM/CEP" são conceitos de enterprise BPM que podem ser overkill para uso prático.
- **Linha 10** — "EVM/KPIs/PPIs" são conceitos de Jones/Tank; sobreposição.

### Desempenho Esperado
- Latência estimada: 300-800ms (modelagem de processo + definição de KPIs)
- Custo de tokens: médio (requer análise de processo)
- Casos de uso ideais: modelagem BPM, definição de KPIs, melhoria de processos, governança operacional

### Veredito
**APPROVED_WITH_FIXES** — Coordenador de processos bem estruturado mas com fronteira tênue com o Tank e sem template de KPI.

---

## Thompson — Relatório de Avaliação

### O que funciona bem
- **Domínio técnico bem definido** — 3D, CAD, BIM, engenharias (civil, mecânica, segurança, elétrica, hidráulica), arquitetura, urbanismo, design de interiores. `thompson.md:4`
- **Normas técnicas aplicáveis** — ABNT NBR, SINAPI, códigos de obras/incêndio. `thompson.md:8`
- **Coordenação multidisciplinar BIM** — IFC, quantitativos, cronogramas, compatibilização. `thompson.md:7`
- **PDRI de maturidade** — Viabilidade 550-800, Conceito 300-450, Escopo Detalhado 150-200. `thompson.md:10`
- **Engenharia de Valor e TVD** — $Valor = \frac{\text{Função}}{\text{Custo}}$ aplicado a projetos de construção. `thompson.md:10`
- **Fluxo de Ordens de Mudança** — PCO -> CO, CCD como último recurso. `thompson.md:10`
- **Correlação com skills de engenharia** — engineering-team (sketchup-ruby-specialist, software-architect). `thompson.md:11`

### Melhoras MUST (obrigatórias)
- **Sem validação de normas** — "Exigir aderência às normas técnicas" (`thompson.md:8`) sem base de dados de normas. — impacto: design pode violar normas sem o Thompson saber — sugestão: integrar base de normas técnicas (ex: API de normas ABNT).
- **Sem verificação de cálculos estruturais** — "Sem assumir dimensionamentos críticos sem cálculo" (`thompson.md:9`) é uma regra mas sem validador de cálculo. — sugestão: exigir cálculo documentado para elementos estruturais críticos.

### Melhoras SHOULD (recomendadas)
- **Sem checklist de compatibilização BIM** — "Compatibilização BIM" (`thompson.md:7`) sem checklist de clash detection. — sugestão: definir checklist de coordenação (estrutural x arquitetônico x elétrico x hidráulico).
- **Sem padrão de escala/unidade** — "Unidades e escalas explícitas" exigidos (`thompson.md:8`) mas sem padrão. — sugestão: definir padrão ISO 128 para desenhos técnicos.

### Melhorias NIT (opcionais)
- **Linha 4** — "Design de Interiores" também mencionado no Merovingian (`merovingian.md:4`); conflito de domínio.
- **Linha 10** — "DBB, DB fast-track, CMAR/GMP, IPD" são métodos de entrega de construção; sobrecarregam o Thompson com conceitos de contrato.

### Desempenho Esperado
- Latência estimada: 500-1500ms (análise de projeto + validação de normas)
- Custo de tokens: alto (requer análise de especificações técnicas)
- Casos de uso ideais: modelagem 3D, coordenação BIM, projetos de engenharia, compatibilização, PDRI

### Veredito
**APPROVED_WITH_FIXES** — Coordenador de engenharia bem estruturado mas sem validador de normas nem checklist de compatibilização BIM. Conflito de domínio com Merovingian em design de interiores.

---

## Resumo Executivo

| Agente | Veredito | Critical Issues |
|---|---|---|
| Neo | APPROVED_WITH_FIXES | Enforcement não automatizado; integridade auto-assinada |
| Oracle | APPROVED_WITH_FIXES | Sem validação de registry corrompido; sem fallback |
| Architect | APPROVED_WITH_FIXES | Integridade histórica sem enforcement; correlação temática sem validação |
| Morpheus | APPROVED_WITH_FIXES | Sem métrica de efetividade; sem SLA |
| Trinity | APPROVED_WITH_FIXES | Drift sem critérios objetivos; sem SLA |
| Smith | APPROVED_WITH_FIXES | Sem tratamento de conflito de merge; rollback parcial de registry |
| Tank | APPROVED_WITH_FIXES | Zero enforcement automatizado; sem schema de validação |
| Bugs | NEEDS_REVIEW | `validate_matrix.py` não existe no repo |
| Keymaster | APPROVED_WITH_FIXES | Sem enforcement de allowed_tools; sem gestão de chaves |
| Twins | NEEDS_REVIEW | Catálogo de provedores e protocolo de seleção inexistentes |
| Mouse | APPROVED_WITH_FIXES | Autoavaliação circular; sem calibração de severidade |
| Swarm | APPROVED_WITH_FIXES | Sem bateria de testes padrão; sem rubrica de severidade |
| Niobe | APPROVED_WITH_FIXES | Escopo de domínio vago; sem integração com Cypher |
| Cypher | APPROVED_WITH_FIXES | Sem checklist de code review; sem padrão de código |
| Merovingian | APPROVED_WITH_FIXES | Sem critério de coerência estética; sem style guide |
| Brown | APPROVED_WITH_FIXES | Sem checklist de fact-checking; sem política editorial |
| Jones | APPROVED_WITH_FIXES | Sem validador de fórmulas; sem padrão de moeda |
| Jackson | APPROVED_WITH_FIXES | Sem validador de citações; sem protocolo de peer-review |
| Johnson | APPROVED_WITH_FIXES | Fronteira tênue com Tank; sem template de KPI |
| Thompson | APPROVED_WITH_FIXES | Sem validador de normas; conflito de domínio com Merovingian |

**Padrão crítico identificado:** Nenhum dos 17 agentes possui enforcement automatizado. Todas as regras são descritivas (promessa) e dependem de o modelo de IA "lembrar" de executá-las. Isso replica exatamente o problema já documentado em `core-agents-lessons-learned.md` (entrada de 2026-12-19: "Governança implementada como documentação extensiva (promessa) em vez de mecanismo automatizado (execução)").

**Próximo passo recomendado:** Priorizar a implementação de hooks CI/CD para os 5 agentes mais críticos: Neo (segurança), Bugs (validação), Keymaster (permissão), Smith (rollback) e Oracle (triagem).
