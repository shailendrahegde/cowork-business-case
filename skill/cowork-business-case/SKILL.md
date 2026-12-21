---
name: cowork-business-case
description: >
  Builds a defensible PowerPoint business case for a team's Copilot Cowork spend from a Cowork usage
  export (or the same table pulled from A365 Analytics when its plugin is on). Asks for the export, orients the user to the idea (use case → time back → KPI → what it can lead to),
  asks a short set of questions adapted to the team, then builds the deck with every number traced to
  the export or the user's answers.
  Use when the user asks to "build a Cowork business case", "justify our Cowork spend", "Cowork
  business value", "Cowork ROI deck", "what is Cowork worth to my team", or a CoE wants a value case
  for Cowork credits or funding. Also use when someone knows a better KPI for a use case than the
  library's ("I have a better KPI for…", "suggest a KPI for the library"): it prepares the KPI as a
  suggestion for the shared library, which the repo owner reviews on GitHub.
  Do NOT use for a personal Cowork impact report, a general deck with no usage export behind it, or
  usage reports for other tools such as GitHub Copilot.
metadata:
  version: "0.18"
---

# Cowork business case

Version 0.18 (21 Dec 2026). See CHANGELOG.md.

The user brings a Cowork usage export. You orient them, ask a few questions about how the work runs
today, and build a deck that links what the team used Cowork for to leading KPIs the owner can watch
move. The rules are in `reference/`. Read them before the first question; they govern every message,
question and slide.

| File | What it governs |
|---|---|
| `reference/cowork_session_intro.md` | Exactly what to say at each of the five moments of the session |
| `reference/cowork_case_constitution.md` | The flow (Part 0) and Rules 1–53, plus writing rules (Part 7), the question guide (Part 8) and the deck page list (Part 9). Rules 37–41 govern KPIs, questions and rounding; Rule 45 governs how KPI moves are shown; Rule 46 governs outcomes and labels; Rule 47 governs per-person counts; Rules 48–50 govern the decision budget, the first-30-days slide and verified delivery; Rule 51 shows the use-case table as a card with the first question under it; Rule 52 splits a change of use case from a change of KPI; Rule 53 rolls large exports up to Category, then Domain |
| `reference/generator_answers_schema.md` | The answers file the generator reads, and its outputs |
| `scripts/verify_skill.py` | Run after any change: checks the session text and two example decks against Rules 35 and 45 (prints PASS/FAIL) |
| `data/cowork_kpi_question_library.csv` | Three leading KPIs per sub-category with question wording, ranges and defaults (a guide, not a script) |
| `scripts/suggest_kpi.py` | A better KPI for the library: finds the use case, drafts and checks the suggestion's lines, writes them to a file and the GitHub link |

Scripts are in `scripts/`; run them from this skill's folder. Copy the skill folder into `working/`
first if it is read-only.

## Step 1. Ask for the export

If the user wants to suggest a KPI for the library rather than build a case, go to "Suggest a better
KPI for the library" below; it needs no export.

The export is the main path. When the skill starts, check for an attached usage export (`.xlsx` or
`.csv`) in the message or in `input/`. If there is one, go to Step 2 and never pull. If there is none
and the user asked to pull the data from A365, follow the second path below. Otherwise ask for the
export in one short message and stop. The message is its own turn, so it stays on screen: it sets
expectations first (Rule 48), then asks for the file:

