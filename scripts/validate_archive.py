#!/usr/bin/env python3
"""Check references, source integrity, dates, ordering and historical fixtures."""
import hashlib
import json
from pathlib import Path
import unittest
from build_archive import date_value, Tree, plain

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
	def test_provenance_and_variants(self):
		for kind,records in self.data.items():
			self.assertEqual(len(records),len({r['id'] for r in records}))
			for r in records:
				variants={v['id']:v for v in r['variants']}
				self.assertEqual(len(variants),len(r['variants']))
				self.assertIn(r['preferred_variant_id'],variants)
				self.assertTrue(r['observations'])
				self.assertEqual(r['text'],plain(r['html']))
				for o in r['observations']:
					self.assertIn(o['source_id'],self.sources)
					self.assertIn(o['variant_id'],variants)
				for v in variants.values():
					for image in v['images']:
						for source in image['asset_source_ids']: self.assertIn(source,self.sources)
	def test_sms_chronology_and_identity(self):
		dates=[r['published']['value'] for r in self.data['sms']]
		self.assertEqual(dates,sorted(dates))
		for r in self.data['sms']:
			if r['person_id']:
				self.assertIn(r['author'],self.people[r['person_id']]['aliases'])
		for p in self.people.values():
			self.assertNotIn('unknown.',p['avatar_url'])
			self.assertTrue(p['post_ids'])
		max_profile=next(p for p in self.people.values() if p['avatar_url'].endswith('/max.jpg'))
		self.assertEqual(set(max_profile['aliases']),{'max','maz',"taktlos'max"})
	def test_adw_legacy_and_awards(self):
		a=self.data['adw']
		self.assertEqual(sum(r['year']==2001 for r in a),17)
		self.assertEqual(sum(r['year']==2002 for r in a),28)
		z=next(r for r in a if r['phrase']=='Zwick-Mühle')
		self.assertEqual((z['year'],z['week']),(2002,27))
		self.assertTrue(any(v['fields']['week'] is None for v in z['variants']))
		r=next(r for r in a if r['phrase']=='Studenten-BILD')
		self.assertEqual(r['award_years'],[2007])
		self.assertTrue(any(not v['fields']['award_years'] for v in r['variants']))
		for r in a:
			self.assertTrue(r['week'] is None or 1<=r['week']<=53)
			self.assertIsNone(r['published'])
	def test_fsr_order_and_proposals(self):
		for run,count in {1:41,2:24,3:21,4:26,5:13}.items():
			rows=[r for r in self.data['fsr'] if r['run']==run and r['entry_type']=='story']
			self.assertEqual([r['sequence'] for r in rows],list(range(1,count+1)))
			self.assertTrue(all(r['author'] and r['text'] for r in rows))
		first=next(r for r in self.data['fsr'] if r['run']==3 and r['sequence']==1)
		self.assertIn('Seth Mantis',first['text'])
		self.assertIn('Sein Held sollte',first['text'])
		proposals=[r for r in self.data['fsr'] if r['entry_type']=='opener_proposal']
		self.assertEqual(len(proposals),6)
		self.assertTrue(all(r['run']==5 for r in proposals))
	def test_page_coverage_fixtures(self):
		pages=read('reports/pages.json')
		for stamp,kind,minimum in [('20050409183639','sms',109),('20030130083335','sms',9),('20020716201648','gossip',4),('20080616060000','adw',323)]:
			page=next(p for p in pages if self.sources[p['source_id']]['capture_timestamp']==stamp and kind in p['extracted_counts'])
			self.assertGreaterEqual(page['extracted_counts'][kind],minimum)
		for p in pages:
			if p['kind'] in ['archive_error','access_denied','frameset']: self.assertFalse(p['extracted_counts'])
		feeds={p['source_id'] for p in pages if p['kind']=='rss'}
		used={o['source_id'] for r in self.data['sms'] for o in r['observations']}
		self.assertTrue(feeds<=used)
		self.assertEqual(sum(bool(r['rss_guids']) for r in self.data['sms']),25)
	def test_gossip_and_luv(self):
		first=self.data['gossip'][0]
		self.assertEqual(first['published']['value'],'2002-06-16')
		self.assertEqual(first['title'],'Oohwee!')
		self.assertIn('M-Audio',first['text'])
		self.assertTrue(first['links'])
		n=next(r for r in self.data['i_luv'] if r['title']=='Nachtfahrt')
		self.assertEqual(len({v['text'] for v in n['variants']}),2)
	def test_date_rollover_and_paragraphs(self):
		self.assertEqual(date_value('DEC31 23:59','20050101010000')['value'],'2004-12-31T23:59')
		self.assertEqual(date_value('JAN01 01:00','20050101010000')['basis'],'year_inferred_from_capture')
		self.assertEqual(plain('<p>ä &amp; <b>Ö</b></p><p>zwei<br>drei</p>'),'ä & Ö\nzwei\ndrei')

if __name__=='__main__':
	unittest.main(verbosity=2)
