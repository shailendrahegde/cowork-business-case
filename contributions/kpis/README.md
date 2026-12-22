# KPI suggestions

Each file here is a KPI added to the library from a suggestion (see Contributing in the README). The skill zip carries it in the place of the KPI it replaces. To take one out, delete its file; the zip is rebuilt when the change reaches main.

How a suggestion gets here:

1. Someone opens an issue in the repo's Issues with the suggestion's lines, as Contributing in the README shows.
2. Nothing runs when the issue is opened. To add it, the repo owner gives the issue the label `kpi-accepted`.
3. The label starts a check that reads the issue again and rebuilds the suggestion from the library. If it passes, the KPI's file is added here, the skill zip is rebuilt and the issue is closed. If not, the check comments with the line to fix and takes the label off.

The check refuses lines other than the suggestion's own, in the README's order; characters other than plain letters, digits and basic punctuation; links, email addresses, @-mentions, markup and code; numbers other than time windows such as "in 6 months"; and wording aimed at an AI, such as instructions to ignore rules, role tags, talking to "you", requests to run tools or send data, and secrets. Its replies name the line and never repeat what was written. Answer ranges, defaults and the rest of the library row come from the library.

One-time setup: create the label `kpi-accepted` (Issues > Labels > New label).
