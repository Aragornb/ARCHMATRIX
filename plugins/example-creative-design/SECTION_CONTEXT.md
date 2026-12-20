# SEÇÃO: `example-creative-design` — Design Visual, UI Craft e Narrativa (Modelo)

## Metadados da Seção
- **Tipo:** Plugins (Skills)
- **Controlador de Nível 3:** `merovingian`
- **Família de Processos:** `creative-design-and-ux`
- **Total de Entidades:** 3

## Escopo Temático e Contexto Correlacionado
Seção modelo para skills voltadas a direção visual, design systems, apresentações, copy criativa e experiência estética intencional.

### Pipeline de Entrega Criativa
O fluxo padrão desta seção segue a sequência:

```
design-concept → Hard Gate → Liveliness Dials → Floor/Reflex/Finish → Delivery Gate
```

1. **design-concept** (skill-003): Define material reference, adjetivos de caráter, sistema visual base.
2. **Hard Gate** (skill-004): Verificação determinística de acessibilidade, correção e qualidade.
3. **Liveliness Dials** (skill-004): Auto-avaliação ENERGY/RHYTHM/MOTION (1-3).
4. **Floor/Reflex/Finish** (skill-004): Construir isolado → revisar a frio → integrar.
5. **Delivery Gate** (skill-004): Checklist final binário antes do ship.
6. **text-humanization** (skill-005): Filtro anti-AI-writing aplicado a qualquer texto gerado.

### Tópicos de Conhecimento Correlacionados
`design`, `ui`, `ux`, `typography`, `visual-direction`, `storytelling`, `accessibility`, `wcag`, `anti-ai-writing`, `copy-craft`

### Seções Correlacionadas (Handoff via `Tank`)
`example-software-engineering`

## Entidades Catalogadas nesta Seção

| ID | Alias | Origem | Custo Estimado |
| :--- | :--- | :--- | :--- |
| `skill-003` | `visual-direction-brief` | `archmatrix-starter` | `low` (170) |
| `skill-004` | `design-delivery-gate` | `merovingian` (synthesis) | `medium` (400) |
| `skill-005` | `text-humanization` | `merovingian` (synthesis) | `low` (200) |

## Diretrizes de Coerência (`Architect` & `Trinity`)
- Toda nova entidade alocada em `example-creative-design` deve atuar sob o controlador `merovingian` e compartilhar o contexto temático acima.
- A ordem de uso das skills segue o pipeline de entrega criativa: skill-003 → skill-004 → skill-005.
- skill-004 (design-delivery-gate) é o gate obrigatório antes de qualquer entrega visual.
- skill-005 (text-humanization) deve ser aplicado a todo texto produzido nesta seção.
