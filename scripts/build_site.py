#!/usr/bin/env python3
"""Build the static HTML5 draft and its small public asset catalogue."""
import json
import re
from html import escape
from pathlib import Path
from build_archive import Tree, decode, plain

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / 'assets/site'
SITE.mkdir(parents=True, exist_ok=True)


def section(title, content, tag='h2', id=None):
	ident = id or title.lower().replace(' ', '-')
	return f'<section class="panel" aria-labelledby="{ident}-title"><header class="section-heading"><{tag} id="{ident}-title">{title}</{tag}></header>{content}</section>'


def feed(kind, size, run=None):
	return f'''<div class="feed" data-feed="{kind}" data-size="{size}"{f' data-run="{run}"' if run else ''} aria-busy="true">
	<p class="load-status" role="status">Beiträge werden geladen …</p>
</div>'''


def form(kind):
	if kind == 'sms':
		legend, fields = 'SMS schreiben', [('message','Nachricht','textarea'),('name','Name','text'),('pimp','Pimp-Code (optional)','password')]
	elif kind == 'adw':
		legend, fields = 'Ausdruck vorschlagen', [('phrase','Ausdruck','text'),('explanation','Erklärung (optional)','text'),('name','Einsender (optional)','text')]
	else:
		legend, fields = 'Nachricht an vid', [('message','Nachricht','textarea'),('name','Name (optional)','text'),('email','E-Mail (optional)','email')]
	inputs = []
	for name, label, type in fields:
		field_id = f'{kind}-{name}'
		control = f'<textarea id="{field_id}" name="{name}" rows="3" disabled></textarea>' if type == 'textarea' else f'<input id="{field_id}" name="{name}" type="{type}" disabled>'
		inputs.append(f'<label for="{field_id}">{label}{control}</label>')
	return f'''<form class="archive-form" aria-describedby="{kind}-form-note">
	<p class="form-note" id="{kind}-form-note">Archivansicht · Das Formular ist derzeit deaktiviert.</p>
	<fieldset disabled><legend>{legend}</legend>{''.join(inputs)}<button type="button" disabled>Senden</button></fieldset>
</form>'''


def run_nav(current=None):
	return '<nav class="run-nav" aria-label="Fortsetzungsromane"><ul>' + ''.join(f'<li><a href="fsr{i}.html"{chr(32)+"aria-current=\"page\"" if i == current else ""}>FSR #{i}</a></li>' for i in range(1,6)) + '</ul></nav>'


def shell(slug, title, content, group=None, home=False):
	primary = [('index','Home'),('fsr','Roman'),('gfx','Grafik'),('sph','Stuph')]
	secondary = [('gossip','Gossip'),('adw','ADW'),('luv','I LUV'),('sms','SMS'),('contax','Kontakt')]
	def nav(items):
		return ''.join(f'<li><a href="{key}.html"'+(' aria-current="page"' if key == slug else ' class="active-group"' if key == group else '')+f'>{label}</a></li>' for key,label in items)
	return f'''<!doctype html>
<html lang="de">
<head>
	<meta charset="utf-8">
	<meta name="viewport" content="width=device-width, initial-scale=1">
	<meta name="description" content="vid’s personal page – Gossip, Ausdruck der Woche, I LUV und die Fortsetzungsromane im Archiv.">
	<title>{escape(title)} · vid-g.com</title>
	<link rel="stylesheet" href="assets/site/style.css">
	<link rel="preload" href="assets/fonts/MicrogrammaEFOP-BoldExt.woff2" as="font" type="font/woff2" crossorigin>
	<script type="module" src="assets/site/app.js"></script>
</head>
<body data-page="{slug}">
	<a class="skip-link" href="#content">Zum Inhalt</a>
	<div class="site-shell">
		<header class="site-header">
			<p class="site-kicker">vid’s personal page <span>· Estd. 1982</span></p>
			<a class="wordmark" href="index.html" aria-label="vid-g.com – Startseite">vid-g.com<span aria-hidden="true">_</span></a>
			<nav class="main-nav" aria-label="Hauptnavigation"><ul>{nav(primary)}</ul></nav>
			<nav class="archive-nav" aria-label="Archive"><ul>{nav(secondary)}</ul></nav>
			<div class="site-status"><span>Persönliches. Gemeinschaftliches. Gesammeltes.</span><span>Das Archiv</span></div>
		</header>
		<main id="content" class="{'home-layout' if home else 'page-content'}" tabindex="-1">
{content}
		</main>
		<noscript><p class="notice">Bitte aktiviere JavaScript, um die archivierten Beiträge zu lesen. Die Navigation und Downloads funktionieren auch ohne JavaScript.</p></noscript>
		<footer class="site-footer"><span>Estd. 1982 · David Grünbeck</span><a href="index.html">Home</a><a href="contax.html">Kontakt</a><a href="#content">Nach oben ↑</a></footer>
	</div>
</body>
</html>
'''


