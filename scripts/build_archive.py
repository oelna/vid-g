#!/usr/bin/env python3
"""Rebuild derived JSON from local captures; Python 3.11+, no dependencies.

Original bytes are never modified. HTML fragments are archival, NOT sanitized.
"""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime
import hashlib
from html import escape, unescape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import urlsplit, urlunsplit, urljoin, unquote
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
VOID = set('area base br col embed hr img input link meta param source track wbr'.split())
MONTHS = {m: i for i, m in enumerate('JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC'.split(), 1)}

def digest(value):
	return hashlib.sha256(value.encode('utf-8')).hexdigest()[:20]

def norm(value):
	return re.sub(r'\s+', ' ', value).strip()

class Node:
	def __init__(self, tag, attrs=None, parent=None, start=0, inner=0):
		self.tag, self.attrs, self.parent = tag, dict(attrs or []), parent
		self.children, self.start, self.inner, self.end, self.outer_end = [], start, inner, inner, inner
	def all(self, tag=None):
		for c in self.children:
			if isinstance(c, Node):
				if tag is None or c.tag == tag:
					yield c
				yield from c.all(tag)
	def text(self):
		if self.tag in {'script', 'style'}:
			return ''
		return ''.join(c.text() if isinstance(c, Node) else c for c in self.children)
	def closest(self, tag):
		n = self.parent
		while n and n.tag != tag:
			n = n.parent
		return n

class Tree(HTMLParser):
	def __init__(self, raw):
		super().__init__(convert_charrefs=True)
		self.raw = raw
		self.lines = [0] + [m.end() for m in re.finditer('\n', raw)]
		self.root = Node('root')
		self.stack = [self.root]
		self.feed(raw)
		for n in self.stack:
			n.end = n.outer_end = len(raw)
	def pos(self):
		line, col = self.getpos()
		return self.lines[line - 1] + col
	def handle_starttag(self, tag, attrs):
		pos = self.pos()
		# Browser-compatible closures needed for the site's omitted </p> tags.
		if tag == 'p' and self.stack[-1].tag == 'p':
			n = self.stack.pop(); n.end = n.outer_end = pos
		n = Node(tag, attrs, self.stack[-1], pos, pos + len(self.get_starttag_text()))
		self.stack[-1].children.append(n)
		if tag not in VOID:
			self.stack.append(n)
	def handle_startendtag(self, tag, attrs):
		self.handle_starttag(tag, attrs)
		if tag not in VOID:
			self.handle_endtag(tag)
	def handle_endtag(self, tag):
		for i in range(len(self.stack)-1, 0, -1):
			if self.stack[i].tag == tag:
				for n in self.stack[i:]:
					n.end = self.pos(); n.outer_end = self.pos() + len(tag) + 3
				del self.stack[i:]
				break
	def handle_data(self, data):
		self.stack[-1].children.append(data)
	def html(self, node):
		return self.raw[node.inner:node.end]
	def outer(self, node):
		return self.raw[node.start:node.outer_end]


def plain(raw):
	# Block boundaries preserve paragraphs; inline elements retain adjoining text.
	raw = re.sub(r'<(?:br\b[^>]*|/p|/div|/li|/tr|/h[1-6])\s*>', lambda m: m[0] + '\n', raw, flags=re.I)
	value = Tree(raw).root.text()
	return '\n'.join(norm(line) for line in value.splitlines() if norm(line))


def sms_text(raw):
	"""Restore linked LINK placeholders to their original URLs, then decode text."""
	tree=Tree(raw)
	for anchor in reversed(list(tree.root.all('a'))):
		if norm(anchor.text())=='LINK' and anchor.attrs.get('href'):
			raw=raw[:anchor.start]+escape(anchor.attrs['href'])+raw[anchor.outer_end:]
	return plain(raw)


