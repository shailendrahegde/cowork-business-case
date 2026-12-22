# Changelog: cowork-business-case

Each saved change adds a version. Small fixes and wording bump the second number (0.1 → 0.2). A change to the deck pages, the KPI library or the session flow is also a minor bump until 1.0. 1.0 is the first version tested end to end with a customer export. Each entry lists what changed and why.

## v0.22 (22 Dec 2026)

- KPI library reviewed against the work each sub-category really does. Every one of the 3,054 KPIs was checked for activities that belong to another function (stress tests offered to strategy teams), work done a few times a year, numbers nobody counts, three variations of one narrow idea, outcomes posing as activities, and freed time sent to unrelated work. 383 KPIs are new and 316 more keep their name with their questions, limits or freed-time wording fixed. Rank 1, the KPI suggested first, changed in 198 sub-categories, usually to the team's most routine output (Service Desk: tickets resolved; Corporate & Business Unit Strategy: decision papers delivered to leadership).
- Shared work. Counts that several people make together (executive briefings, board packs, launches, campaigns, events, bids, postmortems; 79 KPIs) now ask "About how many hours go into one {item}, counting everyone who works on it?" and "In a typical month, about how many {items} does the team {verb} in total?". The total is used as it is, never multiplied by people; the inputs slide says "team hours per {item}" and the notes say why. A typed KPI can be marked shared. Rule 47 and the question guide describe the test: if the team made one more, would most of the hours come from one person?
- The library now passes the deck's writing check throughout (71 lines used to trip it, such as banned words in freed-time wording).
- Checks: verify_skill accepts the shared question form and requires a count's two questions to agree (both per person or both team).

## v0.21 (22 Dec 2026)

