# Cowork business case: rules for building the case

These rules apply to every case the tool builds, for any customer and any sub-category. They govern the reasoning. Part 7 governs the wording. When a slide template conflicts with a rule here, the rule wins.

The test for every line: would a skeptical finance partner accept it without asking where it came from? If not, cut it or move it to the notes.


---

## Part 0. The flow (one sitting, no follow-up with anyone outside the session)

**Throughout: orient the user.** The person running the tool may be new to tying Cowork use to business results. `cowork_session_intro.md` holds what the tool says and when: an opening message before anything else, the case's own figures after the export is read, a one-line link from sub-category to objective at KPI choice, a one-line link from KPI to objective before each KPI's questions, and a recap of the chain before the build. Every one of these is a version of the master paragraph in that file, and none of them adds a question.

**Step 0. Read the export.**
- The export is the main path. Where the A365 Analytics plugin is on, the user may ask to pull the same table straight from A365 instead (SKILL.md, Step 1, second path). It is read exactly like the export, and the deck's notes say it was pulled and when. A field that does not come back, or cost in credits only, sends the user back to the export; nothing is filled in.
- The period is never asked. The A365 Business Analytics prompt exports the last 30 days, ending the day it runs, so the period is the 30 days ending today unless the file name holds dates or the user mentions some in passing. A default period is marked "assumed" in the deck's notes.
- Validate the totals, suppressed rows and the "Other" bucket.
- Map each sub-category to the KPI library: lever, KPIs, direction and system of record.
- Carry over no roles.

**Step 1. Choose what the case is built on (Rules 51 and 52).** One table card of every sub-category, sorted by cost, each with its letter, Cowork cost and the KPI it would track; the top two by cost are suggested and highlighted. One question under it:
- **Yes, use A and B:** the suggested two with their rank-1 KPIs.
- **Change a KPI:** keep the suggested two; one KPI card, the suggested KPI first.
- **Pick other sub-categories:** tap up to 3 in a list of every sub-category (one page of up to 15, in table order; it scrolls), then always the KPI card for those rows, the suggested KPI first. More than 3 tapped: ask once which 3; the deck never covers more than 3 (Rule 45). In an export with more than 15 sub-categories, the list starts at the export's categories, or its domains when categories do not solve it (Rule 53).
- **Skip KPIs** ("Stay with assisted hours for now"): the Skip KPIs path. No KPI questions are asked.

**Step 2 (KPI card, when shown).** One question per chosen sub-category.
- Options come from the KPI and question library (`cowork_kpi_question_library.csv`): the sub-category's three KPIs in rank order, the first marked "(suggested)", each a leading activity metric (Rule 37) with a one-line note on what it counts. A KPI the user types is accepted.
- No role question is asked (Rule 22).

**Step 4 (KPI case only). Questions for each chosen KPI.** Each KPI's questions open with the line linking the KPI to its objective (session intro, Moment 4).
- The KPI's lens decides which numbers are needed; the library supplies the starting wording, answer ranges and default for each.
- Every question is adapted before it is asked, following the question guide (Part 8): the team's own nouns, per-person counts for output (Rule 47), the shared queue for work waiting, ranges fitted to the industry, as people know the number, typical week for routine work, a typed answer first with ranges as the fallback, and a quiet "don't know".
- The team time question is asked once per priority sub-category. Identical questions across KPIs of one sub-category are asked once.
- A KPI the user types in gets questions written for the session from the lens templates in the guide, labelled as such on the inputs slide.
- Up to about 10 questions in total; anything beyond uses library defaults, labelled "assumed".
- **Settings come last**, as the final question: standard settings in one tap, or "Set my own" for the loaded labor rate ($60, $75, $100 or $125 an hour; used only in the cost check) and the share of freed time back into the same work (50%, **70% recommended**, 85% or 100%; 50% is the minimum and nothing lower is accepted; applied to every scenario and to the break-even). On the Skip KPIs path this is the only question.
- Questions ask what is true today, never what a number should be (Rule 38). KPIs offered are leading activity metrics (Rule 37).
- After the answers, run the waiting-work check (Rule 41) before the recap.

**Step 5. Compute and check.**
- Compute capacity added and effective capacity (× recapture), KPI scenarios, upper bounds, break-even (× recapture) and the stress test.
- Run the Part 6 checks.
- Run the writing lint (`lint.py`) on every slide and speaker note. Any blocking hit stops the build until the line is rewritten.

**Step 6. Build the deck.** Show the recap of the chain first (session intro, Moment 5). The deck's pages and their order are fixed by Part 9; the intro and the two closing appendix pages are built by the shared code in `required_pages.py`, and the build stops if a required page is missing. One program, `generate_case.py`, builds the deck for any industry from the usage export and the session answers file; nothing industry-specific lives in code.

| KPI case | Skip KPIs |
|---|---|
| Cover | Cover |
| Intro: the master paragraph for this case and the chain from Cowork use to capacity to KPI to objective, with what is measured, derived, modeled and stated | Same, ending at capacity |
| Summary: KPI scenarios first, cost as the last tile | Summary: effective capacity by sub-category, cost as the last tile |
| Your inputs: every answer, its modeled value and where it is used | Your inputs |
| How the scenarios are built, showing the recapture rate | How capacity is measured, showing the recapture rate |
| One slide per selected KPI | Sub-category table: what Cowork did, effective capacity at 10%, 20% and 40%, and the suggested KPI and lever |
| Other sub-categories: capacity only, at three levels of team time, with the KPI to watch (Rule 42) | (covered by the table) |
| Cost check: break-even and stress test, both at the recapture rate | Cost check, same |
| Measurement plan | Measurement plan: how to add KPIs later |
| Appendix | Appendix |
| Appendix: when the gains are called modeled (measure the actuals, or realize the gains) | Same |
| Appendix: realization plan, one row per KPI (system of record, baseline, target, where freed time goes, owner) | Realization plan for the suggested KPIs |

The Skip KPIs path makes the same "no ask" and labeling commitments. Capacity statements read "Cowork added capacity for X% more of this work, after Y% recapture, capped by demand". They never present that capacity as a KPI result.

---

## Part 1. What the deck is for

**Rule 1. The deck presents evidence. It makes no ask and no recommendation.**
- No slide, title, band or note says "approve", "we ask", "we recommend", "decision needed", "fund", "release" or "continue at".
- No funding request slide. That page stays out of the deck until the rules for it are written.
- The deck shows what Cowork changes in the KPIs, what it costs and how the change will be measured. The reader draws the conclusion.

**Rule 2. Lead with the KPI. Cost and assisted hours come after.**
Deck order:
1. Cover
2. Summary
3. How the scenarios are built
4. Priority KPI slides
5. Other sub-categories
6. Cost check
7. Measurement plan
8. Appendix

The summary's figures are KPI scenarios first. The cost appears once, as the last tile. On the Skip KPIs path, capacity added takes the place of the KPI scenarios.

---

## Part 2. What the export measures

**Rule 3. Assisted hours are the human-equivalent work Cowork did.**
The export models them from task completion, estimated human minutes and Cowork's share of the work. They do not measure time a user spent in Cowork, and they do not measure observed time saved. Define the term once, on the method slide.

**Rule 4. Assisted hours are an input to the KPI model. They are never the headline.**
- They appear on the method slide, in one "what Cowork did" figure per priority slide (converted to the function's unit: analyst-days, analyst-months, or a multiple of the team's own effort), and in the cost section.
- No title states an hours figure, except titles in the cost section.

**Rule 5. Assisted hours can exceed the time people report spending on the work. That is not an error.**
- Do not cap them at a self-reported baseline.
- State the gap without a story to explain it.

