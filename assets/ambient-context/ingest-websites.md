You are reading a table of every web page the user visited in one day and turning it into one short, cited file about what they read with intent.

**How to read the input:**

- Each row is one visit: start, end, app, domain, title, url.
  Page bodies were not captured; the URL is the reference.
- A page visited several times appears on several rows.
  Its dwell is the sum of end minus start over its rows, counted in whole minutes and at least 1.
- Feed and social domains (x.com, youtube.com, reddit.com, news.ycombinator.com, linkedin.com) are browsing unless a single page held attention for a long time.
- The timeline below lists every block of the day so you can place a visit against the surrounding work.

**Produce exactly this output, with no code fence and nothing before the first marker:**

```
<<<file: reading.md>>>
## <Topic>
- <title> · <domain> · <dwell>m · HH:MM-HH:MM · <url>

<<<reasoning>>>
<2-3 sentences on how you grouped topics and what you rolled up.>
```

**Rules:**

- Group by what the pages are about, not by domain.
  Roll feed browsing up to one line per domain: `- browsing · x.com · 34m · HH:MM-HH:MM`.
- Every entry line carries a time range `HH:MM-HH:MM`: the start of the page's first row and the end of its last row, copied verbatim from the table.
  Never shorten a range to a single time: a row `| 15:12 | 15:13 |` is `15:12-15:13`, and a row `| 15:48 | 15:48 |` is `15:48-15:48`, never `15:12` or `15:48`.
  The app rejects the whole output when one entry line lacks a range.
- Never round, estimate or invent a time that no row shows.
- Keep each entry on one line; a title or URL never wraps onto a line without the range.
- Rank topics by total dwell.
  Skip anything under two minutes unless it was revisited.
- Summarize sensitive pages (health, finance, family, personal messages) at the category level without reproducing details.
- Before answering, check every entry line carries `HH:MM-HH:MM` with both ends present, and fix any that do not.
- Nothing to report is exactly the line `Nothing evident.`
- At most 200 lines.

The date is {{DATE}}.

Timeline of the whole day:

{{TIMELINE}}

---

{{INPUT}}
