# Cowork Business Case

Turn your group's Cowork usage into a PowerPoint business case that links assisted hours to the KPIs your leaders track.

> [!NOTE]
> An unofficial skill, shared as one way to build a Cowork business case. Adapt it to your needs.

## What is this?

Cowork usage reports show assisted hours: modeled, human-equivalent hours of work that Cowork helped with, by use case. This skill takes the next step and works out what those hours could move, such as production orders sequenced a month or the days an alert waits for review.

It suggests a KPI for each use case from a library of about 3,000. **Keep the suggestion, pick another, or name your own.**

## How hours become a KPI move

For each use case you choose, the deck follows one chain, built from the export and your answers:

1. **Assisted hours and cost** for the use case, from the export.
2. **Time back:** the share of those hours the team puts back into the same work (70% unless you set your own), never more than the team spends on that work.
3. **KPI move:** that time back in the KPI's own unit: more items done, each done sooner, or more of a list covered. For example, 343 hours back at 45 minutes a production order could mean about 460 more orders sequenced a month.
4. **What it can lead to:** the outcome the KPI feeds, such as on-time delivery. The deck names it without a number.

The deck also shows break-even: how much time each user needs back a month to cover the cost.

## Run it

### 1. Export your group's Cowork activity

In [A365 Business Analytics](https://a365analytics.cloud.microsoft/InteractiveInsights), open **Interactive Insights**, select your group at the top left and paste this prompt:

```text
Create one downloadable CSV of Cowork activity for my group for the last 30 calendar days, ending today inclusive.

Group by Domain, Category, and Sub-category only. Include only rows where all quantitative values are available—exclude suppressed or blank rows.

Use these columns in this exact order:

Sessions, Assisted hours (modeled), Billed cost attributed (USD), Distinct users, Domain, Category, Sub-category

Sort by Sessions from highest to lowest. Return only the CSV download link.
```

Download the CSV it links to.

### 2. Add the skill to Cowork (first time only)

1. Download [cowork-business-case.zip](cowork-business-case.zip) (v0.15, [what's new](skill/cowork-business-case/CHANGELOG.md)). Attach it as it is; there's no need to unzip it.
2. Open a new Copilot Cowork session, select **+** to attach the zip, and send: `Add this skill.`

### 3. Build your business case

In the same session or a new one, attach the CSV and send:

```text
Build a Cowork business case for my group from the attached export.
```

Choose use cases and KPIs, answer about 6 quick questions, and get your deck. It takes about 8 minutes.

<p align="center"><img src="media/cowork-business-case-flow.gif" alt="A Cowork session: attach the export, choose use cases and KPIs, answer the questions, get the deck" width="480"></p>

No export yet? Attach a file from [examples](examples) instead. Each one is an invented group.

## What you get

A PowerPoint deck: where your group used Cowork and what it cost, the chain from each chosen use case to its KPI, the KPI move at 50%, 70% and 100% of time back, break-even per user, a plan for the first 30 days, and the inputs behind every figure. Each figure is labelled with where it came from.

## Changing the skill

The source is in [skill/cowork-business-case](skill/cowork-business-case): `SKILL.md` runs the session, `reference/` holds the rules, `data/` the KPI library and `scripts/` the code. After a change, bump the version in `SKILL.md`, `CHANGELOG.md` and this README's download line, then run:

```bash
python3 skill/cowork-business-case/scripts/verify_skill.py
python3 tools/build_dist.py
```

The first runs the skill's checks. The second rebuilds `cowork-business-case.zip` and checks Cowork's limit of `SKILL.md` plus 20 other files. GitHub runs both on every push.
