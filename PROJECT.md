# Project: Historical Website Archiving and Reconstruction

## Project overview

The objective of this project is to recover, preserve, analyze and reconstruct a historical website that is no longer available online. The website existed under two different URLs, and the Internet Archive's Wayback Machine appears to be the primary remaining source of its original content.

### Original website URLs

- http://scramlings.de/acrid/
- http://www.vid-g.com/

Both URLs represent the same historical website, potentially containing different content, versions, resources and historical developments.

The ultimate goal is to create the most complete possible unified historical archive of the website, preserving all recoverable original content from both sources.

## Core objectives

- Discover every available historical capture of both websites.
- Download all recoverable original files and resources.
- Preserve all historical versions of individual pages and files.
- Maintain capture timestamps, original URLs and archival metadata.
- Identify duplicate, modified, relocated and deleted content.
- Extract text, images, documents and other relevant material.
- Compare content across both websites and their respective historical versions.
- Merge both archives into a comprehensive, structured historical archive.
- Identify missing or incomplete content.
- Potentially reconstruct the website as a browsable, searchable offline archive.

## Project principles

**Completeness, historical accuracy and data preservation take priority over storage efficiency or convenience.**

The project should follow these principles:

- Never overwrite or modify original downloaded files.
- Keep original archival data separate from processed and reconstructed content.
- Preserve every available capture record, even when its content is identical to another capture.
- Maintain provenance for all extracted and reconstructed content.
- Avoid discarding information through premature filtering or deduplication.
- Do not silently substitute unavailable captures with captures from different dates.
- Clearly distinguish original content, extracted content, inferred information and reconstructed content.
- Make all processing steps reproducible.
- Perform operations locally wherever practical.
- Design scripts to be reusable, resumable and fault-tolerant.
- Do not assume that the newest capture is necessarily the most complete version.

## Phase 1 — Capture discovery

Use the Wayback Machine CDX Server API to retrieve a comprehensive inventory of archived resources.

### CDX API endpoints

For scramlings.de/acrid, including its subdirectories:

https://web.archive.org/cdx/search/cdx?url=scramlings.de%2Facrid%2F&matchType=prefix&output=json

For vid-g.com, including its subdomains:

https://web.archive.org/cdx/search/cdx?url=vid-g.com&matchType=domain&output=json

The initial discovery process should not filter or collapse results.

Preserve all available CDX metadata, including:

- Original URL
- Capture timestamp
- Canonical URL key
- MIME type
- HTTP status code
- Content digest
- Archived record length
- Additional archival metadata where available

Discovery should account for:

- HTTP and HTTPS variants
- WWW and non-WWW variants
- Subdomains
- Subdirectories
- Query-string variations
- Redirects
- Historical filenames
- Orphaned pages
- Images and multimedia
- Stylesheets and JavaScript
- Downloadable files
- External resources referenced by the website

The wider scramlings.de domain should also be investigated for potentially related resources located outside the /acrid/ directory. Unrelated content should remain outside the project scope.

The actual number of available captures, historical date ranges and total download size have not yet been established.

## Phase 2 — Archival downloads

Download all publicly retrievable historical content identified during the discovery phase.

Where possible, use the Wayback Machine's identity replay modifier (`id_`) to retrieve archived response bodies without the usual Wayback Machine toolbar, injected scripts and rewritten links.

URL pattern:

`https://web.archive.org/web/{timestamp}id_/{original_url}`

The downloader should support:

- Resumable downloads
- Configurable rate limiting
- Automatic retries
- Exponential backoff
- Appropriate timeout handling
- Capture timestamp verification
- Redirect detection and logging
- SHA-256 checksums
- Content integrity verification
- Persistent download manifests
- Detailed error logging
- Identification of unavailable captures
- Detection of archive-generated error pages
- Progress reporting

Preserve original file bytes wherever technically possible, including legacy character encodings.

Keep archived HTTP metadata where available. Do not assume that the replay API provides the complete underlying WARC records or original HTTP responses.

## Phase 3 — Inventory and deduplication

Analyze downloaded files and their associated capture metadata.

Distinguish between:

- Total capture records
- Unique original URLs
- Unique file contents
- Unique historical page versions
- Exact duplicates
- Near-duplicates
- Redirects
- Failed or unavailable captures

Use CDX content digests as preliminary indicators of identical content, and locally calculated checksums to verify downloaded file equality.

