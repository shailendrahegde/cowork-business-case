# Orienting the user: what the tool says, and when

The person running the tool (a user or a customer CoE) may be new to the idea that Cowork use can be tied to business results. This file holds what the tool says to orient them. It is shown at four moments: the table card after the export is read, at KPI choice (only on a change), before each KPI's questions, and before the build. The deck repeats it on slide 2 (Rule 35).

The idea, in one paragraph (the master text; every moment below is a version of it):

> What your group uses Cowork for shows what it is trying to achieve. A365 sorts that work into sub-categories, and each one points to a number leaders track: its KPI. Cowork's work gives the team time back. Put that time back into the same work, and that KPI can move. Those KPIs haven't been measured yet, so the case estimates how far each could move. That links the hours Cowork saves to results the business tracks.
>
> In the deck, the paragraph names each priority sub-category and the KPI it is tied to, in the same order, in the team's own words. The paragraph makes four points in this order: (1) what the group uses Cowork for shows what it is trying to achieve; (2) each sub-category points to a KPI; (3) the time Cowork gives back goes into that same work, so the KPI can move; (4) until measured, the case estimates how far. A reader should be able to say which work moves which number.

The chain behind it, always in this order and with these words:

| Link | Plain meaning | How sure |
|---|---|---|
| Cowork use | Work Cowork did that a person would otherwise have done, in hours | Measured (usage export) |
| Capacity | Hours the team gets back, up to its own time on the work, with a share put to use | Derived (your inputs) |
| KPI movement | What the team does with that time, counted as an activity leaders can watch weekly: more customer meetings, more of a list covered, work moving sooner | Modeled until measured |
| Can lead to | What the KPI can lead to over time (library `leads_to`) | Not estimated |

Writing rules for every message here: words a new team member would use, short sentences, no jargon (say "time back" before "capacity"), no hype, no contrast frames, no promises. Say "could" for modeled results. Keep each message short enough to read in 15 seconds. Call the rows sub-categories, as A365 and the export do, and name the sub-category itself when a message is about one (Rule 54). Every question starts with squares, one per block (choosing, one per sub-category, settings), filled up to the current one ("■■□□ Production Planning: …"), because Cowork's question card does not show the card header.

---

## Moment 1 and 2. Opening: the table card and one question (Step 1 of 3)

No chat text: the orientation is the table card (`step1_card` from `prepare_export.py`), with the first question card under it. Text sent alongside a question card is hidden; a table card is not.

> **Your Cowork business case: 3 steps, about 8 minutes**
> You'll get a deck that links what your group used Cowork for to KPIs leaders track.
> (fill line split into three steps, the first filled: "1  Choose sub-categories and KPIs" Now · "2  A few quick questions" About 6 · "3  Your deck" Built and checked)
> **Your group used Cowork most for {A} and {B}** (its own heading, under a rule)
> {n} sub-categories, highest Cowork cost first. The highlighted two are suggested.
> (table: letter, sub-category, Cowork cost, KPI it would track; A and B highlighted)
> Sub-categories are A365's level above use cases; each has 3 KPIs to choose from, or name your own. This export: {assisted_hours} hrs of Cowork work, {cost}.

**More than 15 sub-categories (Rule 53).** Same intro, heading and suggested two with their KPIs. The line under the heading reads "{n} sub-categories in {c} categories: the suggested two first, then every category by Cowork cost." (or domains, when categories do not solve it). Below them, the categories (or domains) by cost: name, number of sub-categories, cost, and "Largest: {sub-category}" under the name; up to 12 open; past 12, the top 10 open and the rest folded under "{k} more categories". Call them categories and domains, as the export does; never functions, teams or departments.

Question (header "Step 1 of 3"): "■□□□ Build the case on A and B with the KPIs shown?"
Options: Yes, use A and B · Change a KPI · Pick other sub-categories · Skip KPIs (stay with assisted hours for now)

## Moment 3. At KPI choice (only on a change)

In a large export, "Pick other sub-categories" first asks "■□□□ Which categories should the case cover? Pick up to 3." (each option: "{n} sub-categories, {cost}; largest: {sub-category}"), then the sub-categories in them by name. When the export is rolled up to domains, it asks for domains first, then categories the same way if those domains still hold more than 15 sub-categories. Otherwise it shows every sub-category as a tap, in table order, on one page of up to 15 that scrolls: "{letter}: {sub-category}", with "{cost}; tracks {kpi}" under each. Question: "■□□□ Which sub-categories should the case cover? Pick up to 3." 


One card, one question per chosen sub-category: "■□□□ Which KPI should {sub_category} move?" The suggested KPI comes first, marked "(suggested)", then the library's other two. Each option's description says in plain words what it counts ("Counts how many get done each month", "Tracks how long it takes, in days", "Tracks the share of critical assets covered"). No line above the card: it would be hidden. If the user types a KPI, accept it and ask nothing more about the objective until Moment 4.

## Moment 4. Before each KPI's questions (one line)

> **{kpi}** is how you'd see the capacity from {sub_category} work move {objective}. The next {n} questions give the numbers to model that link.

For a KPI the user typed in, add: "I wrote these questions for your KPI; they're marked as such in the deck."

## Moment 5. Before the build (recap)

Show the chain filled in with their answers, one line per link, then build.

> Here is the chain the deck will show:
> - **Cowork use:** {assisted_hours} hours (measured).
> - **Capacity:** {capacity_hours} hours at {recapture}% put to use, up to each team's own time on the work (derived).
> - **KPI movement:** {kpi_moves} (modeled until Day 90).
> - **Can lead to:** {outcomes}, over time.

## Skip KPIs path

Use the table card and Moment 5 only. In Moment 5, end the chain at capacity and add: "Add KPIs any time; the measurement plan shows how."

## The deck

Slide 2 is the clean intro slide (Rule 35): the master paragraph written for this case, and the four links with this case's figure and how sure each is. Nothing else on the slide.
