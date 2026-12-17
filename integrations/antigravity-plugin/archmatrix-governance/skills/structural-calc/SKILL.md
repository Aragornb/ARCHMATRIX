---
name: structural-calc
description: >
  Protocolo de cálculos estruturais da ARCHMATRIX para Thompson (Nível 3).
  Combinações de cargas, dimensionamento de elementos, verificação Eurocode/ABNT.
---

# ARCHMATRIX Structural Calculation Protocol (Thompson — Nível 3)

Use este protocolo ao realizar cálculos estruturais ou verificar dimensionamentos.

## 1. Combinações de Cargas (NBR 6118 / Eurocode)

### Estados Limites Últimos (ELU)
| Combinação | Fórmula | Uso |
|---|---|---|
| **LC1 (fundamental)** | `1,4G + 1,4Q` | Dimensionamento geral |
| **LC2 (acidental)** | `G + ψ₁Q + A` | Situações acidentais |
| **LC3 (sismos)** | `G + ψ₁Q + ψ₁E` | Zonas sísmicas |

### Fatores de Majoração
| Ação | Fator ELU | Fator ELS (freq.) | Fator ELS (quase) |
|---|---|---|---|
| **Peso próprio (G)** | 1,4 | 1,0 | 1,0 |
| **Carga de uso (Q)** | 1,4 | 0,5 | 1,0 |
| **Vento (W)** | 1,4 | 0,6 | 1,0 |
| **Sismo (E)** | 1,4 | — | — |

### Fatores de Combinação (ψ)
| Tipo de carga | ψ₀ (freq.) | ψ₁ (freq.) | ψ₂ (const.) |
|---|---|---|---|
| **Escritórios** | 0,7 | 0,5 | 0,3 |
| **Áreas de reunião** | 0,7 | 0,5 | 0,2 |
| **Depósitos** | 0,7 | 0,5 | 0,3 |
| **Telhados** | 0,7 | 0,5 | 0,7 |

## 2. Dimensionamento de Elementos

### Concreto Armado (NBR 6118)
| Elemento | Verificações |
|---|---|
| **Viga** | Flexão (As mín/máx), Cisalhamento (Av), Compressão lateral, Flecha |
| **Pilar** | Flexo-compressão, Esbeltez, Armadura mínima (0,15–0,8%), Lanços |
| **Laje** | Flexão (As), Cisalhamento punção, Flecha, Junta de dilatação |
| **Fundaçã0** | Capacidade de carga, Recalque, Momento de tombamento, Cortante |

### Aço (NBR 8800)
| Verificação | Critério |
|---|---|
| **Tracção** | `Nt ≤ 0,90 × Ag × fy / γa1` (seção) / `0,75 × An × fu / γa2` (resbalamento) |
| **Compressão** | `Nc ≤ Ndcr / γa1` (flambagem global/local) |
| **Flexão** | `Md ≤ Mrd` (resistência à flexão) |
| **Cisalhamento** | `Vd ≤ Vrd2` (mescla) / `Vrd1` (alma) |

## 3. Cargas Acidentais e Efeitos

### Cargas Acidentais
- **Impacto:** +25% sobre carga rolante (até 50 kN)
- **Explosão:** pressão dinâmica conforme norma local
- **Incêndio:** redução de propriedades do aço (0,2 fy a 500°C)

### Efeito de Segunda Ordem (P-Δ)
- **Acionar quando:** `α₁ < 10` (α₁ = fator de amplificação de momentos)
- **Métodos:** rigoroso (análise não-linear), simplificado (fator α₁)

## 4. Ferramentas Recomendadas

| Ferramenta | Uso | Link |
|---|---|---|
| **PyNite** | FEM 2D/3D (Python) | GitHub: PyNite |
| **structDXF** | DXF → FEM, Eurocode | GitHub: structDXF |
| **load_combinations-py** | Combinações por Eurocode | GitHub: load_combinations-py |
| **ai-for-structural-engineers** | Cálculos verificados Python | GitHub: JoniNykanen |

## 5. Validação

1. **Equilíbrio:** ΣF = 0, ΣM = 0 em cada nó
2. **Caminho de carga:** carga → laje → viga → pilar → fundação → solo
3. **Razões de uso:** 0,6 ≤ Md/Mr ≤ 0,95 (ideal), ≤ 1,0 (máximo)
4. **Flechas:** L/200 (geral), L/300 (acabamento sensível), L/500 (vidro)
5. **Conferência pontual:** ≥ 3 elementos verificados manualmente

## 6. Escalation

Acionar `Trinity` (Nível 2) quando:
- Razão de uso > 0,95 em qualquer elemento
- Esbeltez fora dos limites normativos
- Cargas acidentais sem norma específica
- Divergência > 10% entre métodos de cálculo

Acionar `Smith` para rollback quando:
- Elemento estrutural dimensionado sem combinação de cargas
- Verificação de flecha omitida em lajes/vigas

## 7. Economia de Tokens
- Tabelas compactas para fatores ψ e combinações
- Fórmulas diretas: `α₁ = 1 / (1 - NEd/Ncr)`
- `max_tokens <= 900` em verificações simples
