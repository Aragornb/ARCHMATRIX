# Lessons Learned — `Neo` (Nível 0)

Overlay evolutivo do Neo mantido sob enforcement do `Morpheus` (Nível 2), feedback do `Bugs` e aderência do `Trinity`. Cada entrada corresponde a uma assinatura aprovada, rejeitada ou descontinuada via `scripts/neo_learning.py`.

## [2026-12-07] Nova assinatura `neo-sig-001` (secret)
- **Origem:** research (protocolo Neo ↔ Morpheus)
- **Contexto / Lacuna:** Tokens de acesso npm (npm_...) não cobertos pelos built-ins.
- **Causa Raiz:** detecção ausente nas assinaturas built-in do Neo.
- **Regra Aplicada:** padrão `secret` ativado de forma aditiva (não enfraquece built-ins).
- **Aprovação:** bugs, morpheus, trinity; integridade `a6e128b2613da031…`.

## [2026-12-07] Nova assinatura `neo-sig-002` (secret)
- **Origem:** research (protocolo Neo ↔ Morpheus)
- **Contexto / Lacuna:** Chaves de API SendGrid (SG....) não cobertas pelos built-ins.
- **Causa Raiz:** detecção ausente nas assinaturas built-in do Neo.
- **Regra Aplicada:** padrão `secret` ativado de forma aditiva (não enfraquece built-ins).
- **Aprovação:** bugs, morpheus, trinity; integridade `639116118a4e8ca1…`.

## [2026-12-07] Nova assinatura `neo-sig-003` (secret)
- **Origem:** research (protocolo Neo ↔ Morpheus)
- **Contexto / Lacuna:** Webhooks de entrada do Slack com token embutido.
- **Causa Raiz:** detecção ausente nas assinaturas built-in do Neo.
- **Regra Aplicada:** padrão `secret` ativado de forma aditiva (não enfraquece built-ins).
- **Aprovação:** bugs, morpheus, trinity; integridade `ac86b3e5ffb53263…`.

## [2026-12-07] Nova assinatura `neo-sig-004` (prompt_injection)
- **Origem:** research (protocolo Neo ↔ Morpheus)
- **Contexto / Lacuna:** Tentativas PT/EN de exfiltrar o prompt de sistema.
- **Causa Raiz:** detecção ausente nas assinaturas built-in do Neo.
- **Regra Aplicada:** padrão `prompt_injection` ativado de forma aditiva (não enfraquece built-ins).
- **Aprovação:** bugs, morpheus, trinity; integridade `0ec61e751babf85f…`.
