# Apoc L3 — Project Roadmap Templates Registry

Dedicated template directory managed by **Apoc (L3 — Autonomous PMO & Roadmap Orchestrator)**. Each JSON file defines a reusable milestone blueprint, default task graph, dependencies, `human_gate` checkpoints, and ARCHMATRIX `owner_agent` mappings for a specific project type.

## Available Templates

| Template File | `project_type` | Milestones | Best Suited For |
| :--- | :--- | :--- | :--- |
| `saas_web.json` | `saas_web` | M1 Concepção → M7 Operação | Web apps, SaaS B2B/B2C, APIs, dashboards, Stripe-billed platforms |
| `automacao_ia.json` | `automacao_ia` | M1 Mapeamento → M5 Deploy/Monitoramento | Multi-agent systems, LLM pipelines, RAG, automated workflows |
| `produto_fisico_ou_servico.json` | `produto_fisico_ou_servico` | M1 Escopo/Viabilidade → M5 Entrega/Pós-venda | Civil/engineering projects, physical products, consulting/field services |
| `custom.json` | `custom` | M1 Descoberta → M3 Validação/Entrega | Novel or hybrid projects derived via initial interview |

## Selecting or Creating Templates

- **Selection:** `python scripts/apoc_roadmap.py init --type <project_type> --project-id <id> --name "<Name>"`
- **Auto-recommendation:** `python scripts/apoc_roadmap.py recommend --description "<brief>"`
- **Adding a new template:** Create `<new_type>.json` in this directory following the same schema (`project_type`, `description`, `keywords`, `milestones`, `tasks`), register it in `apoc_manifest.json`, and run `python -m pytest scripts/test_apoc_roadmap.py`.
