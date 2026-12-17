---
name: ifc-bim-authoring
description: >
  Protocolo de autoração programática IFC/BIM da ARCHMATRIX para Thompson (Nível 3).
  Criação e validação de elementos BIM (paredes, aberturas, coberturas, escadas,
  espaços, grids) via Blender+Bonsai/BlenderBIM.
---

# ARCHMATRIX IFC/BIM Authoring Protocol (Thompson — Nível 3)

Use este protocolo ao criar ou validar elementos BIM programaticamente via IFC (BlenderBIM/Bonsai).

## 1. Fundamentos IFC

- **Biblioteca base:** IfcOpenShell (3076★ GitHub) — parser/gerador IFC canônico
- **Schema:** IFC 4.x (ISO 19650 compatível)
- **Hierarquia de entidades:**
  - `IfcProject` → `IfcSite` → `IfcBuilding` → `IfcBuildingStorey` → `IfcSpace`
  - Elementos construtivos: `IfcWall`, `IfcSlab`, `IfcRoof`, `IfcStair`, `IfcDoor`, `IfcWindow`
  - Elementos MEP: `IfcFlowSegment`, `IfcFlowTerminal`, `IfcFlowController`

## 2. Criação de Elementos (Checklist Bonsai-BIM)

| Elemento | Classe IFC | Parâmetros Obrigatórios |
|---|---|---|
| **Parede** | `IfcWallStandardCase` | Posição (3 pontos), espessura, altura, material, função estrutural |
| **Abertura** | `IfcOpeningElement` | Posição relativa, dimensões (L×A), tipo (porta/janela) |
| **Cobertura** | `IfcRoof` | Tipo (plana/inclinada), inclinação, material, camada térmica |
| **Escada** | `IfcStair` | Degraus (número, altura, profundidade), largura, corrimão |
| **Espaço** | `IfcSpace` | Área, volume, função, compartimentação incêndio |
| **Grid** | `IfcGrid` | Eixos A, B, C... e 1, 2, 3... |

## 3. Regras de Automação

1. **Sempre definir `IfcMaterial`** antes de criar qualquer elemento construtivo
2. **Hierarquia obrigatória:** Project → Site → Building → Storey → Space/Element
3. **Unidades:** definir `IfcUnitAssignment` com mm para dimensões, m² para áreas, m³ para volumes
4. **Camadas construtivas:** cada parede/cobertura deve ter lista de camadas (estrutura, isolamento, acabamento)
5. **Propriedades personalizadas:** usar `IfcPropertySet` para dados SINAPI/BDI

## 4. Validação de Modelo

1. **Seal IFC:** executar `bimcli seal` para validar estrutura
2. **Contagem de entidades:** verificar se cada tipo esperado está presente
3. **Conectividade:** paredes conectam a lajes, lajes conectam a pilares
4. **Quantitativos:** gerar quantitativos automáticos por elemento
5. **Compatibilidade:** verificar se modelo abre em visualizadores padrão (xeokit, BIMcollab)

## 5. Escalation

Acionar `Trinity` (Nível 2) quando:
- Modelo IFC não passa no seal validation
- Entidades criadas sem hierarquia correta
- Incompatibilidade entre disciplinas (ex.: parede atravessando pilar)

## 6. Economia de Tokens
- Usar templates de criação (funções reutilizáveis)
- Listas de parâmetros em vez de descrições longas
- `max_tokens <= 900` em criação de elementos simples
