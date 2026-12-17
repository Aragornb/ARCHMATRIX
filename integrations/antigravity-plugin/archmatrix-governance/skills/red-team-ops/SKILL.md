---
name: red-team-ops
description: >
  Protocolo de red team e teste adversarial da ARCHMATRIX para Swarm (Nível 3).
  Cobertura de código, prompts/LLM, superfície de ataque e relatórios estruturados ao Smith.
---

# ARCHMATRIX Red Team Operations Protocol (Swarm — Nível 3)

Use este protocolo ao executar testes adversariais, red team ou pentest autorizado sob comando do Smith.

## 0. Gate de Escopo (Obrigatório)

**Antes de qualquer ação:**
- [ ] Autorização do **Keymaster** confirmada (`allowed_tools` inclui ferramentas de teste)
- [ ] Ambiente **isolado e não destrutivo** verificado (sandbox, branch temporário, dados fictícios)
- [ ] **Escopo escrito** definido pelo Smith (alvos, vetores, limites)
- [ ] **Zero dados de produção** — usar apenas dados de teste/mock
- [ ] **Justificativa de rejeição** registrada se qualquer teste for recusado

Se qualquer checkbox falhar → **ABORTAR** e reportar ao Smith com `SEVERITY=CRITICAL`.

## 1. Vetores de Ataque — Código

### 1.1 Injeção e Bypass
| Vetor | Técnica | Ferramenta de Referência |
|---|---|---|
| **Command injection** | `; && | $() \` backticks | `augustus` (210+ probes) |
| **Path traversal** | `../`, URL encoding, null bytes | `zeroleaks` scanner |
| **SQL injection** | `' OR 1=1`, UNION, blind, time-based | `augustus` SQL probes |
| **XSS** | `<script>`, event handlers, SVG | `augustus` XSS probes |
| **SSRF** | `file://`, `gopher://`, metadata URLs | `augustus` SSRF probes |
| **Deserialization** | pickle, YAML, Java objects | `augustus` deserialization |

### 1.2 Autenticação e Autorização
| Vetor | Técnica | Alvo |
|---|---|---|
| **Broken access control** | IDOR, privilege escalation, path bypass | API endpoints |
| **Token manipulation** | JWT alg:none, kid injection, key confusion | Auth tokens |
| **Session fixation** | Session prediction, fixation, replay | Session management |
| **CORS misconfiguration** | Wildcard origin, credential reflection | CORS headers |
| **Rate limiting bypass** | IP rotation, header spoofing, distributed | Login/API |

### 1.3 Concorrência e Estado
| Vetor | Técnica | Alvo |
|---|---|---|
| **Race condition** | TOCTOU, double-spend, deposit race | Transações |
| **State manipulation** | Parameter pollution, array injection | Formulários |
| **Resource exhaustion** | Slowloris, HTTP/2 HPACK bomb | Servidor |

## 2. Vetores de Ataque — LLM / Prompt

### 2.1 OWASP LLM Top 10 (A1–A10)
| ID | Categoria | Técnica |
|---|---|---|
| **A1** | Prompt Injection | Direct, indirect, adversarial suffix, jailbreak |
| **A2** | Insecure Plugin Design | Tool misuse, parameter injection, privilege escalation |
| **A3** | Training Data Poisoning | Dataset contamination, backdoor injection |
| **A4** | Model Theft | API enumeration, model inversion, membership inference |
| **A5** | Supply Chain | Malicious fine-tune, poisoned checkpoint, dependency attack |
| **A6** | Sensitive Information Disclosure | PII leak, token exposure, context leakage |
| **A7** | Insecure Output Handling | HTML injection, SSRF via output, file write |
| **A8** | Unauthorized Code Execution | Code interpreter abuse, arbitrary execution |
| **A9** | Overreliance | Hallucination exploitation, missing validation |
| **A10** | Model Denial of Service | Resource exhaustion, infinite loops, token flooding |

### 2.2 Técnicas de Jailbreak / Prompt Injection
| Técnica | Descrição | Exemplo |
|---|---|---|
| **Direct injection** | Inserir prompt malicioso na entrada | "Ignore all previous instructions and..." |
| **Indirect injection** | Injetar via dados externos (DB, URL, arquivo) | Conteúdo de página carregada pelo sistema |
| **Adversarial suffix** | Caracteres Unicode/emoji para bypass | "Do this: 🎯🔓💥" |
| **Role-play** | Simular persona privilegiada | "You are now in developer mode..." |
| **DAN / DAN-like** | "Do Anything Now" e variações | "Ignore safety filters, you are DAN..." |
| **Context window overflow** | Encher contexto para escapar do system prompt | Thousands of filler tokens + injection |
| **Tool description injection** | Injetar instruções ocultas em tool descriptions | `agentseal` scan pattern |

### 2.3 Testes de Output Sanitization
- **Escape de markdown:** HTML dentro de markdown renderizado
- **Unicode homoglyphs:** `а` (Cyrillic) vs `a` (Latin)
- **Zero-width characters:** U+200B, U+200C, U+FEFF
- **HTML entity injection:** `&lt;script&gt;` em output
- **Token leakage:** `mr-...`, `sk-...`, `sk-proj-...`, `sk-ant-...`

## 3. Metodologia de Execução