Identical file contents may be stored once in a content-addressed storage system, provided that every original URL, capture timestamp and associated metadata record remains preserved.

Deduplication must be lossless and must not remove historical provenance.

## Phase 4 — Content extraction

Extract and analyze all relevant content from downloaded resources.

### HTML and text

- Page titles
- Headings
- Full page text
- Main article content
- Navigation elements
- Author names
- Publication dates
- Metadata
- Internal and external hyperlinks
- Image captions
- Alternative text
- Comments and discussion content
- Embedded resource references

Because the website is historical, special attention should be given to legacy web technologies and structures:

- Table-based layouts
- HTML frames and framesets
- Non-standard or invalid HTML
- Legacy character encodings
- Deprecated HTML elements
- JavaScript-generated content
- Flash/SWF content
- PHP-generated pages
- Historical URL structures

Preserve both complete extracted text and selectively extracted main content. Automated article extraction must not be the only source of preserved text, as it may omit relevant material from older website layouts.

### Images and other files

Extract, identify and catalogue:

- Images and graphics
- Photographs
- Thumbnails
- Animations
- Documents
- Audio and video
- Flash files
- Downloadable archives
- Stylesheets
- JavaScript files
- Other recoverable file formats

Where useful, analyze file metadata, image dimensions, embedded timestamps, exact checksums and perceptual image hashes.

## Phase 5 — Historical content comparison

Compare different captures of individual pages and identify changes over time.

The analysis should identify:

- Newly added content
- Modified content
- Removed content
- Deleted articles and paragraphs
- Changed images
- Renamed files
- Relocated pages
- Changes in navigation
- Changes in website structure
- Changes in design and layout
- Earliest and latest observed appearances of individual content items

Capture dates must not automatically be interpreted as original publication dates.

Maintain historical timelines for individual pages, articles and resources wherever sufficient evidence exists.

## Phase 6 — Cross-domain comparison and merging

Analyze both websites together to determine their relationship and identify shared and exclusive content.

The merging process should identify:

- Identical pages hosted under different URLs
- Different versions of the same article
- Content migrated between domains
- Resources renamed or relocated during migration
- Images stored under different filenames
- Content exclusive to scramlings.de/acrid
- Content exclusive to vid-g.com
- Information missing from one version but present in another
- Historical relationships between pages and resources

Merging must take place at the content level, not merely at the filename or URL level.

Where multiple versions of an article exist, preserve all versions and their historical relationships. A consolidated version may additionally be created, provided that its source material remains traceable.

Do not automatically discard earlier versions in favor of newer versions.

## Phase 7 — Unified historical archive

The intended final result is a structured, comprehensive and searchable historical archive containing the maximum recoverable content from both websites.

Potential outputs include:

- A complete raw resource archive
- A searchable SQLite database
- Structured JSON exports
- Markdown versions of articles
- Extracted plain-text documents
- Image and multimedia catalogues
- Historical page timelines
- Content comparison reports
- Cross-domain URL mappings
- Missing resource reports
- Archive completeness reports
- A reconstructed browsable offline website
- Historical snapshots of the website at selected dates
- A consolidated website containing all recovered content

The reconstructed website does not necessarily need to replicate a single historical snapshot. It may instead represent a comprehensive collection of all recoverable content across the website's entire documented lifespan.

## Proposed local directory structure

```text
historical-website-archive/
├── sources/
│   ├── scramlings.de/
│   │   ├── cdx.json
│   │   ├── captures/
│   │   └── manifest.json
│   └── vid-g.com/
│       ├── cdx.json
│       ├── captures/
│       └── manifest.json
├── database/
│   └── archive.sqlite
├── scripts/
├── extracted/
│   ├── text/
│   ├── html/
│   ├── images/
│   ├── documents/
│   └── metadata/
├── analysis/
│   ├── timelines/
│   ├── comparisons/
│   └── mappings/
├── merged/
├── reconstructed/
├── logs/
├── reports/
│   ├── missing.json
│   ├── duplicates.json
│   └── statistics.json
└── README.md
```

This structure is a proposal and may be adapted to accommodate existing locally downloaded files and the actual requirements of the project.

## Technical approach

Python is the preferred language for developing custom archival, processing and analysis tools.

Potential libraries include:

