---
name: mep-coordination
description: >
  Protocolo de coordenação MEP da ARCHMATRIX para Thompson (Nível 3).
  Elétrica, hidrossanitária, climatização e combate a incêndio.
---

# ARCHMATRIX MEP Coordination Protocol (Thompson — Nível 3)

Use este protocolo ao coordenar instalações mecânicas, elétricas e prediais (MEP) em modelos BIM.

## 1. Disciplinas MEP

| Disciplina | Norma | Escopo |
|---|---|---|
| **Elétrica** | NBR 5410 | Instalações de baixa tensão, quadros, circuitos |
| **Hidrossanitária** | NBR 5626 | Água fria/quente, esgoto, águas pluviais |
| **Climatização** | NBR 16401 / ASHRAE 62.1 | Ventilação, HVAC, qualidade do ar |
| **Combate a incêndio** | NBR 14432 | Hidrantes, sprinklers, detecção, alarme |
| **Telecomunicações** | NBR 14560 | Dados, voz, TV, rede estruturada |

## 2. Espaços Mínimos de Roteamento

| Conduíte/Canal | Largura (mm) | Altura (mm) | Distância mínima (mm) |
|---|---|---|---|
| **Conduíte elétrico (2,5mm²)** | 25 | 25 | 50 de hidráulico |
| **Conduíte elétrico (10mm²)** | 40 | 30 | 100 de hidráulico |
| **Duto de ar-condicionado** | 200–600 | 150–400 | 300 de elétrico |
| **Tubulação água fria (¾")** | 25 | 25 | 50 de elétrico |
| **Tubulação esgoto (100mm)** | 110 | 110 | 100 de elétrico |
| **Hidrante** | 200 | 650 | 500 de duto HVAC |

## 3. Matriz de Clash Detection

| Clash | Severidade | Ação |
|---|---|---|
| **Estrutura × MEP** | CRÍTICO | Reprogramar rota MEP ou reforçar estrutura |
| **MEP × MEP (mesma disciplina)** | MÉDIO | Reprojetar rota |
| **MEP × MEP (disciplinas diferentes)** | ALTO | Reunão de coordenação |
| **MEP × Arquitetura** | MÉDIO | Verificar espaços técnicos |
| **MEP × Arquitetura (emergência)** | CRÍTICO | Parar obra até resolução |

### Regras de Prioridade
1. **Gravidade** (gravitas) > **Pressão** (pressão) > **Vazão** (vazão)
2. **Gravidade** > **Estrutura** > **Elétrica** > **HVAC** > **Telecom**
3. Se dois canais colidem no mesmo espaço → gravidade vence

## 4. Cargas Elétricas por Ambiente

| Ambiente | Potência (W/m²) | Coef. Simultaneidade |
|---|---|---|
| **Escritório** | 150 | 0,7 |
| **Sala de reunião** | 200 | 0,9 |
| **Recepção** | 100 | 0,6 |
| **Cozinha** | 300 | 0,8 |
| **Sala de servidores** | 500 | 1,0 |
| **Estacionamento** | 20 | 0,3 |
| **Área de lazer** | 50 | 0,5 |

### Dimensionamento de Circuitos
| Seção Cabo | Corrente Máx. | Circuitos Máx. |
|---|---|---|
| **2,5 mm² (Cu)** | 20 A | 8 tomadas/iluminação |
| **4,0 mm² (Cu)** | 25 A | 10 circuitos |
| **6,0 mm² (Cu)** | 32 A | 12 circuitos |
| **10 mm² (Cu)** | 50 A | Quadro geral |

## 5. Checklist de Coordenação MEP

- [ ] **Espaços técnicos** definidos ( shafts, armários, salas)
- [ ] **Roteamento principal** traçado (colunas montantes, dutos)
- [ ] **Clash detection** executado (hard + soft)
- [ ] **Espaços mínimos** respeitados (tabela §2)
- [ ] **Cargas elétricas** calculadas por ambiente (§4)
- [ ] **Quadros elétricos** dimensionados (Ib, In, Pg)
- [ ] **Tubulações gravidade** verificadas (declividade mínima)
- [ ] **Dutos HVAC** integrados com estrutura (vão livre)
- [ ] **Hidrantes/sprinklers** em posições normativas
- [ ] **Relatório de clash** gerado e distribuído

## 6. Ferramentas Recomendadas

| Ferramenta | Uso | Link |
|---|---|---|
| **Solibri** | Clash detection BIM | solibri.com |
| **Navisworks** | Coordenação MEP | autodesk.com |
| **Revit MEP** | Modelagem MEP | autodesk.com |
| **Dialux** | Iluminação elétrica | dialux.com |
| **HAP** | Cálculo de cargas HVAC | carrier.com |

## 7. Escalation

Acionar `Trinity` (Nível 2) quando:
- Clash crítico entre MEP e estrutura não resolvido
- Carga elétrica total excede entrada disponível
- Tubulação de esgoto sem declividade possível
- Duto HVAC interfere em saída de emergência

Acionar `Smith` para rollback quando:
- Alteração MEP sem atualizar relatório de clash
- Seção de cabo reduzida sem justificativa de carga

## 8. Economia de Tokens
- Tabelas compactas para espaços e cargas
- Checklist binário (sim/não) para coordenação
- `max_tokens <= 900` em verificações simples