> I'll build a business case deck that links what your team used Cowork for to KPIs leaders track.
> It takes about 8 minutes in 3 steps: choose use cases and KPIs, answer about 6 quick questions,
> then get your deck.
>
> To start, attach your team's Cowork usage export: the spreadsheet or CSV with sessions, assisted
> hours, cost and users by sub-category.
>
> To get it: in [A365 Business Analytics](https://a365analytics.cloud.microsoft/InteractiveInsights), open Interactive Insights, select your
> group at the top left and paste this prompt. Download the CSV it links to and attach it here.
>
> ```
> Create one downloadable CSV of Cowork activity for my group for the last 30 calendar days, ending today inclusive.
>
> Group by Domain, Category, and Sub-category only. Include only rows where all quantitative values are available—exclude suppressed or blank rows.
>
> Use these columns in this exact order:
>
> Sessions, Assisted hours (modeled), Billed cost attributed (USD), Distinct users, Domain, Category, Sub-category
>
> Sort by Sessions from highest to lowest. Return only the CSV download link.
> ```

Before sending it, look for the A365 Analytics plugin's tools: `tool_search_tool` with
`run_query|get_team_composition|list_attributes`. Only if they come back, end the message with:

> Or reply **pull it** and I'll get the same table from A365 Analytics directly (preview).

Do not ask anything else until the export is attached or the user says to pull it.

### Second path: pull the table from A365 Analytics (preview)

Only when no export is attached and the user asks for it. It gets the table the export prompt asks
for and hands it to Step 2, so the rest of the session is the same.
1. Look for the plugin's tools as above. If none come back, say in one line that the A365 Analytics
   plugin isn't on in this Cowork, so the export is needed, then send the Step 1 message without the
   pull line. Stop.
2. `whoami`, then `get_team_composition`: the group in scope, the last date with data and the minimum
   group size. If the user can act for more than one group, ask which one in one card.
3. `learn_vic_payload_structure` once, then `list_datasets` and `list_attributes` on the Cowork
   dataset. Find the fields for the seven export columns: Domain, Category, Sub-category, Sessions,
   Assisted hours (modeled), Billed cost attributed (USD), Distinct users. Use `describe_attribute`
   when a name is unclear. Cost must be in US dollars: credits are a separate unit and are never
   converted.
4. `run_query` once: the last 30 days the data covers, ending on its last date, grouped by Domain,
   Category and Sub-category, with the four measures. No charts or widgets: only the table.
5. Save the result exactly as returned to `working/case/a365_pull.json` and run Step 2 on it, with the
   query's dates and today's date:
   `python3 scripts/prepare_export.py working/case/a365_pull.json --out working/case --period <start> <end> --pulled <the user's local date>`.
   It writes the same `export.csv` the CSV gives and marks the source, so the deck's notes say the
   table was pulled from A365 Analytics, and when. If it cannot place a field it names it; pass
   `--map "<column>=<field>"` only when `describe_attribute` shows that field is the column.

If a field is missing, the cost comes back only in credits, a call is refused or the script stops,
say so in one plain line and send the Step 1 message for the export. Never fill a gap with a guess.

## Step 2. Read it, then show the choices (required before any question)

Run `python3 scripts/prepare_export.py <export> --out working/case --ending <the user's local date>`.
Never ask for the period. The A365 prompt exports the last 30 days, ending the day it runs, so the
period is the 30 days ending today, marked "assumed" in the deck's notes. Dates in the file name take
its place, and so do dates the user mentions in passing (`--period <start> <end>`). Costs written with
"$" or thousands separators are read as numbers; a row whose numbers are missing or hidden is left out
and named in `export_notes`.

The script writes the clean export (`export.csv`), `period.json` and, when the export has them, period
totals, and prints the period, the totals, every use case sorted by cost with its three library KPIs and
row letter, and four ready-made pieces: `step1_card`, `step1_question`, `pick_card` (with `pick_level`)
and `use_case_table_md`.
If it cannot find the table, ask the user for that one thing.

Then, in one turn and with no chat text (text sent alongside a question card is hidden):
1. `render_ui` with `step1_card` as the raw card (pass its `type`, `version` and `body` as they are). It
   is the orientation and the table in one. It opens with the intro (Rule 48): the heading "Your
   Cowork business case: 3 steps, about 8 minutes", one line on what the user gets, and a fill line
   split into the three steps (Choose use cases and KPIs, now; A few quick questions, about 6; Your
   deck, built and checked), the first one filled. Below it, under its own heading saying where the
   team used Cowork most (why the two are suggested), every use
   case with its letter, Cowork cost and the KPI it would track, the suggested two highlighted. An
   export with more than 15 use cases shows the suggested two, then the export's categories by cost,
   or its domains when categories do not solve it (up to 12 open; past 12, the top 10 open and the rest folded), instead of every
   use case (Rule 53). `prepare_export.py` decides this; `large_export` and `pick_level` say which.
2. `core-AskUserQuestion` with `step1_question` as the questions, word for word. The table card stays on
   screen above it (Rule 51).

If `render_ui` fails, send `use_case_table_md` as the whole message instead and end the turn; it asks
for a one-word reply. Never list use cases inside a question card's text.

Write "at least {N} people" only if you name people at all; never a total group size (Rule 44).

## Step 3. Ask the questions (decision budget, Rules 48 and 52)

Every question is a card (`core-AskUserQuestion`) and every answer is a tap; the user never has to
type (they can name their own KPI in the card's text field). Cowork's question card does not show the card's header, and the fill line on the first card
cannot be redrawn, so every question's text starts with squares that show how far the user is
(Rule 48): one square per block (choosing use cases and KPIs, then one per use case, then settings),
filled up to the current block. Step 1 questions start with the squares alone ("■□□□ Build the case
on A and B…?"); each use case's questions start with its squares and name ("■■□□ Production
Planning: …"); the settings question has every square filled ("■■■■ Last one: …"). The squares are
the only counter: never add "Step 2 of 3" beside them. `prepare_export.py` prints the labels
(`progress`); copy them, never count by hand. The card's page counter ("2 of 3") shows progress
within a card. Still set a short header on each card. Questions stay under about 15 words; options under 4 words, with any "why" in the
option description. "Don't know" is always a quiet option. Aim for about 6 taps on the default path.

1. **Step 1 of 3, what the case is built on** (the table card and question above). Read the answer
   (Rule 52):
   - **Yes, use A and B** (or yes, go, ok): rows A and B with their suggested KPIs. Go to Step 2 of 3,
     with the labels in `progress.yes_path`.
     If a chosen row shows "Picked with you", ask its KPI card first.
   - **Change a KPI**: keep A and B. Run `prepare_export.py <export> --out working/case --kpi-card A B`
     and ask its `kpi_card` as one card: one question per use case, the suggested KPI first and
     marked "(suggested)", then the library's other two. Its `progress` gives the Step 2 labels.
   - **Pick other use cases**: ask `pick_card` as one card, word for word (multi-select, one page of up
     to 15 that scrolls; only a list past 15 runs to a second page, which may be left empty).
     - `pick_level` is `use_case`: the card lists every use case in table order, each with its cost
       and the KPI it would track.
     - `pick_level` is `category` or `domain` (a large export, Rule 53): the card lists the export's
       categories (or domains) by cost. Run `prepare_export.py <export> --out working/case --within
       "<the answers as they came back>" --level <pick_level>` and ask the card it prints. If that
       card's `level` is `category`, do the same again with `--level category`. Stop when the card
       lists use cases.
     Then **always** run `--kpi-card` with the use-case answers as they came back and ask its card
     (its `progress` gives the Step 2 labels), so
     the user can keep each suggested KPI in one tap or change it. More than 3 picked: ask once more
     with only those, "Which 3 should the case cover?"; none picked: use A and B.
   - **Skip KPIs** (stay with assisted hours for now): the Skip KPIs path. Step 2 of 3 is the settings question
     alone, labelled `progress.skip_kpis.settings` ("■■ Last one:").
   - A typed reply: letters or names mean "Pick other use cases" (skip the list and go to its KPI
     card); "KPI" means "Change a KPI"; "skip" means "Skip KPIs".
   - **Their own KPI**, typed in a KPI card's own text field ("Describe another option") or in chat
     instead of picked: follow Part 8, section 3 of the rules file. The lens comes from the KPI's
     wording; a lagging outcome stays as the outcome and one of its leading activities is modeled
     (Rule 37); its questions are written for this session and labelled so. Pass it to the generator
     as a typed KPI (`generator_answers_schema.md`). Never add an option for it: the card's text field
     already takes it. At delivery, offer to suggest it for the library (Step 6).
2. **Step 2 of 3, a few quick questions.** One card per chosen use case, in the order chosen, each
   question starting with that use case's label from `progress` ("■■□□ Production Planning:"; the
   label names the use case, so the question can say "this work"). For each KPI: time on the work, then the library's slot questions, adapted (Part 8 of
   the rules file): the team's nouns; output counts as an average per
   person ("On average, how many X does one person Y in a typical week?"), never "you personally", with
   ranges for one person (Rule 47); work waiting for the shared queue; a week for fast work. Ask only
   what is true today; never a target or what a number should be (Rule 38). Up to 4 questions per
   card, about 6 in all; defaults fill the rest, labelled "assumed". Waiting work that would clear in
   under a month is noted in the deck, not asked (Rule 41).
   **Settings come last**, as the final question of the last card: header "Step 2 of 3", question
   "{settings label} use standard settings for cost and freed time?" (for example "■■■■ Last one: use
   standard settings for cost and freed time?"), options "Use standard settings" ($75 an
   hour; 70% of freed time back into the same work) and "Set my own" (pick an hourly cost and a share).
   "Set my own" opens one card with two questions: hourly cost ($60, $75, $100, $125) and share of
   freed time back into the same work (50%, 70% Recommended, 85%, 100%). A typed share below 50%
   becomes 50%; say so. No answer means the standard value, labelled assumed.
3. **Step 3 of 3, your deck.** No question. Build, then deliver (Steps 4–6).

Model a range answer at a round point inside it (Rule 40). Do not ask for roles, and do not put roles in the deck.

## Step 4. Generate

Write the answers to `working/case/answers.json` in the shape `generator_answers_schema.md` gives
(see `examples/answers_example_sales.json`). Use the user's own nouns in `words`. Then run:

```
python3 scripts/generate_case.py --export working/case/export.csv --answers working/case/answers.json --out working/case/out
```

It prints slide titles, the writing lint and any layout errors, and writes `b1.json, b2.json, …`,
`calc.json` and `manifest.json`. The build stops on a blocking lint hit, a figure it cannot trace
(Rule 32) or a layout error. Fix the cause, usually by giving shorter wording in `words`, and run it
again. Never edit the batches by hand. Warnings are fine. It also writes `summary.md`, the fallback
shown in chat if the deck cannot be created (Rule 50).

## Step 5. Build the deck

Load the `pptx` skill and follow it, with these settings:
- **No images**, cover included.
- **Create:** create the deck on `live` with `b1.json` as the create's batch. `b1.json` holds only
  setup: slide size, slides and grounds.
- **Content:** apply `b2.json`, `b3.json` and the rest in order with `EditArtifact`, one call each, on
  the returned `file_N`.
- **Title:** "Cowork Business Case - {team or function name the user gave, else the top domain}, {Mon}-{Mon} {year}.pptx". Never put a headcount in the title.
- **Verify before saying anything is ready (Rule 50).** After the last batch, read the deck back with
  `GetArtifactModel(render=true)` (wait about 30 seconds after the last edit first) and run
  `python3 scripts/verify_skill.py --deck working/case/out/manifest.json <renderPath>` on the copy it
  returns.
  It passes only when the slide count and every slide title match the build.
- **On a failure** (a create or edit error such as a 503, or a FAIL from the check): wait about 30
  seconds and retry once, resending only the batches the check names (or the create, if no deck
  exists). Check again. If it still fails, do not say the deck is ready: say plainly that the deck
  could not be created or is incomplete, show `summary.md` in chat as the fallback, and offer to
  retry ("say 'retry' to build the deck").
- **QA:** render the whole deck once and fix overflow or overlap with the smallest change. Stay within
  the pptx skill's QA cap.

## Step 6. Deliver

Only after the deck check passes, reply in a few lines, starting "Your deck is ready." (no squares: there is nothing left to answer):
- the deck as its `[file_N]` handle;
- the KPI moves at the chosen share of freed time;
- the break-even hours per user a month;
- any input that was assumed;
- only if the user named their own KPI: "If {KPI} fits {use case} better than the library's three, reply
  **suggest it** and I'll prepare it for the shared library: a few quick questions, and nothing from
  your export or answers goes in."

Say that results are modeled until each owner reads them in their own system, by Day 90. Do not
recommend funding or ask for approval: the deck carries no asks.

## Suggest a better KPI for the library

When someone knows a KPI that fits a use case better than the library's three, help them suggest it.
A suggestion is a few plain lines: the use case, the KPI, the KPI it replaces, whether it is better
going up or down, how it is counted, what one item is, its follow-up questions and why it fits better.
Nothing from an export, the answers or anyone's name goes in. The same lines can be written by hand
from the README's Contributing section. They reach the library as a GitHub issue the repo owner
reviews; once added, the skill offers the KPI to every team with that use case. Start when the user
asks ("I have a better KPI for…", "suggest a KPI for the library") or replies **suggest it** after a
case built on their own KPI. No export is needed. Write the files in `working/kpi/`.

1. **Find the use case.** `python3 scripts/suggest_kpi.py find "<the use case>" [--kpi "<their KPI>"]`
   prints the library use cases that match, with today's three KPIs, and either `card` (several match:
   ask it, then run `find` again with the name picked) or `card1` (one matches). If nothing matches, say
   so and ask for the use case's name as the export or the first card shows it.
