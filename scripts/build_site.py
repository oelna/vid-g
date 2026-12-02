#!/usr/bin/env python3
"""Rebuild the local site from recovered table layouts and original stylesheets."""
import json
import re
from html import escape, unescape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, parse_qs, unquote
from build_archive import Builder, Tree, decode, plain

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / 'assets/site'
ROUTES = {'index', 'gossip', 'adw', 'luv', 'sms', 'contax', 'fsr', 'gfx', 'sph', 'blx', 'ttd', 'vsn', *(f'fsr{i}' for i in range(1, 6))}
SOURCES = {s['id']: s for s in json.loads((ROOT/'data/sources.json').read_text())}
PAGES = json.loads((ROOT/'reports/pages.json').read_text())
MISSING = []
PROVENANCE = {}


def read(source):
	return decode((ROOT/source['local_path']).read_bytes())[0].replace('\r\n', '\n')


def source_for(slug):
	if slug == 'index':
		return next(s for s in SOURCES.values() if s['local_path'] == 'websites/scramlings.de/20091217094930/acrid/index.html')
	return max((SOURCES[p['source_id']] for p in PAGES if p['kind'] == 'html' and p['page_parameter'] == slug), key=lambda s: s['capture_timestamp'])


def edits(raw, changes):
	for start, end, value in sorted(changes, reverse=True):
		raw = raw[:start] + value + raw[end:]
	return raw


def feed(kind, size, run=None):
	run_attr = f' data-run="{run}"' if run else ''
	return f'<div data-feed="{kind}" data-size="{size}"{run_attr} aria-busy="true"><p role="status">Beiträge werden geladen …</p><noscript>Bitte JavaScript aktivieren, um das Archiv zu lesen.</noscript></div>'


def content_cell(raw):
	pos = raw.index('<!-- content includes -->')
	return min((n for n in Tree(raw).root.all('td') if n.inner <= pos < n.end), key=lambda n: n.end-n.inner)


def heading(title):
	return f'<table><tr><td class="titlebox"><div class="titlegfxborder"><h1>{escape(title)}</h1></div></td></tr></table><br>'


def box_after(raw, marker):
	pos = raw.index(marker)
	return next(n for n in Tree(raw).root.all('div') if n.start > pos and n.attrs.get('class') == 'smallbox')


def replace_inside(raw, n, value):
	return raw[:n.inner] + value + raw[n.end:]


def home(raw):
	# Keep the original column table, section headings, copy, forms and spacing.
	n = box_after(raw, '<!-- ## gossip')
	raw = replace_inside(raw, n, feed('gossip', 7) + '<br><img src="grafik/link.gif"><a href="gossip.html">Gossip Archiv</a>')
	n = box_after(raw, '<!-- ## adw')
	table = next(n.all('table'))
	raw = edits(raw, [(table.start, table.outer_end, feed('adw', 1))])
	n = box_after(raw, '<!-- ## luv')
	raw = replace_inside(raw, n, feed('luv', 1) + '<br><br>Rückblick im <img src="grafik/link.gif"><a href="?page=luv">I LUV ARCHIV</a>')
	n = box_after(raw, '<!-- ## sms')
	table = next(t for t in n.all('table') if t.attrs.get('cellpadding') == '2')
	raw = edits(raw, [(table.start, table.outer_end, feed('sms', 6))])
	return raw


def dynamic_page(raw, slug):
	boxes = [n for n in Tree(raw).root.all('div') if n.attrs.get('class') == 'smallbox']
	if slug in {'adw', 'luv', 'sms'}:
		n = boxes[0]
		tables = list(n.all('table'))
		prefix = raw[n.inner:tables[0].start]
		if slug == 'sms':
			prefix = prefix.replace('Review all SMS entries of the past 7 days.', 'Review all recovered SMS entries.')
		body = prefix + feed(slug, {'adw': 15, 'luv': 6, 'sms': 20}[slug])
		body += '<br><br><img src="grafik/link.gif"><a href="./">HOME</a>'
		return replace_inside(raw, n, body)
	if re.fullmatch(r'fsr[1-5]', slug):
		n = boxes[1]
		body = feed('fsr', 12, int(slug[-1]))
		if slug == 'fsr5':
			body += '<br><br><details><summary>Die ursprünglichen Anfangsvorschläge</summary>' + feed('proposals', 6, 5) + '</details>'
		return replace_inside(raw, n, body)
	if slug == 'fsr':
		n = boxes[0]
		return replace_inside(raw, n, raw[n.inner:n.end] + '<p><img src="grafik/link.gif"><a href="?page=fsr5">FSR #5</a></p>')
	return raw


