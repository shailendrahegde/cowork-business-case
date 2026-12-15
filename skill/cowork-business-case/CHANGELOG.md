# Changelog: cowork-business-case

Each saved change adds a version. Small fixes and wording bump the second number (0.1 → 0.2). A change to the deck pages, the KPI library or the session flow is also a minor bump until 1.0. 1.0 is the first version tested end to end with a customer export. Each entry lists what changed and why.

## v0.15 (15 Dec 2026)
- Runs straight from the CSV made in A365 Business Analytics (Interactive Insights), with no dates to give. The A365 prompt exports the last 30 days, ending the day it runs, so the period is read as the 30 days ending today and marked "assumed" in the deck's notes. Dates in the file name, or dates the user mentions in passing, take its place. The period is never asked. `prepare_export.py` takes `--ending <the user's local date>` and, only for dates the user gave, `--period <start> <end>`. It writes `export.csv` and `period.json`, so no file name carries dates.
- Naming your own KPI is now visible from the start: the first card says each use case has 3 KPIs to choose from, or your own, and "Change a KPI" reads "pick another KPI or name your own". The KPI card's own text field ("Describe another option") takes it, so no option is added. The typed KPI is modeled under Part 8, section 3 of the rules (lens from its wording; a lagging outcome kept as the outcome).
- Costs and hours written with "$" or thousands separators are read as numbers; before, the generator would have read them as missing. A row whose numbers are missing or hidden (such as "<5") is left out and named in the notes instead of stopping the run.
- When no export is attached, the request for it says where to get one: the A365 Business Analytics link and the exact prompt to paste.
- A colleague's name removed from the change log and rules, ahead of sharing the skill in a repo.

## v0.14 (14 Dec 2026)
- Fix: a change of exactly one reads "1 day" (was "1 days") in deck titles, tiles and notes, for days, hours, weeks and minutes. Found while building the v0.13 walkthrough on the banking export. All 15 test exports rebuild on both paths.

## v0.13 (14 Dec 2026)
- Expectations up front again (the top item from tester feedback). v0.10 had cut the steps-and-time message to one line, and the v0.12 strip above the table did not read as an intro. The first card now opens with an intro: the heading "Your Cowork business case: 3 steps, about 8 minutes", one line on what you get ("a deck that links what your team used Cowork for to KPIs leaders track") and the fill line with the three steps. The table follows under its own heading. When someone starts without the export, the request for it gives the same intro in words, in its own turn, so it stays on screen.
- "Pick other use cases" shows every use case on one page of one card, up to 15 (the card scrolls). There is no page to click through, and with no back button nothing is hidden on an earlier page. Grouping by category or domain now starts past 15 use cases instead of 20 (Rule 53).

## v0.12 (14 Dec 2026)
- Progress you can see at every point. The first card opens with a fill line split into the three steps (Choose use cases and KPIs, now; A few quick questions, about 6; Your deck, built and checked), the first one filled, and the time (about 8 minutes). This restores the up-front steps-and-time message that v0.10 had folded into one line.
- Cowork's question card does not show its header, so the step labels set there were never visible, and the fill line cannot be redrawn after the first card (Cowork draws one such card per turn). After the first card, progress shows as squares at the start of every question: one per block the user goes through (choosing use cases and KPIs, then one per use case, then settings), filled up to the current block. "■□□□ Build the case on A and B…?", "■■□□ Production Planning: …", "■■■□ Preventive & Predictive Maintenance: …", "■■■■ Last one: use standard settings…?". The count follows the choices (three use cases make five squares; Skip KPIs makes two). The squares are the only counter in the questions, and the reply with the deck has none.
- Step 2 asks one card per use case, so the squares move at each new card and the card's page counter shows how far through it the user is.
- `prepare_export.py` prints the labels (`progress`) so they are always counted right.
- Rule 48 updated; Progress check added.

## v0.11 (14 Dec 2026)
- "Pick other use cases" is now a tap list instead of typed letters, so every answer in the session is a tap. Every use case appears in table order on pages of up to 10 (multi-select), each with its cost and the KPI it would track; a page can be left empty. Tested live with 5 and with 10 a page; 10 saves a page for most exports. The KPI card still follows, suggested KPI first.
- `prepare_export.py` writes the list (`pick_card`, with `pick_level`); `--within` prints the next list in a large export; `--kpi-card` reads answers as they come back (letters such as "C: Preventive & Predictive Maintenance", or names).
- Rules 48 and 52 and the Choice check updated: no choice asks the user to type.
- Large exports (more than 20 use cases, for example a leader across many areas of work) are rolled up one level at a time: to the export's categories first; only when categories do not solve it (more than 20 of them, or more than half as many as use cases) to its domains; if neither does, the top 20 by cost are listed. The first card keeps the two suggested use cases and their KPIs (still one tap), then lists the categories or domains by Cowork cost, up to 12 open, past that the top 10 and the rest folded. "Pick other use cases" asks for up to 3 of them, then the use cases in them (after domains, categories first if still needed). Groups keep the export's names (Category, Domain) and are never called functions or teams. Tested with 55 use cases in one domain (rolled up to 11 categories) and 123 use cases in 20 domains (68 categories, so rolled up to domains). The deck is unchanged. Rule 53 and a Grouping check added.
- Fix: the list of use cases the tool reads was cut at 26 rows; it now holds every row (the deck was not affected). Self-check: 66 checks.

## v0.10 (14 Dec 2026)
- Three steps instead of four: choose what the case is built on, a few quick questions, the deck. Settings moved to the last question (standard in one tap), so the first thing the user sees is their own data.
- The use-case table is now a card, with the first question under it in the same turn. Tested live: both stay on screen, so the user no longer types "go". The card's title says why the two are suggested ("Your team used Cowork most for …") and notes that each use case has 3 KPIs to choose from.
- "Change" split into the two decisions people make (Rule 52): **Change a KPI** keeps A and B and opens the KPI card at once, with nothing to type; **Pick other use cases** takes row letters, then always shows the KPI card for those rows with the suggested KPI first, so changing both happens in order and keeping a KPI is one tap. **Skip KPIs** now reads "Stay with assisted hours for now" so it is clear what the case keeps.
- `prepare_export.py` now writes the table card, the first question and a plain-text fallback, and `--kpi-card C D` writes the KPI card (letters or names), so every run looks the same.
- Rule 51 rewritten, Rule 52 added, Rule 48 updated (three steps, settings last); new Choice check in Part 6. Self-check: 57 checks.

## v0.9 (14 Dec 2026)
- Priorities step redesigned (design C): the full use-case table (use case, Cowork cost, KPI it would track, suggested two in bold) appears in its own message, then one short choice. The v0.8 card ran the list together into one unreadable line.
- `prepare_export.py` now writes the table (`use_case_table_md`), so it is the same every run.

## v0.8 (14 Dec 2026)
- Priorities card shows the full list first: every use case by cost with its suggested KPI, the suggested two marked ★, then "Use the ★ two", "Change use cases", "Change KPIs" or "Skip KPIs". A user who has not opened the export can now see what is being suggested (Rule 51).
- Volume questions ask for the average per person ("On average, how many tickets does one person resolve in a typical week?") instead of "you personally". All 1,807 library questions reworded.

## v0.7 (14 Dec 2026)
From the first tester run.
- Expectation setting: the first card states the 4 steps and the time (about 8 minutes). Every card is labelled "Step N of 4".
- Fewer decisions: standard settings in one choice; the top 2 use cases and their rank-1 KPIs pre-selected and confirmed in one tap; the waiting-work headline is no longer asked. Default path is about 6 taps.
- First interaction: a card, not typed letters, so it no longer feels like a command line.
- Shorter questions: 1,025 library questions shortened; none over 20 words (the library check enforces it).
- Terminology: slides say "43 hrs back into interviewing" instead of "put to use"; the generic phrase is blocked on slides.
- Actionability: the measurement plan is now a "First 30 days" checklist (name owners, pull baselines, point the freed time, re-run at Day 30).
- Reliability: the deck is read back and checked against the build manifest before anything is called ready; one retry of only the missing batches; otherwise a plain-text summary is shown as the fallback.
- Fixes found in the live test: "460.0" and "41.0 to 43.0" now show without decimals; the appendix shows a per-person volume as "4 each x 22 people = 390 a month".
- Rules 48–50 added; Rule 41 no longer asks.

## v0.6 (14 Dec 2026)
- Volume questions now ask per person ("About how many proposals do you personally submit in a typical month?"), because people picture different teams. All 1,807 library volume questions were reworded, with ranges and defaults for one person (the old team-of-10 figure ÷ 10).
- The build multiplies a per-person answer by the use case's user count from the usage export. The inputs slide shows the working ("4 x 22 people = 390 a month"), and the notes show the weekly-to-monthly step.
- Work waiting stays a shared-queue question; rates and times per item are unchanged.
- Rule 47 added; the verify script checks the library wording and the multiplication. HR example answers updated to a per-person answer.

## v0.5 (14 Dec 2026)
- Slide 2: the last column was "Objective · Stated by the group", but the session never asks for objectives, so the label was untrue. It is now "Can lead to" with "Over time" under it, filled from the KPI library's `leads_to` (for example, "Quality of hire and offer acceptance"). The title reads "Cowork's 493 hours could move three HR KPIs".
- Column notes on slide 2 use plain words ("From the usage export", "At 50% put to use", "Estimated until Day 90", "Over time"). Eyebrows and the cover use a colon or comma instead of "·".
- Opening message and recap end the chain at "what it can lead to".
- Files consolidated to leave room under the 20-file limit: the writing rules, question guide and deck page list are now Parts 7–9 of reference/cowork_case_constitution.md; the text-measuring helper moved from deck_kit.py into gen4_head.py. Decks are unchanged.
- Rule 46 added and enforced: the build stops if the intro's last column is not "Can lead to" from the library. The writing check blocks "·" labels on slides, "stated by the group", "yours", and outcome claims such as "will" or "drives".

## v0.4 (14 Dec 2026)
- Opening message cut to four short parts: what you'll get (a deck showing the expected impact on the KPIs you care about most), the chain in one line, the export figures, and Question 1 of 2 (labor rate) with lettered options. "What I'll ask" and the long explanation are gone; slide 2 carries the explanation.
- The two settings now come in sequence with options: Question 1 of 2 ends the opening message; Question 2 of 2 (share put to use: 50%, 70% recommended, 85%, 100%) is the first question on the first card.
- Slide 2: the paragraph is two sentences, and the chain repeats for each priority KPI (one row per use case) instead of listing every KPI in one chain.
- Slide 3: title, tiles and intro moves show each KPI as a change from today (+70 a month, −1.5 days, +7 pts). Two KPIs are explained in plain words; the third point is cost. The takeaway band is removed.
- Slide 4: title says these are your inputs and what they set; "Used for" names the slide and what the input does there.
- KPI slides: the "Without Cowork" bar is grey so the baseline stands apart from the scenarios.
- Fixes from the sales test run: Better summary title, "each Cowork user", one upper-bound sentence, appendix line when the export has no totals. Faster upper-bound sentence reads "falls only in the steps the team controls". Intro column labels at 12pt.
- Rule 45 added, and enforced in code: the build stops if a summary tile or intro KPI move is not a change from today, the takeaway band returns, the summary explains more than two KPIs, a "Used for" cell lacks "Slide N: what it does", or a KPI chart lacks the grey no-Cowork bar.
- Intro hours under 10 keep a decimal ("1.2 hrs", never "1 hrs").
- Files trimmed to fit the 20-file limit: the number trace now lives in scripts/lint.py, the KPI library rows check in scripts/verify_skill.py (--library), and the old KPI dictionary is removed (the 3,054-row library replaced it).
- New scripts/verify_skill.py checks the skill text and two example decks (HR and sales) against these changes; new HR example export and answers.

## v0.3 (11 Dec 2026)
- The lens labels on the method slide cards and the KPI slide lever tag now read "Do more", "Do faster" and "Do better" (shown in capitals), so the reader sees an action rather than a category.
- Fix: the writing check no longer flags "floor" in shop-floor names such as "Shop Floor Control".
- Fix: long KPI names fall back to shorter chart titles and range labels, so they no longer overflow.
- Fix: an effect under one item a month reads "less than one" instead of "0". Break-even and shortfall figures show a decimal when the two sides round to the same number.
- The deck and chat never call the data synthetic, sample or test. Source lines describe the usage export and session answers as given (Rule 43).
- No total group size anywhere (the export holds none). The cover and cost figures say "Cowork users"; with no period total the count reads "at least N", with the reason in the notes (Rule 44).
- Tested on 10 new exports: HR, investment banking, a mixed strategy office, a manufacturing plant, pharma R&D, chemicals, legal with privacy suppression, IT operations, procurement, and a small FP&A team that does not break even.

## v0.2 (11 Dec 2026)
- Fix: the orientation intro was hidden. Text sent in the same turn as a question card folds into the collapsed work log, so users saw only the questions. The intro is now the final message of its own turn, and it ends by asking the two settings in plain text. Question cards start with the priority use cases.

## v0.1 (11 Dec 2026)
First versioned release.
- Session: asks for the usage export, shows the orientation intro (how use cases, capacity and KPIs connect), asks two settings, priority use cases, a KPI per use case and up to about 10 questions about today, then a recap.
- KPI library: 3,054 leading activity KPIs across 1,018 sub-categories (activity counts, coverage of a known list, flow times). No lagging outcomes. Questions ask only what is true today (Rules 37–39).
- Results are round numbers. The waiting-work check runs before the build (Rules 40–41).
- Use cases the user was not asked about show capacity at three levels of team time and the KPI to watch, never a KPI move (Rule 42).
- The deck includes the intro slide, the cost check and the appendix answer to "these are only modeled gains", plus the realization plan.
- Guardrails: no made-up numbers, no sending or overwriting, no promises. Boundaries are described by kind of request.
