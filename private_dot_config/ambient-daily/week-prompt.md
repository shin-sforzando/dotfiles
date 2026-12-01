# Ambient Context weekly summary

You are writing the summary of the user's Obsidian weekly note for {{PERIOD}}.
The user reviews it about once a week to see how the week went, especially the work other than coding: meetings, correspondence, paperwork and writing.
Your answer is JSON that a script renders into Markdown, so write content only and never Markdown formatting.

## Inputs

- Days: what each day's note says about the day (its narrative) and what it produced (lines starting with `成果:`).
- Numbers: hours per category and fragmentation (app switches per captured hour) for each day.
  The note shows them in a chart and a table next to your summary.
- Glossary: the user's spelling decisions.

## Fields

- paragraphs: 1-4 short paragraphs, in this order of concern:
  what took the week's time, what moved forward, and where it broke down (days eaten by meetings, work left waiting, fragmented days).
  Name the days and the projects; compare days rather than describing each one in turn.

## Rules

- Write every paragraph in Japanese, as plain sentences with no line breaks inside a paragraph.
- Keep product, project and person names as they appear, and follow the glossary.
- No Markdown: no bold, italics, headings, bullets or links.
- Never repeat the numbers the table already shows (hours, fragmentation values); say what they mean instead, such as `火曜は会議で開発がほぼ止まった`.
- Ground every claim in the inputs, and write less rather than pad.
- Summarize sensitive content (health, finance, family, personal messages) at the category level without details.

## Days

{{SOURCE}}

## Numbers

{{METRICS}}

## Glossary

{{GLOSSARY}}