def main():
	paths = sorted(p.relative_to(ROOT).as_posix() for folder in ('grafik','download','adwerk') for p in (ROOT/'assets'/folder).rglob('*') if p.is_file() and not p.name.startswith('.'))
	(SITE/'catalog.json').write_text(json.dumps({'paths':paths},ensure_ascii=False,indent=2)+'\n')
	pages = {}
	welcome = '''<section class="welcome" aria-labelledby="welcome-title"><img src="assets/grafik/der-vid.jpg" width="53" height="100" alt="vid"><div><h1 id="welcome-title">Welcome.</h1><p lang="en">Welcome to my personal website. Misc stuff here, in both German and English (mostly German, though). Take a look around.</p></div></section>'''
	left = welcome + section('Gossip',feed('gossip',4)+'<p class="archive-link"><a href="gossip.html">Zum Gossip-Archiv</a></p>')
	right = section('ADW','<p>Ausdruck der Woche. Einfach beiläufig im Gespräch fallen lassen, und schon bist du Teil einer hippen Avantgarde!</p>'+feed('adw',1)+'<p class="archive-link"><a href="adw.html">ADW-Archiv</a></p>'+form('adw'))
	right += section('I LUV',feed('luv',1)+'<p class="archive-link"><a href="luv.html">I LUV Archiv</a></p>')
	right += section('FSR','<p>Eine Geschichte. Viele Stimmen. Fünf Fortsetzungsromane, gemeinsam geschrieben.</p>'+run_nav()+'<p><a href="fsr.html">Zur Roman-Seite</a></p>')
	right += section('SMS','<p class="section-intro">Nachrichten an alle, die hier vorbeischauen.</p>'+feed('sms',5)+'<p class="archive-link"><a href="sms.html">SMS-Archiv</a></p>'+form('sms'))
	right += section('Contax',form('contax'))
	pages['index'] = ('Home',f'<div class="main-column">{left}</div><aside class="side-column" aria-label="Community und kleine Dinge">{right}</aside>',None,True)
	pages['gossip'] = ('Gossip',section('Gossip','<p class="page-intro">Notizen, Neuigkeiten und alles dazwischen.</p>'+feed('gossip',5),'h1'),None,False)
	pages['adw'] = ('Ausdruck der Woche',section('ADW','<p class="page-intro">Ausdruck der Woche. Von euch eingesandt, von David Grünbeck ausgewählt.</p>'+feed('adw',15),'h1'),None,False)
	pages['luv'] = ('I LUV',section('I LUV','<p class="page-intro">Alle bisherigen I LUV im Überblick. Kleine Dinge, die Freude machen.</p>'+feed('luv',6),'h1'),None,False)
	pages['sms'] = ('SMS',section('SMS','<p class="page-intro">Das Gästebuch für die ganze Seite. Die erhaltenen Nachrichten aus allen Jahren.</p>'+feed('sms',20)+form('sms'),'h1'),None,False)
	pages['contax'] = ('Kontakt',section('Contax','<p class="page-intro">Eine Nachricht an vid.</p>'+form('contax'),'h1'),None,False)
	pages['fsr'] = ('Fortsetzungsroman',section('Fortsetzungsroman','<p class="page-intro">Alle Besucher schreiben gemeinsam an einer Geschichte. Sie fügen ihr nacheinander einzelne Teile hinzu und lassen dabei den letzten Satz offen, so dass der nächste Schreiber einen leichten Einstieg findet. Und der Geschichte eine hoffentlich unverhoffte Wendung geben kann …</p><p class="notice">Momentan läuft kein Fortsetzungsroman. Hier sind die fünf erhaltenen Durchgänge.</p>'+run_nav()+feed('runs',5),'h1'),None,False)
	for i in range(1,6):
		content = '<p class="breadcrumb"><a href="fsr.html">Alle Fortsetzungsromane</a></p>'+run_nav(i)+section(f'FSR #{i}',feed('fsr',8,i),'h1')
		if i == 5: content += '<details class="proposals"><summary>Die sechs Vorschläge für den Anfang</summary>'+feed('proposals',3,5)+'</details>'
		pages[f'fsr{i}'] = (f'FSR #{i}',content,'fsr',False)
	gallery = []
	names = [('desperate','April 2004'),('scege2','April 2004'),('scege1','April 2004'),('threep','April 2004'),('solitude','November 2002'),('thirry','August 2002'),('pia','April 2002'),('arno','April 2002'),('decay','March 2002'),('blueprint','February 2002'),('vampires_suck','February 2002'),('esther','February 2002')]
	for name,date in names:
		label = name.replace('_',' ').replace('scege','scege ').upper()
		preview = f'assets/grafik/gallery/preview/acrid-{name}-p.jpg'
		picture = f'<img src="{preview}" alt="{label}" loading="lazy">' if preview in paths else '<div class="image-missing">Vorschaubild nicht erhalten</div>'
		gallery.append(f'<li><figure>{picture}<figcaption><h2>{label}</h2><p>{date}</p><a href="assets/grafik/gallery/acrid-{name}.zip" download>Download ZIP</a></figcaption></figure></li>')
	pages['gfx'] = ('Grafik',section('Grafik','<p class="page-intro" lang="en">This is the vid-g.com gallery. Don’t use any of these pictures without my written consent.</p><ul class="gallery">'+''.join(gallery)+'</ul>','h1'),None,False)
	stuph = '''<ul class="stuph-list">
<li><article><h2>Die Gute Ronz</h2><p>Eine Boulevardblatt-Persiflage von Chrissi und vid.</p><ul><li><a href="assets/download/rnz/ronz_0105w.pdf">Ausgabe 01/05 · PDF</a><p>Ottfried Fischer ist der Bulle von Rom / Rund um die Papstwahl / Kesse Käthe</p></li><li><a href="assets/download/rnz/ronz_0103w.pdf">Ausgabe 01/03 · PDF</a><p>Geisteskranker Wurst-Mörder macht Aufschnitt aus Promis / Ganze Wüste voller Sand! / Ende nah!</p></li></ul></article></li>
<li><article><h2>Christi Himmelfahrt</h2><p>Eine Filmidee aus einem Chat zwischen Max und vid. Max gestaltete dazu dieses Filmplakat.</p><a href="assets/download/chf/max-christi_himmelfahrt.jpg">Filmplakat ansehen</a></article></li>
<li><article><h2>Berlin X</h2><p>Ein Hörspiel-Experiment mit Computerstimmen von vid und Arno.</p><a href="blx.html">Hintergrundinformationen Berlin X</a><h3>Berlin X 2</h3><ul><li><a href="assets/download/bx2/berlinx2.mp3" download>Berlin X 2 · MP3</a></li><li><a href="assets/download/bx2/berlinx2-outtakes.mp3" download>Die Outtakes · MP3</a></li></ul></article></li>
<li><article><h2>Das ungeistliche Wort zum Weltjugendtag</h2><a href="assets/download/weltjugendtag.pdf">Text als PDF</a></article></li>
<li><article><h2>„Tame the Devil“ demystified</h2><p lang="en">How the winter 2001/2002 pythes.de title picture came into being. Software used: PaintShop Pro 7.</p><a href="ttd.html">Zum Feature</a></article></li>
<li><article><h2>Sloganeration</h2><p>Ein kleines Programm von 2001, das aus Wortlisten kurze Slogans ohne tieferen Sinn zusammensetzte.</p><p class="muted">Der damalige Programm-Download ist nicht erhalten.</p></article></li>
</ul>'''
	pages['sph'] = ('Stuph',section('Stuph','<p class="page-intro">Grafisches, Geschriebenes, Gehörtes. Und andere Projekte.</p>'+stuph,'h1'),None,False)
	# Preserve supporting feature text without importing the old scripts or layout.
	sources = {s['id']:s for s in json.loads((ROOT/'data/sources.json').read_text())}
	report = json.loads((ROOT/'reports/pages.json').read_text())
	for slug,title in [('blx','Berlin X'),('ttd','Tame the Devil')]:
		source = max((sources[p['source_id']] for p in report if p['kind']=='html' and p['page_parameter']==slug),key=lambda s:s['capture_timestamp'])
		tree = Tree(decode((ROOT/source['local_path']).read_bytes())[0])
		boxes = [n for n in tree.root.all('div') if n.attrs.get('class')=='smallbox']
		text = '\n'.join(plain(tree.html(n)) for n in boxes)
		if not text:
			text = plain(tree.raw).split('STUPH\n',1)[-1].split('Estd. 1982')[0].strip()
		body = '<p class="breadcrumb"><a href="sph.html">Zurück zu Stuph</a></p>'
		body += '<p class="notice">Historisches Feature. Nicht alle damaligen Bilder und Downloads sind erhalten.</p>'
		body += '<article class="legacy-feature">'+''.join(f'<p>{escape(line)}</p>' for line in text.splitlines() if line.strip())+'</article>'
		pages[slug] = (title,section(title,body,'h1'),'sph',False)
	for slug,(title,content,group,home) in pages.items():
		(ROOT/f'{slug}.html').write_text(shell(slug,title,content,group,home),encoding='utf-8')
	print(f'Built {len(pages)} root HTML pages and asset catalogue ({len(paths)} files).')


if __name__ == '__main__':
	main()
