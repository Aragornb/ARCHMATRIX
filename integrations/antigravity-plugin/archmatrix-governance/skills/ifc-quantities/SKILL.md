---
name: ifc-quantities
description: >
  Protocolo de extração de quantitativos IFC da ARCHMATRIX para Thompson,
  com integração ao Jones para VAER/EVM.
---

# ARCHMATRIX IFC Quantities Protocol (Thompson + Jones — Níveis 3)

Use este protocolo ao extrair quantitativos de modelos IFC ou ao integrar quantitativos ao pipeline financeiro do Jones.

## 1. Entidades Quantificáveis (IFC 4.x)

| Entidade IFC | Grandeza | Unidade SINAPI |
|---|---|---|
| **IfcWall** | volume (m³), área (m²) | 5,300 — Alvenaria |
| **IfcSlab** | volume (m³), área (m²) | 5.4.1 — Laje |
| **IfcColumn** | volume (m³), peso (kg) | 5.1.1 — Pilar |
| **IfcBeam** | volume (m³), comprimento (m) | 5.1.2 — Viga |
| **IfcDoor** | quantidade | 6.1.1 — Porta |
| **IfcWindow** | quantidade | 6.2.1 — Janela |
| **IfcStair** | quantidade, comprimento | 5.3.1 — Escada |
| **IfcRoof** | área (m²) | 5.5.1 — Cobertura |
| **IfcPipeSegment** | comprimento (m) | 9.1.1 — Tubulação |
| **IfcCableSegment** | comprimento (m) | 10.1.1 — Eletroduto |

## 2. Regras de Extração

### Fonte Única da Verdade
- Quantitativos **sempre** do modelo IFC (não do CAD paralelo)
- Se houver divergência > 5% entre IFC e CAD → registrar `clash_detection`
- Extrair via `IfcOpenShell` (Python) ou `bimql` (SQL-like)

### Unidades
- Converter tudo para **unidades SINAPI** antes de exportar
- Comprimento → metros (não mm)
- Volume → m³ (não cm³)
- Área → m² (não cm²)
- Peso → kg (não g)

### Perdas e BDI
| Item | Perda (%) | BDI (%) |
|---|---|---|
| **Aço CA-50** | 3,0 | 20–30 |
| **Concreto** | 5,0 | 20–30 |
| **Alvenaria** | 3,0 | 20–30 |
| **Revestimentos** | 5,0 | 20–30 |
| **Instalações elétricas** | 2,0 | 20–30 |

## 3. Integração com Jones (Pipeline Financeiro)

```
IFC (Thompson) → Quantitativos → SINAPI → Jones (VAER/EVM)
```

### Fluxo
1. **Thompson** extrai quantitativos do IFC (SKILL: `ifc-quantities`)
2. **Thompson** consulta tabela SINAPI (preço unitário × quantidade = custo total)
3. **Thompson** exporta CSV/JSON para Jones
4. **Jones** (SKILL: `financial-audit`) calcula:
   - **PV** = custos planejados por etapa
   - **AC** = custos reais (atualização mensal)
   - **EVM** = CPI, SPI, EAC, VAC
   - **VAER** = Variação Absoluta do Efeito de Risco

### Payload JSON (Thompson → Jones)
```json
{
  "project": "NOME",
  "ifc_version": "4.3",
  "extraction_date": "2025-01-15",
  "quantities": [
    {"entity": "IfcWall", "volume_m3": 120.5, "unit": "m3"},
    {"entity": "IfcSlab", "area_m2": 450.0, "unit": "m2"},
    {"entity": "IfcColumn", "volume_m3": 15.2, "unit": "m3"}
  ],
  "sinapi_prices": {
    "IfcWall": {"price_per_m3": 280.00, "source": "SINAPI 2025-01"},
    "IfcSlab": {"price_per_m2": 145.00, "source": "SINAPI 2025-01"}
  }
}
```

## 4. Sanity Checks

| Verificação | Regra |
|---|---|
| **Área × Volume** | Volume de laje = Área × Espessura (±5%) |
| **Comprimento × Peso** | Peso de aço = Comprimento × Peso teórico (±3%) |
| **Coeficiente cobertura** | Área cobertura ≈ Área planta × fudge (±10%) |
| **Relação parede/laje** | Área parede ≈ 2 × Perímetro × Altura (±15%) |
| **Quantidade de portas** | Portas ≈ Área planta / 12m² (±20%) |

## 5. Ferramentas Recomendadas

| Ferramenta | Uso | Link |
|---|---|---|
| **IfcOpenShell** | Extração de propriedades IFC | ifcopenshell.org |
| **bimql** | Query SQL-like em IFC | GitHub: buildingsmart |
| **blenderbim** | Extração via Blender | GitHub: blendersky |
| **SINAPI-py** | Consulta preços SINAPI | GitHub: SINAPI |

## 6. Escalation

Acionar `Trinity` (Nível 2) quando:
- Modelo IFC sem propriedades de material
- Divergência > 10% entre fontes de quantitativos
- Entidades IFC sem classe definida

## 7. Economia de Tokens
- Tabelas compactas para entidades e unidades
- Payload JSON mínimo (só grandezas + preços)
- `max_tokens <= 900` em extrações simples
