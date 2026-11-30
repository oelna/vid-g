# Data contract — version 1.0.0

All files use UTF-8. Content files are arrays. IDs are deterministic hashes of extraction keys, not original database IDs. Corrections to a key can change an ID. The generator does not edit original downloads.

## Content collections

| File | Main fields | Order |
| --- | --- | --- |
| `gossip.json` | `title` (nullable), `author` (printed signature), `published`, text, HTML, links, images | Published date ascending |
| `adw.json` | `phrase`, `phrase_raw`, `year`, `week` (nullable), `submitted_by`, `explanation`, `award_years` | Year, known week ascending, then unknown weeks alphabetically |
| `i_luv.json` | `title`, text, HTML, links, images; `published: null` | Stable ID; no invented chronology |
| `fsr.json` | `run` (1–5), `sequence`, `entry_type`, `author`, text, HTML | Run, story before proposals, sequence |
| `sms.json` | `author`, `person_id`, `avatar_url`, `published`, `completeness`, `rss_guids`, text, HTML | Displayed local date/time ascending |

`fsr_runs.json` lists ordered story IDs, proposal IDs, and separately sourced run metadata. Run 1 and run 2 have printed start/end dates. Run 5 has a printed launch schedule; that schedule is not an entry publication date. `entry_type: opener_proposal` distinguishes alternative openings from the selected story. FSR 3's opening quotation belongs to its first contribution and is retained with it.

The I LUV posts are unsigned. `author` is therefore null; `author_attribution` records the site-ownership context separately. Historical spelling and signatures are retained. Blog signatures remain in the preserved text as well as the author field.

ADW `phrase` separates a printed “[Ausdruck des Jahres YYYY]” annotation into `award_years`. `phrase_raw` and variants retain the original label. The archive labels two different 2005 entries as expression of the year: that source inconsistency is preserved. Weeks are printed week numbers, not converted ISO dates. Forty-four entries have no recoverable week. One 2002 entry, “Zwick-Mühle,” obtains its week from the contemporary homepage; its archive variant still has a null week. ADW's generic `text`/`html` preserve the source card or row, including printed metadata; a new site should use the dedicated phrase/explanation fields for presentation.

## Dates and uncertainty

`published` is null when no publication date was found. Otherwise it contains:

- `value`: ISO-like date or datetime; no fabricated seconds or timezone.
- `raw`: printed date representation.
- `precision`: `day`, `minute`, or `second`.
- `basis`: `explicit`, `explicit_rss`, or `year_inferred_from_capture`.
- `timezone`: explicit RSS offset, or null when unspecified.

HTML SMS timestamps omit the year. The extractor selects the most recent valid occurrence of that month/day/time no later than the capture plus a one-day tolerance for timezone differences. `capture_gap_days` exposes the distance from that inferred date to the capture. This is an inference, not proof, particularly for stale content. RSS supplies explicit dates for 25 matched posts, overriding the display-level inferred date while preserving it in variants. Sources with conflicting content remain inspectable.

`first_observed_capture` and `last_observed_capture` describe archive observations only. Capture timestamps come from the downloaded index/directory names. The downloads contain no response headers establishing that replay served the requested capture without redirecting.

## SMS people

`people.json` groups posts by a normalized, non-default avatar URL. `aliases` retains every observed name, including punctuation and case. Each SMS keeps its original `author` and can reference a shared `person_id`.

Matching is explicitly inferred (`basis: shared_nondefault_avatar_url`), not verified real-world identity. Default `unknown.jpg` pictures do not create a shared person. Posts without a distinctive picture retain `person_id: null`; identical usernames alone do not join them to a profile. Thirteen posts remain unlinked. No visual face recognition or guessed cross-avatar identities are used.

For example, `max`, `maz`, and `taktlos'max` share `/grafik/sms/max.jpg`; many `…aler` aliases share `/grafik/sms/koaler.jpg`. Four of fifteen profile groups have locally downloaded image files. All picture URLs remain available regardless of local image availability.

## Variants and source references

Every item has:

- `variants`: distinct extracted field/text/link/image combinations; each has `id`, `fields`, `text`, `html`, `links`, and `images`.
- `observations`: `{source_id, variant_id, locator}` linking every appearance to its source file and position.
- `preferred_variant_id`: the selected display variant. Full SMS text takes priority over feed excerpts; otherwise longer extracted text is preferred. ADW prioritizes known weeks and explanations.
- Top-level `text`, `html`, `links`, `images`: convenience copies of that display variant. SMS top-level dates may be enriched from RSS; their earlier printed forms remain in variant fields. ADW awards are the union of observed labels.

Whitespace and presentation-only changes can share one semantic variant, but every original file and capture record survives. Do not mistake multiple variants for separate posts.

Deduplication keys are publication timestamp + title for gossip; year + week + normalized phrase for ADW; title for I LUV; run + story/proposal + sequence for FSR; and minute + author + avatar group + normalized full text for HTML SMS. A uniquely matching phrase/year connects an undated ADW archive row to its dated counterpart. RSS is matched by author, displayed minute, and compatible text prefix; its GUID is retained. These are conservative heuristics for this corpus, not general identity guarantees. Sequence/title keys can preserve conflicting versions under one item rather than silently discard them.

## Provenance and assets

`sources.json` inventories each non-metadata downloaded file: relative path, SHA-256, size, original URL candidates, capture IDs, capture timestamp, and decoding. UTF-8 is used when valid; otherwise Windows-1252 preserves the site's legacy German characters. Original bytes remain authoritative.

`captures.json` preserves all 718 index rows, including duplicates and missing files. The supplied `.cdx.json` files have only timestamp and URL, so MIME type, HTTP status, CDX digest, and full download verification cannot be reconstructed from them.

Relative links use the original URL. The original `/acrid` URL without a trailing slash is treated as the `/acrid/` directory, based on the local index and matching site layout; that base-URL inference is recorded on the source. The URL itself is not rewritten in provenance. Standard port 80 and HTTP/HTTPS are normalized for matching; arbitrary hosts and picture filenames are not collapsed.

Each image includes `src`, resolved `url`, `alt`, and `asset_source_ids`, which lists all matching downloaded source files across captures. An empty list means missing locally. Choose a capture explicitly in a future frontend; this foundation does not silently substitute an asset from another date. Original embedded objects, video markup, and formatting remain in `html` even when they are not ordinary links/images.

## Schema and reports

`schema.json#/$defs/gossip` (and the corresponding definitions for `adw`, `i_luv`, `fsr`, and `sms`) describes each content array. Supporting manifests are documented here; they are not covered by that content schema.

`reports/pages.json` records every detected HTML/RSS body, its classification, extracted text path, and entry counts. Archive error pages and framesets are excluded from content records. `reports/issues.json` records indexed captures without corresponding files. `reports/missing-images.json` and `reports/duplicate-files.json` expose missing media and exact byte duplicates. Originals remain the place to inspect layout details not retained in the simplified text.
