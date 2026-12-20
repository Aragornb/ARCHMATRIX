---
name: design-delivery-gate
description: >
  Deterministic delivery gate for visual design and UI craft.
  Combines anti-slop hard gates, taste rules, impeccable commands,
  and hallmark floor/reflex/finish into a single verification pipeline.
---

# Design Delivery Gate

## Purpose
Block delivery of any visual/UI output until it passes a deterministic checklist of accessibility, correctness, and craft quality.

## Hard Gate
The following checks MUST all pass before any design is shipped. Each is binary: pass or fail.

| # | Check | Source |
|---|-------|--------|
| H1 | No fictional data in forms, tables, or user-facing fields | anti-slop R-02 |
| H2 | All interactive controls are keyboard-accessible (Tab/Enter/Escape) | anti-slop R-03 |
| H3 | Color contrast meets WCAG AA (4.5:1 text, 3:1 large text/UI) | anti-slop R-17 |
| H4 | No stretched or distorted images (preserve aspect ratio) | taste #6 |
| H5 | No watermarks or placeholder text in final output | taste #8 |
| H6 | Only one font family used per page/screen | taste #4 |
| H7 | Supplied brand colors are preserved (no drift) | taste #3 |
| H8 | No decorative icons used as content | taste #10 |
| H9 | No gradient text (legibility failure) | taste #11 |
| H10 | No centered text blocks (except hero/title) | taste #9 |
| H11 | Subject matter stays in frame (no cropping of key content) | taste #2 |
| H12 | First sentence appears before any layout decision | taste #1 |
| H13 | Spacing follows 8px grid (or documented variant) | taste skill-step 5 |
| H14 | Build succeeds with zero errors and zero warnings | anti-slop R-23 |
| H15 | All links are valid and reachable | taste skill-step 9 |
| H16 | Tested on at least one real device or device emulator | taste skill-step 6 |
| H17 | Exported at 2x and 3x resolutions | taste skill-step 7 |
| H18 | Empty, loading, and error states are implemented | anti-slop R-25 |
| H19 | Mobile viewport tested (no horizontal scroll) | anti-slop R-27 |
| H20 | Console is clean (no unhandled errors) | anti-slop R-26 |

**Result:** If any check fails, the design does NOT ship. Fix the failing check and re-run.

## Rules

### Design Principles (from taste-skill)
1. **Write the first sentence before the layout.** Content drives structure, not the reverse.
2. **Keep the subject in frame.** Never crop what the user needs to see.
3. **Keep supplied brand colors.** Do not introduce unsolicited palette drift.
4. **Use one font per page.** One family, one weight scale. No mixing.
5. **No stretched images.** Preserve aspect ratio; use object-fit or padding.
6. **No watermarks.** Final output is clean.
7. **No fake data in forms.** Use real or clearly marked placeholder data.
8. **No centered text blocks.** Left-align body text; center only for titles/hero.
9. **No decorative icons.** Every icon must carry semantic meaning.
10. **No gradient text.** Gradients break contrast and legibility.

### Workflow Commands (from impeccable — 24 determinist actions)
Use these as iterative refinement steps. Run in order; skip only if explicitly not applicable.

| Command | Action |
|---------|--------|
| `init` | Scan all UI files; list every component found |
| `bolder` | Increase contrast where hierarchy is weak |
| `quieter` | Remove decorative elements that add noise |
| `distill` | Strip non-essential visual elements |
| `critique` | Self-audit against Hard Gate checklist |
| `audit` | Run automated checks (contrast, links, console) |
| `polish` | Apply final spacing and alignment corrections |
| `live` | Test on real device or emulator |
| `shape` | Define clear visual boundaries for each section |
| `compress` | Reduce visual density without losing information |
| `expand` | Add breathing room where elements feel cramped |
| `align` | Verify all elements follow the grid |
| `balance` | Check visual weight distribution across the page |
| `contrast` | Verify luminance difference between all color pairs |
| `rhythm` | Ensure consistent spacing intervals (8px multiples) |
| `hierarchy` | Confirm one primary, one secondary, one tertiary level |
| `spacing` | Measure, don't guess — verify all gaps |
| `typography` | Check font size scale, line-height, and letter-spacing |
| `color` | Validate palette against brand tokens |
| `state` | Verify default, hover, focus, active, disabled, loading, error, empty |
| `motion` | Check that animations serve a purpose and respect prefers-reduced-motion |
| `responsive` | Test at every breakpoint; no horizontal scroll |
| `export` | Generate 2x and 3x assets |
| `verify` | Final end-to-end check before handoff |

### Liveliness Dials
Self-assessment scale for the three axes of visual vitality. Rate 1-3 before delivery.

| Dial | 1 (Flat) | 2 (Balanced) | 3 (Vivid) |
|------|----------|--------------|-----------|
| **ENERGY** | Static, no focal point | Clear focal point, moderate emphasis | Strong focal point, deliberate emphasis |
| **RHYTHM** | Random spacing, no pattern | 8px grid, consistent intervals | 8px grid with intentional breaks |
| **MOTION** | No motion at all | Purposeful transitions, reduced-motion respected | Rich but restrained micro-interactions |

**Rule:** At least one dial must be 2 or higher. If all are 1, the design is dead -- inject energy before delivery.

### Floor / Reflex / Finish (from hallmark)
1. **Floor:** Build the hero/primary screen in isolation first. No surrounding context. Validate it standalone.
2. **Reflex:** Step away. Revisit after a cold interval. Critique without reference to the original brief.
3. **Finish:** Integrate with surrounding context. Run the full Hard Gate. Ship only what passes.

### Purpose-Gate
Every design element must answer: "What problem does this solve?" If no purpose can be stated, remove it.

## Workflow

1. **Concept** -- Define material reference and 2-3 character adjectives.
2. **Floor** -- Build hero in isolation.
3. **Critique (cold)** -- Revisit without the brief.
4. **Reflex** -- Integrate with surrounding context.
5. **Refine** -- Run `bolder`, `quieter`, `distill`, `polish` as needed.
6. **Audit** -- Run automated checks (contrast, links, console, states).
7. **Liveliness** -- Rate ENERGY/RHYTHM/MOTION dials.
8. **Finish** -- Full Hard Gate checklist.
9. **Export** -- 2x and 3x assets.
10. **Ship** -- Only if all Hard Gate checks pass.

## Validation

- Run the Hard Gate checklist as a binary pass/fail.
- Liveliness dials must not all be 1.
- At least one Floor/Reflex/Finish cycle completed.
- Purpose-Gate: every remaining element has a stated purpose.
- Build succeeds with zero errors.
- Console clean on all tested viewports.

## Anti-Patterns

| Anti-Pattern | Example | Fix |
|-------------|---------|-----|
| Gradient text on brand background | `background: linear-gradient(...); -webkit-background-clip: text;` | Solid color with sufficient contrast |
| Centered body text | `<p style="text-align:center">` | Left-align; center only titles |
| Decorative icon as content | `<img src="decorative-star.png">` next to heading | Remove icon or replace with semantic SVG |
| Stretched hero image | `img { width: 100%; height: 300px; }` | `object-fit: cover;` with correct aspect ratio |
| Fake form data | `name="John Doe"`, `email="test@test.com"` | Use real data or clearly marked placeholder |
| All dials at 1 | ENERGY=1, RHYTHM=1, MOTION=1 | Inject focal point, enforce 8px grid, add purposeful transitions |
| No empty state | Blank screen when data is absent | Implement empty state with clear call-to-action |
| Gradient text | `background-clip: text` | Solid color meeting contrast ratio |