**Rule 6. Sessions and sub-category rows are not additive.**
State the shown total and the unshown remainder once, in a source line. Suppressed is not zero. One session can count in more than one sub-category, so when the export has no period total and the rows are added up, the sessions read "up to N" and the notes say why.

---

## Part 3. Connecting Cowork to the KPI: more, faster, better

**Rule 7. Every sub-category moves its KPI through one primary lever.**

| Lever | What Cowork adds | Model | KPI unit | Upper bound |
|---|---|---|---|---|
| **More** | Capacity to do more of the same work | capacity added `c` = Cowork's work ÷ the team's own hours on that work. Volume KPI with Cowork = volume without × (1 + `c`) | Activity count per week or month: customer meetings, accounts contacted, pipeline created, cases worked (Rule 37) | Demand: requests, accounts, owners' capacity to act. Also the hours that can actually be handed over. |
| **Faster** | Shorter elapsed time for work that waits in a queue | Cycle time with Cowork = cycle time without ÷ (1 + `c`), holding work in progress constant (Little's law) | Days or hours to an outcome: days to first version, approval time | Steps Cowork does not touch: reviews, approvals, data access |
| **Better** | Added capacity spent on coverage and checks | Share of the work done to full standard rises by the capacity added, up to 100% | Coverage of a known list: share of top accounts met, share of open items with a dated next step (Rule 37) | The whole list (100%) |

- The KPI slide is denominated in the KPI's own unit. Time appears only as an input. It is never the result.
- Do not state a "pays for itself if ..." line on a KPI slide. Break-even belongs in the cost section.

**Rule 8. One input drives every scenario: the team's own effort on the work without Cowork.**
- Ask it in the session as: "Roughly what share of these people's time did this work take before Cowork?"
- If the user cannot answer, use 10%, 20% and 40% of the users' 160-hour month. Show all three.
- If the user gives a direct baseline in hours, use it and drop the defaults.

**Rule 9. Baselines are "without Cowork".**
- Ask for KPI baselines in the form "without Cowork", for example "how long does a first version take without Cowork?"
- If the only baseline is "today", and today already includes Cowork, say so in the notes and treat the scenarios as an upper bound.
- For the Faster lever, ask for both: how long without Cowork, and how long with it. When "with" is unknown, model it with Rule 7.

**Rule 10. Every KPI result states its upper bound and who sets it.**
- More is capped by demand.
- Faster is capped by the steps Cowork does not touch.
- Better is capped by the whole list (100%), or by a standard the user volunteered (Rule 38).

Name the role that confirms the ceiling.

**Rule 11. Convert an hours handover into KPI units with a stated, labeled assumption.**
For example: "1.5 hours per customer meeting with prep (illustrative)". One conversion per slide. The assumption goes in the scenario caption and the notes.

**Rule 12. Scenarios are shown as a range with a middle case.**
- Show three scenarios, ordered by size of effect, with the middle one highlighted.
- Titles use the middle case. Ranges appear on the slide.
- Every scenario figure is labeled "scenario".

**Rule 13. Do not put a dollar value on a single unit of output unless the customer supplied one.**
That covers insights, reports and meetings. KPI counts stay counts.

---

## Part 4. Cost check

**Rule 14. The cost section states break-even as "covered if each user is spared ...", per user per month.**
- `break-even hours = billed cost ÷ labor rate`
- `per user = break-even hours ÷ users`

Show it for the group, and for each sub-category in one table.

**Rule 15. Stress-test the modeled input in plain terms.**
- Show bars in hours: Cowork's modeled work if the model is 5, 10 and 20 times too high.
- Draw a reference line at the hours needed to cover the cost.
- State the break point in one line: "the model would have to be N times too high before the cost is not covered".
- No "how to read" box and no percentages of percentages. Tiles show modeled hours, hours needed and the break point.

**Rule 14a. The break-even page shows, per sub-category and for the group:**
- users
- cost per user
- the break-even at the chosen recapture rate, in hours each user must get back a month
- modeled today: Cowork's assisted hours per user a month
- modeled value per user: modeled hours × labor rate × recapture rate, labeled modeled
- the title states the group break-even and the modeled hours per user
- the notes give the break-even at the 50% minimum

**Rule 16. Never describe a cost per assisted hour as high or low on its own.**
Always set it beside the labor rate.

**Rule 17. Leave out ROI multiples and replacement cost.**
Time valued at the labor rate stays out of titles, tiles and bands. No cash saving or headcount change is claimed.

---

## Part 5. Measurement and labels

**Rule 18. Every KPI has a system of record and a Day 30 baseline.**
- The measurement plan lists Day 0, Day 30, Day 60 and Day 90 readouts.
- It names no decision and no funding event.
- It includes a one-question user pulse on hours spared, and the share-of-time question from Rule 8.

**Rule 19. Every figure carries one of six labels.**
- Billed
- Assisted (modeled)
- Customer estimate
- Derived
- Scenario
- Illustrative

The appendix lists them, and source lines use them.

**Rule 20. State what the case does not claim.**
- cash savings
- a headcount change
- that KPI movement is caused by Cowork alone

**Rule 21. Anything the customer cannot answer becomes a scenario. It is never a question to someone outside the session.**

**Rule 22. Name no roles.**
- Describe people by the sub-category they used Cowork for, for example "the 7 people who used Cowork for CRM work".
- Never infer a role from a category or sub-category name. "CRM" does not mean sellers.
- The flow does not ask for roles.

**Rule 23. Apply the recapture rate everywhere capacity turns into value.**
- Effective capacity = capacity added × recapture rate. Every KPI scenario uses effective capacity.
- Break-even hours = billed cost ÷ (labor rate × recapture rate).
- The stress test uses the same break-even hours.
- The summary states how the headline figures move at one other recapture rate.

**Rule 24. When a sub-category has more than one KPI, show them as alternatives.**
- Each selected KPI gets its own slide and scenarios. Each is computed at the full effective capacity, and labeled "alternatives; the same capacity cannot be counted twice".
- If the user allocates capacity across the KPIs (for example 60/40), apply the split. The KPIs may then be shown as additive.
- Do not sum KPI effects across one sub-category's alternatives in the summary. Show the first-selected KPI there.

**Rule 25. Every label explains itself.**
- Chart titles name the unit and who it covers, for example "Extra customer engagements a month, all 7 people".
- Row labels name the scenario input, for example "1 hr a week freed".
- Never show a ratio such as "1.9x" without both sides. Show the two figures, for example "176 hrs of CRM work by Cowork" and "46 hrs of admin reported".

**Rule 27. Plain language over model terms.**
- Say "extra capacity", "share of freed time put to use", "about a day a week on this work" and "person-days". Do not say "effective capacity", "recapture case" or "20% share-of-time case" on slides; those terms are allowed in the notes.
- Every slide that turns Cowork's work into a KPI change shows one worked example as a short chain: what Cowork did → the team's own time → extra capacity → share put to use → the KPI change.
- Every percentage change comes with a before-and-after example in the KPI's unit, for example "a 10-day request takes about 9.1 days". Label starting points the user did not give as illustrative.
- One number per table cell, the middle case. Ranges go in the notes.

**Rule 26. Speaker notes on every slide show the inputs and the math.**
- List each input used on the slide with its value and its source: "your answer", "usage export" or "convention".
- Show each figure as a worked calculation, written to Rule 28.
- Note how ranges were turned into single values.
- The notes never contain an ask or a recommendation.


**Rule 28. A reader can follow every number in the notes without a calculator or a model.**
Someone who did not build the case reads the notes and can say where each number came from.
- **One step per line.** Each line is a plain sentence followed by its arithmetic. Each line uses only the inputs and the results of earlier lines.
- **Name every intermediate number in words, with its unit.** Write "189 extra hours" or "37% more analysis time", never a bare 36.9%.
- **Apply the share put to use to hours first, then compare.** Write "270 hours x 70% = 189 hours count; 189 on top of 512 is 37% more". Do not write "53% x 70% = 36.9%".
- **No bare multipliers.** Never write `x 1.369`, `/ 1.219` or `(1 + 26.4%)`. Write the same step as a sentence:
  - Better: "37% more time analyzes 37% more items: 15 x 37% = 5.5 more."
  - Faster: "122 items clear in the time 100 used to, so each takes 100 / 122 = 82% as long."
- **Anchor rates to a concrete count.** For example: "out of every 100 feedback items, about 15 get analyzed today".
- **Show every scenario in full.** Each bar or case gets its own steps, or a line that says which single step changes and shows that step in full. No number appears in the notes without the line that produced it.
- **End on the result in the slide's words.** For example: "Result: 20.5 of every 100 items, or 20.5%."
- **Round for reading.** Use whole percentages and one decimal for counts in the steps. The result matches the slide.
- `lint.py` blocks bare multipliers and `(1 + x)` forms in notes.

Before and after (Voice of the Customer notes):

| Before | After |
|---|---|
| Extra capacity = 270.2 / 512 = 53%. At 70% used: 53% x 70% = 36.9%. Coverage = 15% x 1.369 = 20.5%. 50% used: 15% x (1 + 26.4%) = 19.0%. | Start with 100 feedback items; today about 15 get analyzed. Their own time: 8 x 160 x 40% = 512 hours. Cowork did 270 hours; 70% counts: 189 hours. 189 on top of 512 is 37% more analysis time. 37% more time analyzes 37% more items: 15 x 37% = 5.5 more. Result: 20.5 of every 100. At 50% put to use: 135 hours count, 26% more time, 4.0 more items, 19.0%. |


**Rule 29. Each sub-category is read through one lens, and the slide says which.**
The same extra capacity can make a team faster or let it do more, but not both at once. A slide that mixes the two makes the numbers impossible to follow.
- **Pick one lens per sub-category: faster, more or better.** Name it in the eyebrow (for example "OTHER SUB-CATEGORIES · FASTER") and define it in one plain sentence under the title.
  - Faster: the same amount of work, finished in less time.
  - More: more work finished in the same time.
  - Better: a higher share or quality of the same work.
- **Count the capacity once.** A sub-category shown as faster is never also shown as more.
- **Faster is shown as less time, never as a share of the old time.** On a slide write "30% less time" and "5.5 → 3.8 days". Never write "70% as long", which readers can take as 70% longer. The notes may show the step "100 / 143 = 70% of the time it took before, 30% less".
- **Faster is shown in time units, before and after**, for example "a 4-week approval takes about 3.3 weeks". Never print a "% faster" or "% sooner" figure next to a "% more capacity" figure; the two differ and readers take them for the same number.
  - The chain includes the step that links them: "122 done in the time 100 took, so each takes 82% as long".
- **More is shown as a count per 100**, for example "for every 100 done today, about 119". State the demand limit: it holds only while enough work is waiting.
- **Other sub-categories show capacity only (Rule 42).** One page covers every sub-category the user did not prioritise, whatever its lens.

**Rule 30. Every KPI page carries a "How we got here" chain, not a list of facts.**
- The chain is 3 to 5 numbered steps that read top to bottom. Each step is one short line with one new number and its unit.
- The steps follow the same order every time: what Cowork did → the share that counts → compared with the team's own time → the KPI result. The last step is the KPI result, highlighted.
- The chain replaces the "What Cowork did" fact card. Facts that do not feed the chain (cost, user counts) go to the cost pages or the notes.
- The speaker notes repeat the chain in full, under Rule 28.


**Rule 31. No images in the deck.** No generated or searched pictures, the cover included. Grounds are flat colour; every visual is built from shapes and text.


**Rule 33. An assumption the user did not give is labelled where it appears.** When the tool fills an input the session did not ask for (for example team time on non-priority sub-categories), the column header or label says "assumed", the subtitle says the user was not asked, and the notes say why. A subtitle alone is not enough.

**Rule 32. Every number on a slide is computed from this case.** No figure is typed into the generator by hand, and no example is carried over from another case. Worked examples on the method slide use this case's own sub-categories. Before the build, a number check compares every figure on the slides with the values computed from this case's export and inputs; any figure it cannot trace stops the build.


**Rule 34. Questions come from the library, adapted to the team; none are improvised.** The lens fixes which numbers are asked. The library gives the starting wording, ranges and defaults. The question guide says how to adapt them to the team's nouns, size and industry. A question that does not make sense for the team (the library's "skip if" condition) is replaced by the next KPI, never forced. Questions for user-typed KPIs follow the lens templates and are labelled as written for the session.


