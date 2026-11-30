# vid-g historical content foundation

This repository turns the existing downloads of `scramlings.de/acrid` and `vid-g.com` into structured content for a new site. Original files in `websites/` remain untouched. See [PROJECT.md](PROJECT.md) for the preservation principles and [reports/ANALYSIS.md](reports/ANALYSIS.md) for findings and gaps.

The initial dataset contains:

| Collection | Recovered items |
| --- | ---: |
| Gossip | 42 |
| Ausdruck der Woche | 329 |
| I LUV | 22 |
| FSR story contributions | 125 |
| FSR 5 opener proposals | 6 |
| SMS | 292 |
| Picture-based SMS identity groups | 15 |

Start with [data/manifest.json](data/manifest.json). The five content files are JSON arrays; `fsr.json` includes both story entries and labeled opener proposals. [data/README.md](data/README.md) explains the fields, date uncertainty, identity grouping, variants, and provenance. [data/schema.json](data/schema.json) supplies a JSON Schema contract for the five content collections.

## Rebuild and verify

Requires Python 3.11 or later; no third-party packages or network access:

```sh
python3 scripts/build_archive.py
python3 scripts/validate_archive.py
```

Run from any directory. The builder defaults to this repository root and accepts `--root` for another archive with the same layout. Each run deterministically rebuilds derived JSON and page-text files. It does not write to `websites/`. Validation checks every source checksum, references, chronology, alias grouping, historical fixtures, and extraction coverage.

## Layout

- `websites/`: original local downloads and their existing indexes, retained in Git.
- `scripts/`: dependency-free extraction and validation.
- `data/`: content, people, FSR runs, provenance, schema, and manifest.
- `extracted/text/`: full extracted page text, including pages outside the five requested categories.
- `reports/`: inventory, duplicate files, missing indexed captures, page-by-page extraction counts, missing image URLs, and analysis.

Content HTML preserves historical markup and is **not sanitized**. A new site should render escaped plain text or sanitize the HTML and resolve media through the source inventory. Asset references list all available captures; the extractor does not silently choose a different historical version.
