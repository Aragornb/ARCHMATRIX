# Política de Segurança e Quarentena — ARCHMATRIX

A segurança do repositório é regida pelo **Nível 0 (`Neo` — Portão de Entrada e Saída)**, apoiado pelo **Nível 3 (`Keymaster`)** e executado pelo **Nível 2 (`Smith`)**.

## 1. Regras Inegociáveis

- **Zero segredos versionados:** é estritamente proibido commitar chaves de API, tokens OAuth, credenciais de nuvem, senhas, dados pessoais ou arquivos `.env` em `core/`, `plugins/`, `agents/`, `integrations/` ou `docs/`.
- **Auditoria na Entrada e na Saída (`Neo`):** prompts, argumentos de ferramentas, bases `knowledge/` e saídas finais passam por verificação contra exposição de credenciais e *prompt injection*.
- **Menor privilégio (`Keymaster`):** toda Skill ou Agente deve declarar em `manifest.json` apenas as `allowed_tools` estritamente necessárias e o `security_clearance` correspondente (`level-1`, `level-2` ou `level-3`).
- **Proteção do núcleo (`core/`):** entidades de Nível 4 (`plugins/` e `agents/`) não podem modificar regras ou especificações dos Níveis 0 a 3 sem autorização explícita.

## 2. Protocolo de Quarentena e Rollback (`Smith`)

Ao detectar vazamento de credenciais, *prompt injection* ou desvio grave de escopo (*drift*):

1. Abra uma issue usando o template **Incidente de Quarentena** (`quarantine-incident.yml`).
2. Altere `"status"` no `manifest.json` da entidade afetada para `"quarantine"` e atualize `plugins/_registry.json` ou `agents/_registry.json` para impedir sua seleção pela `Oracle`.
3. Reverta o commit problemático na branch `main` com `git revert <sha>`.
4. Somente após remediação e nova validação completa (`python scripts/validate_matrix.py` + revisão `Neo`/`Trinity`) a entidade pode retornar para `"active"`.

## 3. Invariantes de Aprendizado Seguro do `Neo` e Limites de Garantia

- **Aprendizado exclusivamente aditivo:** `scripts/neo_learning.py` permite que o `Neo` aprenda novos padrões em `core/level-0-security/neo-knowledge/learned_signatures.json` sem jamais desativar ou enfraquecer as regras *built-in*.
- **Integridade e validação anti-ReDoS:** assinaturas exigem aprovação tripla (`morpheus`, `bugs`, `trinity`), amostras sintéticas com repetição (`"A*36"`), prova contra corpus benigno, teste de tempo ReDoS (com ambiente sanitizado) e hash `integrity_sha256` verificado em tempo de execução.
- **Defesa em profundidade (`Neo` Nível 0):** além de segredos ancorados, o `Neo` suporta modo `fail-closed` (`--neo-failure-mode closed`), inspeção de *prompt injection* indireto em saídas de ferramentas (`PostToolUse`), PII validado por checksum (Luhn, CPF Mod-11, SSN, IBAN Mod-97), bloqueio de ofuscação Unicode / *Trojan Source* e auditoria MCP anti-*rug pull* (`scripts/neo_mcp_scanner.py`) + benchmark (`scripts/neo_learning.py eval`).
- **Transparência sobre limites:** a detecção de *prompt injection* por regex funciona como **alarme heurístico de boa fé**, não como barreira semântica absoluta; em repositórios críticos, recomenda-se combinar `validate_matrix.py` com ferramentas dedicadas como `gitleaks` ou `detect-secrets`.

## 4. Reporte Responsável de Vulnerabilidades

Se você identificar uma vulnerabilidade de segurança, vazamento de credenciais ou bypass nos guardrails deste repositório, **não abra uma issue pública**. Utilize o recurso **GitHub Private Vulnerability Reporting** na aba **Security → Advisories → Report a vulnerability** do repositório.