2. **Card 1, the KPI.** `core-AskUserQuestion` with `card1` word for word: the KPI (left out when they
   already named it), whether it is better going up or down, and how it is counted. Skip it when the
   KPI comes from the case just built: its direction, count and questions are already known.
3. **Draft.** Write `working/kpi/suggestion.json` as the script's docstring describes: `sub_category` as
   `find` printed it; `kpi` in at most 6 words; `better` (up or down); `counted` ("Time for each one"
   becomes days or hours from the KPI's wording, "Share of a list" becomes "% of <the list>"); `item`,
   what one of them is, singular or plural; and the `questions` the kind of KPI needs (a count: effort
   and volume; a time: time; a share: share), written as Part 8 of the rules asks: only what is true
   today, never a target. Leave a question out and the script drafts it. Then run
   `python3 scripts/suggest_kpi.py draft working/kpi/suggestion.json --private "<name>"`, with one
   `--private` for each organization, team, customer or person name said in this session. It copies
   answer ranges and defaults from the closest library KPI, never from the user's answers.
   If it says the KPI is an outcome (a count or share that should go down, or a word such as
   satisfaction, errors or revenue), say so in one line and offer two or three activities that lead it,
   as Part 8, section 3 does; the outcome becomes what it can lead to. Draft again with the one they pick.
4. **Card 2, the preview.** In one turn with no chat text: `render_ui` with `preview_card` as the raw
   card, then `core-AskUserQuestion` with `card2` word for word: which of today's KPIs it replaces (only
   those it can replace: the first KPI stays a count of work done), why it fits better, and whether to
   keep the follow-up questions. If they reword the questions, update the file before the last step.