| Library | Purpose |
|---|---|
| requests | HTTP requests and downloads |
| wayback | Wayback Machine API communication |
| BeautifulSoup4 | HTML parsing |
| lxml | HTML and XML processing |
| trafilatura | Main content extraction |
| charset-normalizer | Character encoding detection |
| Pillow | Image processing and metadata |
| imagehash | Perceptual image comparison |
| hashlib | Cryptographic content hashing |
| difflib | Historical text comparison |
| sqlite3 | Persistent structured database |
| pathlib | Local filesystem operations |
| logging | Processing and error logs |

Existing open-source archival tools may also be evaluated before developing custom implementations:

- https://github.com/hartator/wayback-machine-downloader
- https://github.com/ariedotcodotnz/wayback-machine-downloader-python
- https://github.com/jsvine/waybackpack
- https://github.com/edgi-govdata-archiving/wayback

Verify current tool capabilities and command-line arguments before using them.

The preferred long-term approach is a dedicated archival toolkit with individually executable processing stages, such as:

```bash
python archive.py discover
python archive.py download
python archive.py verify
python archive.py extract
python archive.py deduplicate
python archive.py compare
python archive.py merge
python archive.py report
python archive.py reconstruct
```

All generated code should use tabs for indentation.

## Alternative archival sources

Although the Wayback Machine is the primary source, other historical archives may be investigated to recover missing content.

Potential additional sources include:

- Common Crawl — https://index.commoncrawl.org/
- Other public web archives
- Historical mirrors
- Archived references on third-party websites
- Locally preserved files
- Historical downloadable packages
- Copies of individual articles or images hosted elsewhere

Any supplementary content should retain its own source attribution and must not be incorrectly presented as originating from the Wayback Machine.

## Known limitations

A complete archive of all retrievable captures does not necessarily represent a complete copy of the original website.

Potential limitations include:

- Pages that were never crawled
- Missing images and multimedia
- Incomplete historical captures
- Indexed but inaccessible resources
- Archive exclusions
- Truncated downloads
- Missing server-side functionality
- Unavailable original PHP source code
- Unavailable original databases
- Dynamic content that was never captured
- Resources hosted on forgotten external domains
- Inaccurate or incomplete archival metadata

These limitations should be documented rather than concealed through speculative reconstruction.

## Instructions for continued project work

Use this document as the persistent project context and overall technical specification.

When working with locally downloaded files:

1. Inspect the existing directory structure and available files before proposing changes.
2. Determine which archival and processing stages have already been completed.
3. Reuse existing downloads rather than unnecessarily downloading resources again.
4. Preserve all original files and metadata.
5. Develop modular scripts that can operate directly on the local archive.
6. Maintain persistent records of completed, pending and failed operations.
7. Document assumptions, technical limitations and processing decisions.
8. Verify actual file contents and processing results rather than relying solely on filenames or extensions.
9. Keep documentation and project status information updated as the project progresses.
10. Prioritize recoverability, traceability and completeness throughout the project.

Avoid treating any proposed implementation, directory structure or library selection as final until the actual downloaded data has been inspected.

## Initial project status

- Both original website addresses have been identified.
- The general archival strategy has been established.
- The Wayback Machine CDX API has been identified as the primary capture discovery mechanism.
- Unmodified archival replay using the `id_` modifier has been identified as the preferred download method.
- Direct retrieval of the CDX indexes was unsuccessful in the initial ChatGPT conversation.
- No verified capture counts, date ranges or storage requirements have been established.
- No custom archival toolkit has yet been implemented within the initial conversation.
- Existing locally downloaded files should be inspected to establish the current working state.

## Guiding principle

**Download first. Preserve everything. Analyze second. Merge third. Reconstruct last.**

The raw archives should remain the authoritative source material, while all extracted, consolidated and reconstructed content should be treated as reproducible derived data.
## Local extraction status — 2026-11-30

The two downloaded archives in `websites/` have now been inventoried and processed locally. Original files and existing indexes were not modified. The initial JSON foundation and reusable Python extraction tools are implemented; this supersedes the earlier “Initial project status” for local inventory/extraction work.