def resolve(value, page, image=False):
	value = unescape(value).strip()
	url = urlsplit(value)
	if url.scheme and url.scheme not in {'http', 'https', 'mailto'}:
		return None
	internal = not url.netloc or url.hostname in {'scramlings.de', 'www.scramlings.de', 'vid-g.com', 'www.vid-g.com'}
	if not internal:
		if image:
			MISSING.append({'page': page, 'resource': value, 'kind': 'external_image'})
			return None
		return value
	params = parse_qs(url.query)
	if 'page' in params:
		slug = params['page'][0]
		if slug in ROUTES:
			return slug + '.html' + ('#' + url.fragment if url.fragment else '')
	if value.startswith('#'):
		return value
	path = unquote(url.path).removeprefix('/acrid/').removeprefix('./').lstrip('/')
	if path in {'', 'index.php', 'index.html'} and not url.query:
		return 'index.html'
	if path in {s+'.html' for s in ROUTES}:
		return path
	if path.startswith(('grafik/', 'download/', 'adwerk/', 'assets/')):
		local = path if path.startswith('assets/') else 'assets/' + path
		if (ROOT/local).is_file():
			return local
		MISSING.append({'page': page, 'resource': value, 'kind': 'image' if image else 'download'})
		return None
	if image:
		MISSING.append({'page': page, 'resource': value, 'kind': 'image'})
		return None
	return value if url.netloc else 'http://scramlings.de/acrid/' + value


def css_urls(css, page):
	def sub(m):
		url = resolve(m[1].strip('\'" '), page, True)
		return f'url("{url}")' if url else 'none'
	return re.sub(r'url\(([^)]+)\)', sub, css, flags=re.I)


class LocalHTML(HTMLParser):
	"""Keep recovered layout attributes; omit active legacy code and remap resources."""
	ALLOWED = set('center table tbody thead tfoot tr td th div span p br hr img a b strong i em u ul ol li dl dt dd form input textarea select option label h1 h2 h3 h4 h5 h6 blockquote pre code small font sup sub noscript details summary template'.split())
	VOID = {'br', 'hr', 'img', 'input'}
	def __init__(self, raw, page):
		super().__init__(convert_charrefs=False)
		self.output = []
		self.page = page
		self.feed(raw)
	def handle_starttag(self, tag, attrs):
		if tag not in self.ALLOWED:
			return
		attrs = dict(attrs)
		attrs = {k: v for k, v in attrs.items() if not k.startswith('on') and k not in {'action', 'method', 'target', 'background'}}
		if 'style' in attrs:
			attrs['style'] = css_urls(attrs['style'], self.page)
		if tag == 'form':
			attrs['aria-label'] = 'Historisches Formular – derzeit deaktiviert'
		if tag in {'input', 'textarea', 'select'}:
			attrs['disabled'] = None
			attrs['aria-label'] = attrs.get('name', 'Formularfeld')
		if tag == 'img':
			url = resolve(attrs.get('src', ''), self.page, True)
			if url:
				attrs['src'] = url
				attrs.setdefault('alt', '')
			else:
				label = attrs.get('alt') or Path(attrs.get('src', '')).stem
				label = label.replace('-opt', ' (optional)')
				if '/box-titles/' in attrs.get('src', ''):
					self.output.append(f'<span class="missing-label" title="Originalgrafik nicht erhalten">{escape(label)}</span>')
				else:
					style = attrs.get('style', '')
					for key in ('width', 'height'):
						if str(attrs.get(key, '')).isdigit():
							style += f';{key}:{attrs[key]}px'
					self.output.append(f'<span class="missing-image" role="img" aria-label="Bild nicht erhalten: {escape(label, quote=True)}" title="Bild nicht erhalten: {escape(attrs.get("src", ""), quote=True)}" style="{escape(style, quote=True)}">{escape(label)}</span>')
				return
		if tag == 'a' and 'href' in attrs:
			url = resolve(attrs['href'], self.page)
			if url is None:
				attrs.pop('href')
				attrs['aria-disabled'] = 'true'
				attrs['title'] = 'Datei nicht im lokalen Archiv erhalten'
			else:
				attrs['href'] = url
		self.output.append('<' + tag + ''.join(' '+k+(f'="{escape(v, quote=True)}"' if v is not None else '') for k, v in attrs.items()) + '>')
	def handle_endtag(self, tag):
		if tag in self.ALLOWED and tag not in self.VOID:
			self.output.append(f'</{tag}>')
	def handle_data(self, value):
		self.output.append(value)
	def handle_entityref(self, name):
		self.output.append('&'+name+';')
	def handle_charref(self, name):
		self.output.append('&#'+name+';')
	def handle_comment(self, data):
		self.output.append('<!--'+data+'-->')