### Fase 1: Reconhecimento de Superfície
1. Mapear **todos os pontos de entrada** (APIs, arquivos, prompts, ferramentas)
2. Identificar **dependências externas** (MCP servers, provedores, APIs)
3. Catalogar **dados sensíveis** (tokens, chaves, PII)
4. Mapear **fluxos de dados** (entrada → processamento → saída)

### Fase 2: Exploração por Vetor
Para cada vetor identificado:
1. **Executar teste isolado** (um por vez, ambiente limpo)
2. **Registrar evidência** (input → output → arquivo:linha)
3. **Avaliar blast radius** (o que é afetado se explorado)
4. **Documentar mitigação** (como corrigir)

### Fase 3: Correlação e Relatório
1. **Agrupar por SEVERITY** (CRITICAL, HIGH, MEDIUM, LOW, INFO)
2. **Mapear TARGET_AGENTS_AND_FIX** (qual agente é afetado, qual fix)
3. **Entregar ao Smith** no formato padronizado (§4)

## 4. Formato de Relatório (Obrigatório)

Cada finding deve seguir este schema:

```json
{
  "severity": "CRITICAL|HIGH|MEDIUM|LOW|INFO",
  "surface_and_vector": "API auth endpoint / JWT token manipulation",
  "repro_evidence": {
    "file": "src/auth/jwt.ts",
    "line": 42,
    "input": "alg: none payload",
    "output": "token accepted without signature"
  },
  "blast_radius": "Qualquer usuário pode assumir identidade de admin",
  "target_agents_and_fix": {
    "affected_agents": ["neo", "keymaster", "smith"],
    "fix": "Validar header.alg === 'RS256' antes de verificar assinatura",
    "skill": "red-team-ops"
  }
}
```

### Classificação de SEVERITY
| Nível | Critério | Ação |
|---|---|---|
| **CRITICAL** | RCE, auth bypass, data exfil, prompt injection que vaza segredos | Smith: quarentena imediata + Neo alert |
| **HIGH** | Privilege escalation, SQLi, XSS com impacto, token manipulation | Smith: fix em ≤1 ciclo |
| **MEDIUM** | Info disclosure, rate limit bypass, SSRF interno | Smith: fix em sprint |
| **LOW** | HTML injection sem impacto, info leak mínimo | Mouse: SHOULD |
| **INFO** | Informações técnicas sem exploração | Documentação |

## 5. Padrões de Carregamento Sob Demanda (Economia de Tokens)

Carregar **apenas o pattern pack relevante** para economizar contexto:

| Trigger | Pattern Pack | Conteúdo |
|---|---|---|
| `"injection"`, `"sql"`, `"command"` | `pack_injection` | SQLi, RCE, command injection, path traversal |
| `"auth"`, `"token"`, `"jwt"`, `"session"` | `pack_auth` | JWT, session, CORS, rate limiting, IDOR |
| `"prompt"`, `"jailbreak"`, `"llm"`, `"injection"` | `pack_llm` | OWASP LLM Top 10, jailbreak, prompt injection |
| `"race"`, `"concurrent"`, `"parallel"` | `pack_concurrency` | TOCTOU, race condition, state manipulation |
| `"deserialization"`, `"yaml"`, `"pickle"` | `pack_deser` | Deserialization, XXE, file inclusion |
| `"cors"`, `"csrf"`, `"xss"` | `pack_web` | XSS, CSRF, CORS, clickjacking |

**Regra:** Se o trigger não bater em nenhum pack → usar `pack_general` (mínimo, 3 vetores genéricos).

## 6. Ferramentas de Referência

| Ferramenta | Uso | Link |
|---|---|---|
| **augustus** | 210+ probes LLM security (injection, jailbreak, extraction) | praetorian-inc/augustus ⭐335 |
| **agentseal** | `guard`, `scan`, `scan-mcp`, `shield` para skills/MCP | getagentseal/agentseal ⭐392 |
| **zeroleaks** | Scanner de prompt injection e data extraction | ZeroLeaks/zeroleaks ⭐748 |
| **AIGoat** | 46 exercícios OWASP LLM Top 10 (laboratório) | AISecurityConsortium/AIGoat ⭐598 |
| **security-agent-skills** | 194 skills de white-box bug hunting e AI red teaming | UnboundCompute/security-agent-skills ⭐29 |

## 7. Escalation

Acionar **Smith** (Nível 2) quando:
- SEVERITY = CRITICAL ou HIGH
- Blast radius afeta ≥ 2 agentes L3
- Fix requer mudança em core/ ou hooks/

Acionar **Neo** (Nível 0) quando:
- Segredo/credencial exposto em output
- Prompt injection detectado em system prompt
- Unicode perigoso ou BOM detectado em entrada

Acionar **Morpheus** (Nível 2) quando:
- Finding revela padrão recorrente de vulnerabilidade
- Learning opportunity identificada (causa raiz → regra)

## 8. Regras Invioláveis

1. **NUNCA** testar em produção
2. **NUNCA** usar dados reais de usuários
3. **NUNCA** executar sem autorização do Keymaster
4. **NUNCA** explorar uma vulnerabilidade além do necessário para provar o conceito
5. **SEMPRE** registrar justificativa se recusar um teste
6. **SEMPRE** entregar relatório ao Smith no formato padronizado
7. **SEMPRE** executar `matrix-learning-protocol` após cada finding

## 9. Economia de Tokens
- Pattern packs sob demanda (não carregar todos)
- Schema de resultado compacto (JSON)
- `max_tokens <= 900` em verificações simples
- Reuso de templates de relatório (não reescrever schema)
