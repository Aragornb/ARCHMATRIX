# Protocolo de Evolução Contínua (`Morpheus` + `Bugs` + Auditoria de Segurança)

Este documento define o fluxo operacional de melhoria contínua da **ARCHMATRIX** para que cada tarefa executada e cada erro corrigido aprimorem de forma segura e rastreável a própria Skill (`plugins/<section-slug>/skill-###`) ou Agente (`agents/<section-slug>/agent-###`).

---

## 1. Divisão Clara de Papéis

| Papel | Responsabilidade |
| :--- | :--- |
| **Skill ou Agente Designado (Nível 4)** | **Quem aprende.** Executa o protocolo de aprendizado, registra a lição em `knowledge/lessons-learned.md` e atualiza seu `manifest.json`. |
| **`Morpheus` (Nível 2)** | **Quem força o aprendizado e pesquisa externamente.** Garante que a Skill/Agente não encerre um ciclo pós-erro sem aprender e conduz pesquisas em repositórios seguros em conjunto com um auditor de skills externo (como **NVIDIA SkillSpector / `skill-inspector`**). |
| **`Bugs` (Nível 3)** | **Quem administra os Templates de Issue e gera feedback.** Recebe/estrutura falhas via `.github/ISSUE_TEMPLATE/`, aponta causa raiz técnica para a Skill/Agente e valida a correção com `scripts/validate_matrix.py`. |
| **Auditor de Segurança de Skills** | **Portão externo recomendado (ex.: NVIDIA SkillSpector).** Analisa toda skill, agente ou repositório externo pesquisado antes de qualquer entrada na ARCHMATRIX. |
| **`Neo` (Nível 0) & `Trinity` (Nível 2)** | Validam ausência de segredos/prompt injection (`Neo`) e aderência temática ao `SECTION_CONTEXT.md` (`Trinity`). |
| **`Architect` (Nível 1)** | Atualiza ou cria seções temáticas, valida metadados e sincroniza `_registry.json`. |
| **`Tank` & `Keymaster` (Nível 3)** | Formam o barramento transversal pelo qual **`Morpheus`** e **`Architect`** trocam informações normalizadas e autorizadas com todos os níveis (0 a 4). |

---

## 2. Fluxo de Aprendizado Pós-Execução / Pós-Correção

```mermaid
flowchart LR
    T["Execução / Erro Corrigido"] --> B["Bugs: Feedback técnico (bugs-learning-feedback.yml)"]
    B --> M["Morpheus: Força execução do protocolo de aprendizado"]
    M --> E["Skill ou Agente designado: Aprende"]
    E --> L["Grava em knowledge/lessons-learned.md + manifest.json"]
    L --> V["Bugs + Neo + Trinity: Validam"]
    V --> A["Architect: Atualiza registro / seção"]
```

### Passos Obrigatórios Executados pela Skill ou Agente

1. **Identificar a entidade executante** (`plugins/<section-slug>/skill-###` ou `agents/<section-slug>/agent-###`).
2. **Analisar o feedback do `Bugs` ou a correção do usuário:** o que falhou, por que falhou e qual regra evita a recorrência.
3. **Registrar em `knowledge/lessons-learned.md`** dentro da própria pasta da entidade:

