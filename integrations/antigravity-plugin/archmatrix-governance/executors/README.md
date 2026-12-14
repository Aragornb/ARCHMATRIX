# Executors Layer (`Hydrogen` — Nível 4 & Coletores, IDE-Agnostic)

- **Modelo (`Hydrogen`):** tier rápido e econômico suportado pela sua IDE/provedor (ex.: `haiku`, `mini`, `flash` ou equivalente leve) em subagentes executores e coletores L4 do `Tank`, mantendo baixo custo por turno.
- **Loop de Verificação:** `Executar → Verificar (testes/validação) → Corrigir` com teto de **3 iterações**; se falhar após 3 ciclos, escala ao `Carbon` (`Morpheus` + `Bugs`).
- **Autoaprimoramento (`Morpheus`):** ao corrigir erro ou receber feedback do `Bugs`, a skill/agente executor registra a lição em `knowledge/lessons-learned.md` e atualiza `manifest.json` sem carregar históricos de outras entidades.