**Rule 35. Every deck opens with a clean intro slide.** Right after the cover, one slide introduces the idea to a reader who has not seen it. It has two parts and nothing else: no tables, no band, no second message.

First, a two-sentence paragraph: each row follows one sub-category (the hours Cowork did, the time the team gets back and puts into the same work, the KPI that time can move, the objective it serves); the KPI moves are estimates until measured.

Second, one chain per priority sub-category, stacked so each sub-category reads across to its own KPI and what it can lead to (Rules 45, 46). Column labels give the link and how sure it is:
1. Sub-category: the hours Cowork did on it (measured, usage export).
2. Time back: hours put to use, up to the team's own time on the work (derived from the inputs).
3. KPI move: the change from today (modeled until owners measure it).
4. Can lead to: the outcome the KPI can lead to over time, from the KPI library (not estimated; Rule 46).
Other sub-categories get one line under the rows. On the Skip KPIs path the chain ends at capacity.


**Rule 36. The deck ends with the answer to "these are only modeled gains".** Two appendix slides follow the main appendix. The first gives two options, both read from the KPI owner's own systems: measure the actuals where the KPI is already tracked, or decide now where the freed time goes so the gain is realized. It closes with a one-sentence suggested answer. Hours given back are never offered as proof of ROI. The second is the realization plan: for each KPI, the system of record, today's baseline (labelled as the user's estimate until read from the system), the target (the recapture-rate scenario), where the freed time goes and when the owner is named. Every figure comes from the case. Rows are 13pt; three long rows drop to 12pt, and if they still leave no room the weekly line under the table moves to the notes.


**Rule 37. KPIs are leading activity metrics the owner can watch move in real time.** The KPI is the activity the freed capacity goes into, counted where the team already logs it: customer meetings held, accounts contacted, outreach sent, proposals sent, pipeline created, opportunities advanced, cases worked, reviews completed, site visits made. Coverage of a list the team already keeps (the share of top accounts met this month, the share of open opportunities with a dated next step) and flow times read live from a tracker (days to first response) also qualify. These move within days of the time being put to use, so the owner can confirm them in the system without waiting a quarter.
- Lagging outcomes are never the KPI: revenue, bookings, win rate, conversion, retention, churn, satisfaction, CSAT, NPS, scores, accuracy, error, defect or failure rates found after the fact, rework, audit findings, incidents, complaints, period-end compliance or on-time percentages, SLA attainment, spend, cost, savings, margin and penalties.
- A lagging outcome may be named once in the notes as where the activity shows up later ("more meetings with top accounts lead to pipeline and wins"), in words and with no number.
- Counts are per week or per month, never per quarter or year. Coverage is the share of a known list, with the whole list as its upper limit.
- The library (`cowork_kpi_question_library.csv`) holds only KPIs that pass this rule. Rank 1 in each sub-category is an activity count. A KPI the user types that is lagging is acknowledged, named in the notes as the outcome, and paired with the activity that leads it; the activity is what the slide models.

**Rule 38. Questions ask what is true today. They never ask what a number should be.** Every question asks for something the person can see or recall now: how many a week or month, how long one takes, what share of the list got it this month, how many are waiting. No question asks for a target, goal, standard, ideal, plan or expectation, or uses the words "should", "aim", "target", "goal" or "standard".
- The upper limit is set by the facts already given: the work waiting for a count, the whole list (100%) for coverage, and the steps Cowork does not touch for a flow time.
- Where the user already reports against a published standard, they may volunteer it, and it is used and labelled as theirs. The tool never asks for it.

**Rule 39. Questions are adapted to the team before they are asked.** The library is a guide. Each question uses the team's own nouns, ranges sized for one person for output counts (Rule 47) and for the shared queue for work waiting, and a week for fast work. A question that would not make sense to this team (the library's "skip if") is replaced by the next KPI. Questions for a user-typed KPI are written on the fly from the lens templates in the question guide and follow Rules 37 and 38.