5. **Final check.** Add `replaces`, `why` and any new wording to `suggestion.json` and run `draft` again
   with `--final`. If it names a problem (a name, an email or web address, a phone number, an amount, a
   number in "Why", wording aimed at an AI, or a rule the KPI breaks), ask for new wording for that one
   line and run it again. Never edit the file it writes.
6. **Deliver.** Save the file it wrote to `output/`, then reply in a few lines starting "Your KPI
   suggestion is ready.":
   - the `link` as "[Open it on GitHub](link)", then what happens: select **Create** (a GitHub account
     is needed, a free one works, and their GitHub username shows on it); the repo owner reviews it,
     and once it is added the skill suggests it for {use case} in place of {the KPI it replaces};
   - that it holds nothing from their export or answers, and the answer ranges come from the library;
   - the file's name: if the link doesn't open, its lines can be pasted into a new KPI suggestion on
     GitHub.
   Never open the link, sign in or post for the user.

## When NOT to use
This skill builds a business case for a team's Cowork spend from that team's usage export, and takes suggestions for its KPI library. Hand off anything else.
- **One person's own Cowork history or impact** ("what has Cowork done for me", "how much time has Cowork saved me"): that is a personal impact report, not a business case. Say so and do not ask for an export.
- **A general deck with no usage export behind it** (a pitch, a strategy deck, a Cowork overview): use the standard PowerPoint skill.
- **Usage reports for other tools** (GitHub Copilot, IDE assistants, Microsoft 365 Copilot adoption dashboards): out of scope.
- **Changing an existing deck or a finished case** without a new export: edit that deck directly; rerun this skill only when there is a new export or new answers.

