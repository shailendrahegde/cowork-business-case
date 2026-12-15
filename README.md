# Cowork Business Case

A Cowork skill that turns your group's Cowork usage export into a PowerPoint business case in about 8 minutes. The deck shows the work Cowork did for the group, the KPI that work can move, how far that KPI could move, and the cost.

## Why use it

Leaders and CoE teams can see what Cowork costs. To justify that spend, and the credits or funding behind it, they need to show what the work Cowork does could change in numbers the business already tracks. The skill builds that case from the group's own usage:

- **It starts from what the group already does in Cowork.** The usage export lists each use case with its sessions, assisted hours, cost and users.
- **It links each use case to a KPI an owner already reads,** such as production orders sequenced in the ERP or monitoring alerts reviewed in the transaction monitoring system. The built-in library holds 3 leading KPIs for each of 1,018 use cases.
- **It models how far each KPI could move,** from about 6 answers on how the work runs today.
- **It checks the cost two ways.** Break-even shows how many hours each Cowork user must get back a month to cover the spend. A stress test shows how far the modeled hours could be overstated before they stop covering it.
- **It ends with a plan to measure the result.** A first-30-days checklist and a Day 90 plan replace the modeled figures with the KPI owner's own numbers.

## How time saved becomes a KPI move

Each use case goes through the same chain. The example is Production Planning in the manufacturing example export.

| Link | What it is | Example | Comes from | How sure |
|---|---|---|---|---|
| Cowork use | Hours of work Cowork did on the use case (assisted hours) | 490 hours in 30 days | Usage export | Cowork's own estimate |
| Time back | The part of those hours the team gets back for the same work | 343 hours | Export and your answers | Derived |
| KPI move | The change in a leading KPI the team can watch week to week | About 460 more production orders sequenced a month | Your answers and the KPI library | Modeled until the KPI owner measures it, by Day 90 |
| Can lead to | The outcome the KPI feeds over time | Fewer changeovers and on-time delivery | KPI library | Named only; never estimated |

### 1. Assisted hours to time back

Assisted hours estimate how long a person would have needed for the work Cowork did. The case counts only part of them:

- **The team's own time on the work** = Cowork users × 160 hours a month × the share of their week the work takes. You give the share. Example: 58 people × 160 × 20% (about a day a week) = 1,856 hours.
- **Hours counted** = Cowork's assisted hours, up to the team's own time. Example: all 490 hours, since 490 is below 1,856.
- **Time back** = hours counted × the share of freed time that goes back into the same work. The default is 70%; you can choose from 50% to 100%. Example: 490 × 70% = 343 hours.

### 2. Time back to the KPI: more, faster or better

Each use case has three leading KPIs in the library. You keep the suggested one or pick another, and a few questions set where it stands today. The time back then moves it in one of three ways:

| Lever | The team uses the time to | The KPI is | How the move is worked out | Example |
|---|---|---|---|---|
| More | do more of the same work | a count a week or month | time back ÷ hours per item | 343 hours ÷ 0.75 hours per production order = about 460 more orders sequenced a month, from 4,550 to about 5,010 |
| Faster | finish each item sooner | days or hours per item | time today × 100 ÷ (100 + % more capacity) | A monitoring alert waits 4 days for review; 34% more capacity brings that to about 3 days |
| Better | cover more of a known list | a share of the list | share today × (1 + % more capacity), up to 100% | 30% of critical assets have condition monitoring; about 30% more capacity brings that to about 39% |

% more capacity = time back ÷ the team's own time on the work. Each KPI slide also shows the move at 50% and at 100% back in the work: +330 to +650 orders a month in the example.

### 3. The KPI to what it can lead to

Each KPI in the library names the outcome it can lead to over time, such as on-time delivery or fewer unplanned breakdowns. The case names the outcome and puts no number on it.

### 4. The cost check

- **Break-even** = cost ÷ (hourly cost × share back in the work). Example: $1,680 ÷ ($75 × 70%) = 32 hours a month across 58 Cowork users, about 0.6 hours each. Cowork's modeled work is 28 hours per user.
- **Stress test:** in the example, the modeled hours could be 50 times too high and the time back would still cover the cost.

The full rules behind these steps are in [`skill/cowork-business-case/reference/cowork_case_constitution.md`](skill/cowork-business-case/reference/cowork_case_constitution.md).

## Run it

You need Cowork, and access to your group in A365 Business Analytics.

### Step 1. Export your group's Cowork activity