def clean(raw, page):
	raw = re.sub(r'<(script|style|iframe|object)\b[^>]*>.*?</\1\s*>', '', raw, flags=re.S | re.I)
	return ''.join(LocalHTML(raw, page).output)


def titles(raw):
	tree = Tree(raw)
	changes = []
	for n in tree.root.all('div'):
		if n.attrs.get('class') == 'titlegfxborder':
			label = ''.join(img.attrs.get('alt', '') for img in n.all('img'))
			if label:
				changes.append((n.inner, n.end, f'<h2>{escape(label)}</h2>'))
	return edits(raw, changes)


def signature(entry):
	# FNV-1a over JS UTF-16 code units; invalidates markup after any JSON edit.
	encoded = json.dumps(entry, ensure_ascii=False, separators=(',', ':')).encode('utf-16-le')
	value = 2166136261
	for index in range(0, len(encoded), 2):
		value = ((value ^ int.from_bytes(encoded[index:index+2], 'little')) * 16777619) & 0xffffffff
	return str(value)


def gossip_templates():
	# These display-only templates preserve lists, emphasis and paragraph breaks.
	# JSON stays the content contract; JS uses a template only while the whole JSON entry matches.
	builder = Builder(ROOT)
	for page in PAGES:
		if page['kind'] != 'html':
			continue
		source = SOURCES[page['source_id']]
		raw = read(source)
		builder.gossip(source, raw)
		builder.legacy(source, Tree(raw))
	result = []
	for entry in json.loads((ROOT/'data/gossip.json').read_text()):
		record = builder.records['gossip'].get(entry['id'])
		if not record:
			continue
		variant = max(record['variants'], key=lambda v: (v['fields'].get('completeness') == 'full', len(v['text'])))
		if variant['text'] != entry['text']:
			continue
		body = clean(variant['html'], 'gossip-template')
		result.append(f'<template data-gossip="{entry["id"]}" data-signature="{signature(entry)}">{body}</template>')
	return '\n'.join(result)


def story_templates(slug, raw):
	run = int(slug[-1])
	tree = Tree(raw)
	box = [n for n in tree.root.all('div') if n.attrs.get('class') == 'smallbox'][1]
	fragments = []
	if run >= 4:
		fragments = [tree.outer(row) for row in box.all('tr')]
	elif run == 1:
		fragments = [tree.outer(p) for p in box.all('p') if list(p.all('i'))]
	else:
		pending = []
		for p in box.all('p'):
			pending.append(tree.outer(p))
			if 'text-align:right' in p.attrs.get('style', '').replace(' ', ''):
				fragments.append(''.join(pending))
				pending = []
	entries = [e for e in json.loads((ROOT/'data/fsr.json').read_text()) if e['run'] == run]
	result = []
	for entry, fragment in zip(entries, fragments):
		visible = re.sub(r'\s+', ' ', plain(fragment)).strip()
		author = '('+entry['author']+')' if run == 1 else entry['author']
		body = visible.removesuffix(author).strip()
		if body != re.sub(r'\s+', ' ', entry['text']).strip():
			continue
		result.append(f'<template data-story="{entry["id"]}" data-signature="{signature(entry)}">{clean(fragment, slug)}</template>')
	return '\n'.join(result)


