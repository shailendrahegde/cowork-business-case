# Cowork business-case deck generator

One program builds the Cowork business-case deck for any usage-export CSV in any industry. It writes patch batches that a separate step applies to a live deck. It never touches a deck itself.

```
python3 generate_case.py --export <usage export.csv> --answers <answers.json> --out <dir> [--totals <period totals.csv>]
```

| File | What it is |
|---|---|
| `generate_case.py` | The generator. No industry content: every word comes from the answers file, the export or the KPI library. |
| `preview.py` | QA aid. Draws each slide to PNG with metric-compatible fonts (Liberation Sans for Arial, Gelasio for Georgia) and reports text that wraps past its box. |

## Outputs (in `--out`)

- `b1.json, b2.json, …`: patch batches, each with at most 195 patches. `b1.json` holds only `set_slide_size 16:9`, one `add_slide` for each slide after the first, the deck-wide `GROUND` background and `NAVY` on slide 0: the live engine re-centres any shape added in the same batch as the size change, so content starts in `b2.json`, in deck order. A slide is never split across batches.
- `calc.json`: every computed value. It covers totals and where they came from, the break-even, the stress multiples, and for each priority the inputs (answer, modeled value, assumed or not), own time, capacity, scenarios and months to clear. It also has the other sub-category rows and which of them were left off a page for space.
- `manifest.json`: for each slide, its number, key, role, title and patch count. It also lists batch sizes, check results and rows that overflowed into notes.

## Page order

The order comes from Part 9 of `cowork_case_constitution.md`, and `required_pages.check_required` verifies it before anything is written.

KPI path:
1. cover
2. intro (`intro_slide`)
3. summary
4. inputs
5. method
6. one KPI page per priority (1 to 3)
7. other sub-categories: a Faster page if any rows are read as Faster, and a More-and-Better page if any rows are read as More or Better (0 to 2 pages)
8. break-even
9. stress test
10. measurement plan
11. appendix
12. modeled gains (`modeled_gains_slide`)
13. realization plan (`realization_slide`)

Skip-KPIs path: the KPI and other-sub-category pages are replaced by one sub-category table page (role `subcategories`). It shows extra capacity at 10%, 20% and 40% team time and the library's suggested KPI and lever for each sub-category. The intro chain ends at capacity.

Slide references such as "slide 4" and "slides 6 to 10" are resolved from the final order.

## answers.json schema

### Top level

| Field | Required | Meaning |
|---|---|---|
| `industry` | no | Label used in the intro and notes. Default: the `Industry` column of the period-totals file, lower-cased. |
| `period.start`, `period.end` | no | ISO dates. Default: `period.json` beside the clean export (written by `prepare_export.py`), else dates in the export's file name (`_YYYY-MM-DD_to_YYYY-MM-DD`), else the 30 days ending `session_date` or today, marked assumed in the notes. On the second path `period.json` has `"source": "a365 pull"` and a `pulled` date, and the notes say the table was pulled from A365 Analytics and when. |
| `session_date` | no | Date shown in source lines. Default: the period end. |
| `labor_rate` | yes | Loaded labor rate, $/hour. Used only in the cost check. |
| `labor_rate_source` | no | `"answer"` (default) or `"assumed"`. |
| `recapture` | no | Share of freed time put to use, 0.5 to 1.0. Default 0.70. Anything below 0.5 stops the build. |
| `recapture_source` | no | `"default"` (shown as "recommended default") or `"answer"`. Default: `"default"` when the value is 0.70. |
| `path` | no | `"kpi"` (default) or `"skip"`. |
| `totals` | no | `{sessions, users, hours, cost}`. Each one overrides the period-totals file. |
| `priorities` | KPI path | 1 to 3 priority sub-categories, in slide order. Each must be a different sub-category. More than 3 are held to the 3 with the highest Cowork cost (the build prints "Held to 3 sub-categories"; tell the user); the rest show capacity only. |
| `other_overrides` | no | Per sub-category settings for the non-priority sub-categories (see below). |

### Each priority

| Field | Meaning |
|---|---|
| `sub_category` | Exactly as in the export's `Sub-category` column. It is matched to the library on the domain, category and sub-category triple, then on category and sub-category, then on sub-category alone. |
| `kpi` | Library KPI: `{"rank": 1-3, "answer": "<the words the user picked>"}`. User-typed KPI: `{"name", "lens": More/Faster/Better, "unit", "better": higher/lower, "item", "items", "answer", "shared": true if several people work on each item}`. A typed KPI is labelled "typed KPI" on the inputs slide and "written for this session" in the notes (Rule 34). |
| `time_share` | `{"answer": raw text, "value": 0.05-0.6}`, the team's share of time on the work. If it is missing, 20% is assumed and labelled. |
| `slots` | `{slot: {"answer": raw text, "value": modeled number, "unit": ..., "per": "person"}}`. `volume` is per person by default (Rule 47): give the per-person value; the generator multiplies by the sub-category's user count and shows the working. For a shared KPI (library questions marked `team`, or a typed KPI with `"shared": true`) give the team's total; it is not multiplied, and effort is everyone's hours for one item. Otherwise set `"per": "team"` only for an old answers file with a team total. A slot the lens needs that is not given falls back to the library default for that KPI and is labelled "assumed" on the slide and in the notes (Rule 33). Team-level counts (`volume`, `waiting`, `outside_volume`) are scaled from the library's team of 10 to the sub-category's user count and rounded to a friendly number. |
| `headline` | More lens only: `"extra"` ("could clear about N {kpi_items} a month"), `"level"` ("could lift {kpi_items} from V to about V+N a month") or `"backlog"` ("could clear the W-{item} backlog in about M months"). Default: `extra` if `waiting` is given, else `level`. |
| `words` | Plain-words fields, all optional (defaults in brackets): `use` [sub-category], `short` [label], `label` [sub-category; prefix on inputs rows], `kpi` [KPI name, lower-cased], `cover` [kpi], `objective` [library `freed_time_goes_to`], `queue` ["{Items} waiting"], `system` [library system; used on the realization page], `work` [sub-category; "used Cowork for {work}", "hours of {work} work"], `work_short` [work; used in titles], `item`/`items` [library], `kpi_items` [items; title noun], `summary` [items; summary title noun], `count_label` [KPI name; tiles], `card` [count_label; KPI card], `waiting_word` ["waiting"], `demand` [none; adds "while {demand} wait" to the KPI card], `goes_to` [lens default; "Freed time goes to …"], `freed` [library `freed_time_goes_to`], `limit` [library `limit`]. |

