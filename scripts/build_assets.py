#!/usr/bin/env python3
"""Copy the newest locally available capture of each requested asset path."""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import shutil

from build_archive import stored_path

ROOT = Path(__file__).resolve().parents[1]
DIRECTORIES = {'grafik', 'download', 'adwerk'}


def main():
	archive = ROOT / 'websites'
	urls = defaultdict(set)
	for index in sorted(archive.glob('*/.cdx.json')):
		for timestamp, url in json.loads(index.read_text()):
			urls[stored_path(index.parent, timestamp, url)].add(url)

	candidates = defaultdict(list)
	for source in sorted(archive.rglob('*')):
		if not source.is_file() or source.is_symlink():
			continue
		parts = source.relative_to(archive).parts
		if len(parts) < 4 or any(part.startswith('.') for part in parts):
			continue
		if not re.fullmatch(r'\d{14}', parts[1]):
			continue
		path = parts[2:]
		if parts[0] == 'scramlings.de' and path[0] == 'acrid':
			path = path[1:]
		if len(path) >= 2 and path[0] in DIRECTORIES:
			candidates[Path(*path)].append((parts[1], source))

	if not candidates:
		raise RuntimeError('No matching files found in websites/')
	entries = []
	for relative, versions in sorted(candidates.items()):
		# Equal timestamps use the source path as a deterministic tie breaker.
		timestamp, source = max(versions)
		destination = ROOT / 'assets' / relative
		destination.parent.mkdir(parents=True, exist_ok=True)
		shutil.copyfile(source, destination)
		content = source.read_bytes()
		if destination.read_bytes() != content:
			raise RuntimeError(f'Copy verification failed: {destination}')
		entries.append({
			'path': destination.relative_to(ROOT).as_posix(),
			'source_path': source.relative_to(ROOT).as_posix(),
			'capture_timestamp': timestamp,
			'original_urls': sorted(urls[source]),
			'bytes': len(content),
			'sha256': hashlib.sha256(content).hexdigest(),
			'available_captures': len(versions),
		})

	counts = Counter(Path(entry['path']).parts[1] for entry in entries)
	report = {
		'selection': 'Latest locally available capture timestamp per relative path across both sites; ties use source path.',
		'query_pages': 'Downloader __q filenames retain separate URL-query captures; original URLs are recorded per file.',
		'counts': dict(sorted(counts.items())),
		'total_files': len(entries),
		'total_bytes': sum(entry['bytes'] for entry in entries),
		'files': entries,
	}
	(ROOT / 'reports').mkdir(exist_ok=True)
	(ROOT / 'reports' / 'assets.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
	print(f"Copied and verified {len(entries)} files: {dict(sorted(counts.items()))}")


if __name__ == '__main__':
	main()