- Three sub-categories now build every time. Before, every case with three failed on the inputs slide (the table ran off the slide in all 36 test decks). With three, each sub-category's KPI row (its name, "KPI: …" with the lever, "Slide N: the KPI this work moves") heads its inputs, the inputs drop the sub-category in front, and the answer and its modeled value share one column. One or two sub-categories keep the table as before; their decks are unchanged.
- Never under 12pt and never off the slide. When space runs out, in this order: a one-line title lifts the table; inputs the KPI slides do not use go to the notes; input names get shorter; last, answered inputs go to the notes from the bottom up (never a KPI or share-of-time row). The notes name each one and the source line says how many.
- The case is held to the top 3. If more than 3 sub-categories reach the deck builder, it keeps the 3 with the highest Cowork cost in the order chosen, prints "Held to 3 sub-categories" for the agent to tell the user, and notes it; the rest show capacity only.
- Long names: the caption under a KPI chart gets shorter wording instead of running past three lines. The realization plan now measures its bold KPI column as bold (a long KPI name could run out of its cell), drops to 12pt for three long rows, and moves its weekly line to the notes if there is still no room.
- Checks: verify_skill builds three sub-categories with every input answered and long answers, and a four-sub-category case (86 checks). Rule 45 and the page list describe the grouped inputs; Part 6 adds an inputs fit check.
- Fixed a line in SKILL.md that still said "use case" (split across two lines, so v0.20's rename missed it).

## v0.20 (22 Dec 2026)
- The rows are called sub-categories everywhere, A365's own name for the level the export is grouped by. A365 sorts Cowork work into domain > category > sub-category > use case, and the case works at sub-category, so calling the rows use cases was one level off. Cards, questions, slides, notes, the rules and the README now say sub-category, and name the sub-category itself when a sentence is about one (Rule 54).
- The levels are explained once: the first card says sub-categories are A365's level above use cases, and the method slide gives the four levels. KPI library wording that names the work itself, such as "AI use cases assessed", stays as written.
- A wording check stops a deck that calls its rows use cases, outside A365's level chain and outside library or answer text for the export's rows. It runs apart from the checks that screen library text, so library KPIs that count use cases still build.
- What was exported is the group's, as in A365 and the README: "attach your group's Cowork usage export", "Your group used Cowork most for ...".
- Sessions added up across rows read "up to N" in the notes, since one session can count in more than one sub-category (Rule 6).
- The method slide keeps the definition of assisted hours and moves its cards down when the subtitle takes two lines. The inputs slide's KPI rows read "the KPI this work moves", which keeps the table on the slide. The number check skips the digits in product names (A365).
- Internal names follow: `sub_category_table_md`, `pick_level` "sub_category", `progress.sub_categories` and the Skip KPIs page role `subcategories`.
- Contributing: a suggestion's first line is "Sub-category:"; "Use case:" is still accepted.

## v0.19 (21 Dec 2026)
- KPI suggestions are made on GitHub only. The README's Contributing section points to the repo's Issues: open an issue with the suggestion's lines (Use case, KPI, Replaces, Better when, Counted as, Item, the questions its kind needs, Why). Nothing is sent from a Cowork session: the skill no longer prepares suggestions or links, and when a user named their own KPI, the reply with the deck points them to the Issues page.
- The checks on suggestions moved from the skill to the repo (`tools/kpi_suggestions.py`), with the same rules, so the skill zip no longer carries `suggest_kpi.py`.

## v0.18 (21 Dec 2026)
- A KPI suggestion is now a few plain lines, the same whether the skill writes them or someone writes them from the README's Contributing section: Use case, KPI, Replaces, Better when, Counted as, Item, the follow-up questions and Why. The item can be singular or plural. A count needs both an Effort question and a Volume question; a time needs one Time question; a share needs one Share question. Answer ranges, defaults, units, what the KPI can lead to, where it is tracked and the standard wording are rebuilt from the library when it is added, never taken from the suggestion.
- Nothing runs when a suggestion is opened as an issue. The repo owner reads it and adds it with the label `kpi-accepted`, which checks it again, adds the KPI to the library and rebuilds the skill zip; if a check fails, it says which line to fix and takes the label off. This replaces v0.17's automatic pull request, which was never published.
- Checks against malicious content, run by the skill and again by the repo: only the suggestion's lines, each once and in order; plain letters, digits and basic punctuation only, so hidden, look-alike and control characters are refused; short lines with no word over 30 letters; no links, email addresses, @-mentions, markup or code; numbers only as time windows such as "in 6 months", and none in Why; no wording aimed at an AI (instructions to ignore rules, role tags, talking to "you", requests to run tools or send data, secrets, shouting). Replies on GitHub name the line and never repeat what was written. The library's own text is held to the same rules, so a direct edit of it is caught too.

## v0.17 (21 Dec 2026)
- Suggest a better KPI for the library. Someone who knows a KPI that fits a use case better than the library's three sends "I have a better KPI for <use case>", or replies **suggest it** after a case built on their own KPI. Two cards: the KPI, whether it is better going up or down, and how it is counted; then a preview of the suggestion with which of today's KPIs it beats, why it fits better, and whether to keep the follow-up questions the skill drafted for it. The skill gives back a link that opens a GitHub issue with the suggestion filled in. A check in the repo turns the issue into a pull request, and merging it puts the KPI in the library, in place of the one it beats.
- Nothing sensitive goes in. The skill never asks for names, contact details, numbers from the user's work or any sign-in. Answer ranges and defaults are copied from the closest library row, never from the user's answers. `suggest_kpi.py` blocks email and web addresses, phone numbers, amounts, long numbers, any number in "why", markup, and the organization, team, customer and people names said in the session. The repo runs the same checks before the pull request opens.
- Suggestions follow the library's KPI rules (Rules 37-39): a count of work done, the time for each one, or the share of a known list covered; at most 6 words; no outcome words; questions about today only. A count or share that should go down, or an outcome word such as satisfaction, is kept as what the KPI can lead to, and the skill offers the work that leads it. The first KPI for each use case stays a count of work done, and each use case keeps two kinds of KPI.
- The reply with the deck ends with the offer when the user named their own KPI.

## v0.16 (18 Dec 2026)
- Second path: pull the table from A365 Analytics. The export stays the main path. When no export is attached and the A365 Analytics plugin is on in Cowork, the request for the export ends with "Or reply **pull it** and I'll get the same table from A365 Analytics directly (preview)." The skill then gets the table the export prompt asks for (the last 30 days by domain, category and sub-category, with sessions, assisted hours, billed cost in US dollars and distinct users) and the session carries on as usual. If the plugin isn't on, a field doesn't come back or cost comes back only in credits, it says so and asks for the export. Nothing is filled in.
- `prepare_export.py` reads the pulled result saved as returned (a list of rows, columns and rows, or text holding JSON, a markdown table or CSV), matches its fields to the export's seven columns by name and writes the same `export.csv`. `--pulled <date>` marks the source, and the deck's notes say the table was pulled from A365 Analytics, and when.
- Tested without the live plugin: five result shapes give the same use cases and first card as the CSV, the case matches the CSV's figure for figure, and a missing field or cost in credits stops with a plain message. Not yet run against the live plugin.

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