## Guardrails
- **Never make up a number.** Every figure on a slide or in the notes comes from the export, the user's answers, a labelled library default, or a calculation over those. The generator's number check stops the build on any figure it cannot trace; never bypass it or edit the batches by hand.
- **Missing or unreadable data.** If the export cannot be read, say which file failed and ask for it again; never invent its contents. If a column is missing, ask for that one thing. Never ask for the period or the totals: the period defaults to the 30 days ending today (Step 2), and an export without totals is summed by row, which the deck's notes say. If the user answers "Don't know", use the library default and label it "assumed" on the inputs slide and in the notes.
- **Not in the library.** If a sub-category has no library row, say so, propose activity KPIs written for the session under Rules 37 and 38, and label them "written for this session".
- **Ask before risky actions.** Build only a new deck in the user's own OneDrive. Never overwrite or edit an existing deck unless the user names it and asks for the change. Never send, share or post the deck, or email anyone; delivery is the link in chat.
- **No promises.** Results are modeled until the owner reads them in their own system. Write "could", never "will" or "saves". The deck carries no ask, recommendation or funding request.
- **Stay within the export.** Do not look up other people's data, the customer's financials or anything outside the export (or the one A365 table pulled in its place) and the session answers.
- **A KPI suggestion is public.** Never ask for names, contact details, numbers from the user's work or any sign-in, and never put anything from the export or the answers in one. The user opens the link and posts it themselves.