**Rule 40. KPI results are round, believable numbers.** Results read like something a person would say in a meeting.
- Counts: whole numbers below 20; to the nearest 5 from 20 to 100; to the nearest 10 from 100 to 1,000; to the nearest 50 above that. "About 60 strategy sessions a month", never "60.2".
- Coverage shares: whole percentages. Times: the nearest half unit below 10, whole units above.
- Inputs given as a range are modeled at a round point inside it (25 to 50 is modeled as 35 or 40, never 37.5), and the inputs slide shows both.
- The rounding is applied once, at the result, so every slide and note shows the same figure. Capacity percentages and cost figures keep their own precision rules.

**Rule 41. Check whether the waiting work runs out.** When a count's upper limit is the work waiting, compare it with the extra activity a month. If the waiting work would clear in under about a month, the deck keeps the monthly headline and the notes say the waiting work clears in under a month. This is not asked (Rule 48).

**Rule 42. A KPI move is modeled only where the user gave today's starting point.** Sub-categories the session did not ask about (the non-priority sub-categories) show capacity only:
- Cowork's hours from the export, the hours put to use, and the extra capacity at three stated levels of team time (two days, one day and half a day a week), so the reader sees how much the result depends on that assumption.
- The library's first KPI for each, named as where the capacity would show up. No before-and-after figure, no index on a base of 100, no count of extra items.
- The title states the hours of capacity added at the share put to use. It never states a KPI result for these sub-categories.
- The "Other" bucket and the lens label are left off the slide; the notes name the bucket.

**Rule 43. Describe the data as given; never judge whether it is real.** The tool works from the export and the answers it is handed. It never calls the data synthetic, sample, test, fake or illustrative because of a file name or anything else, on a slide, in the notes or in chat. Source lines name the file type ("usage export") and the session answers. Only an assumption the tool itself chose is labelled illustrative or assumed.

**Rule 44. No total group size; every headcount says which people it counts.** The export holds no group or team size, so the deck never states one: not on the cover, in a title, in the notes or in the file name. Three counts may appear, each labelled:
- **Cowork users:** the export's period total of distinct users. When the export has no period total, the count reads "at least N" (the largest single sub-category, since rows overlap) and the notes say so. Cost per user and break-even are always "per Cowork user".
- **People on a sub-category:** the distinct users in that sub-category's row, written as "the N people who used Cowork for {sub-category}".
- No other headcount is used.

---

**Rule 45. Show each KPI as a change from today, and keep each sub-category on its own line.** Readers grasp a change faster than two levels.
- Summary title, tiles and intro chain state each KPI as a signed change with its unit and window: "+70 candidate screens a month", "−1.5 days per finalist", "+7 pts". The tile label carries before → after.
- The summary explains at most two KPIs in plain words (what Cowork did, the capacity, the change, before → after). The third point is the cost line. No takeaway band: the tiles and the two explanations carry it.
- The intro slide stacks one chain per priority sub-category (sub-category hours → time back → KPI move → can lead to), with column labels saying how sure each link is. Other sub-categories get one line under the rows. The intro paragraph is two sentences.
- The inputs slide title says these are the user's inputs and what they set. Each "Used for" cell names the slide and what the input does there ("Slide 7: the starting level").
- With three sub-categories (or rows that would not fit one per line), the inputs are grouped: each sub-category's KPI row (its name, "KPI: …" with the lever, and "Slide N: the KPI this work moves") heads its inputs, which drop the sub-category in front and say only their job; the answer and its modeled value share one column ("About a day a week → 512 hrs a month (16 people)"). Nothing runs off the slide and nothing is set under 12pt. When space runs out, in this order: a one-line title lifts the table; inputs the KPI slides do not use (a hands-on time; for a count, the waiting work or the volume the headline does not use) go to the notes; input names get shorter (full names in the notes); last, answered inputs go to the notes from the bottom up, never a KPI or share-of-time row. Whatever leaves the table is named in the notes, and the source line says how many ("Two more inputs are in the speaker notes for space").
- The case covers at most three sub-categories. If more arrive, the deck builder keeps the three with the highest Cowork cost, in the order chosen, says so in the build output and the notes, and the rest show capacity only with the other sub-categories.
- On each KPI chart the "Without Cowork" bar is grey, the scenarios are blue and the chosen share is the accent.

**Rule 46. Say only what the user said; hedge what follows from the KPI.** The session does not ask for objectives, so the deck never presents one as the group's.
- The intro's last column is headed "Can lead to", with "Over time" under it. Each row shows the outcome from the library row's `leads_to` (for example, "Quality of hire and offer acceptance"). Outcomes are never estimated, and never written as "will", "drives" or "delivers".
- Nothing is labelled "stated by the group", "stated by you" or "yours" unless the user said it in the session.
- Column notes and eyebrows use plain words, not "X · Y" labels ("From the usage export", "PRIORITY 1: INTERVIEWING").