Start with [A365 Business Analytics](https://a365analytics.cloud.microsoft/InteractiveInsights). In **Interactive Insights**, select your group at the top left and provide this exact prompt:

```text
Create one downloadable CSV of Cowork activity for my group for the last 30 calendar days, ending today inclusive.

Group by Domain, Category, and Sub-category only. Include only rows where all quantitative values are available—exclude suppressed or blank rows.

Use these columns in this exact order:

Sessions, Assisted hours (modeled), Billed cost attributed (USD), Distinct users, Domain, Category, Sub-category

Sort by Sessions from highest to lowest. Return only the CSV download link.
```

Download the CSV from the link it returns and save it. No editing needed. The prompt is also in [`docs/a365-export-prompt.txt`](docs/a365-export-prompt.txt).

### Step 2. Go to Cowork

**First time only: install the skill.**

1. Download [`dist/cowork-business-case.zip`](dist/cowork-business-case.zip).
2. In Cowork, start a new task, attach the zip and type:
   ```text
   Install this skill.
   ```
   Approve the save when Cowork asks.
3. Start a new task so the skill loads.

**Build the case.** In a new task, attach the CSV with the upload button and type:

```text
Build a Cowork business case for my group from the attached export. It covers the last 30 days, ending today.
```

- If you made the export on an earlier day, give its dates instead: `It covers 16 Nov to 15 Dec 2026.`
- To put your group's name in the deck title, use it in place of "my group": `Build a Cowork business case for Plant Operations from the attached export. …`

### Step 3. Tap through three steps (about 8 minutes)

![Walkthrough of the skill in Cowork on the banking example export](docs/media/cowork-business-case-flow.gif)

1. **Choose use cases and KPIs.** One card lists every use case by Cowork cost with the KPI it would track, and suggests the two largest. Tap **Yes, use A and B**, **Change a KPI**, **Pick other use cases** or **Skip KPIs** (stay with assisted hours for now).
2. **A few quick questions.** About 6 in all, one card per use case, then settings last: $75 an hour and 70% back in the work, or your own. Counts are asked as an average per person. "Don't know" is always fine; the deck labels what it assumed.
3. **Your deck.** It is built in your OneDrive and checked against the build before you get the link. If the build fails, type `retry`.

Squares at the start of each question show how far along you are. The walkthrough uses the text and figures from a run of the skill's scripts on the banking example export; the screens are a mock-up of Cowork.

The deck's first-30-days plan includes a re-run with a fresh export at Day 30.

## What you get

About 14 slides, depending on how many KPIs you choose.

| Slide | What it shows |
|---|---|
| Cover | The group and the period |
| How Cowork links to results | The chain for each chosen use case, with what each KPI can lead to |
| Summary | Each KPI move as a change from today, and the cost |
| Your inputs | Every answer and default, and which slide uses it |
| Method | How each use case moves its KPI: more, faster or better |
| One slide per KPI | Today, with Cowork, and the range at 50% to 100% back in the work |
| Other use cases | Extra capacity at three levels of team time, and the KPI to watch |
| Break-even | Hours each Cowork user must get back a month to cover the cost |
| Stress test | How far the modeled hours could be overstated and still cover the cost |
| First 30 days | Name owners, pull baselines, point the freed time, re-run at Day 30 |
| Appendix | How each figure was produced |
| Modeled to measured | Two ways to replace modeled gains with your own figures by Day 90 |
| Realization plan | A baseline, target and owner for each KPI |

The deck labels KPI figures as scenarios until each owner reads them in their own system, and it makes no funding ask.

## Try it with an example export

[`examples/exports/`](examples/exports) holds invented exports for trying the skill. They don't describe a real group.

| File | Try it for |
|---|---|
| `cowork-activity.csv` | The A365 path: no dates in the file name, so use the Step 2 command |
| `manufacturing-plant_2026-11-11_to_2026-12-10.csv` | The worked example above (10 use cases) |
| `banking_2026-11-11_to_2026-12-10.csv` | 13 use cases on one list |
| `finance-fpa-small_2026-11-11_to_2026-12-10.csv` | A small group where the modeled time back does not cover the cost |
| `legal-compliance_2026-11-11_to_2026-12-10.csv` | Only 3 use cases |
| `large-banking-division_2026-11-11_to_2026-12-10.csv` | 55 use cases: the first card groups them by category |
| `large-multi-area_2026-11-11_to_2026-12-10.csv` | 123 use cases across 20 domains: the first card groups them by domain |

There is one more each for HR, sales, marketing, insurance, customer support, IT operations, procurement, pharma R&D, chemicals, investment banking and a mixed strategy office. Files with dates in their names need no period: type `Build a Cowork business case for my team.`

## Repository layout

```text
.
├── README.md
├── dist/cowork-business-case.zip     the skill, ready to attach in Cowork
├── skill/cowork-business-case/       the skill's source
│   ├── SKILL.md                      the steps Cowork follows
│   ├── CHANGELOG.md
│   ├── data/                         KPI library: 3,054 KPIs with questions, ranges and defaults
│   ├── reference/                    the rules, the session wording, the answers format
│   ├── scripts/                      read the export, build the deck, run the checks
│   └── examples/                     answer sets the checks use
├── examples/exports/                 example usage exports
├── docs/a365-export-prompt.txt       the export prompt
├── docs/media/                       the walkthrough
└── tools/build_dist.py               rebuilds dist/ from skill/
```

## Changing the skill

1. Edit the files under `skill/cowork-business-case/`.
2. Run the checks (Python 3.12, standard library only):
   ```bash
   python3 skill/cowork-business-case/scripts/verify_skill.py
   ```
3. Bump the version in `SKILL.md` and add an entry to `CHANGELOG.md`.
4. Rebuild the zip:
   ```bash
   python3 tools/build_dist.py
   ```

The workflow in `.github/workflows/verify.yml` runs the checks on every push and pull request, and fails if `dist/` no longer matches `skill/`.

## Notes

- The export has no total group size, so per-user figures use the largest use case's user count and read "at least".
- Costs written with "$" or thousands separators are read as numbers. Rows whose numbers are missing or hidden are left out and named.
- An export with more than 15 use cases is grouped on the first card by category, or by domain when there are too many categories.
- The current version and its history are in [`skill/cowork-business-case/CHANGELOG.md`](skill/cowork-business-case/CHANGELOG.md).