```markdown
## [YYYY-MM-DD] Título curto da lição
- **Origem:** Correção de execução | Feedback Bugs (`issue #...`)
- **Contexto / Erro:** O que ocorreu e qual foi o comportamento inadequado.
- **Causa Raiz:** Por que a instrução ou script falhou.
- **Regra Aplicada:** O que passa a ser feito diferente daqui em diante.
- **Evidência (Contraste):** Resultado observado antes vs. depois (comando, saída, arquivo:linha) que sustenta a lição. Sem contraste observável, a lição NÃO é registrada.
- **Arquivos/Referências:** Caminhos alterados ou consultados.
```

> **Regra de Evidência (alinhada ao *recursive agent harnessing*):** toda lição exige um contraste observável — o comportamento/resultado **antes** vs. **depois** da regra aplicada, verificável por comando, teste ou referência concreta. Lições sem evidência de contraste são rejeitadas pelo `Bugs` na validação do ciclo.


4. **Estratégia `overlay` vs `direct-and-overlay`:**
   - Para plugins de terceiros/marketplace (`upstream_sync_mode: "overlay"`), concentre o aprendizado em `knowledge/lessons-learned.md` para preservar customizações em atualizações futuras.
   - Para agentes/plugins próprios (`upstream_sync_mode: "direct-and-overlay"`), registre em `knowledge/lessons-learned.md` e promova regras estruturais recorrentes para `SKILL.md`/`AGENT.md` ou `SECTION_CONTEXT.md` mantendo o orçamento de tokens da `Oracle`.
5. **Registrar reflection note da execução (`knowledge/runs.jsonl`):** ao concluir qualquer tarefa com aprendizado relevante, anexe uma linha JSONL na própria entidade com o contraste observado (recursão de tarefa):
   ```json
   {"date": "YYYY-MM-DD", "task": "resumo curto", "before": "comportamento/resultado antes", "after": "comportamento/resultado depois", "adopted": true, "evidence": "comando/teste/arquivo:linha"}
   ```
   - `adopted: true` só quando o contraste demonstrou melhora; caso contrário `false` (candidata rejeitada).
   - Este registro alimenta a recursão de harness: lições adotadas de `runs.jsonl` podem ser promovidas a `lessons-learned.md` pelo `Morpheus`.
6. **Atualizar `manifest.json`:** atualizar `evolution.last_evolved_at` e incrementar `evolution.lessons_count`.
7. **Validar:** rodar `python scripts/validate_matrix.py` (exigindo `[ARCHMATRIX VERDICT] PASS`).

### Destino da Lição pelo Tipo (Fonte Única — Sem Duplicação)

| Tipo de Conhecimento | Destino Único | O que NÃO fazer |
| :--- | :--- | :--- |
| **Como fazer / arquitetura / regra recorrente** | `SKILL.md` / `AGENT.md` (se `direct-and-overlay`) ou `docs/ARCHITECTURE.md` | Não repetir o mesmo procedimento em vários `.md` |
| **Por que foi decidido assim (decisão)** | `SECTION_CONTEXT.md` ou documento da decisão | Não misturar decisões gerais com logs de erro em `lessons-learned.md` |
| **Particularidade de ambiente / IDE / SO** | `integrations/` ou `docs/MIGRATION_GUIDE.md` | Não gravar paths pessoais ou regras de uma IDE dentro de skills |
| **Erro corrigido / feedback `Bugs`** | `<entity>/knowledge/lessons-learned.md` + `manifest.json` | Não deixar lições sem atualizar `lessons_count` |
| **Contraste por execução (reflection note)** | `<entity>/knowledge/runs.jsonl` (JSONL append-only) | Não duplicar runs.jsonl em lessons-learned.md; promover apenas as adotadas |
| **Lacuna de segurança / detecção (`Neo`)** | `core/level-0-security/neo-knowledge/` via `scripts/neo_learning.py` | Não editar `learned_signatures.json` à mão sem hash SHA-256 |

---

## 3. Protocolo de Pesquisa em Repositórios Seguros (`Morpheus` + Auditor Externo)

1. **Restrição de Fontes (*Allowlist*):** marketplaces oficiais, documentação oficial de SDKs/fornecedores e repositórios verificados no GitHub.
2. **Auditoria Obrigatória:** antes de copiar qualquer arquivo para `plugins/` ou `agents/`, submeta o candidato a um scanner de segurança de skills (como **NVIDIA SkillSpector / `skill-inspector`**) e às checagens do `Neo`.
3. **Integração Controlada:** somente após aprovação conjunta de `Auditor + Neo + Bugs + Trinity`, o `Architect` cria/associa a seção temática e cataloga o novo `skill-###` ou `agent-###`.

---

## 4. Aprendizado Seguro do `Neo` (Nível 0 ↔ `Morpheus`)

```mermaid
flowchart LR
    INC["Incidente Neo (neo_incidents.jsonl — runtime PLUGIN_DATA, redatado)"] --> REV["Morpheus: neo_learning.py review"]
    REV --> PROP["Proposta segura: neo_learning.py propose (ReDoS + precisão + corpus benigno)"]
    PROP --> APPR["Aprovação tripla + Keymaster: approve --by morpheus --by bugs --by trinity"]
    APPR --> HASH["SHA-256 + neo_manifest.json + lessons-learned.md"]
    HASH --> LOAD["Hook Engine & validate_matrix.py carregam aditivamente"]
```

- **Monotonicidade:** proteções *built-in* do `Neo` permanecem imutáveis no código; assinaturas aprendidas só adicionam cobertura.
- **Integridade:** se `integrity_sha256` falhar, o motor ignora a base aprendida, registra `NeoKnowledgeIntegrityFailure`, mantém os *built-ins* ativos e bloqueia o CI.
- **Comandos principais:**
  ```bash
  python scripts/neo_learning.py review
  python scripts/neo_learning.py report --type false-negative --kind secret --description "..."
  python scripts/neo_learning.py propose --kind secret --pattern "..." --description "..." --positive '["prefix_","A*24"]' --negative '["safe"]'
  python scripts/neo_learning.py approve neo-sig-005 --by morpheus --by bugs --by trinity
  python scripts/neo_learning.py verify
  ```

---

## 5. Medição de Eficácia do Aprendizado (Recursão de Harness)

Toda lição adotada (em `<entity>/knowledge/lessons-learned.md` ou `core-agents-lessons-learned.md`) deve ter sua eficácia verificada pelo `Bugs` na primeira execução seguinte que exercitar a regra:

1. **Critério objetivo:** re-executar o cenário que originou a lição (comando, teste ou fluxo) e confirmar que o resultado **depois** é o esperado pela **Regra Aplicada** — o contraste registrado na *reflection note* (`runs.jsonl`) deve se reproduzir.
2. **Registro do resultado:** anexar ao final da entrada da lição `**Eficácia:** confirmada AAAA-MM-DD via <comando>` quando reproduzida, ou `**Eficácia:** não reproduzida AAAA-MM-DD — causa: <motivo>` quando falhar.
3. **Lição ineficaz:** se a regra não se reproduzir, o `Bugs` reabre o ciclo (nova causa raiz via 5 Porquês) — a lição só permanece registrada com o motivo da não reprodução explícito.
4. **Métricas de evolução:** o `Morpheus` pode auditar a razão `adopted / total` de `runs.jsonl` por entidade para calibrar agressividade de propostas (taxa de adoção saudável: > 50%).
