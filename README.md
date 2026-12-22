# Cowork Business Case

Turn your group's Cowork usage into a PowerPoint business case that links assisted hours to the KPIs your leaders track.

## What is this?

Cowork usage reports show assisted hours: modeled, human-equivalent hours of work that Cowork helped with. A365 sorts that work into domain > category > sub-category > use case, and the export groups it by sub-category. This skill takes the next step and works out what those hours could move in each sub-category, such as credit memos completed a month or the days an alert waits for review.

It suggests a KPI for each sub-category from a library of about 3,000. **Keep the suggestion, pick another, or name your own.** Know a better one? [Suggest it](#contributing).

## How hours become a KPI move

For each sub-category you choose, the deck follows one chain, built from the export and your answers:

1. **Assisted hours and cost** for the sub-category, from the export.
2. **Time back:** the share of those hours the team puts back into the same work (70% unless you set your own), never more than the team spends on that work.
3. **KPI move:** that time back in the KPI's own unit: more items done, each done sooner, or more of a list covered. For example, 222 hours back at 10 hours a credit memo could mean about 20 more credit memos a month.
4. **What it can lead to:** the outcome the KPI feeds, such as sound lending growth. The deck names it without a number.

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

1. Download [cowork-business-case.zip](cowork-business-case.zip) (v0.22, [what's new](skill/cowork-business-case/CHANGELOG.md)). Attach it as it is; there's no need to unzip it.
2. Open a new Copilot Cowork session, select **+** to attach the zip, and send: `Add this skill.`

### 3. Build your business case

In the same session or a new one, attach the CSV and send:

```text
Build a Cowork business case for my group from the attached export.
```

Choose sub-categories and KPIs, answer about 6 quick questions, and get your deck. It takes about 8 minutes.

<p align="center"><img src="media/cowork-business-case-flow.gif" alt="A Cowork session: attach the export, choose sub-categories and KPIs, answer the questions, get the deck" width="480"></p>

## What you get

A deck of about 14 slides in your OneDrive:

- **The case on a page:** each chosen sub-category linked to its KPI, the KPI's modeled move from today, and what Cowork cost.
- **A slide for each KPI:** where it starts, where it could go at 50%, 70% and 100% of time back, and how the figure was reached. Other sub-categories show as extra capacity.
- **The cost check:** the hours each user needs back a month to cover the cost, and how far the modeled hours could be overstated and still cover it.
- **The plan and the workings:** a plan for the first 30 days, a Day 90 plan to measure each KPI in its own system, and every input behind the figures.

<p align="center"><img src="media/cowork-business-case-demo-deck.gif" alt="The 14-slide demo deck, one slide at a time" width="720"></p>

Download the [demo deck](examples/cowork-business-case-demo-data.pptx). It is built on demo data for an invented banking group.

## How many credits

Most runs have clocked between 300 and 800 credits each to build a business case.

## Contributing

Know a KPI that fits a sub-category better than the three the skill offers? Suggest it here on GitHub. Once it's added to the library, the skill offers it to every group with that sub-category.

Go to this repo's [Issues](https://github.com/shailendrahegde/cowork-business-case/issues), select **New issue**, then **KPI suggestion**, and fill in these lines:

```text
Sub-category: Interviewing & Selection
KPI: Interview debriefs written
Replaces: Interviews held
Better when: up
Counted as: count per week
Item: interview debrief
Effort question: About how many hours of work go into one interview debrief?
Volume question: On average, how many interview debriefs does one person write in a typical week?
Why: A written debrief is what the hiring panel decides on.
```

- **Sub-category** and **Replaces:** the sub-category, and which of its three KPIs yours should replace, named as the skill shows them.
- **Better when** and **Counted as:** a count per week or per month, or a share of a list such as % of key accounts, is better when it goes up. A time for each one, in days or hours, is better when it goes down.
- **Item:** what one of them is. Singular or plural both work.
- **Questions:** a count needs both an **Effort question** (the hours of work for one item) and a **Volume question** (how many one person does in a typical week or month). A time needs one **Time question** (how long one item takes today, start to finish). A share needs one **Share question** (what share of the list is covered today). Fill in only the ones your KPI needs, and ask about today, never a target.
- **Why:** one sentence on why it fits better.

Use plain words, with no names, links, numbers or details from your own work. Any other lines or characters are refused, and each suggestion is reviewed before it's added.