Slots used by each lens:

| Lens | Needed slots | Optional |
|---|---|---|
| More | `effort` (hours or minutes per item), plus `waiting` or `volume`. If neither is given, the library's `waiting` default is used, else its `volume` default. | both `waiting` and `volume` |
| Faster | `cycle` (time per item today, in its unit) | `hands_on` (shown in notes only) |
| Better | `rate` (share of the list covered today) | `target` only if the user volunteered a standard they already report against (Rule 38); otherwise the cap is the whole list (100%) |

### other_overrides (non-priority sub-categories)

`{"<sub-category>": {"lens", "kpi", "item", "items", "short", "what", "before", "unit", "base", "better", "suffix", "time_share"}}`

Every field is optional. Without an override, the lens is the library's rank-1 KPI lens and the starting point is the library default for that KPI:
- Faster: the cycle default and its unit.
- Better: the rate default.
- More: a reference count of 100.

The library holds no Avoid KPIs (Rule 37); the generator still reads one for older answer files.

## Computed, answered or assumed

| Figure | Source |
|---|---|
| Sessions, users, assisted hours, cost per sub-category | Usage export (billed or assisted) |
| Totals | Answers `totals`, else the period-totals file. If neither has them, the sum of rows; users fall back to the largest row, a lower bound. The appendix notes say so. |
| Labor rate, recapture, KPI choice, time share, slot answers | Answered. Raw text and modeled value both appear on the inputs slide. |
| Unanswered slots, priority time share, non-priority time share (20%) and starting points | Assumed. Labelled "assumed" or "illustrative" where they appear, with the reason in the notes. |
| Own time | Computed: users × 160 × share. |
| Counted hours | Computed: min(assisted hours, own time) × recapture. |
| More | Computed: extra items a month = counted hours ÷ hours per item. Months to clear = waiting ÷ extra items. Level = volume a month + extra items. |
| Faster | Computed: capacity = counted hours ÷ own time. Time per item = before × 100 ÷ (100 + capacity %), shown as "X% less" and as before → after. |
| Better | Computed: higher-is-better rate × (1 + capacity), capped at 100% and at the target. Lower-is-better rate × 100 ÷ (100 + capacity %), floored at the target. |
| Avoid | Computed: items brought in-house = min(counted hours ÷ hours per item, items sent outside a month). Spend avoided = items × outside cost per item. |
| Break-even | Computed: cost ÷ (rate × recapture), in total and per user, and at the other rate (50%, or 70% when recapture is 50%). |
| Stress test | Computed: the break point is modeled hours ÷ hours needed. Bars show the three largest round multiples (2, 3, 5, 10, 20, 50, …) below the break point, and the title names the largest. If the break point is below 2, bars show "as modeled", ×2 and ×5. If the case does not break even, the title, caption and break-point tile say so. |

Each sub-category is read through one lens, so its capacity is counted once.

## Checks (any failure stops the build with a non-zero exit)

1. **Required pages** (`check_required(roles, path)`): every required page is present and in order. The other-sub-category pages may number 0 to 2.
2. **Layout**: every text box and text shape is measured with `lines_of` (in `gen4_head.py`) (text height must fit the box plus 50,000 EMU), and every element must sit on the slide. Tables size their rows from the words; if a table would run into the band, the font steps down (never below 12pt) and then rows are dropped. Dropped rows are listed in that slide's notes and in `manifest.json` `overflow`. Shared-page `ERR` entries also stop the build (exit 2).
3. **Writing lint** (`lint.lint`): any blocking hit stops the build. Warnings are printed. Library phrases are reused only if they pass the lint; otherwise a lens-generic phrase is used.
4. **Number trace** (`scripts/lint.py`, `numcheck`): every number on a slide must be a value the generator registered while formatting (all figures pass through the `n0`/`n1`/`ng`/`usd`/`pc` helpers), a number from the answers file or the library rows used, or a structural number (step numbers, Day 0/30/60/90, 100, 160). Exit 3 on any untraced figure.


## Limitations

- Line measurement is a character-width estimate, so it is conservative for short labels. `preview.py` is a closer check, but the live engine's rendering is the final word.
- Plain-words fields such as `kpi_items`, `count_label` and `waiting_word` make titles read naturally, but the session has to supply them. Without them, defaults come from the library's `item`/`items` and the KPI name, which can read stiffly ("Periodic reviews overdue cleared a month").
- The Avoid lens needs hours per item, which the library does not ask for. When it is unanswered, the More KPI's effort default is used and labelled assumed.
- Rule 24 (several KPIs for one sub-category, shown as alternatives) is not supported. Each priority must be a different sub-category.
