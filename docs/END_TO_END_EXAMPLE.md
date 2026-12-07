# Exemplo Ponta a Ponta: Roteamento → Erro/Incidente → Aprendizado → Validação

Este guia demonstra um ciclo real completo na **ARCHMATRIX** cobrindo os Níveis 0 a 4 e os dois fluxos de evolução (`Skill/Agente` e `Neo ↔ Morpheus`).

---

## Cenário A — Skill de Nível 4 (`skill-002` / `clean-code-review`)

1. **Entrada e Triagem (`Neo` Nível 0 + `Oracle` Nível 1):**
   - Prompt do usuário: `"Faça o refactor e clean code review da API Python com testes"`.
   - `matrix_hook_engine.py` (`PreInvocation`) verifica segredos/prompt injection (`Neo = OK`) e consulta `plugins/_registry.json` (`Oracle`):
     - Seleciona `domain=cypher`, `section=example-software-engineering`, candidato `skill-002 (clean-code-review)`.

2. **Execução com Falha e Registro pelo `Bugs` (Nível 3):**
   - Durante a tarefa, `run_command` falha (`exit status 1`) ao rodar o script de checagem; `PostToolUse` captura o erro, sanitiza eventuais segredos e grava na fila `bugs_feedback_queue.jsonl` (`domainController: "cypher"`, `section: "example-software-engineering"`).
   - No `Stop`, o motor detecta `errorCount > 0` em contexto ARCHMATRIX e força a continuação com `[MORPHEUS + BUGS]`.

3. **Aprendizado na Própria Skill (`Morpheus` + `matrix-learning-protocol`):**
   - A skill `skill-002` registra a causa raiz em `plugins/example-software-engineering/skill-002/knowledge/lessons-learned.md`:
     ```markdown
     ## [2026-12-07] Validar encoding UTF-8 explícito ao ler arquivos no Windows
     - **Origem:** Correção de execução | Feedback Bugs
     - **Contexto / Erro:** `UnicodeDecodeError` em ambiente Windows com locale cp1252.
     - **Causa Raiz:** `Path.read_text()` chamado sem `encoding="utf-8"`.
     - **Regra Aplicada:** Passar `encoding="utf-8"` explicitamente em toda leitura/escrita.
     - **Evidência / Arquivos:** `scripts/check.py` validado após correção.
     ```
   - Atualiza `plugins/example-software-engineering/skill-002/manifest.json`:
     - `evolution.lessons_count`: `0` → `1`
     - `evolution.last_evolved_at`: `"2026-12-07T12:00:00Z"`

4. **Prova antes de Concluído (`Bugs` + `Neo` + `Trinity`):**
   - Executa `python scripts/validate_matrix.py` e obtém `[ARCHMATRIX VERDICT] PASS`.
   - Só após `PASS` o `Stop` libera o encerramento da resposta ao usuário.

---

## Cenário B — Evolução Segura do `Neo` (`Neo` ↔ `Morpheus`)

1. **Incidente / Falso Negativo:**
   - Um colaborador reporta um novo prefixo de token não coberto pelos padrões *built-in* (sem colar o segredo real):
     ```bash
     python scripts/neo_learning.py report --type false-negative --kind secret --description "Tokens com prefixo custom_tok_ de 24 caracteres"
     ```
2. **Revisão pelo `Morpheus` (Nível 2):**
   ```bash
   python scripts/neo_learning.py review
   ```
3. **Proposta Validada (Anti-ReDoS + Precisão + Corpus Benigno):**
   ```bash
   python scripts/neo_learning.py propose \
     --kind secret \
     --pattern "(?<![A-Za-z0-9_])custom_tok_[A-Za-z0-9]{24}" \
     --description "Tokens internos custom_tok_" \
     --positive '["custom_tok_","A*24"]' \
     --negative '["custom_tok_docs"]'
   ```
4. **Aprovação Tripla (`Morpheus` + `Bugs` + `Trinity`) com *Clearance* do `Keymaster`:**
   ```bash
   python scripts/neo_learning.py approve neo-sig-005 --by morpheus --by bugs --by trinity
   python scripts/validate_matrix.py
   ```
5. **Resultado:** `learned_signatures.json` recebe `neo-sig-005` e novo `integrity_sha256`, `neo_manifest.json` e `core/level-0-security/neo-knowledge/lessons-learned.md` são atualizados, e o `matrix_hook_engine.py` + `validate_matrix.py` passam a bloquear o novo padrão aditivamente.