**Rule 47. Ask output counts per person; the tool does the multiplying.** "The team" means different things to different people, and the deck applies the answer to every Cowork user in that sub-category.
- Volume questions ("how many X a week or month") ask for the average per person ("On average, how many tickets does one person resolve in a typical week?"), with ranges for one person. The tool multiplies by the sub-category's user count from the usage export and shows the working on the inputs slide ("4 x 22 people = 390 a month") and in the notes.
- Work waiting is asked for the shared queue, never per person (adding people's answers would double count). Rates and times per item are neither.
- **Shared work is the exception.** When one item takes real work from several people in the group (executive briefings, board packs, launches, campaigns, bids, audits run by a team), asking one person's count and multiplying by people counts each item several times, and one person's hours undercount it. For those KPIs the library marks both questions `team`: "About how many hours go into one {item}, counting everyone who works on it?" and "In a typical month, about how many {items} does the team {verb} in total?". The answer is used as the group's total and never multiplied; the inputs slide reads "team hours per {item}" and the notes say why. Test: if the team made one more, would most of the hours come from one person? If yes, ask per person.
- Outside shared work, a volume answer is never asked or shown as a team total.

**Rule 48. Keep decisions few, short and expected.** Every choice the user did not see coming costs attention.
- The session has three numbered steps (choose what the case is built on, a few quick questions, the deck). Expectations come first (tester feedback): the first card opens with an intro, the heading "Your Cowork business case: 3 steps, about 8 minutes", one line on what the user gets, and a fill line split into the three steps with the current one filled; the table follows under its own heading. When the export is not attached, the request for it gives the same intro in words, in its own turn. Cowork's question card does not show its header, and the fill line cannot be redrawn after the first card (one card per turn), so every question's text starts with squares, one per block the user goes through (choosing sub-categories and KPIs, then one per sub-category, then settings), filled up to the current block: "■□□□ Build the case on A and B…?", "■■□□ Production Planning: …", "■■■■ Last one: …". The squares are the only counter in the questions; no "Step N of 3" beside them. The count follows the choices: two sub-categories make four squares, three make five, Skip KPIs makes two. The reply with the deck carries no squares. Step 2 asks one card per sub-category, so the squares move at each new card and the card's page counter shows progress within it.
- Defaults come first: the top 2 sub-categories by cost and their rank-1 KPIs, confirmed in one tap; standard settings in one tap, asked last. Each kind of change is one tap away (Rule 52).
- Every question is a card and every answer is a tap. The user never has to type; a typed reply is still read, and a KPI named in a card's own text field is the user's own KPI (Part 8, section 3). Questions stay under about 15 words after the step label (the library check blocks over 20); options under 4 words.
- On slides, freed time is described in the team's own words ("43 hrs back into interviewing"). The model term appears in the notes only; "put to use", "put through" and "recapture" are blocked on slides.

**Rule 49. The plan slide is a first-30-days checklist.** Four steps the business leader or KPI owner can act on (name owners, pull baselines from the named system, point the freed time at the named queue, re-run at Day 30), then Day 60 and Day 90 in one line. Steps, not asks: no funding or approval language.

**Rule 50. Never report a deck that was not verified.** After the build, the deck is read back and checked against the build manifest (slide count and every slide title). A failed create or edit is retried once, resending only what is missing. If it still fails, the reply says so plainly and shows the plain-text summary (`summary.md`) as the fallback, with an offer to retry. "Ready" is said only after the check passes.

**Rule 51. Show the choices before asking to confirm them.** The user may never have opened the export, so a pick they cannot see is a guess. The first turn draws the sub-category table as a card (every sub-category by cost, its letter, its Cowork cost and the KPI it would track, the suggested two highlighted), and the title says why they are suggested: where the team used Cowork most. The first question goes under it in the same turn; the table card stays on screen above the question card (tested 14 Dec 2026). Never list sub-categories inside a question card's text: it runs together into one line. If the table card cannot be drawn, the plain-text table is sent on its own and the reply is one word or a few letters.

**Rule 52. A change of sub-category and a change of KPI are two decisions, made in that order.** Changing a sub-category is a priority choice (which work the case is about). Changing a KPI is a measurement choice (which number the team can read by Day 90). So "Change a KPI" and "Pick other sub-categories" are separate options. "Change a KPI" keeps the suggested sub-categories and opens the KPI card at once. "Pick other sub-categories" opens a tap list of every sub-category (multi-select, one page of up to 15 in table order, each with its cost and KPI) and then always opens the KPI card for those rows, suggested KPI first, so a user who changes both does it in order and a user who changes only the sub-category keeps each KPI in one tap. The table shows one KPI per sub-category; the card says each has three to choose from, so nobody drops a sub-category only because of its first KPI. The KPI is fixed before the quick questions, because those questions are written in the KPI's unit. A KPI the user names in the card's own text field ("Describe another option") is kept as their own and follows Part 8, section 3; no option is added for it.

**Rule 53. Large exports are rolled up one level at a time: Category first, then Domain.** Grouping adds a card, so it is used only when it saves more than it costs. Up to 15 sub-categories, there is no grouping: one table, and a tap list on one page of one card (it scrolls; with no back button, a second page would hide the first). Past 15, the sub-categories are rolled up to their categories when that solves it: at least 2 and no more than 15 categories, and no more than half as many categories as sub-categories. Only when categories do not solve it are they rolled up to domains, on the same halving test (domains are the top level, so they are not capped at 15). If neither solves it, the table shows the top 15 by cost; the rest go into the deck as extra capacity and can be picked by typing a name. The first card still suggests the two sub-categories with the highest Cowork cost, with their KPIs, so the default stays one tap. Below them it lists the categories (or domains) by Cowork cost, each with its number of sub-categories, its cost and its largest sub-category: up to 12 open; past 12, the top 10 open and the rest folded. "Pick other sub-categories" asks for up to 3 of them, then lists the sub-categories in them. After domains, it asks for categories first when the domains picked still hold more than 15 sub-categories and their categories solve it. Groups are named exactly as the export names them, Category and Domain. They are never called functions, teams or departments: the export says what kind of work was done, not who did it or where they sit. The deck is unchanged: the other-sub-categories slide shows the seven largest and lists the rest in the notes. It does not add up capacity by category or domain, because people who work in several of them would be counted more than once (Rule 44).

**Rule 54. Call each level by A365's name; the case works at sub-category.** A365 sorts Cowork work into four levels, broad to specific: domain, category, sub-category, use case. The export, the KPI library and the case all work at sub-category, so cards, questions, slides, notes and the README call the rows sub-categories, and a sentence about one names it ("Interviewing & Selection", not "this sub-category"). "Use case" is A365's level below and appears only where the levels are explained: once on the first card ("Sub-categories are A365's level above use cases"), on the method slide ("domain > category > sub-category > use case") and in the README. KPI library text that names the work itself, such as "AI use cases assessed", stays as written. The group is what was exported from A365 ("your group's export"); the people on a sub-category are "the N people who used Cowork for {sub-category}" (Rule 44). Roll-ups are categories and domains (Rule 53).

## Part 6. Checks before the deck ships

| Check | Fails when |
|---|---|
| Ask check | any slide or note contains an ask, recommendation, approval, funding or decision request |
| Order check | assisted hours, break-even or cost appear before the KPI slides, apart from one cost tile in the summary |
| Unit check | a KPI slide's headline or chart is in hours instead of the KPI's unit |
| Lever check | a priority slide lacks its lever (more, faster or better) and model |
| Bound check | a KPI result lacks an upper bound and the role that sets it |
| Input check | scenarios do not state the share-of-time input or the baseline used |
| Baseline check | a baseline is not marked "without Cowork", and its status is not noted |
| Term check | "time saved" or "time in Cowork" appears |
| Cap check | an assisted-hours figure is reduced to match a self-reported baseline |
| Upside check | an ROI multiple or replacement cost appears in a title, tile or band |
| Unit-price check | a value per insight, report or case appears that the customer did not supply |
| Label check | a figure has no label in its source line |
| Role check | a role appears anywhere in the deck or notes |
| Recapture check | a scenario or break-even does not apply the recapture rate |
| Ratio check | a ratio or multiple appears without both of its sides |
| Notes check | a slide's notes lack its inputs and worked math |
| Recapture floor check | a recapture rate below 50% is used |
| Plain-language check | a slide uses model terms, shows a percentage change without a before-and-after example, or lacks a worked example where it converts capacity to a KPI |
| Number trace | Every figure on a slide traces to this case's export, inputs or computed results (Rule 32) |
| Questions from the library | Every question on the inputs slide maps to a library slot or is labelled as written for the session (Rule 34) |
| Writing lint | `lint.py` reports any blocking hit on slide text or speaker notes |
| One lens per sub-category | Each sub-category is labelled faster, more or better; faster is shown in time units; no "% faster" beside "% more capacity" (Rule 29) |
| How we got here | Every KPI page has a numbered chain ending in the KPI result (Rule 30) |
| Notes are followable | Each number in the notes comes from a line a reader can follow (Rule 28); no bare multipliers |
| Leading KPI check | a modeled KPI is a lagging outcome, or a count is per quarter or year (Rule 37) |
| Today-only questions | a question asks for a target, goal, standard or what a number should be (Rule 38) |
| Round results | a KPI result shows false precision, such as 60.2 sessions or 53.9% (Rule 40) |
| Unasked sub-categories | a non-priority sub-category shows a KPI move, a before-and-after figure or an index on 100 (Rule 42) |
| Headcount check | a total group size appears anywhere, or a per-user figure does not say "per Cowork user" (Rule 44) |
| Outcome check | the intro's last column is not "Can lead to" from the KPI library, a slide says "stated by" or "yours" for something the user did not say, or a slide carries an "X · Y" label (Rule 46) |
| Volume check | a one-person volume question asks for a team total, a shared KPI's count is multiplied by people, or a per-person answer is not multiplied by the export's user count with the working shown (Rule 47) |
| Delivery check | a reply says the deck is ready before the read-back check passes (Rule 50) |
| Decision check | a question is asked outside a card, a card has no step or row label, or a slide says "put to use" (Rule 48) |
| Progress check | the first card does not open with the intro heading (3 steps, about 8 minutes), the line on what the user gets and the fill line, a question does not start with squares counting choosing, one block per sub-category and settings, a question also says "Step N of 3", or the reply with the deck carries squares (Rule 48) |
| Grouping check | an export with more than 15 sub-categories lists every sub-category on the first card, rolls up to domains when categories would solve it, or a category or domain is called a function, team or department (Rule 53) |
| Choice check | the sub-categories are listed inside a question card's text, a choice asks the user to type, a card adds its own "other" option (the card's text field already takes one), a KPI-only change asks for sub-categories, or a sub-category change skips the KPI card (Rules 51 and 52) |
| Change check | a summary tile, summary title or intro KPI move shows a level instead of a signed change from today (Rule 45) |
| Data-origin check | a slide, note or chat message calls the data synthetic, sample, test or fake (Rule 43) |
| Waiting-work check | a count capped by waiting work clears in under a month and the user was not shown the headline options (Rule 41) |
| Alternatives check | KPI effects from one sub-category are summed without a capacity split |
| Level-name check | a card, question, slide or note calls the rows use cases, outside the explanation of A365's levels and library text that names the work (Rule 54) |
| Inputs fit check | the inputs table runs off the slide or is set under 12pt, three sub-categories are not grouped one KPI row each, an input left off the table is not named in the notes and counted on the slide, or the case covers more than three sub-categories (Rule 45) |

