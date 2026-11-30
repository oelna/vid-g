# Data contract — version 1.0.0

All files use UTF-8. Content files are arrays. IDs are deterministic hashes of extraction keys, not original database IDs. Corrections to a key can change an ID. The generator does not edit original downloads.

## Content collections

| File | Main fields | Order |
| --- | --- | --- |
| `gossip.json` | `id`, `title` (nullable), `author`, `published` (`value`, `raw`), `text`, `links`, `images` | Published date ascending |
| `adw.json` | `id`, `submitted_by`, `week`, `year`, `explanation`, `published`, `award_years`, `text` | Year, known week ascending, then unknown weeks alphabetically |
| `i_luv.json` | `id`, `title`, `author`, `order`, `text`, `images` | Reverse archive display order, starting with Schaumseifenspender |
| `fsr.json` | `id`, `run` (1–5), `sequence`, `author`, `text` | Run, then sequence |
| `sms.json` | `id`, `author`, `person_id`, `published` (ISO string), `text` | Displayed local date/time ascending |

`fsr_runs.json` lists ordered story IDs, proposal IDs, and separately sourced run metadata. Run 1 and run 2 have printed start/end dates. Run 5 has a printed launch schedule; that schedule is not an entry publication date. `fsr.json` contains only the 125 story contributions, with exactly `id`, `run`, `sequence`, `author`, and decoded plain `text`. Six alternative openings are in `fsr_proposals.json` using the same five-field structure; their sequence is proposal order, not story order. The proposal IDs in `fsr_runs.json` refer to that separate file. Neither export stores `entry_type`, HTML, variants, or per-entry provenance. FSR 3's opening quotation belongs to its first contribution and is retained with it.

I LUV uses exactly the six fields listed above. `author` is `vid`, as requested, for these unsigned site-owner posts. Images contain only filename `src` and nullable `alt`; existing IDs and selected plain text remain intact. `order` runs from 1 through 22. The latest `?page=luv` archive supplies the base order, reversed to put Schaumseifenspender first as requested. Two older-only entries (Motorrad and oelna.de v11) are inserted next to their earlier neighbors; those positions are inferred. This is display order, not confirmed publication chronology. `reports/i-luv-order.json` records the ordering sources and inferred insertions. HTML, publication fields, variants, and per-entry provenance are omitted. Historical spelling and signatures are retained. Blog signatures remain in the preserved text as well as the author field.

ADW contains exactly the eight fields listed above. `text` is the expression itself, with printed “[Ausdruck des Jahres YYYY]” annotations stored separately in `award_years`. The archive labels two different 2005 entries as expression of the year: both labels are preserved. Weeks are printed week numbers, not converted ISO dates. Forty-four entries have no recoverable week. One 2002 entry, “Zwick-Mühle,” obtains its week from the contemporary homepage. `published` remains null because individual publication dates are not available. HTML, phrase duplicates, variants, and per-entry provenance are omitted from this simplified export; the original downloaded pages remain available.

## SMS format

Each SMS contains exactly `id`, `author`, `person_id`, `published`, and `text`. The original author spelling and existing message ID remain intact. `published` is the date/time string directly, including a timezone offset only when recovered from RSS. `text` is decoded plain text: a linked “LINK” label is replaced by its original href, including query parameters. Literal unlinked occurrences of “LINK” remain unchanged. HTML, links arrays, profile images, variants, and per-message provenance are not cached in this export. Profile pictures come from `people.json`.

Pictureless or default-picture messages can use an existing person when their author matches exactly one person's alias, ignoring case. This connects the legacy `NESCHATT`, `VID`, and `OELNA` messages and a `Kaiowa` message. Six messages still have no matching person and retain null `person_id`. The extraction still uses original markup internally to deduplicate and select the fullest message, and the original downloaded pages remain available.

## Dates and uncertainty

Gossip contains 42 posts sorted by `published.value`, earliest first, with stable IDs breaking ties. Each `published` object contains only `value` (normalized date or datetime) and `raw` (the printed date). All 42 dates are explicit; times have no confirmed timezone. No time is invented for date-only posts. ADW retains a null `published`; FSR and I LUV omit the field.

Gossip omits `links` and `images` when their arrays would be empty. Links retain `text`, the original `href`, the resolved absolute `url`, `start`, and `length`, in source order. Offsets are derived from the actual HTML anchors after the same decoding and whitespace normalization used for `text`; they do not guess from matching labels. `start` is zero-based and both numbers count UTF-16 code units, matching JavaScript string indexing. `text.slice(start, start + length)` selects the linked phrase. Apply replacements from the highest start offset to the lowest to keep remaining offsets valid, or assemble the result from slices of the unchanged original text. Escape text and URLs when constructing HTML.

