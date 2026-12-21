# Cypher L3 — Code Review Checklist

## Auditoria de Segurança
- [ ] Nenhum segredo/token exposto no código
- [ ] Nenhum PII (CPF, cartão, email) hardcodado
- [ ] Sanitização de input em todos os endpoints
- [ ] Validação de output (XSS prevention)
- [ ] Dependências verificadas (se houver)
- [ ] Error handling não expõe stack trace

## Qualidade de Código
- [ ] Segue padrão de nomenclatura do projeto
- [ ] Funções com responsabilidade única
- [ ] Complexidade ciclomática <= 10
- [ ] Cobertura de testes >= 80%
- [ ] Zero warnings do linter
- [ ] Documentação de funções públicas

## Performance
- [ ] Sem N+1 queries
- [ ] Looping adequado (sem nested loops desnecessários)
- [ ] Memory usage considerado
- [ ] No bloqueio desnecessário de I/O

## Compliance
- [ ] Segue padrões do domínio (PEP 8, ESLint, etc.)
- [ ] Testes pré-produção passaram
- [ ] Feedback técnico registrado no Bugs