def link_offsets(raw, text):
	"""Locate original anchors in normalized text; offsets use JS UTF-16 units."""
	marked = re.sub(r'<(?:br\b[^>]*|/p|/div|/li|/tr|/h[1-6])\s*>', lambda m: m[0] + '\n', raw, flags=re.I)
	tree = Tree(marked)
	anchors = [a for a in tree.root.all('a') if a.attrs.get('href')]
	owners = {id(a): i for i, a in enumerate(anchors)}
	chars = []; labels = []
	def collect(node, owner=None):
		if node.tag in {'script', 'style'}: return
		owner = owners.get(id(node), owner)
		for child in node.children:
			if isinstance(child, Node): collect(child, owner)
			else:
				chars.extend(child); labels.extend([owner] * len(child))
	collect(tree.root)
	value = ''.join(chars)
	output = []; positions = defaultdict(list); cursor = 0
	# Match plain(): split lines, collapse whitespace and drop empty lines.
	for line in value.splitlines(keepends=True):
		words = list(re.finditer(r'\S+', line))
		if words and output: output.append('\n')
		for i, word in enumerate(words):
			if i: output.append(' ')
			for j in range(word.start(), word.end()):
				owner = labels[cursor+j]
				if owner is not None: positions[owner].append(len(output))
				output.append(line[j])
		cursor += len(line)
	if ''.join(output) != text: raise ValueError('Link offset normalization differs from exported text')
	result = []
	for i, anchor in enumerate(anchors):
		if not positions[i]:
			result.append({'start':None,'length':0})
			continue
		start, end = positions[i][0], positions[i][-1]+1
		if norm(text[start:end]) != norm(anchor.text()): raise ValueError('Link span differs from anchor text')
		result.append({'start':len(text[:start].encode('utf-16-le'))//2,'length':len(text[start:end].encode('utf-16-le'))//2})
	return result


def decode(raw):
	try:
		return raw.decode('utf-8'), 'utf-8'
	except UnicodeDecodeError:
		return raw.decode('cp1252', errors='replace'), 'windows-1252'


def canonical(url):
	p = urlsplit(url)
	return urlunsplit(('http' if p.scheme in ('http', 'https') else p.scheme, p.netloc.lower().replace(':80', ''), p.path, p.query, ''))


def stored_path(site, timestamp, url):
	p = urlsplit(url)
	path = p.path.lstrip('/')
	if p.query:
		q = '__q' + hashlib.sha256(unquote(p.query).encode()).hexdigest()[:12]
		if not path or path.endswith('/'):
			path += q + '/'
		else:
			b = Path(path)
			path = str(b.with_name(b.stem + q + b.suffix)) if b.suffix else path + q
	result = site / str(timestamp) / path
	if result.is_dir():
		result /= 'index.html'
	return result


def date_value(raw, capture=None):
	raw = raw.strip(' []')
	m = re.fullmatch(r"(\d{2})'([A-Za-z]{3})'(\d{4})", raw)
	if m:
		return {'value':f'{m[3]}-{MONTHS[m[2].upper()]:02}-{int(m[1]):02}', 'raw':raw, 'precision':'day', 'basis':'explicit'}
	if re.fullmatch(r'\d{4}-\d\d-\d\d \d\d:\d\d:\d\d', raw):
		return {'value':raw.replace(' ', 'T'), 'raw':raw, 'precision':'second', 'basis':'explicit', 'timezone':None}
	m = re.fullmatch(r'(?:[A-Z]{3} )?([A-Z]{3}) (\d{1,2}), (\d{4})', raw)
	if m and m[1] in MONTHS:
		return {'value':f'{m[3]}-{MONTHS[m[1]]:02}-{int(m[2]):02}', 'raw':raw, 'precision':'day', 'basis':'explicit'}
	m = re.fullmatch(r'([A-Z]{3})(\d{1,2}) (\d\d):(\d\d)', raw)
	if m and capture and m[1] in MONTHS:
		cap = datetime.strptime(capture, '%Y%m%d%H%M%S')
		candidates = []
		for year in (cap.year-1, cap.year):
			try:
				v = datetime(year, MONTHS[m[1]], int(m[2]), int(m[3]), int(m[4]))
				if v <= cap + timedelta(days=1): candidates.append(v)
			except ValueError: pass
		if candidates:
			v = max(candidates)
			return {'value':v.isoformat(timespec='minutes'), 'raw':raw, 'precision':'minute', 'basis':'year_inferred_from_capture', 'timezone':None, 'capture_gap_days':(cap-v).days}
	return {'value':None, 'raw':raw, 'precision':None, 'basis':'unresolved'}


class Builder:
	def __init__(self, root):
		self.root = root
		(self.root/'extracted/text').mkdir(parents=True, exist_ok=True)
		self.sources, self.captures, self.pages, self.issues = [], [], [], []
		self.records = {k:{} for k in ['gossip','adw','i_luv','fsr','sms']}
		self.assets = defaultdict(list)
		self.identities = {}
		self.runs = defaultdict(list)
		self.counts = Counter()
	def write(self, path, obj):
		p = self.root / path; p.parent.mkdir(parents=True, exist_ok=True)
		p.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
	def inventory(self):
		mapping = defaultdict(list)
		for site in sorted((self.root/'websites').iterdir()):
			index = site/'.cdx.json'
			if not index.exists(): continue
			for position, (ts, url) in enumerate(json.loads(index.read_text())):
				p = stored_path(site, ts, url)
				item = {'id':f'capture-{site.name}-{position+1:04}', 'timestamp':str(ts), 'original_url':url, 'index_path':str(index.relative_to(self.root)), 'index_row':position+1, 'local_path':str(p.relative_to(self.root)) if p.is_file() else None}
				self.captures.append(item)
				if p.is_file(): mapping[p].append(item)
				else: self.issues.append({'kind':'indexed_capture_missing', 'capture_id':item['id'], 'url':url})
		for p in sorted((self.root/'websites').rglob('*')):
			if not p.is_file() or p.name.startswith('.'): continue
			raw = p.read_bytes(); rel = str(p.relative_to(self.root)); caps = mapping[p]
			source = {'id':'source-'+digest(rel), 'local_path':rel, 'sha256':hashlib.sha256(raw).hexdigest(), 'bytes':len(raw), 'capture_ids':[c['id'] for c in caps], 'capture_timestamp':p.relative_to(self.root/'websites').parts[1], 'original_urls':sorted({c['original_url'] for c in caps})}
			self.sources.append(source)
			base = (source['original_urls'] or [''])[0]
			if urlsplit(base).path == '/acrid':
				base = base.replace('/acrid', '/acrid/', 1)
				source['base_url_basis'] = 'inferred_directory_slash_from_local_index_and_matching_site_layout'
			else:
				source['base_url_basis'] = 'original_url'
			source['base_url'] = base
			for c in caps: c['source_id'] = source['id']
			for url in source['original_urls']: self.assets[canonical(url)].append(source['id'])
			if not caps: self.issues.append({'kind':'unmapped_file', 'source_id':source['id']})
			if re.search(br'<(?:html|rss)\b', raw[:5000], re.I):
				decoded, encoding = decode(raw); source['encoding'] = encoding
				yield source, decoded
	def media(self, raw, url):
		tree = Tree(raw)
		links = [{'text':norm(a.text()), 'href':a.attrs['href'], 'url':urljoin(url,a.attrs['href'])} for a in tree.root.all('a') if a.attrs.get('href')]
		images = [{'src':n.attrs['src'], 'url':urljoin(url,n.attrs['src']), 'alt':n.attrs.get('alt')} for n in tree.root.all('img') if n.attrs.get('src')]
		return links, images
	def add(self, kind, key, fields, source, fragment, locator):
		if kind=='adw':
			fields['phrase_raw']=fields['phrase']
			award=re.search(r'\s*\[Ausdruck des Jahres (\d{4})\]',fields['phrase'])
			fields['award_years']=[int(award[1])] if award else []
			if award: fields['phrase']=fields['phrase'][:award.start()].strip()
			key=f'{fields["year"]}/{fields["week"]}:{fields["phrase"]}'
		item_id = kind+'-'+digest(key)
		record = self.records[kind].setdefault(item_id, {'id':item_id, **fields, 'variants':[], 'observations':[]})
		links, images = self.media(fragment, source['base_url'])
		content = {'fields':fields, 'text':plain(fragment), 'html':fragment.strip(), 'links':links, 'images':images}
		# Ignore presentation/whitespace differences, preserve distinct links and image paths.
		semantic = json.dumps([fields, norm(content['text']), [(x['text'],canonical(x['url'])) for x in links], [canonical(x['url']) for x in images]], sort_keys=True, ensure_ascii=False)
		vid = 'variant-'+digest(semantic)
		if not any(v['id']==vid for v in record['variants']): record['variants'].append({'id':vid, **content})
		observation = {'source_id':source['id'], 'variant_id':vid, 'locator':locator}
		if observation not in record['observations']: record['observations'].append(observation)
		self.counts[(source['id'],kind)] += 1
		return record
	def identity(self, author, avatar, source):
		url = canonical(urljoin(source['base_url'], avatar)) if avatar else None
		generic = not url or Path(urlsplit(url).path).name.lower() in {'unknown.jpg','unknown.gif','default.jpg','anonymous.jpg','void.gif'}
		# Anonymous/default pictures do not establish a person identity.
		if generic: return None
		key = 'person-'+digest(url)
		person = self.identities.setdefault(key, {'id':key, 'basis':'shared_nondefault_avatar_url', 'confidence':'inferred', 'avatar_url':url, 'aliases':[], 'source_ids':[]})
		if author not in person['aliases']: person['aliases'].append(author)
		if source['id'] not in person['source_ids']: person['source_ids'].append(source['id'])
		return key
	def sms_html(self, source, tree):
		for i, row in enumerate(tree.root.all('tr')):
			cells = [c for c in row.children if isinstance(c,Node) and c.tag=='td']
			if len(cells)!=2: continue
			imgs = list(cells[0].all('img'))
			spans = list(cells[1].all('span'))
			if not imgs or len(spans)<2: continue
			avatar=imgs[0].attrs.get('src','')
			if '/sms/' not in avatar: continue
			author = norm(spans[0].text()).rstrip(' >')
			stamp = norm(spans[-1].text())
			if not re.fullmatch(r'\[[A-Z]{3}\d{1,2} \d\d:\d\d\]',stamp): continue
			date = date_value(stamp, source['capture_timestamp'])
			fragment = tree.raw[spans[0].outer_end:spans[-1].start].strip()
			person = self.identity(author, avatar, source)
			fields = {'author':author, 'person_id':person, 'avatar_url':canonical(urljoin(source['base_url'],avatar)), 'published':date, 'completeness':'full', 'rss_guids':[]}
			key=json.dumps([date['value'],author,person,norm(plain(fragment))],ensure_ascii=False)
			self.add('sms',key,fields,source,fragment,f'tr[{i+1}]')
		# 2003 board entries predate picture-based profiles.
		for i, p in enumerate(tree.root.all('p')):
			if p.closest('td') and any('/sms/' in n.attrs.get('src','') for n in p.closest('td').all('img')): continue
			spans = list(p.all('span'))
			if len(spans)!=2 or not norm(spans[0].text()).endswith('>'): continue
			stamp=norm(spans[1].text())
			if not re.fullmatch(r'\[[A-Z]{3}\d{1,2} \d\d:\d\d\]',stamp): continue
			# Picture rows have their avatar in the adjacent cell, and were handled above.
			row=p.closest('tr')
			if row and any('/sms/' in n.attrs.get('src','') for n in row.all('img')): continue
			author=norm(spans[0].text()).rstrip(' >'); date=date_value(stamp,source['capture_timestamp'])
			fragment=tree.raw[spans[0].outer_end:spans[1].start].strip()
			fields={'author':author,'person_id':None,'avatar_url':None,'published':date,'completeness':'full','rss_guids':[]}
			self.add('sms',json.dumps([date['value'],author,None,norm(plain(fragment))],ensure_ascii=False),fields,source,fragment,f'p[{i+1}] legacy SMS')
	def adw(self, source, tree):
		rows = list(tree.root.all('tr'))
		for i,row in enumerate(rows):
			cells=[c for c in row.children if isinstance(c,Node) and c.tag=='td']
			values=[norm(c.text()) for c in cells]
			if len(values)==4 and re.fullmatch(r'\d{0,2}',values[2]) and re.fullmatch(r'\d{4}',values[3]) and values[0]:
				explanation = None
				if i+1<len(rows):
					nextcells=[c for c in rows[i+1].children if isinstance(c,Node) and c.tag=='td']
					if len(nextcells)==1 and nextcells[0].attrs.get('colspan')=='4': explanation=plain(tree.html(nextcells[0])) or None
				fields={'phrase':values[0].strip('"'), 'submitted_by':values[1] or None, 'week':int(values[2]) if values[2] else None, 'year':int(values[3]), 'explanation':explanation, 'published':None, 'week_convention':'as_printed'}
				fragment=tree.outer(row)+(tree.outer(rows[i+1]) if explanation else '')
				self.add('adw',f'{fields["year"]}/{fields["week"]}:{fields["phrase"]}',fields,source,fragment,f'tr[{i+1}]')
		# Current ADW cards provide weeks beyond the final available archive page.
		for i, table in enumerate(tree.root.all('table')):
			if not any(n.attrs.get('alt')=='woche' for n in table.all('img')): continue
			if any(True for _ in table.all('table')): continue
			cells=list(table.all('td')); vals=[norm(c.text()) for c in cells]
			week=next((v for v in vals if re.fullmatch(r'\d{1,2}/\d{4}',v)),None)
			bold=next(table.all('b'),None)
			if not week or not bold: continue
			w,y=map(int,week.split('/')); sender=vals[vals.index(week)-1]
			explanation=None
			for j,c in enumerate(cells):
				if any(n.attrs.get('alt')=='erklaerung' for n in c.all('img')) and j+1<len(cells): explanation=plain(tree.html(cells[j+1])) or None
			phrase=norm(bold.text()).strip('"')
			fields={'phrase':phrase,'submitted_by':sender or None,'week':w,'year':y,'explanation':explanation,'published':None,'week_convention':'as_printed'}
			self.add('adw',f'{y}/{w}:{phrase}',fields,source,tree.outer(table),f'table[{i+1}] current ADW')
	def luv(self, source, tree):
		for i,img in enumerate(tree.root.all('img')):
			if not re.search(r'/luv/\d+\.',img.attrs.get('src','')): continue
			container=img.closest('table')
			# Homepage uses a centered image and paragraph inside .smallbox.
			n=img.parent
			while n:
				if n.tag=='div' and any(x in n.attrs.get('class','').split() for x in ['smallbox','inbox']):
					if container is None or container.start<n.start: container=n
					break
				n=n.parent
			if not container: continue
			bold=next(container.all('b'),None)
			if not bold: continue
			title=norm(bold.text()).rstrip('.')
			if len(title)>120: continue
			fragment=tree.html(container)
			fragment=re.split(r'R(?:&uuml;|ü)ckblick im',fragment)[0]
			fields={'title':title,'author':None,'author_attribution':'David Grünbeck, site ownership; unsigned entry','published':None}
			self.add('i_luv',title.casefold(),fields,source,fragment,f'img[{i+1}] /luv/')
	def gossip(self, source, raw):
		section=re.search(r'<!--\s*## gossip.*?-->(.*?)(?=<!--\s*##|\Z)',raw,re.S|re.I)
		if not section: return
		s=section[1]
		pattern=r'<p\b[^>]*>\s*((?:\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)|(?:[A-Z]{3} [A-Z]{3} \d{1,2}, \d{4}))\s*</p>'
		starts=list(re.finditer(pattern,s))
		for i,m in enumerate(starts):
			fragment=s[m.end():starts[i+1].start() if i+1<len(starts) else len(s)]
			# The outer section closes after the final entry; trim only closing wrappers.
			fragment=re.sub(r'(?:\s*</div>|\s*<br\s*/?>|\s*<!--.*?-->)+\s*$','',fragment,flags=re.S)
			title=None
			titlematch=re.match(r'\s*<p\b[^>]*font-size:14pt[^>]*>(.*?)</p>',fragment,re.S)
			if titlematch: title=plain(titlematch[1]);fragment=fragment[titlematch.end():]
			authors=re.findall(r'\[\*[^\]\n]+\]',plain(fragment))
			date=date_value(m[1])
			fields={'title':title,'author':authors[-1] if authors else None,'published':date}
			self.add('gossip',json.dumps([date['value'],title]),fields,source,fragment,f'gossip dated block {i+1}')
	def legacy(self, source, tree):
		for img in tree.root.all('img'):
			name=img.attrs.get('src','')
			if 'tit_hme_gossip.gif' in name:
				table=img.closest('table'); box=next(table.all('div'),None)
				if not box: continue
				s=tree.html(box); starts=list(re.finditer(r"<b>(\d{2}'[A-Za-z]{3}'\d{4})</b>",s))
				for i,m in enumerate(starts):
					fragment=s[m.end():starts[i+1].start() if i+1<len(starts) else len(s)]
					titlematch=re.match(r'\s*<p[^>]*font-size:14pt[^>]*>(.*?)</p>',fragment,re.S)
					title=plain(titlematch[1]) if titlematch else None
					if titlematch: fragment=fragment[titlematch.end():]
					date=date_value(m[1]); authors=re.findall(r'\[\*[^\]\n]+\]',plain(fragment))
					self.add('gossip',json.dumps([date['value'],title]),{'title':title,'author':authors[-1] if authors else None,'published':date},source,fragment,f'legacy gossip block {i+1}')
			if 'tit_hme_ausdruck.gif' in name:
				table=img.closest('table'); raw=tree.html(table)
				m=re.search(r'Kalenderwoche (\d+)/(\d+):.*?<b>"(.*?)"</b>',raw,re.S)
				if m:
					phrase=plain(m[3]);w=int(m[1]);y=int(m[2])
					fields={'phrase':phrase,'submitted_by':None,'week':w,'year':y,'explanation':None,'published':None,'week_convention':'as_printed'}
					self.add('adw',f'{y}/{w}:{phrase}',fields,source,m[0],'legacy current ADW')
			m=re.search(r'tit_rmn_roman([12])\.gif',name)
			if m:
				run=int(m[1]);table=img.closest('table');box=next(table.all('div'),None)
				if not box: continue
				stamp=re.search(r"ABGESCHLOSSEN\.\s*\|\s*(\d\d)'(\d\d)'(\d{4})-(\d\d)'(\d\d)'(\d{4})",box.text())
				if stamp:
					self.runs[run].append({'source_id':source['id'],'status':'completed_as_printed','start_date':f'{stamp[3]}-{stamp[2]}-{stamp[1]}','end_date':f'{stamp[6]}-{stamp[5]}-{stamp[4]}','raw':stamp[0]})
				seq=0;pending=[]
				for p in box.all('p'):
					if run==1:
						italics=list(p.all('i'))
						if italics:
							seq+=1;self.add_fsr(source,run,seq,norm(italics[-1].text()).strip('()'),tree.raw[p.inner:italics[-1].start],False)
					elif 'text-align:right' in p.attrs.get('style','').replace(' ',''):
						seq+=1;self.add_fsr(source,run,seq,norm(p.text()),''.join(pending),False);pending=[]
					else: pending.append(tree.outer(p))
	def fsr(self, source, tree, page):
		if not re.fullmatch(r'fsr[1-5]',page): return
		run=int(page[-1]); proposals=run==5 and 'OPENER VORSCHLAEGE' in ''.join(n.attrs.get('alt','') for n in tree.root.all('img'))
		boxes=[n for n in tree.root.all('div') if n.attrs.get('class')=='smallbox']
		if len(boxes)<2: return
		box=boxes[1]; seq=0
		if run==5:
			self.runs[5].append({'source_id':source['id'],'schedule_text':plain(tree.html(boxes[0])),'basis':'printed_schedule_not_entry_publication_dates'})
		if run==1:
			for p in box.all('p'):
				italics=list(p.all('i'))
				if not italics: continue
				author=norm(italics[-1].text()).strip('()')
				fragment=tree.raw[p.inner:italics[-1].start];seq+=1
				self.add_fsr(source,run,seq,author,fragment,False)
		elif run in (2,3):
			pending=[]
			for p in box.all('p'):
				if 'text-align:right' in p.attrs.get('style','').replace(' ',''):
					seq+=1; author=norm(p.text())
					self.add_fsr(source,run,seq,author,''.join(pending),False);pending=[]
				else: pending.append(tree.outer(p))
			if any(plain(p) for p in pending): self.issues.append({'kind':'fsr_unattributed_tail','source_id':source['id'],'run':run,'html':''.join(pending)})
		else:
			for cell in box.all('td'):
				ps=list(cell.all('p'))
				if len(ps)<2: continue
				if 'text-align:right' not in ps[-1].attrs.get('style','').replace(' ',''): continue
				seq+=1
				self.add_fsr(source,run,seq,norm(ps[-1].text()),''.join(tree.outer(p) for p in ps[:-1]),proposals)
	def add_fsr(self, source, run, seq, author, fragment, proposal):
		fields={'run':run, 'sequence':seq, 'entry_type':'opener_proposal' if proposal else 'story', 'author':author, 'published':None}
		self.add('fsr',f'{run}:{fields["entry_type"]}:{seq}',fields,source,fragment,f'FSR {run} {fields["entry_type"]} {seq}')
	def rss(self, source, raw):
		# Some feeds use HTML entities invalid in XML. Convert only those entities
		# to numeric references; preserve the original source bytes and CDATA.
		fixed=re.sub(r'&([A-Za-z][A-Za-z0-9]+);',lambda m: ''.join('&#'+str(ord(c))+';' for c in unescape(m[0])) if m[1] not in {'amp','lt','gt','quot','apos'} and unescape(m[0])!=m[0] else m[0],raw)
		try: root=ET.fromstring(fixed)
		except ET.ParseError as e:
			self.issues.append({'kind':'rss_parse_error','source_id':source['id'],'error':str(e)});return
		for i,item in enumerate(root.findall('./channel/item')):
			title=item.findtext('title','');guid=item.findtext('guid');stamp=item.findtext('pubDate')
			encoded=item.findtext('{http://purl.org/rss/1.0/modules/content/}encoded')
			avatar=None
			if encoded:
				t=Tree(encoded);imgs=list(t.root.all('img')); avatar=imgs[0].attrs.get('src') if imgs else None
				spans=list(t.root.all('span')); fragment=t.html(spans[-1]) if spans else encoded;author=title
			else:
				author,_,fragment=title.partition(': ')
			when=parsedate_to_datetime(stamp)
			date={'value':when.isoformat(), 'raw':stamp, 'precision':'second', 'basis':'explicit_rss', 'timezone':when.strftime('%z')}
			person=self.identity(author,avatar,source)
			fields={'author':author,'person_id':person,'avatar_url':canonical(avatar) if avatar else None,'published':date,'completeness':'excerpt' if plain(fragment).endswith('...') else 'feed_text','rss_guids':[guid] if guid else []}
			matches=[]; msg=norm(plain(fragment)); prefix=msg[:-3].rstrip() if msg.endswith('...') else msg
			for record in self.records['sms'].values():
				if record['author']!=author: continue
				if (record['published']['value'] or '')[:16]!=when.isoformat()[:16]: continue
				if any(norm(v['text']).startswith(prefix) or prefix.startswith(norm(v['text']).rstrip('.')) for v in record['variants']): matches.append(record)
			if len(matches)==1:
				record=matches[0]
				# Reuse the existing record ID; preserve the feed as a separate variant.
				key='rss-temp:'+str(guid)
				temp=self.add('sms',key,fields,source,fragment,f'RSS item {i+1}')
				record['variants'].extend(v for v in temp['variants'] if v['id'] not in {a['id'] for a in record['variants']})
				record['observations'].extend(o for o in temp['observations'] if o not in record['observations'])
				record['rss_guids']=sorted(set(record['rss_guids']+fields['rss_guids']))
				record['published']=date
				if not record['person_id'] and person: record['person_id']=person;record['avatar_url']=fields['avatar_url']
				del self.records['sms'][temp['id']]
			else:
				self.add('sms','rss:'+str(guid),fields,source,fragment,f'RSS item {i+1}')
	def run(self):
		pages=list(self.inventory())
		# Parse full pages first so RSS excerpts can be matched to complete SMS posts.
		for source, raw in pages:
			tree=Tree(raw);url=(source['original_urls'] or [''])[0]
			page=dict(re.findall(r'(\w+)=([^&]*)',urlsplit(url).query)).get('page','')
			title=next(tree.root.all('title'),None)
			kind='rss' if '<rss ' in raw[:500] else 'html'
			if 'Zugriff verweigert!' in raw or '<h2>Error 403</h2>' in raw: kind='access_denied'
			elif title and 'Wayback Machine' in norm(title.text()): kind='archive_error'
			elif list(tree.root.all('frame')): kind='frameset'
			textpath=f'extracted/text/{source["id"]}.txt'
			(self.root/textpath).write_text(plain(raw),encoding='utf-8')
			self.pages.append({'source_id':source['id'],'title':norm(title.text()) if title else None,'kind':kind,'page_parameter':page,'text_path':textpath})
			if kind=='html':
				self.sms_html(source,tree);self.adw(source,tree);self.luv(source,tree);self.gossip(source,raw);self.fsr(source,tree,page);self.legacy(source,tree)
		for source,raw in pages:
			if '<rss ' in raw[:500]: self.rss(source,raw)
		self.finish()
	def luv_order(self, records, source_map):
		# Reconcile archive display order, preferring the latest page's ordering.
		pages=sorted((p for p in self.pages if p['kind']=='html' and p['page_parameter']=='luv'),key=lambda p:(source_map[p['source_id']]['capture_timestamp'],p['source_id']),reverse=True)
		ordered=[];insertions=[];base_source=None
		for page in pages:
			sid=page['source_id']
			positions=sorted((int(re.search(r'img\[(\d+)\]',o['locator'])[1]),r['id']) for r in records.values() for o in r['observations'] if o['source_id']==sid)
			ids=list(dict.fromkeys(rid for _,rid in positions))
			if not ids: continue
			if not ordered:
				ordered=ids; base_source=sid; continue
			previous=None
			for rid in ids:
				if rid not in ordered:
					index=ordered.index(previous)+1 if previous else 0
					ordered.insert(index,rid)
					insertions.append({'id':rid,'source_id':sid,'after_id_in_original_order':previous})
				previous=rid
		missing=set(records)-set(ordered)
		if missing: raise ValueError(f'I LUV entries missing from archive pages: {sorted(missing)}')
		ordered.reverse()
		self.write('reports/i-luv-order.json',{'base_source_id':base_source,'direction':'Reverse archive display order, starting with Schaumseifenspender; not confirmed publication chronology.','legacy_placement':'Older-only entries inserted after their preceding neighbor in the older archive before reversing; relative placement is inferred.','legacy_insertions':insertions,'entry_ids':ordered})
		return ordered
	def finish(self):
		source_map={s['id']:s for s in self.sources}
		export_counts={}
		alias_people=defaultdict(set)
		for person in self.identities.values():
			for alias in person['aliases']: alias_people[alias.casefold()].add(person['id'])
		# Earlier ADW lists omit week numbers. Merge only an exact phrase/year
		# with a single dated counterpart, retaining both source observations.
		for r in list(self.records['adw'].values()):
			if r['week'] is not None: continue
			matches=[s for s in self.records['adw'].values() if s['week'] is not None and (s['year'],s['phrase'])==(r['year'],r['phrase'])]
			if len(matches)==1:
				target=matches[0];target['variants'].extend(r['variants']);target['observations'].extend(r['observations'])
				del self.records['adw'][r['id']]
		for kind,records in self.records.items():
			for r in records.values():
				observed=sorted(source_map[o['source_id']]['capture_timestamp'] for o in r['observations'])
				r['first_observed_capture'],r['last_observed_capture']=observed[0],observed[-1]
				# Prefer full text, then longer text. All competing variants remain available.
				preferred=max(r['variants'],key=lambda v:(v['fields'].get('completeness')=='full',len(v['text'])))
				if kind=='adw':
					preferred=max(r['variants'],key=lambda v:(v['fields']['week'] is not None,bool(v['fields']['explanation']),len(v['text'])))
					r.update(preferred['fields'])
					r['award_years']=sorted({year for v in r['variants'] for year in v['fields']['award_years']})
				r['preferred_variant_id']=preferred['id'];r['text']=preferred['text'];r['html']=preferred['html'];r['links']=preferred['links'];r['images']=preferred['images']
				for v in r['variants']:
					for img in v['images']: img['asset_source_ids']=self.assets.get(canonical(img['url']),[])
				if kind=='sms': r['identity_status']='avatar_group' if r['person_id'] else 'unresolved'
			key=(lambda r:(r['year'],r['week'] or 99,r['phrase'])) if kind=='adw' else (lambda r:(r['run'],r['entry_type']!='story',r['sequence'])) if kind=='fsr' else (lambda r:((r.get('published') or {}).get('value') or '9999',r['id']))
			output=sorted(records.values(),key=key)
			if kind=='gossip':
				compact=[]
				for r in output:
					item={'id':r['id'],'title':r['title'],'author':r['author'],'published':{k:r['published'][k] for k in ('value','raw')} if r['published'] else None,'text':r['text']}
					if r['links']:
						spans=link_offsets(r['html'],r['text'])
						item['links']=[{**{k:link[k] for k in ('text','href','url')},**span} for link,span in zip(r['links'],spans,strict=True)]
					images=[{'src':Path(urlsplit(img['src']).path).name,'alt':img['alt']} for img in r['images'] if Path(urlsplit(img['src']).path).name.lower()!='link.gif']
					if images: item['images']=images
					compact.append(item)
				output=compact
			if kind=='i_luv':
				output=[{'id':rid,'title':records[rid]['title'],'author':'vid','order':i,'text':records[rid]['text'],'images':[{'src':Path(urlsplit(img['src']).path).name,'alt':img['alt']} for img in records[rid]['images']]} for i,rid in enumerate(self.luv_order(records,source_map),1)]
			if kind=='adw':
				output=[{'id':r['id'],'submitted_by':r['submitted_by'],'week':r['week'],'year':r['year'],'explanation':r['explanation'],'published':r['published'],'award_years':r['award_years'],'text':r['phrase']} for r in output]
			if kind=='fsr':
				fields=('id','run','sequence','author','text')
				self.write('data/fsr_proposals.json',[{k:r[k] for k in fields} for r in output if r['entry_type']=='opener_proposal'])
				output=[{k:r[k] for k in fields} for r in output if r['entry_type']=='story']
			if kind=='sms':
				output=[]
				for r in sorted(records.values(),key=key):
					matches=alias_people[r['author'].casefold()]
					person_id=r['person_id'] or (next(iter(matches)) if len(matches)==1 else None)
					output.append({'id':r['id'],'author':r['author'],'person_id':person_id,'published':r['published']['value'],'text':sms_text(r['html'])})
			self.write(f'data/{kind}.json',output)
			export_counts[kind]=len(output)
		people=[]
		for p in sorted(self.identities.values(),key=lambda p:p['id']):
			# Count each deduplicated SMS once, regardless of capture frequency.
			counts=Counter(r['author'] for r in self.records['sms'].values() if r['person_id']==p['id'])
			name=min(p['aliases'],key=lambda alias:(-counts[alias],alias.casefold(),alias))
			people.append({'id':p['id'],'name':name,'avatar_url':Path(urlsplit(p['avatar_url']).path).name,'aliases':sorted(p['aliases'])})
		self.write('data/people.json',people)
		self.write('data/fsr_runs.json',[{'run':i,'metadata_observations':self.runs[i],'entry_ids':[r['id'] for r in sorted(self.records['fsr'].values(),key=lambda r:r['sequence']) if r['run']==i and r['entry_type']=='story'],'opener_proposal_ids':[r['id'] for r in sorted(self.records['fsr'].values(),key=lambda r:r['sequence']) if r['run']==i and r['entry_type']=='opener_proposal']} for i in range(1,6)])
		self.write('data/sources.json',self.sources);self.write('data/captures.json',self.captures)
		for p in self.pages: p['extracted_counts']={k:self.counts[(p['source_id'],k)] for k in self.records if self.counts[(p['source_id'],k)]}
		self.write('reports/pages.json',self.pages);self.write('reports/issues.json',self.issues)
		missing={}
		for kind,records in self.records.items():
			for r in records.values():
				for v in r['variants']:
					for img in v['images']:
						if not img['asset_source_ids']: missing.setdefault(img['url'],set()).add(r['id'])
		self.write('reports/missing-images.json',[{'url':u,'record_ids':sorted(ids)} for u,ids in sorted(missing.items())])
		duplicates=defaultdict(list)
		for s in self.sources: duplicates[s['sha256']].append(s['id'])
		self.write('reports/duplicate-files.json',[{'sha256':h,'source_ids':ids} for h,ids in duplicates.items() if len(ids)>1])
		stats={'schema_version':'1.0.0','source_files':len(self.sources),'indexed_captures':len(self.captures),'mapped_captures':sum(bool(c['local_path']) for c in self.captures),'unique_file_contents':len(duplicates),'page_kinds':dict(Counter(p['kind'] for p in self.pages)),'records':export_counts,'sms_people':len(self.identities),'fsr_story_entries_by_run':dict(Counter(str(r['run']) for r in self.records['fsr'].values() if r['entry_type']=='story')),'fsr_opener_proposals':sum(r['entry_type']=='opener_proposal' for r in self.records['fsr'].values()),'missing_image_urls':len(missing),'issues':dict(Counter(i['kind'] for i in self.issues))}
		self.write('reports/statistics.json',stats);print(json.dumps(stats,ensure_ascii=False,indent=2))
		self.write('data/manifest.json',{'schema_version':'1.0.0','generator':'scripts/build_archive.py','content_files':{k:{'path':f'{k}.json','count':export_counts[k],'schema_ref':f'schema.json#/$defs/{k}'} for k in self.records},'supporting_files':['people.json','fsr_runs.json','fsr_proposals.json','sources.json','captures.json'],'original_root':'websites/','timestamp_policy':'Capture timestamps are observations, never publication dates. See README.md.','html_policy':'Archival unsanitized HTML; sanitize before website rendering.'})

if __name__=='__main__':
	parser=argparse.ArgumentParser();parser.add_argument('--root',type=Path,default=ROOT)
	args=parser.parse_args();Builder(args.root).run()