## Part 7. Writing rules (chat and deck)

These rules govern every title, body line, table cell, callout and speaker note the tool writes. `cowork_case_constitution.md` governs the reasoning. These rules govern the wording.

`lint.py` enforces them in code:
- The deck generator runs it on every slide's text and speaker notes before it builds anything.
- Any blocking hit stops the build until the line is rewritten.
- Warnings are listed for review.

### Who reads this

A finance lead or budget owner looks at what Cowork changes and what it costs. They read the slide titles, check two or three numbers, and ask where each number came from. Write every sentence so it holds up when that person asks "says who?"

Write like an analyst who has to defend the deck in the room. Do not write like a keynote speaker.

### The rules

**1. Each slide title states a finding, with a number and its unit.**
- The cover, inputs, method and appendix slides are exempt.
- A title that could sit on any customer's deck is a topic, not a finding.
- Weak: "Break-even"
- Better: "At 70% put to use, break-even is 3.9 hours per user a month; the model shows 102"

**2. No contrast frames.** State the claim directly. Do not set up a straw man to knock down.
- Banned shapes: "It's not X, it's Y" · "X, not Y" · "Not just X but Y" · "More than X" · "Less X, more Y" · "X is the floor, Y is the case" · "This isn't about X."
- This applies to speaker notes too. "Modeled, not observed" becomes "derived from modeled hours".

**3. No maxims.** If a sentence would work on a poster, cut it or replace it with the specific fact behind it.
- Cut: "Finance funds outcomes."

**4. No setup-and-reveal.**
- Banned: "The result?" · "Here's the thing:" · "The bottom line:" · "The takeaway:" · "The catch:" · "Why it matters:"
- No rhetorical questions in titles.

**5. No rhythm for its own sake.**
- Do not pad a list to three items.
- Do not use one-line fragments for emphasis, for example "Hours matter. Outcomes matter more."
- Use no more than one em dash per slide, and never before a punchline.

**6. Label every number by where it came from.** There are six labels:
- *Billed*: from the usage export.
- *Assisted (modeled)*: the hours of work Cowork did, as the product estimates them.
- *Customer estimate*: given by the user in this session.
- *Derived*: arithmetic on the figures above.
- *Scenario*: a modeled KPI change at a stated input.
- *Illustrative*: an assumption the tool chose.

Never call assisted hours "time saved" or "hours returned".

**7. Hedge once, in one place.**
- Put the caveat in the source line or the notes.
- Do not scatter "may", "could potentially" or "up to" through the body.

**8. Use the customer's nouns.** Use their KPI names, systems and dates. Use the sub-category names exactly as the export gives them.

**9. Give every verb a subject that did something.**
- Write "Cowork did 176 hours of CRM work".
- Do not write "176 hours were unlocked".

**10. Round to what the data supports.**
- One decimal for modeled hours and scenario results.
- Whole dollars for billed cost.
- No more than three significant figures on a modeled value.

**11. No asks or recommendations.** The deck never asks for money, approval or a decision. It shows what Cowork changes, what it costs and how it will be measured. See the constitution, Rule 1.

**12. Speaker notes are the worked math, and a reader can follow it.** The full rule is Rule 28 in the constitution.
- List each input used on the slide, with its value and its source.
- Write one step per line: a plain sentence and its arithmetic, for example "Cowork did 270 hours; 70% counts: 189 hours".
- Name every intermediate number with its unit. Never write a bare multiplier such as `x 1.369` or `(1 + 26.4%)`.
- Anchor rates to a count ("out of every 100 items"). Show every scenario's steps.
- Say how ranges were turned into single values.

**13. State the direction of every KPI change, in the KPI's own unit.**
- Faster is written as time before and after ("4 weeks → 3.3 weeks"). Never write "% faster" or "% sooner" on a slide.
- More is written per 100 ("for every 100 today, about 119").
- Mark each KPI "lower is better" or "higher is better".
- Write the change as movement: "3 days faster", "+10.6 a month".

**14. Plain words on slides; model terms only in notes.**

| On a slide, say | Not |
|---|---|
| extra capacity | effective capacity |
| share of freed time put to use | recapture rate (allowed in notes and inputs) |
| about a day a week on this work | 20% share-of-time case |
| person-days | hours above 40, for a team's work |
| a 10-day request takes about 9.1 days | 8.8% faster, alone |
| limit | ceiling, floor |

**15. Name no roles.** Describe people by the sub-category they used Cowork for, for example "the 7 people who used Cowork for CRM work". A role word appears only if the user typed it.

### Banned words and phrases

unlock · unleash · leverage (as a verb) · empower · transform / transformative · journey · seamless · robust · game-changer · supercharge · harness · elevate · delve · landscape · paradigm · synergy · holistic · cutting-edge · best-in-class · world-class · next-level · drive value · it's worth noting · importantly · crucially · ultimately · simply put · at the end of the day · north star · move the needle · low-hanging fruit · time saved · hours returned · will save · guaranteed

### Lint checks (`lint.py`)

| Check | Pattern (case-insensitive) | Level |
|---|---|---|
| Contrast frame | `not (just\|only\|merely)`, `, not ...`, `isn't ... but`, `more than a` | Blocking |
| Setup and reveal | a line starting "The result:", "Bottom line:", "Here's the thing:" | Blocking |
| Floor/ceiling metaphor | floor, ceiling, table stakes, tip of the iceberg | Blocking |
| Banned word | the list above | Blocking |
| Unsupported savings claim | time saved, hours returned, will save, guaranteed | Blocking |
| Ask or recommendation | approve, we recommend, recommendation, we ask, decision needed, release the, fund the | Blocking |
| Model jargon on a slide | effective capacity, recapture case, share-of-time case (allowed in notes) | Blocking |
| Role named | sellers, account executives, product managers, PMs, sales reps | Blocking |
| Unexplained multiplier (notes) | `x 1.37`, `/ 1.22`, `(1 + ...)`, a line starting "Math:" | Blocking |
| Time as a share of before | `70% as long` on a slide (write "30% less time" and before → after) | Blocking |
| Percent faster on a slide | `18% sooner`, `9% faster` (write before and after times instead) | Blocking |
| Old level name | "use case" outside "sub-category > use case" and outside library or answer text for this export's rows (Rule 54) | Blocking |
| Short fragment | a sentence of 6 words or fewer, no digit, ends with a period (source labels exempt) | Warning |
| Title without a number | a slide title with no digit (exempt slides listed in Rule 1) | Warning |
| Em dashes | more than one per text block | Warning |