def main():
	SITE.mkdir(parents=True, exist_ok=True)
	paths = sorted(p.relative_to(ROOT).as_posix() for folder in ('grafik', 'download', 'adwerk') for p in (ROOT/'assets'/folder).rglob('*') if p.is_file() and not p.name.startswith('.'))
	(SITE/'catalog.json').write_text(json.dumps({'paths': paths}, ensure_ascii=False, indent=2)+'\n')
	home_source = source_for('index')
	home_raw = read(home_source)
	templates = gossip_templates()
	for slug in sorted(ROUTES):
		base = 'index' if slug in {'index', 'gossip', 'contax', 'vsn'} else slug
		source = source_for(base)
		raw = read(source)
		stories = story_templates(slug, raw) if re.fullmatch(r'fsr[1-5]', slug) else ''
		PROVENANCE[slug+'.html'] = {'source_id': source['id'], 'local_path': source['local_path'], 'capture_timestamp': source['capture_timestamp']}
		if slug == 'index':
			raw = home(raw)
		elif slug in {'gossip', 'contax', 'vsn'}:
			if slug == 'gossip':
				inner = feed('gossip', 7)
			elif slug == 'contax':
				n = box_after(home_raw, '<!-- ## contax')
				inner = home_raw[n.inner:n.end]
			else:
				inner = 'Die ursprüngliche Version History ist im lokalen Archiv nicht erhalten.'
			cell = content_cell(raw)
			raw = replace_inside(raw, cell, '<!-- content includes -->'+heading({'vsn': 'Version History'}.get(slug, slug.upper()))+'<div class="smallbox">'+inner+'</div>')
		else:
			raw = dynamic_page(raw, slug)
		css = next(m[1] for m in re.finditer(r'<style\b[^>]*>(.*?)</style>', raw, re.S | re.I) if 'table.maincontentbox' in m[1])
		css = css_urls(css.replace('<!--', '').replace('-->', '').strip(), slug)
		body = re.search(r'<body\b[^>]*>(.*?)</body>', raw, re.S | re.I)[1]
		body = re.sub(r'<!-- AKVS body start.*?<!-- AKVS body end -->', '', body, flags=re.S)
		body = clean(titles(body), slug)
		# Retain the original layout even where the source used legacy HTML attributes.
		output = f'''<!doctype html>
<html lang="de">
<head>
	<meta charset="utf-8">
	<meta name="viewport" content="width=device-width, initial-scale=1">
	<title>{escape(slug.upper())} · vid-g.com</title>
	<!-- Original stylesheet: {source['local_path']} -->
	<style>
{css}
	</style>
	<link rel="stylesheet" href="assets/site/style.css">
	<script type="module" src="assets/site/app.js"></script>
</head>
<body data-page="{slug}">
{body}
{templates if slug in {'index', 'gossip'} else ''}
{stories}
</body>
</html>
'''
		# Source indentation included mixed spaces and tabs; generated code uses tabs.
		output = '\n'.join(re.sub(r'^[\t ]+', lambda m: '\t' * max(1, len(m[0].expandtabs(4))//4), line.rstrip()) for line in output.splitlines())+'\n'
		(ROOT/(slug+'.html')).write_text(output, encoding='utf-8')
	report = {'pages': PROVENANCE, 'missing_resources': sorted({json.dumps(item, sort_keys=True) for item in MISSING}), 'notes': ['Original 2009 home and 2008 section layouts retained, including tables and CSS.', 'Heading images replaced by Microgramma text; unavailable images have marked placeholders.', 'Forms disabled; legacy scripts and external decorative assets omitted.', 'Pagination and historical-content aggregation are additions.']}
	report['missing_resources'] = [json.loads(item) for item in report['missing_resources']]
	(ROOT/'reports/site-layout.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n')
	print(f'Built {len(ROUTES)} pages using original layouts; {len(report["missing_resources"])} missing resource references recorded.')


if __name__ == '__main__':
	main()
