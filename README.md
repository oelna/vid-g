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

## Browse the reconstructed site

Serve the project root with any static HTTP server, for example:

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

Open <http://localhost:8000/>. There is no build step or external JavaScript dependency needed to browse. Opening the files directly with `file://` will not load the JSON feeds.

Open <http://localhost:8000/index2.html> for the hand-built homepage. [home.js](assets/site/home.js) fetches the five collections, people and asset catalogue once per visit. Each pager updates its own section and URL parameter. For example, <http://localhost:8000/index2.html?gossip_page=2&sms_page=3> opens Gossip on page two and SMS on page three. Change `data-size` on either ordered list to adjust the number of entries. AdW and I LUV show one item each. FSR shows a short excerpt from the last contribution.

### Generated archive pages

The root HTML pages follow the original `?page=` slugs: `adw.html`, `luv.html`, `sms.html`, `fsr.html`, `fsr1.html`–`fsr5.html`, `gfx.html`, `sph.html`, `blx.html`, and `ttd.html`. `index.html` is the homepage; `gossip.html` and `contax.html` provide additional standalone views. The unrecovered Version History has a short placeholder at `vsn.html`. Old `index.html?page=…` links redirect to the corresponding local page.

The current reconstruction uses the original table markup, embedded stylesheets, dimensions, spacing, navigation, supporting-page content and form layouts. Its homepage is based on the recovered December 2009 capture; section pages use their latest recovered 2008 layouts. This intentionally preserves differences between those versions. [reports/site-layout.json](reports/site-layout.json) records the source capture for each page and unavailable resource references.

Small additions are limited to JSON loading, pagination, missing-image placeholders, and live Microgramma headings in the original red title tables. SMS, ADW and contact inputs are disabled. Original legacy scripts, tracking and external decorative assets are omitted. Missing headers (`header2.jpg` / `umleitung.png`), backgrounds and other unrecovered images prevent a pixel-perfect match; no replacement artwork is invented.

Gossip and FSR pages contain sanitized, inert display templates reconstructed from the original entries, preserving lists, emphasis, paragraph breaks and each story's individual presentation. A fingerprint of the corresponding JSON entry invalidates its template if the JSON is edited; the page then uses the plain-text renderer. Rebuild the site after editing archival data or the generator. The content JSON formats remain unchanged.

Pagination is available for Gossip, ADW, I LUV, SMS and the story runs. Its state is in the URL (for example `sms.html?sms_page=2`), and browser back/forward navigation restores the selected page. I LUV begins with Schaumseifenspender; dated feeds show the newest entries first; stories follow sequence order.

## Rebuild and verify

Requires Python 3.11 or later; no third-party packages or network access:

```sh
python3 scripts/build_archive.py
python3 scripts/validate_archive.py
python3 scripts/build_assets.py
python3 scripts/build_site.py
```

Run from any directory. The builder defaults to this repository root and accepts `--root` for another archive with the same layout. Each run deterministically rebuilds derived JSON and page-text files. It does not write to `websites/`. Validation checks every source checksum, references, chronology, alias grouping, historical fixtures, simplified formats, and extraction coverage.

## Layout

- `websites/`: original local downloads and their existing indexes, retained in Git.
- `assets/`: reconstructed `grafik/`, `download/`, and `adwerk/` directories, using the latest locally available capture of each relative file path across both sites.
- Root `*.html`: the hand-built `index2.html` and the generated archive pages.
- `assets/site/`: shared rendering JavaScript, minimal additional CSS and local asset catalogue.
- `scripts/`: dependency-free extraction, site generation and validation.
- `data/`: content, people, FSR runs, provenance, schema, and manifest.
- `extracted/text/`: full extracted page text, including pages outside the five requested categories.
- `reports/`: inventory, duplicate files, missing indexed captures, page-by-page extraction counts, missing image URLs, and analysis.

Content JSON uses decoded plain text. Escape it when rendering, and construct links from the stored link arrays. Gossip link offsets locate each linked phrase in the text, including repeated labels. Links without visible text have null offsets and require separate rendering. Original HTML remains in `websites/`; the source inventory records available captures.

The asset builder copies and verifies 83 files (73 in `grafik`, six in `download`, four in `adwerk`), preserving nested directories and original bytes. [reports/assets.json](reports/assets.json) records each selected source, capture timestamp, original URL, and checksum. ZIP downloads remain ZIP files. The `adwerk` PHP files contain captured HTML, not server-side source; query-dependent pages retain the downloader's `__q` suffixes to avoid filename collisions. The builder does not rewrite links or delete unrelated files already in `assets/`.
