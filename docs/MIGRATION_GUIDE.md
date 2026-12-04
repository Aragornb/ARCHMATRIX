# Guia de Migração e Catalogação — ARCHMATRIX

Este guia explica como importar ou criar Skills (Plugins) e Agentes no seu fork/clone do **ARCHMATRIX**, associando cada entidade a uma seção temática por semelhança de processos.

## 1. Estrutura Obrigatória por Seção e Entidade

### Plugins (`plugins/<section-slug>/skill-###/`)
```text
plugins/<section-slug>/
├── _section.json          # Contrato da seção temática e lista de IDs
├── SECTION_CONTEXT.md     # Contexto correlacionado e fronteiras temáticas
└── skill-###/
    ├── SKILL.md           # Instruções operacionais
    ├── manifest.json      # Metadados padronizados (incluindo "section" e "evolution")
    ├── knowledge/         # Dados de apoio e lessons-learned.md
    └── scripts/           # Scripts auxiliares (.gitkeep se vazio)
```

### Agentes (`agents/<section-slug>/agent-###/`)
```text
agents/<section-slug>/
├── _section.json          # Contrato da seção temática e lista de IDs
├── SECTION_CONTEXT.md     # Contexto correlacionado e fronteiras temáticas
└── agent-###/
    ├── AGENT.md           # Instruções do agente
    ├── manifest.json      # Metadados padronizados (incluindo "section" e "evolution")
    ├── knowledge/         # Materiais de apoio e lessons-learned.md
    └── scripts/           # Scripts auxiliares (.gitkeep se vazio)
```

## 2. Regra do `Architect` para Seções Temáticas

1. **Preservação da origem:** Ao importar skills existentes de sua IDE/marketplace, copie os arquivos mantendo o `SKILL.md` funcional original intacto.
2. **Associação ou criação de seção:**
   - Consulte `plugins/_registry.json` ou `agents/_registry.json` (`sections`) para localizar uma seção com mesma família de processos, temática e `domain_controller`.
   - Se existir, aloque a nova entidade em `<section-slug>/skill-###` (ou `agent-###`) e atualize `_section.json` e `SECTION_CONTEXT.md`.
   - Se não existir seção compatível, crie uma nova pasta `<section-slug>/` em `kebab-case` com `_section.json` e `SECTION_CONTEXT.md` garantindo correlação temática.
3. **Separação de artefatos:** scripts executáveis vão para `scripts/` e materiais de referência/contexto vão para `knowledge/`.
4. **Numeração imutável e índices:** atribua o próximo ID sequencial livre (`skill-###` / `agent-###`) e atualize `plugins/_registry.json` e `agents/_registry.json`.

## 3. Validação Local Antes do Commit

```bash
python scripts/validate_matrix.py
python scripts/test_matrix_hooks.py
```
