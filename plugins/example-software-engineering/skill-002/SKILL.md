---
name: clean-code-review
description: >
  Modelo de skill do domínio Cypher para revisão objetiva de código, detecção
  de bugs, tratamento explícito de erros e verificação por testes determinísticos.
---

# Clean Code Review (Starter Skill)

Use esta skill ao revisar, refatorar ou validar código de produção.

## Protocolo de Revisão
1. **Correção e Bordas:** verifique entradas nulas/vazias, concorrência e erros nunca engolidos silenciosamente.
2. **Modularidade:** evite duplicação de lógica e mantenha funções coesas e com tipagem explícita.
3. **Segurança:** confirme ausência de credenciais hardcoded e validação em fronteiras de confiança.
4. **Verificação:** execute os testes automatizados pertinentes após qualquer alteração.
