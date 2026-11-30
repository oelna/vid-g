# Initial archive analysis — 2026-11-30

**Format update:** `people.json`, `sms.json`, `adw.json`, and `fsr.json` now use the requested simplified structures. FSR contains 125 story entries; six alternative openings are stored separately in `fsr_proposals.json`. ADW stores the expression in `text` and omits HTML, variants, and per-entry provenance. SMS text contains original URLs in place of linked “LINK” labels. Unique case-insensitive alias matching connects seven previously unlinked messages, leaving six unlinked. Detailed per-message metadata described in this initial analysis is no longer exported in `sms.json`; the raw downloads remain available.

The downloaded material supports a useful structured archive of all five requested content types. It is a collection of scattered snapshots, not a complete database export. The original downloads were left unchanged.

## What is available

There are 561 downloaded resource files after excluding macOS metadata and the four downloader/index files. They contain 257 distinct SHA-256 hashes. Both supplied indexes together contain 718 capture rows; 695 rows map to existing files and 23 do not. Several rows can point to the same local file. All rows, including duplicates, are preserved in `data/captures.json`.

File contents reveal 113 ordinary HTML pages, nine RSS feeds, 98 framesets, three access-denied pages, and 218 Wayback error pages. In particular, many files named `robots.txt` actually contain HTML. File extensions alone considerably overstate the amount of usable historical material.

Early `vid-g.com` pages frame `http://scramlings.de/acrid/`. The substantive historical content is in the scramlings captures. The 2013 `vid-g.com` homepage is a later ADW-focused design, but says there is no current ADW. The captured 2013 ADW and annual-vote URLs contain access-denied responses, so they do not extend the phrase archive.

## Recovered content

| Type | Items | Coverage and detail |
| --- | ---: | --- |
| Gossip | 42 | Printed dates from 2002-06-16 to 2009-09-21; titles where present, signatures, text, links, images, and embedded markup |
| ADW | 329 | Entries labeled 2001–2009; 285 have weeks, 44 have only a year; submitters, explanations, and annual-award labels where present |
| I LUV | 22 | Modern archive, homepage cards, and the 2002 layout; simplified export retains the selected full text, with reverse archive display order and two inferred legacy positions |
| FSR story | 125 | Runs 1–5 with ordered contributions and printed author names |
| FSR proposals | 6 | Alternative openings submitted for run 5, separate from the selected story |
| SMS | 292 | Dates from 2003-01-21 to 2009-12-14, combining homepage snippets, all nine weekly archive captures, and all nine RSS feeds |

The FSR story contribution counts are 41, 24, 21, 26, and 13 for runs 1–5 respectively. The early combined Roman archive records run 1 as 2001-10-20 to 2001-11-07 and run 2 as 2002-01-02 to 2002-03-02. Run 5's planned launch is printed as 2005-04-11. These dates describe runs, not the individual contributions. The printed schedule itself has a weekday/date inconsistency, so its full wording is retained.

The oldest ADW archive rows omit week numbers altogether. These entries are included with null weeks. A contemporary 2002 homepage identifies “Zwick-Mühle” as week 27, allowing one exact phrase/year match to gain a week. Three phrases acquired annual-award suffixes in later captures; these are versions of the same entries, not extra phrases. Two different 2005 phrases carry the “Ausdruck des Jahres 2005” label in the source; both labels are preserved.

One 2003 homepage shows “Abu? Kannst du mir ne Zeitmaschine bauen?” as its current ADW without a week. Later archive rows label that phrase week 8 of 2003, which would be after the homepage's January capture date. The full page is preserved; its capture time is not used to rewrite the printed archive week. Dates in these downloads warrant continued caution.

## SMS identities and date evidence

Fifteen inferred identity groups connect usernames through shared non-default picture URLs. Examples include `max` / `maz` / `taktlos'max`, Julia's aliases on `kwala.jpg`, and the numerous `…aler` aliases on `koaler.jpg`. Thirteen posts lack a distinctive picture and remain unlinked; a generic unknown avatar never merges users.

Four of the fifteen profile groups have downloaded picture assets. For the remaining groups, the historical URL still supports alias grouping even though the image bytes are absent. Fifty-three distinct image URLs referenced by extracted content are unavailable locally, including content images and interface graphics. All missing image references are listed rather than replaced.

Every bracketed SMS timestamp in the local HTML is accounted for. The RSS captures match 25 posts already recovered from HTML and add exact timestamps, time zones, GUIDs, and independent observations. Some feed bodies are shortened, so full HTML messages remain the display version. Two RSS documents contain HTML entities invalid in XML; the parser repairs those entities in memory without modifying the files.

HTML SMS dates lack years. Their inferred year is explicitly marked, and their raw month/day/time is retained. The furthest such message is 43 days before its capture. This cannot prove that a frozen page never displayed a message from an earlier year. Exact RSS evidence takes priority where available.

## Gaps and next reconstruction work

- Gossip snapshots cover intermittent dates; no dedicated gossip archive was found in the supplied index. Missing intervals cannot be reconstructed from these files alone.
- The ADW archive's latest recovered weekly archive page is June 2008. Later homepage cards add a few isolated entries through December 2009. Forty-four early entries have no week; the 2013 archive response is inaccessible.
- The FSR entries and I LUV posts generally have no individual publication dates. Capture dates remain observation metadata. Existing FSR endings are preserved without inventing continuations or declaring all runs complete.
- SMS week windows are discontinuous. The dataset contains every identified local message, not every message ever posted on the original site.
- The capture indexes lack HTTP status, original response headers, and CDX digests. A requested capture's replay timestamp cannot be independently verified from these downloads. Error bodies are classified separately.
- Avatar URL reuse is evidence of a profile relationship, not verified real-world identity. Different pictures are not merged based on similar names.

The JSON is ready to support an initial modern frontend: category views, a sequential FSR reader, a phrase archive, and site-wide SMS with alias-aware profiles. A later recovery pass should target the missing capture rows, unavailable media, additional homepage snapshots, and the inaccessible later ADW archive. Such a pass should preserve its own retrieval metadata and avoid silently replacing historical versions.

## Verification

Eleven automated checks pass, covering original source hashes, all index rows, record IDs, manifest counts, and source references, SMS chronology and aliases, legacy ADW rows and awards, FSR ordering and opener proposals, page extraction fixtures, RSS coverage, I LUV order and simplified fields, exact gossip link offsets, and year rollover. A separate inventory check found no mismatch between printed HTML SMS timestamps and extracted message observations. Rebuilding twice produces identical derived JSON and text output.