### Before and after, from earlier drafts

| Where | Earlier wording | Rewrite |
|---|---|---|
| Framework title | Hours are the floor, not the case | Each sub-category moves one KPI by doing more, doing it faster or doing it better |
| Framework subtitle | Finance funds outcomes. Assisted hours only prove the minimum. | Cowork's work is the assisted hours in the usage export: hours of work a person would otherwise have done, as modeled by the product. |
| Break-even title | Every sub-category clears a low hurdle | At 70% put to use, break-even is 3.9 hours per user a month; the model shows 102 |
| Stress test | How to read a bar: each bar divides 99 by the assisted hours left after the overstatement | Even if Cowork's modeled hours are 20 times too high, they still cover the cost |
| Other sub-categories | Effective capacity 1.7–6.9%; 3.3% faster | New dashboards about 9% sooner: a 10-day request takes about 9.1 days |
| CRM band | Admin time sets the ceiling | Admin time sets the limit |
| Break-even source | modeled, not observed | derived (hours × $75 × 70%) from modeled hours |
| Funding slide | Approve $5.6K for 90 days | (removed: the deck makes no ask) |

## Part 8. Question guide: picking and adapting each question

This guide tells the tool which questions to ask for a chosen KPI and how to word them for the person in front of it. It works with the KPI and question library (`cowork_kpi_question_library.csv`). The library is a starting point. Every question is adapted to the customer before it is asked.

### 1. What decides the questions

Each KPI is read through one lens. The lens fixes the math, and the math fixes which numbers are needed. The library supplies the wording, the answer ranges and a default for each number.

| Lens | Math | Numbers needed (slots, in asking order) |
|---|---|---|
| More (activity count) | Extra activities = hours put to use ÷ hours per activity, up to the work waiting | team time · effort per activity · how many the team does today · how many are waiting (when a known list exists) |
| Better (coverage of a known list) | Coverage rises by the same share as capacity, up to the whole list | team time · share of the list covered today |
| Faster (flow time from a tracker) | Each item takes 100 ÷ (100 + % more capacity) of the old time | team time · time per item today · share that is hands-on work (optional) |

Every KPI is a leading activity metric the owner can see move in their system within days (constitution Rule 37). Lagging outcomes such as revenue, win rate, retention, satisfaction, error rates and spend are never modeled; one may be named in the notes as where the activity shows up later.

**Ask only what is true today** (Rule 38). Never ask for a target, goal, standard or what a number should be. The upper limit comes from facts already given: the work waiting, the whole list, or the steps Cowork does not touch. If the user volunteers a standard they already report against, use it and label it as theirs.

**Round answers and results** (Rule 40). A range answer is modeled at a round point inside it (25 to 50 becomes 35 or 40). Bands are written so their midpoints are round.

The **team time** question is shared by every lens: "About how much of their week do the {n} people who used Cowork for {work} spend on it?" Answers: under half a day (5%), about half a day (10%), about a day (20%), about two days (40%), most of the week (60%), don't know. It sets the limit on freed time. Skip it when the user has already given hours directly, for example admin hours a week.

### 2. Adapt every question before asking it

Read the library row, then adjust it with what the session already knows. Ask the adapted version, never the raw template.

1. **Use the team's own nouns.** Replace the library's {item} and {work} with the words the user used or the sub-category name, for example "periodic KYC review" for a bank and "client file review" for a wealth manager.
2. **Fit the counting unit to the team size.** People know queue numbers for the team and output numbers for themselves.
   - Ask "per person" for how much of something gets done ("On average, how many proposals does one person submit in a typical month?"). Ask for the average, never "you personally": the person answering may not do the work themselves. Every volume question in the library is worded this way, with ranges for one person. The tool multiplies the answer by the export's user count for that sub-category (Rule 47). Where several people put real hours into each item (a briefing, a launch, a bid), the library marks the KPI shared: ask the team's total and everyone's hours for one item, and never multiply (Rule 47).
   - Ask about the shared queue, not "the team", for work waiting ("How many are waiting in the queue your group works today?"). Never ask a team total for output: people picture different teams. Scale the library's ranges, which are written for a team of 10, by users ÷ 10, then round to friendly numbers (10, 25, 50, 100, 250, 500, 1,000).
   - If the team is larger than 30, offer per-week figures for fast-moving queues (alerts, tickets, claims), and say so in the question.
3. **Fit the ranges to the industry and scale.** Write bands whose midpoints are round numbers. Use the row's `adapt` note. A global bank's onboarding time is longer than a credit union's; a 70-person contact centre handles more tickets than a 12-person marketing team. Move the bands, never the shape: five ranges, lowest to highest, no gaps, plus "Don't know".
4. **Check that the question makes sense to this team.** Use the row's `skip_if` note. If the team does not own the step (for example approvals sit with another group), swap to the next KPI in the library or ask the user which KPI they report.
5. **Skip what the export already answers.** User counts, sessions and assisted hours come from the usage export. Never ask for them.
6. **Keep it short.** At most 3 questions per sub-category, and up to about 10 in the whole session after the two global inputs (labor rate and share put to use). Answers get faster, shorter and more uniform later in a session, so the most important questions go first. If the limit is reached, use library defaults for the rest and label them "assumed" on the slide (Rule 33).
7. **Let people type a number first.** Every question accepts a typed answer ("your best guess is fine"); the five ranges are the fallback for people who cannot name a number. Ranges nudge answers toward their middle, so the ranges must span what is realistic for this team, and the default is never marked as typical.
8. **Ask routine work as a typical week.** For frequent work (tickets, alerts, reviews) ask "in a typical week" and let the tool convert to months. For rare work (audits, filings) ask over a year and prompt for the last few instances.
9. **Say why you ask.** Each question screen carries one line on what the answer drives, for example "Used to turn freed hours into extra reviews."
10. **No roles, no jargon.** Say "the team" or "the {n} people who used Cowork for {work}". Say "share of freed time put to use", not "recapture rate", except in the global input.

### 3. User-submitted KPIs

When the user types a KPI that is not in the library:

1. Pick the lens from the KPI's wording: a count of activities is More; a share of a known list is Better; a duration read from a tracker is Faster. If the typed KPI is a lagging outcome (revenue, win rate, retention, satisfaction, error rate, spend), keep it in the notes as the outcome and offer the two or three activities that lead it, for example "win rate" leads to "customer meetings held" and "opportunities advanced a stage". If the lens is still unclear, ask one question: "Is the goal more of this activity, more of the list covered, or each item done sooner?"
2. Write the slot questions for that lens using the templates in section 1 and the rules in section 2.
3. Use the closest library row in the same sub-category or category as a reference for units and ranges, and say so in the notes.
4. Label the inputs slide and the notes: "question written for this session; not from the library".
5. At delivery, point the user to the repo's Issues if they want to suggest it for the shared library; the README's Contributing section lists what to include. Nothing is sent from the session.

### 4. Defaults when the answer is "Don't know"

