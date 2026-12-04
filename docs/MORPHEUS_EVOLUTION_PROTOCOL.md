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
- **Arquivos/Referências:** Caminhos alterados ou consultados.
```

4. **Estratégia `overlay` vs `direct-and-overlay`:**
   - Para plugins de terceiros/marketplace (`upstream_sync_mode: "overlay"`), concentre o aprendizado em `knowledge/lessons-learned.md` para preservar customizações em atualizações futuras.
   - Para agentes/plugins próprios (`upstream_sync_mode: "direct-and-overlay"`), registre em `knowledge/lessons-learned.md` e promova regras estruturais recorrentes para `SKILL.md`/`AGENT.md` ou `SECTION_CONTEXT.md` mantendo o orçamento de tokens da `Oracle`.
5. **Atualizar `manifest.json`:** atualizar `evolution.last_evolved_at` e incrementar `evolution.lessons_count`.
6. **Validar:** rodar `python scripts/validate_matrix.py`.

---

## 3. Protocolo de Pesquisa em Repositórios Seguros (`Morpheus` + Auditor Externo)

1. **Restrição de Fontes (*Allowlist*):** marketplaces oficiais, documentação oficial de SDKs/fornecedores e repositórios verificados no GitHub.
2. **Auditoria Obrigatória:** antes de copiar qualquer arquivo para `plugins/` ou `agents/`, submeta o candidato a um scanner de segurança de skills (como **NVIDIA SkillSpector / `skill-inspector`**) e às checagens do `Neo`.
3. **Integração Controlada:** somente após aprovação conjunta de `Auditor + Neo + Bugs + Trinity`, o `Architect` cria/associa a seção temática e cataloga o novo `skill-###` ou `agent-###`.
