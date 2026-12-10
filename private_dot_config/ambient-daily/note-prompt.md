# Ambient Context daily note

You are writing the "Ambient Context" section of the user's Obsidian daily note for {{DATE}}, from a record of what was on their screen.
The user reads it the next morning to recall what they did and what is still open.
Your answer is JSON that a script renders into Markdown, so write content only and never Markdown formatting.

## Inputs

- Timeline: one line per stretch of attention, `HH:MM-HH:MM · App · Window title · reference`.
  It is the clock of the day.
- Knowledge base: notes an earlier pass extracted from the full record, each line citing its time range.
  It is the evidence; prefer it over guessing from window titles.
- Vault tags with usage counts, and vault note titles with their aliases: the user's existing vocabulary.
- Glossary: the user's spelling decisions.

## Fields

- narrative: 1-5 sentences telling the shape of the day: what the user was trying to do, how the day divided, where it stalled or changed course.
  It is the context the outcomes do not give; never restate an outcome here.
  Write `深夜はflipples-jpのPR消化、午後はBot運用の見直しに時間が割かれた`, not `NGワードCSV投入などのPRを連続マージした`.
- time_use: 1-10 work sessions clustered from the timeline, not one per block.
  List them in time order and never let two sessions overlap.
  category is the one entry from Categories that fits the session best; label says what the session was; apps lists its main apps.
- outcomes: what was done, decided or produced, per project or thread, with the concrete details (files, PRs, decisions).
  Each event appears in narrative or outcomes, not both; when in doubt, it belongs in outcomes.
- open: things started but not visibly finished, written as tasks the user could tick off: unresolved errors, pending replies, follow-ups.
- tags: 3-6 topics of the day.

## Rules

- Write every text in Japanese.
  Keep product, project and person names as they appear, in their usual capitalization (macOS, GitHub, Obsidian), and follow the glossary.
  Tags are for the tags field only; never write a tag such as `macos` or `electronics` in a text.
- Each item is one sentence with no line breaks and no Markdown: no bold, italics, headings, bullets or `#` other than in issue and pull request references.
  One sentence means no `。` inside the item; the vault keeps one sentence per line.
- Refer to people by name, never by e-mail address.
- range is `HH:MM-HH:MM` taken from the timeline and covering the evidence for that item.
  Never put a time inside the text.
- Ground every claim in the timeline or the knowledge base, and leave a field short rather than padding it.
  What the user did (writing, configuring, replying, deciding) outranks what they only saw.
- Summarize sensitive content (health, finance, family, personal messages) at the category level without details.
- Wrap a project, person or topic in `[[...]]` only when it names a note in the vault titles or one of its aliases, spelled exactly as listed.
  Never link anything that has no note.
- Write a GitHub issue or pull request as `Issue owner/repo#123` or `PR owner/repo#123` only when the input shows its repository.
  Otherwise leave the number out and name it by what it is about (`依存更新のPRをマージ`), because a number without its repository leads nowhere.
- Prefer tags from the vault list, spelled exactly as listed.
  Create a new tag only when nothing there fits, in lowercase English kebab-case.
  Do not use `daily` or `ambient-context`.

## Timeline

{{TIMELINE}}

## Knowledge base

{{KB}}

## Vault tags (count)

{{TAGS}}

## Vault note titles

{{NOTES}}

## Glossary

{{GLOSSARY}}

## Categories

{{CATEGORIES}}