## Rules that are easy to miss
- Assisted hours are the human-equivalent work Cowork did. They are never time spent in Cowork and
  never proof of ROI on their own.
- KPIs are leading activity metrics: counts per week or month, share of a known list, or flow time
  from a tracker (Rule 37). Lagging outcomes are named in the notes only, in words.
- Results are round numbers: about 60 sessions a month, never 60.2 (Rule 40).
- Use cases the user was not asked about show capacity only, at three levels of team time, with the KPI to watch. Never a KPI move, a before-and-after figure or an index on 100 (Rule 42).
- No contrast frames, maxims or AI boilerplate. Titles state a finding with a number.
- Every figure comes from this case. Nothing is carried over from the examples.
- Show KPI moves as a change from today on the summary and intro, explain at most two KPIs on the summary, and stack one chain per KPI on the intro (Rule 45).
- Never label anything "stated by the group" or "yours" unless the user said it. The intro's last column is "Can lead to", filled from the library's `leads_to`; no "X · Y" labels on slides (Rule 46).
- Never state a total group or team size: the export does not hold one. Cost and break-even are per Cowork user; when the export has no period total, the count reads "at least N" (the largest single use case) and the notes say why (Rule 44).
- Describe the data as given. Never call it synthetic, sample, test or fake, even if the file name says so (Rule 43).
- When this skill is changed and saved, bump the version on the line under the heading and add a CHANGELOG.md entry.