Links without visible text retain `start: null` and `length: 0`; skip these during text replacement. They have no phrase to replace, and associating image-only links with their images remains separate work. Gossip images contain only filename `src` and nullable `alt`, excluding the decorative `link.gif` icon. Entries with no remaining content images omit `images`. Image placement and embedded-media markup are not represented in the simplified JSON; originals remain available.

HTML SMS timestamps omit the year. The extractor selects the most recent valid occurrence of that month/day/time no later than the capture plus a one-day tolerance for timezone differences. The extractor computes `capture_gap_days` internally; SMS no longer exports this metadata. This is an inference, not proof, particularly for stale content. RSS supplies explicit dates for 25 matched posts, overriding the inferred date in the simplified SMS export. Original source pages remain inspectable.

`first_observed_capture` and `last_observed_capture` describe archive observations only. Capture timestamps come from the downloaded index/directory names. The downloads contain no response headers establishing that replay served the requested capture without redirecting.

## SMS people

`people.json` contains only `id`, `name`, `avatar_url`, and `aliases`. `name` is the most common alias across that person's deduplicated SMS posts, counting each message once rather than each capture. Ties are resolved alphabetically (case-insensitive, then original spelling). `avatar_url` is just the filename, such as `max.jpg`. `aliases` retains every observed name, including punctuation and case. Existing person IDs are preserved, and each SMS references its person through `person_id`.

Grouping is inferred from shared non-default avatar URLs, not verified real-world identity. Default `unknown.jpg` pictures do not create a shared person. For SMS without a distinctive picture, a unique case-insensitive alias match now supplies the existing person ID; six messages remain unlinked. No visual face recognition or guessed cross-avatar identities are used.

For example, `max`, `maz`, and `taktlos'max` share `/grafik/sms/max.jpg`; many `…aler` aliases share `/grafik/sms/koaler.jpg`. Four of fifteen profile groups have locally downloaded image files. All picture URLs remain available regardless of local image availability.

## Variants and source references

All five content exports use the simplified formats above. Historical HTML, variants, and per-entry observations are processed internally but not exported in content records. Full text is preferred over RSS excerpts; otherwise longer extracted text is preferred. ADW prioritizes known weeks and explanations. Original files, capture records, extracted page text, and inventory reports remain available for source inspection.

Deduplication keys are publication timestamp + title for gossip; year + week + normalized phrase for ADW; title for I LUV; run + story/proposal + sequence for FSR; and minute + author + avatar group + normalized full text for HTML SMS. A uniquely matching phrase/year connects an undated ADW archive row to its dated counterpart. RSS is matched internally by author, displayed minute, and compatible text prefix; its GUID is used internally but omitted from the simplified SMS export. These are conservative heuristics for this corpus, not general identity guarantees. Sequence/title keys can preserve conflicting versions under one item rather than silently discard them.

## Provenance and assets

`sources.json` inventories each non-metadata downloaded file: relative path, SHA-256, size, original URL candidates, capture IDs, capture timestamp, and decoding. UTF-8 is used when valid; otherwise Windows-1252 preserves the site's legacy German characters. Original bytes remain authoritative.

`captures.json` preserves all 718 index rows, including duplicates and missing files. The supplied `.cdx.json` files have only timestamp and URL, so MIME type, HTTP status, CDX digest, and full download verification cannot be reconstructed from them.

Relative links use the original URL. The original `/acrid` URL without a trailing slash is treated as the `/acrid/` directory, based on the local index and matching site layout; that base-URL inference is recorded on the source. The URL itself is not rewritten in provenance. Standard port 80 and HTTP/HTTPS are normalized for matching; arbitrary hosts and picture filenames are not collapsed.

Gossip and I LUV images use filename-only references; missing-resource reporting still uses complete original image URLs internally. `reports/missing-images.json` lists missing images and associated record IDs. `reports/assets.json` records the source captures of reconstructed local assets.

## Schema and reports

`schema.json#/$defs/gossip` (and the corresponding definitions for `adw`, `i_luv`, `fsr`, and `sms`) describes each content array. `fsr_proposals.json` uses the same item structure as the FSR definition. Supporting manifests are documented here; they are not covered by that content schema.

`reports/pages.json` records every detected HTML/RSS body, its classification, extracted text path, and entry counts. Archive error pages and framesets are excluded from content records. `reports/issues.json` records indexed captures without corresponding files. `reports/missing-images.json` and `reports/duplicate-files.json` expose missing media and exact byte duplicates. Originals remain the place to inspect layout details not retained in the simplified text.