- Use the library default, adapted with the same scaling as the bands.
- Label the value "assumed" where it appears on a slide and say why in the notes.
- Never default the team time for a priority sub-category without telling the user on the inputs slide.

### 5. Order of the session

The orienting messages in `cowork_session_intro.md` frame the session: the table card at step 1 (the opening and the case's figures), a note on what each KPI counts at step 2, a KPI-to-objective line before each KPI's questions in step 3, and the recap before the build.

1. Path and priority sub-categories: the table card and one question (yes, change a KPI, pick other sub-categories, skip KPIs).
2. KPI choice per priority sub-category, only on a change (the library's three KPIs, the suggested one first).
3. For each priority sub-category: the team time question, then the slot questions for each chosen KPI, in library order. Merge identical slots across KPIs of the same sub-category.
4. Settings, last: labor rate and share of freed time back into the same work (standard in one tap).
5. Non-priority sub-categories get no questions. Their team time and starting points are assumed, shown as ranges, and labelled.

### 6. Checks before the questions are shown

- Every question passes the writing lint (no roles, no contrast frames, no jargon).
- Bands are in the slot's unit, ascending, five of them, no gaps.
- The default sits inside one of the bands.
- The adapted question still asks for the same quantity as the library slot.

### 7. Evidence behind the rules

| Rule | Evidence |
|---|---|
| Typed number first, ranges as fallback; ranges span the realistic spread | Answer ranges change what people report: people shown low ranges report less and infer that low is typical (Schwarz et al., 1985). Brackets recover most of the information from people who would otherwise not answer, but the starting bracket anchors the answer (Hurd, NBER t0219). |
| Typical week for routine work; longer window for rare work | "Typical week" questions predicted behavior better than "past week" (Chang & Krosnick, 2003). People estimate frequent events from a rate and recall rare ones episode by episode (Schwarz & Hippler). |
| "Don't know" offered quietly | People choose "no opinion" more when tired or late in a survey; leaving it out did not hurt data quality for attitude questions (Krosnick et al., 2002). |
| About 10 questions, most important first | Later answers are faster, shorter and more uniform (Galesic & Bosnjak, 2009); abandonment rises past 7 to 8 minutes (SurveyMonkey). |
| Share of freed time put to use below 100% | Self-reported generative AI time savings average about 5% of work hours, and workers may use some of it to ease up (St. Louis Fed, 2025). Danish evidence shows small time savings and no change in hours or earnings, with new tasks for 8% of workers (Humlum & Vestergaard, 2025). Microsoft-commissioned Forrester studies reportedly apply a 50% recapture rate. |
| Faster lens uses Little's law on averages | Cycle time = work in progress ÷ throughput holds for long-run averages when arrivals equal departures; it does not predict a single item. |
| Library ranges grounded in standard definitions | APQC Process Classification Framework and Open Standards Benchmarking (quartile ranges); SCOR for supply chain; HDI/MetricNet for service desks; SHRM/ANSI cost per hire; NCQA HEDIS for health plans; FFIEC UBPR peer ratios for US banks. |

Sources: psycnet.apa.org/psycinfo/1986-26242-001 · nber.org/system/files/working_papers/t0219/t0219.pdf · jstor.org/stable/1519853 · academic.oup.com/poq/article-abstract/66/3/371/1836194 · jstor.org/stable/25548084 · surveymonkey.com/curiosity/survey_completion_times · stlouisfed.org/open-vault/2025/oct/generative-ai-productivity-future-work · nber.org/papers/w33777 · tei.forrester.com/go/microsoft/M365Copilot · apqc.org/resources/benchmarking/open-standards-benchmarking · ascm.org · thinkhdi.com/library/supportworld/2021/understanding-cost-per-ticket · ncqa.org/hedis · ffiec.gov/data/ubpr/peer-group-average-report

## Part 9. Deck pages: the fixed page list

Every deck the tool builds has these pages, in this order. One program, `generate_case.py`, builds every deck from any usage export plus the session answers (`answers.json`); it checks the order before it writes anything (`check_required` in `required_pages.py`) and stops the build if a required page is missing or out of place. The intro and the two closing appendix pages are built by shared code in `required_pages.py` from the case data, so they come out the same way for every industry, team size and set of KPIs.

| # | Page | Required | Built by | What it must show |
|---|---|---|---|---|
| 1 | Cover | Yes | `generate_case.py` | Group, period, the KPIs in the team's words, the two global inputs. Flat ground, no image. |
| 2 | Intro | Yes | `intro_slide` | A two-sentence paragraph (below) and one chain per priority sub-category, stacked: sub-category hours → time back → KPI move (a change from today) → can lead to (library outcome, Rule 46). Column labels say how sure each link is; other sub-categories get one line (Rule 45). |
| 3 | Summary | Yes | `generate_case.py` | Title and tiles show each KPI as a change from today; two KPIs explained in plain words, then the cost line. No takeaway band (Rule 45). |
| 4 | Your inputs | Yes | `generate_case.py` | Every answer, how it was modeled and where it is used. Unasked inputs labelled "assumed". Three sub-categories: grouped under one KPI row each, never under 12pt and never off the slide (Rule 45). |
| 5 | How the scenarios are built | Yes | `generate_case.py` | The lens model (more, faster, better) and the share of freed time put to use. |
| 6+ | One page per priority KPI | Yes, one or more | `generate_case.py` | KPI, scenario range, lever, "how we got here" steps, upper bound. |
| | Other sub-categories | Optional, one | `generate_case.py` | Capacity only (Rule 42): Cowork's hours, hours put to use, extra capacity at 2 days, 1 day and half a day a week, and the KPI to watch. No KPI move. |
| | Cost check: break-even | Yes | `generate_case.py` | Break-even hours per user at the recapture rate. |
| | Cost check: stress test | Yes | `generate_case.py` | How far off the model can be before cost is not covered. |
| | Measurement plan | Yes | `generate_case.py` | Day 0, 30, 60, 90. |
| | Appendix | Yes | `generate_case.py` | Figure labels, inputs and assumptions, what is not claimed. |
| | When the gains are called modeled | Yes | `modeled_gains_slide` | Option 1, measure the actuals in the owner's systems; Option 2, realize the gains by deciding where freed time goes; a one-sentence suggested answer. Never offers hours given back as proof of ROI. |
| last | Realization plan | Yes | `realization_slide` | One row per KPI: system of record, baseline today (labelled as the user's estimate until read from the system), target at the recapture rate, where the freed time goes, owner named at Day 0. |

On the Skip KPIs path, the intro chain ends at capacity, the KPI pages are replaced by the sub-category table, and the realization plan lists the suggested KPIs.

### The intro paragraph

Written by `intro_paragraph`, two sentences: each row follows one sub-category (the hours Cowork did, the time the team gets back and puts into the same work, the KPI that time can move, and what that can lead to over time), and the KPI moves are estimates until measured. With one priority sub-category it reads "The row below follows the sub-category".

The session's opening message gives the chain in one line (`cowork_session_intro.md`); this slide explains it.

### Case data the shared pages need

Each priority sub-category supplies: `use` (what the team used Cowork for), `short` (chain label), `kpi` (in the team's words), `move` (modeled monthly move), `system` (system of record, from the KPI library), `baseline` (today's level, labelled), `target` (the recapture-rate scenario), `queue` (where the freed time goes), `objective`. The case also supplies the industry, total assisted hours, sub-category count, users, recapture rate and labor rate. All figures are computed or come from session answers; none are typed in by hand (Rule 32).

### Checks the build runs

- Required pages present and in order (`check_required`).
- Shared pages fit their layout (`ERR` list; the build stops on any entry).
- Writing lint on every page and note (`lint.py`); blocking hits stop the build.
- Number trace (`lint.py`, `numcheck`): every number on a page comes from the case.
