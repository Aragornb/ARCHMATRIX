---
name: hvac-loads
description: >
  Protocolo de dimensionamento de cargas térmicas HVAC da ARCHMATRIX para Thompson (Nível 3).
  Cálculo Manual J, seleção de equipamentos, balanceamento de fluxos.
---

# ARCHMATRIX HVAC Load Calculation Protocol (Thompson — Nível 3)

Use este protocolo ao dimensionar sistemas HVAC em projetos de engenharia.

## 1. Carga Térmica — Manual J

### Fatores Obrigatórios
| Fator | Descrição | Unidade |
|---|---|---|
| **Carga sensível** | Calor por variação de temperatura | BTU/h |
| **Carga latente** | Calor por umidade (vaporização) | BTU/h |
| **Carga total** | Sensível + Latente | BTU/h |

### Entradas de Projeto
1. **Geografia:** cidade, latitude, temperatura externa (verão/inverno)
2. **Orientação:** fachadas N/S/L/O com coeficientes de sombreamento
3. **Vidros:** área, SHGC (Solar Heat Gain Coefficient), U-value
4. **Infiltração:** nível de vedação (tight/normal/loose), ACH (air changes/hour)
5. **Ocupação:** número de pessoas, horários, atividade (metabolismo)
6. **Iluminação:** potência (W), horas de uso, eficiência
7. **Equipamentos:** W/m² ou potência total por ambiente
8. **Envelope:** paredes, telhado, piso — R-value de cada camada

### Fórmulas Fundamentais
- **Carga por parede:** `Q = A × ΔT / R-value`
- **Carga por vidro:** `Q = A × SHGC × I_solar + A × U × ΔT`
- **Carga por infiltração:** `Q = 1.08 × CFM × ΔT` (sensível)
- **Carga latente:** `Q = 4840 × CFM × ΔW` (variação de umidade)

## 2. Seleção de Equipamentos

### Critérios
1. **Capacidade:** BTU/h total e sensível (sensible heat ratio SHR ≥ 0.70)
2. **Eficiência:** SEER (resfriamento), HSPF (aquecimento), COP
3. **Carga parcial:** verificar desempenho em 70% e 50% de carga
4. **Modulação:** preferir inverter/compressor modulante para evitar cycling

### Tabela de Referência
| Tipo | Aplicação | Faixa BTU/h |
|---|---|---|
| Split wall | Residencial pequeno | 9.000–24.000 |
| Cassetete | Comercial médio | 36.000–48.000 |
| Ducted | Residencial/comercial | 18.000–120.000 |
| VRF/VRV | Edifícios grandes | 100.000+ |
| Chiller | Industrial/edifícios | 100 TR+ |

## 3. Balanceamento de Fluxos

### Vazões Mínimas (NBR 16401 / ASHRAE 62.1)
| Ambiente | Vazão por pessoa | Vazão por área |
|---|---|---|
| Escritório | 2,5 L/s | 1,2 L/s·m² |
| Sala de reunião | 4,0 L/s | 1,5 L/s·m² |
| Loja comercial | — | 2,5 L/s·m² |
| Restaurante | 4,0 L/s | 2,0 L/s·m² |

### Dutos
- **Velocidade recomendada:** 4–6 m/s (distribuição), 8–10 m/s (coleta)
- **Perda de carga máxima:** 1,5 Pa/m (dutos principais), 2,0 Pa/m (ramais)
- **Formato:** retangular (espaço limitado) ou circular (eficiência)

## 4. Validação

1. **Carga total ≤ capacidade do equipamento** com margem de 10%
2. **SHR compatível** com carga sensível/latente do ambiente
3. **Vazões ≥ mínimas** por NBR 16401
4. **Velocidades dentro** da faixa recomendada
5. **Distribuição uniforme** de ar (diferença < 2°C entre ambientes)

## 5. Escalation

Acionar `Trinity` (Nível 2) quando:
- Carga calculada excede capacidade máxima de equipamentos comerciais
- Vazões necessárias comprometem espaço técnico
- Divergência > 15% entre métodos de cálculo (Manual J vs software)

## 6. Economia de Tokens
- Tabelas compactas para vazões e capacidades
- Fórmulas diretas: `Q = A × ΔT / R`
- `max_tokens <= 900` em cálculos de carga simples
