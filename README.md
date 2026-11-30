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

Start with [data/manifest.json](data/manifest.json). The five content files are JSON arrays; `fsr.json` contains only story entries; the six alternative openings are in `fsr_proposals.json`. [data/README.md](data/README.md) explains the fields, date uncertainty, identity grouping, variants, and provenance. [data/schema.json](data/schema.json) supplies a JSON Schema contract for the five content collections.

## Rebuild and verify

Requires Python 3.11 or later; no third-party packages or network access:

```sh
python3 scripts/build_archive.py
python3 scripts/validate_archive.py
python3 scripts/build_assets.py
```

Run from any directory. The builder defaults to this repository root and accepts `--root` for another archive with the same layout. Each run deterministically rebuilds derived JSON and page-text files. It does not write to `websites/`. Validation checks every source checksum, references, chronology, alias grouping, historical fixtures, simplified formats, and extraction coverage.

## Layout

- `websites/`: original local downloads and their existing indexes, retained in Git.
- `assets/`: reconstructed `grafik/`, `download/`, and `adwerk/` directories, using the latest locally available capture of each relative file path across both sites.
- `scripts/`: dependency-free extraction and validation.
- `data/`: content, people, FSR runs, provenance, schema, and manifest.
- `extracted/text/`: full extracted page text, including pages outside the five requested categories.
- `reports/`: inventory, duplicate files, missing indexed captures, page-by-page extraction counts, missing image URLs, and analysis.

Content JSON uses decoded plain text. Escape it when rendering, and construct links from the stored link arrays. Gossip link offsets locate each linked phrase in the text, including repeated labels. Links without visible text have null offsets and require separate rendering. Original HTML remains in `websites/`; the source inventory records available captures.

The asset builder copies and verifies 83 files (73 in `grafik`, six in `download`, four in `adwerk`), preserving nested directories and original bytes. [reports/assets.json](reports/assets.json) records each selected source, capture timestamp, original URL, and checksum. ZIP downloads remain ZIP files. The `adwerk` PHP files contain captured HTML, not server-side source; query-dependent pages retain the downloader's `__q` suffixes to avoid filename collisions. The builder does not rewrite links or delete unrelated files already in `assets/`.