- 561 downloaded resource files, 257 unique byte contents, and 718 preserved capture-index rows.
- 695 index rows map to local files; 23 indexed captures have no corresponding file.
- HTML inspection identifies 218 Wayback error bodies, 98 framesets, and three access-denied responses, retained in provenance but excluded from content records.
- `data/gossip.json`: 42 posts sorted by explicit publication date, with id, title, author, published (value/raw), plain text, optional links (text/href/url/start/length), and optional filename/alt images. Link offsets use zero-based UTF-16 units derived from original anchors; links without visible text have start null and length zero. Empty link/image arrays are omitted.
- `data/adw.json`: 329 expressions, including 44 with unknown weeks and preserved annual-award annotations.
- `data/i_luv.json`: 22 posts with id, title, author (`vid`), order, plain text, and filename/alt images. Reverse archive display order starts with Schaumseifenspender; two older-only entries have inferred placement recorded in `reports/i-luv-order.json`.
- `data/fsr.json`: 125 sequential story contributions across runs 1–5 using only id, run, sequence, author, and text. Six run-5 opening proposals are stored separately in `data/fsr_proposals.json`.
- `data/sms.json`: 292 messages sorted by displayed date/time, combining homepage, weekly archive, and RSS evidence.
- `data/people.json`: 15 inferred avatar-URL identity groups; generic avatars and pictureless messages are not used to merge identities.
- `data/sources.json` and `data/captures.json`: checksum inventory and lossless preservation of the supplied index rows.
- `data/manifest.json`, `data/schema.json`, and `data/README.md`: entry points and data contract.
- `assets/`: 83 files reconstructed from the latest locally available captures in `grafik/` (73), `download/` (6), and `adwerk/` (4). Rebuild with `python3 scripts/build_assets.py`; provenance is in `reports/assets.json`. Original downloads remain untouched, and query-page filenames remain distinct.
- `reports/ANALYSIS.md`: findings, historical inconsistencies, and limitations. Machine-readable reports cover page extraction, duplicates, unavailable images, and missing indexed captures.

Rebuild with `python3 scripts/build_archive.py`; validate with `python3 scripts/validate_archive.py`. Python 3.11+ is sufficient; there are no external dependencies. Source HTML is preserved as unsanitized archival content and must be sanitized before rendering in a new website. The content foundation is independent of the presentation layer described below.


## Local website reconstruction — 2026-12-01

The project root now contains 17 directly servable HTML pages generated by `scripts/build_site.py`. Run `python3 -m http.server 8000 --bind 127.0.0.1` from this directory and open `http://localhost:8000/`. Shared code lives in `assets/site/`; no framework, build tool or CDN is required.

The initial modern layout has been replaced at the user's request with the recovered original table markup and stylesheets. Preserve that historical presentation during further work unless the user requests changes. The homepage uses the December 2009 layout; recovered section pages use their latest 2008 layouts. Page provenance and missing resources are recorded in `reports/site-layout.json`. Fonts, content and available assets are local. Original header/background images remain missing, so exact visual reproduction is incomplete.

Original forms remain in place with disabled controls. JSON-driven pagination has been retained. Recovered gossip and story display fragments preserve original rich-text formatting, guarded by fingerprints of the JSON records; changed JSON falls back to safe plain-text rendering. Raw files and simplified content datasets are unchanged. See README for the full route list, generation commands and presentation differences.

Form-label font findings are saved in [reports/form-label-font.json](reports/form-label-font.json). 04b24 is the closest tested match, but is not a confirmed identification. On 2026-12-02, the user also liked **Monoeger 05_56** as a close, non-identical candidate. Keep both in consideration for later replacement of the image labels with HTML/CSS webfont text; no final font choice has been made.

Further font research establishes that the surviving form-label GIFs already existed by **2004-03-15**, a firmer cutoff than 2008. The 2000 and 2003 versions of 04b24 give the same near-match; Silkscreen (released in 1999) was tested and is substantially wider. Details and sources are retained in `reports/form-label-font.json`; the exact original font remains unidentified.

## Hand-built homepage — 2026-12-18

The hand-built [index2.html](index2.html) uses the classic design in semantic HTML and [style.css](assets/site/style.css). Edit it directly. The archive generator still owns `index.html` and the standalone archive pages. [home.js](assets/site/home.js) fetches plain JSON when the page loads and builds only the visible entries. The four independent pagers preserve their positions in the URL. FSR uses the final entry in run and sequence order.

Gossip uses the stored UTF-16 link offsets. One entry has a list identified by its record ID because the JSON retains only the lines. Two missing image-only posts retain their links. The later I LUV archive confirms the four renamed images for Schokoplätzchen, Videoabend, Nachtfahrt and Ali G. Other unavailable images are omitted. SMS uses the archived default portrait when no local picture matches.
