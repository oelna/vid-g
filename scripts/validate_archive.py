#!/usr/bin/env python3
"""Check references, source integrity, dates, ordering and historical fixtures."""
import hashlib
import json
from pathlib import Path
import unittest
from build_archive import date_value, Tree, plain, sms_text, link_offsets

ROOT=Path(__file__).resolve().parents[1]
def read(name):
	return json.loads((ROOT/name).read_text())

class ArchiveTests(unittest.TestCase):
	@classmethod
	def setUpClass(cls):
		cls.data={k:read(f'data/{k}.json') for k in ['gossip','adw','i_luv','fsr','sms']}
		cls.sources={s['id']:s for s in read('data/sources.json')}
		cls.people={p['id']:p for p in read('data/people.json')}
	def test_original_bytes_unchanged(self):
		for s in self.sources.values():
			self.assertEqual(hashlib.sha256((ROOT/s['local_path']).read_bytes()).hexdigest(),s['sha256'])
	def test_every_index_row_preserved(self):
		expected=sum(len(json.loads(p.read_text())) for p in (ROOT/'websites').glob('*/.cdx.json'))
		self.assertEqual(len(read('data/captures.json')),expected)
		for c in read('data/captures.json'):
			if c['local_path']: self.assertIn(c['source_id'],self.sources)
	def test_unique_ids_and_manifest_counts(self):
		for kind,records in self.data.items():
			self.assertEqual(len(records),len({r['id'] for r in records}))
			self.assertEqual(read('data/manifest.json')['content_files'][kind]['count'],len(records))
	def test_sms_chronology_and_identity(self):
		dates=[r['published'] for r in self.data['sms']]
		self.assertEqual(dates,sorted(dates))
		for r in self.data['sms']:
			self.assertEqual(set(r),{'id','author','person_id','published','text'})
			if r['person_id']:
				self.assertIn(r['author'].casefold(),[alias.casefold() for alias in self.people[r['person_id']]['aliases']])
		for p in self.people.values():
			self.assertNotIn('unknown.',p['avatar_url'])
			self.assertEqual(set(p),{'id','name','avatar_url','aliases'})
			self.assertEqual(p['avatar_url'],Path(p['avatar_url']).name)
			authors=[r['author'] for r in self.data['sms'] if r['person_id']==p['id']]
			self.assertTrue(authors)
			self.assertEqual(authors.count(p['name']),max(authors.count(alias) for alias in p['aliases']))
		max_profile=next(p for p in self.people.values() if p['avatar_url']=='max.jpg')
		self.assertEqual(set(max_profile['aliases']),{'max','maz',"taktlos'max"})
	def test_adw_legacy_and_awards(self):
		a=self.data['adw']
		self.assertEqual(len(a),329)
		self.assertEqual(a[0],{'id':'adw-60e0790e67951615e246','submitted_by':None,'week':None,'year':2001,'explanation':None,'published':None,'award_years':[],'text':'Bastard'})
		self.assertEqual(sum(r['year']==2001 for r in a),17)
		self.assertEqual(sum(r['year']==2002 for r in a),28)
		z=next(r for r in a if r['text']=='Zwick-Mühle')
		self.assertEqual((z['year'],z['week']),(2002,27))
		r=next(r for r in a if r['text']=='Studenten-BILD')
		self.assertEqual(r['award_years'],[2007])
		for r in a:
			self.assertEqual(set(r),{'id','submitted_by','week','year','explanation','published','award_years','text'})
			self.assertTrue(r['week'] is None or 1<=r['week']<=53)
			self.assertIsNone(r['published'])
	def test_fsr_order_and_proposals(self):
		self.assertEqual(len(self.data['fsr']),125)
		for run,count in {1:41,2:24,3:21,4:26,5:13}.items():
			rows=[r for r in self.data['fsr'] if r['run']==run]
			self.assertEqual([r['sequence'] for r in rows],list(range(1,count+1)))
			self.assertTrue(all(r['author'] and r['text'] for r in rows))
		first=next(r for r in self.data['fsr'] if r['run']==3 and r['sequence']==1)
		self.assertIn('Seth Mantis',first['text'])
		self.assertIn('Sein Held sollte',first['text'])
		proposals=read('data/fsr_proposals.json')
		self.assertEqual(len(proposals),6)
		self.assertTrue(all(r['run']==5 for r in proposals))
		for r in self.data['fsr']+proposals:
			self.assertEqual(set(r),{'id','run','sequence','author','text'})
		story_ids={r['id'] for r in self.data['fsr']}
		proposal_ids={r['id'] for r in proposals}
		self.assertFalse(story_ids & proposal_ids)
		for run in read('data/fsr_runs.json'):
			self.assertEqual(run['entry_ids'],[r['id'] for r in self.data['fsr'] if r['run']==run['run']])
			self.assertEqual(run['opener_proposal_ids'],[r['id'] for r in proposals if r['run']==run['run']])
		self.assertEqual(read('data/manifest.json')['content_files']['fsr']['count'],125)
	def test_page_coverage_fixtures(self):
		pages=read('reports/pages.json')
		for stamp,kind,minimum in [('20050409183639','sms',109),('20030130083335','sms',9),('20020716201648','gossip',4),('20080616060000','adw',323)]:
			page=next(p for p in pages if self.sources[p['source_id']]['capture_timestamp']==stamp and kind in p['extracted_counts'])
			self.assertGreaterEqual(page['extracted_counts'][kind],minimum)
		for p in pages:
			if p['kind'] in ['archive_error','access_denied','frameset']: self.assertFalse(p['extracted_counts'])
		feeds=[p for p in pages if p['kind']=='rss']
		self.assertEqual(len(feeds),9)
		self.assertTrue(all(p['extracted_counts'].get('sms',0)>0 for p in feeds))
		self.assertEqual(sum('+' in r['published'] for r in self.data['sms']),25)
	def test_sms_plain_text_urls(self):
		self.assertEqual(len(self.data['sms']),292)
		self.assertEqual(self.data['sms'][0],{'id':'sms-f5c5c9e83870b696c86b','author':'NESCHATT','person_id':'person-f42032dddd3b263fb309','published':'2003-01-21T23:39','text':'er meint eher die playgirl'})
		self.assertEqual(sms_text('LINK bleibt, <a href="http://example.com/?a=1&amp;b=2">LINK</a><br>Gr&uuml;&szlig;e &amp; <a href="https://example.org/">LINK</a>'), 'LINK bleibt, http://example.com/?a=1&b=2\nGrüße & https://example.org/')
		self.assertTrue(any('http://www.titanic-magazin.de/archiv/0905/democrazy1.php' in r['text'] for r in self.data['sms']))
	def test_gossip_and_luv(self):
		first=self.data['gossip'][0]
		self.assertEqual(first['published']['value'],'2002-06-16')
		self.assertEqual(first['title'],'Oohwee!')
		self.assertIn('M-Audio',first['text'])
		self.assertTrue(first['links'])
		gossip=self.data['gossip']
		self.assertEqual(len(gossip),42)
		self.assertEqual([r['published']['value'] for r in gossip],sorted(r['published']['value'] for r in gossip))
		self.assertEqual(first['published'],{'value':'2002-06-16','raw':"16'Jun'2002"})
		self.assertEqual(first['images'],[{'src':'delta44.jpg','alt':None}])
		for r in gossip:
			self.assertEqual(set(r)-{'links','images'},{'id','title','author','published','text'})
			self.assertEqual(set(r['published']),{'value','raw'})
			for key in ('links','images'):
				if key in r: self.assertTrue(r[key])
			for link in r.get('links',[]):
				self.assertEqual(set(link),{'text','href','url','start','length'})
				if link['start'] is None:
					self.assertEqual((link['text'],link['length']),('',0))
				else:
					encoded=r['text'].encode('utf-16-le')
					self.assertEqual(encoded[2*link['start']:2*(link['start']+link['length'])].decode('utf-16-le'),link['text'])
			for image in r.get('images',[]):
				self.assertEqual(set(image),{'src','alt'})
				self.assertEqual(image['src'],Path(image['src']).name)
				self.assertNotEqual(image['src'].lower(),'link.gif')
		luv=self.data['i_luv']
		self.assertEqual([r['order'] for r in luv],list(range(1,23)))
		self.assertEqual([r['title'] for r in luv],['Schaumseifenspender','OEG V6','Kokosduschgel','Laugenbrötchen','Kapuzenpullis','Zeichen 282','Lichterketten','Bauwerke, die die Natur in die Knie zwingen','Tracker','Helligkeit bis in den späten Abend','Balkon/Dachterrasse','Katzen','Achterbahnen','Deckenventilator','Axe Inca','Links, the cat','Motorrad','Ali G','oelna.de v11','Nachtfahrt','Videoabend','Schokoplätzchen'])
		for r in luv:
			self.assertEqual(set(r),{'id','title','author','order','text','images'})
			self.assertEqual(r['author'],'vid')
			for image in r['images']:
				self.assertEqual(set(image),{'src','alt'})
				self.assertEqual(image['src'],Path(image['src']).name)
	def test_link_offsets(self):
		raw='<p>😀 same <a href="one">same</a> &amp; <a href="two">  <b>same</b>   again </a> same</p><p><a href="image"><img src="x.jpg"></a><a href="three">next<br>line</a></p>'
		text=plain(raw)
		self.assertEqual(text,'😀 same same & same again same\nnext\nline')
		self.assertEqual(link_offsets(raw,text),[{'start':8,'length':4},{'start':15,'length':10},{'start':None,'length':0},{'start':31,'length':9}])
		gut=next(r for r in self.data['gossip'] if r['title']=='Gut')
		links=[link for link in gut['links'] if link['text']=='diesem']
		self.assertEqual(len(links),2)
		self.assertNotEqual(links[0]['start'],links[1]['start'])
		self.assertNotEqual(links[0]['url'],links[1]['url'])
	def test_date_rollover_and_paragraphs(self):
		self.assertEqual(date_value('DEC31 23:59','20050101010000')['value'],'2004-12-31T23:59')
		self.assertEqual(date_value('JAN01 01:00','20050101010000')['basis'],'year_inferred_from_capture')
		self.assertEqual(plain('<p>ä &amp; <b>Ö</b></p><p>zwei<br>drei</p>'),'ä & Ö\nzwei\ndrei')

if __name__=='__main__':
	unittest.main(verbosity=2)
