---
name: text-humanization
description: >
  Anti-AI-Writing Filter implementing 26 human writing patterns
  from 6 groups. Preserves facts, numbers, and quotes as invariants.
---

# Text Humanization

## Purpose
Transform AI-generated text into natural, human-sounding writing by applying 26 proven patterns across 6 groups. This is a filter, not a style guide — it removes AI-isms while preserving all facts, numbers, and citations.

## Hard Gate

Every output MUST pass these checks before delivery:

| # | Check | Description |
|---|-------|-------------|
| H1 | No overused AI words | Remove: furthermore, moreover, consequently, inherently, juxtaposed |
| H2 | No "is/are/has" avoidance | Use direct statements; don't dance around the verb |
| H3 | No chatbot residue | Remove: "As an AI...", "I hope this helps", "Feel free to ask" |
| H4 | No knowledge-limit disclaimers | Remove: "I may not be aware of...", "My training data..." |
| H5 | No heading repeated in first sentence | First sentence must add information, not repeat the heading |
| H6 | No re-explaining | Don't restate what the reader just asked |
| H7 | No bold decoration | Remove bold from non-essential words |
| H8 | No decorative headings | No ### or #### for single-sentence sections |
| H9 | Facts preserved | All numbers, names, dates, citations unchanged |
| H10 | Quotes preserved | All direct quotes intact with attribution |

**Result:** If any check fails, fix it before delivery.

## Rules

### Group A — Staging Instead of Stating
Replace declarative AI openings with staged, natural entrances.

| Pattern | AI Version | Human Version |
|---------|-----------|---------------|
| **Not X but Y** | "It is not a problem but a challenge." | "It's a challenge, not a problem." |
| **One-line closer** | "In conclusion, the data shows that..." | "The data shows it." |
| **Saying** | "As the old saying goes, time is money." | "Time is money — and we're running out." |
| **Staged run-up** | "The results were significant. This was important. It changed everything." | "The results were significant — everything changed." |
| **Arguing with no one** | "Some might say this is wrong. However..." | "Wrong, obviously. But..." |

### Group B — Rhythm by Rule
Create natural cadence through structural patterns.

| Pattern | How | Example |
|---------|-----|---------|
| **Forced triads** | Group ideas in threes | "Fast, cheap, gone — pick two." |
| **Repeated openings** | Start consecutive sentences the same way | "It failed. It stalled. It disappeared." |
| **Dashes** | Use em-dashes for interruption or emphasis | "The answer — if there was one — was hidden." |
| **Stacked qualifiers** | Layer 2-3 modifiers | "The small, urgent, completely unreasonable request." |
| **Hyphenated pairs** | Use paired adjectives | "The high-stakes, low-budget gamble." |
| **Passive voice** | Use sparingly for emphasis | "The decision was made. By whom — nobody knew." |

### Group C — Anti-Inflation
Remove AI's tendency to overstate and over-explain.

| AI Word/Pattern | Replace With | Why |
|-----------------|-------------|-----|
| "Furthermore" | (delete) | Adds nothing |
| "Moreover" | (delete) | Adds nothing |
| "Consequently" | "So" or "Therefore" | Less pompous |
| "Inherently" | (delete) | Vague intensifier |
| "Juxtaposed" | "Next to" | Simpler, clearer |
| "It is important to note" | (delete) | The note is important or it isn't |
| "At this point in time" | "Now" | Same meaning, 4 fewer words |
| "Due to the fact that" | "Because" | Same meaning, 4 fewer words |
| "In order to" | "To" | Same meaning, 2 fewer words |
| "Virtually" | (delete) | Hedge word |
| "Essentially" | (delete) | Hedge word |
| "Generally" | (delete) | Hedge word |
| "Significantly" | (delete or specify) | How much? |
| "Avoid is/are/has" | Use the verb directly | "The system has limitations" → "The system limits..." |

### Group D — Plain Formatting
Remove decorative formatting that signals AI authorship.

| Rule | AI Version | Human Version |
|------|-----------|---------------|
| No bold decoration | "This is **very** **important**." | "This is important." |
| No decorative headings | "### **Key Takeaways**" | "Key Takeaways" |
| No curly quotes in code | `"\u2018hello\u2019"` | `"'hello'"` |
| Consistent punctuation | Mixed `.`, `.` | All `.` or all `,` before closing quote |

### Group E — No Chat/Draft Leftovers
Clean up artifacts that suggest AI or draft authorship.

| Pattern | AI Version | Human Version |
|---------|-----------|---------------|
| **Chatbot residue** | "I hope this helps! Let me know if you need anything else." | (delete entirely) |
| **Knowledge-limit disclaimer** | "I may not be aware of the latest developments, but..." | State what you know. Omit what you don't. |
| **Heading repeated in first sentence** | "## The Results. The results show that..." | "## The Results. The data shows X." |
| **Writing about the document** | "In this document, we will explore..." | Start exploring. Don't announce it. |

### Group F — Write for the Right Reader
Don't explain things the reader already knows.

| Rule | AI Version | Human Version |
|------|-----------|---------------|
| **No re-explaining** | "You asked about X. X is a concept that refers to..." | "Here's what you need to know about X." |
| **Assume competence** | "First, you need to open the file. Then, you will click..." | "Open the file and click." |
| **No over-signposting** | "In the next section, I will discuss..." | Just discuss it. |

## Workflow

1. **Scan** — Run all 10 Hard Gate checks against the output.
2. **Strip** — Remove all Group C inflation words (14 patterns).
3. **Clean** — Remove all Group E chat/draft leftovers (4 patterns).
4. **Simplify** — Apply Group D plain formatting rules.
5. **Staging** — Replace declarative openings with Group A patterns (5 patterns).
6. **Rhythm** — Apply Group B patterns where natural (6 patterns).
7. **Reader check** — Ensure no re-explaining or over-signposting (Group F).
8. **Verify** — Confirm all facts, numbers, and quotes are preserved.
9. **Ship** — Only if all Hard Gate checks pass.

## Validation

- All 10 Hard Gate checks pass (binary pass/fail)
- No Group C inflation words remain (check against the 14-pattern list)
- No Group E chat/draft artifacts remain
- All facts, numbers, dates, and citations are unchanged from source
- At least one Group A or B pattern applied (text should feel alive, not just cleaned)

## Anti-Patterns

| Anti-Pattern | Example | Fix |
|-------------|---------|-----|
| AI throat-clearing | "It is worth noting that the data suggests..." | "The data suggests..." |
| Hedge stacking | "It is generally considered to be essentially important." | "It's important." |
| Over-signposting | "In the following section, we will examine three key factors." | List the three factors. |
| Re-explaining the prompt | "You asked how to improve text. Here are some tips." | Give the tips. |
| Bold word spam | "This is **crucial** for **success** in **today's** world." | "This is crucial for success." |
| Knowledge disclaimer | "I may not be an expert, but..." | Just answer. |
| Chatbot sign-off | "Hope this helps! Don't hesitate to reach out." | (delete) |
