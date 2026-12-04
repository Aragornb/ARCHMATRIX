---
name: matrix-safe-research
description: >
  Protocolo do Morpheus para pesquisar novas skills, agentes e práticas em
  repositórios seguros em conjunto obrigatório com um auditor de segurança de
  skills (como NVIDIA SkillSpector / skill-inspector), antes de catalogar via Architect.
---

# ARCHMATRIX Safe Research Protocol (Morpheus + Auditoria de Segurança)

Use este protocolo sempre que for necessário buscar novas skills, agentes ou padrões externos para preencher uma lacuna da ARCHMATRIX.

## 1. Fontes Seguras Permitidas (*Allowlist*)

1. Marketplaces oficiais da plataforma/IDE (ex.: Antigravity Marketplace oficial e parceiros verificados).
2. Documentação oficial dos fornecedores/SDKs (Google, Vercel, Firebase, Flutter, MongoDB, NVIDIA, OpenAI, Anthropic, etc.).
3. Repositórios verificados de organizações oficiais no GitHub.

Rejeite imediatamente fontes anônimas, scripts ofuscados ou repositórios sem proveniência clara.

## 2. Portão de Auditoria de Segurança (NVIDIA SkillSpector ou Equivalente)

Antes de copiar qualquer arquivo para `plugins/` ou `agents/`:

1. **Inspeção obrigatória:** execute um auditor de segurança de skills (recomendado: **NVIDIA SkillSpector / `skill-inspector`**) sobre a pasta ou repositório candidato.
2. **Critério de aprovação:** nenhum achado crítico de exfiltração, execução arbitrária oculta, permissões excessivas ou prompt injection.
3. **Verificação `Neo`:** confirme ausência de segredos ou comandos para acessar caminhos fora de escopo.

## 3. Catalogação Controlada (`Architect` + `Trinity` + `Bugs`)

1. **Alocação em seção (`Architect`):** associe a nova skill/agente a uma seção existente em `plugins/<section-slug>/` ou `agents/<section-slug>/` (ou crie uma nova seção com `_section.json` e `SECTION_CONTEXT.md`).
2. **Coerência temática (`Trinity`):** garanta que o conhecimento está correlacionado à temática da seção.
3. **Validação final (`Bugs`):** execute `python scripts/validate_matrix.py` e atualize `plugins/_registry.json` ou `agents/_registry.json`.
