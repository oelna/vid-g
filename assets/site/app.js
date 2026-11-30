const DATA = new URL('../../data/', import.meta.url);
const ROOT = new URL('../../', import.meta.url);
const routes = new Set(['index', 'gossip', 'adw', 'luv', 'sms', 'contax', 'fsr', 'fsr1', 'fsr2', 'fsr3', 'fsr4', 'fsr5', 'gfx', 'sph', 'blx', 'ttd']);
const aliases = { hme: 'index', rmn: 'fsr', contact: 'contax' };
const cache = new Map();
let assets = new Set();
let people = new Map();
const controllers = [];

function node(tag, className, text) {
	const element = document.createElement(tag);
	if (className) element.className = className;
	if (text !== undefined) element.textContent = text;
	return element;
}

async function json(url) {
	const key = String(url);
	if (!cache.has(key)) {
		cache.set(key, fetch(url).then(response => {
			if (!response.ok) throw new Error(`HTTP ${response.status}`);
			return response.json();
		}).catch(error => { cache.delete(key); throw error; }));
	}
	return cache.get(key);
}

function local(path) {
	return new URL(path, ROOT).href;
}

function safeURL(value) {
	try {
		const url = new URL(value, 'http://scramlings.de/acrid/');
		if (!['http:', 'https:', 'mailto:'].includes(url.protocol)) return null;
		if (['scramlings.de', 'www.scramlings.de', 'vid-g.com', 'www.vid-g.com'].includes(url.hostname)) {
			const slug = url.searchParams.get('page');
			const route = aliases[slug] || slug;
			if (routes.has(route)) return local(`${route}.html`);
			const path = decodeURIComponent(url.pathname).replace(/^\/acrid\/?/, '').replace(/^\//, '');
			if (!path || path === 'index.php' || path === 'index.html') {
				if (!slug) return local('index.html');
			}
			if (assets.has(`assets/${path}`)) return local(`assets/${path}`);
		}
		return url.href;
	} catch { return null; }
}

function anchor(text, href, className) {
	const url = safeURL(href);
	if (!url) return node('span', className, text);
	const a = node('a', className, text);
	a.href = url;
	return a;
}

function imagePath(filename, kind) {
	const folders = kind === 'luv' ? ['assets/grafik/luv/'] : kind === 'sms' ? ['assets/grafik/sms/'] : ['assets/grafik/aktuell/', 'assets/grafik/'];
	return folders.map(folder => folder + filename).find(path => assets.has(path));
}

function images(parent, list = [], kind) {
	let missing = false;
	for (const item of list) {
		if (item.src.toLowerCase() === 'link.gif') continue;
		const path = imagePath(item.src, kind);
		if (!path) { missing = true; continue; }
		const img = node('img', 'post-image');
		img.src = local(path);
		img.alt = item.alt || '';
		img.loading = 'lazy';
		img.addEventListener('error', () => img.replaceWith(node('p', 'missing-note', 'Bild nicht erhalten.')), { once: true });
		parent.append(img);
	}
	if (missing) parent.append(node('p', 'missing-note', 'Bild nicht erhalten.'));
}

// Render slices of the unchanged string, so repeated labels keep their own URLs.
// JSON offsets use UTF-16 code units, the same units as String.slice().
function paragraphs(parent, text, links = []) {
	const spans = links.filter(link => Number.isInteger(link.start) && link.start >= 0 && link.length > 0 && link.start + link.length <= text.length).sort((a, b) => a.start - b.start);
	let lineStart = 0;
	for (const line of text.split('\n')) {
		const lineEnd = lineStart + line.length;
		const p = node('p');
		let cursor = lineStart;
		for (const link of spans) {
			const start = Math.max(lineStart, link.start);
			const end = Math.min(lineEnd, link.start + link.length);
			if (start >= end || start < cursor) continue;
			p.append(document.createTextNode(text.slice(cursor, start)));
			p.append(anchor(text.slice(start, end), link.url || link.href));
			cursor = end;
		}
		p.append(document.createTextNode(text.slice(cursor, lineEnd)));
		if (line.trim()) parent.append(p);
		lineStart = lineEnd + 1;
	}
}

function dateLabel(value) {
	if (!value) return '';
	// Retain the historical displayed clock time, without timezone conversion.
	const match = value.match(/^(\d{4})-(\d{2})-(\d{2})(?:T(\d{2}:\d{2}))?/);
	return match ? `${match[3]}.${match[2]}.${match[1]}${match[4] ? ` · ${match[4]}` : ''}` : value;
}

function time(value) {
	const element = node('time', 'entry-date', dateLabel(value));
	element.dateTime = value;
	return element;
}

function gossipEntry(entry) {
	const article = node('article', 'gossip-entry');
	article.id = entry.id;
	const header = node('header', 'entry-header');
	if (entry.published) header.append(time(entry.published.value));
	if (entry.title) header.append(node('h3', 'entry-title', entry.title));
	article.append(header);
	images(article, entry.images, 'gossip');
	const body = node('div', 'entry-text');
	paragraphs(body, entry.text, entry.links);
	article.append(body);
	const extras = (entry.links || []).filter(link => link.start === null);
	if (extras.length) {
		const list = node('ul', 'attachment-links');
		for (const link of extras) {
			const li = node('li');
			let label = 'Verknüpfter Inhalt';
			try { label = decodeURIComponent(new URL(link.url).pathname.split('/').pop()) || label; } catch { /* use fallback */ }
			li.append(anchor(label, link.url || link.href));
			list.append(li);
		}
		article.append(list);
	}
	if (entry.author && !entry.text.trimEnd().endsWith(entry.author)) article.append(node('footer', 'byline', entry.author));
	return article;
}

function adwEntry(entry) {
	const article = node('article', 'adw-entry');
	article.id = entry.id;
	article.append(node('p', 'entry-date', entry.week ? `KW ${String(entry.week).padStart(2, '0')} / ${entry.year}` : `${entry.year} · Woche unbekannt`));
	article.append(node('h3', 'adw-phrase', entry.text));
	if (entry.explanation) paragraphs(article, entry.explanation);
	const details = node('dl', 'adw-details');
	details.append(node('dt', '', 'Eingesandt von'), node('dd', '', entry.submitted_by || 'Nicht überliefert'));
	article.append(details);
	if (entry.award_years.length) article.append(node('p', 'award', `Ausdruck des Jahres ${entry.award_years.join(', ')}`));
	return article;
}

function luvEntry(entry) {
	const article = node('article', 'luv-entry');
	article.id = entry.id;
	const media = node('div', 'luv-media');
	images(media, entry.images, 'luv');
	article.append(media);
	const body = node('div', 'entry-text');
	body.append(node('h3', 'entry-title', entry.title));
	const prefix = `${entry.title}.`;
	paragraphs(body, entry.text.startsWith(prefix) ? entry.text.slice(prefix.length).trimStart() : entry.text);
	article.append(body);
	return article;
}

function smsEntry(entry) {
	const article = node('article', 'sms-entry');
	article.id = entry.id;
	const person = people.get(entry.person_id);
	const avatarPath = person && imagePath(person.avatar_url, 'sms');
	if (avatarPath) {
		const img = node('img', 'avatar');
		img.src = local(avatarPath); img.alt = ''; img.width = 36; img.height = 36; img.loading = 'lazy';
		article.append(img);
	} else {
		const avatar = node('span', 'avatar avatar-fallback', (person?.name || entry.author || '?').slice(0, 1).toUpperCase());
		avatar.setAttribute('aria-hidden', 'true');
		article.append(avatar);
	}
	const body = node('div', 'sms-body');
	const header = node('header', 'sms-meta');
	const author = node('strong', 'sms-author', entry.author);
	if (person) author.title = `Auch bekannt als: ${person.aliases.join(', ')}`;
	header.append(author, time(entry.published));
	body.append(header);
	const links = [...entry.text.matchAll(/https?:\/\/[^\s<>]+/g)].map(match => {
		const url = match[0].replace(/[.,;!?)\]]+$/, '');
		return { start: match.index, length: url.length, url };
	});
	paragraphs(body, entry.text, links);
	article.append(body);
	return article;
}

function storyEntry(entry) {
	const article = node('article', 'story-entry');
	article.id = entry.id;
	article.append(node('h3', 'story-author', `${String(entry.sequence).padStart(2, '0')} / ${entry.author || 'Unbekannt'}`));
	paragraphs(article, entry.text);
	return article;
}

function runEntry(entry) {
	const descriptions = { 1: 'Groteske Anekdote aus dem Leben einer Volksmusik-Moderatorin.', 2: 'Eine Ent-weih-nachtsgeschichte mit Messern und Leichen.', 3: 'Ein mittelloser Autor des dritten Jahrtausends schreibt eine Rittergeschichte.', 4: 'Wo Pulp Fiction noch mit Blut geizte …', 5: 'Der fünfte Durchgang. Eine Geschichte mit offenem Ausgang.' };
	const article = node('article', 'run-entry');
	const title = node('h2', 'entry-title');
	const a = node('a', '', `FSR #${entry.run}`); a.href = local(`fsr${entry.run}.html`); title.append(a);
	article.append(title, node('p', '', descriptions[entry.run]), node('p', 'entry-date', `${entry.entry_ids.length} Beiträge`));
	const dated = entry.metadata_observations.find(item => item.start_date && item.end_date);
	if (dated) article.append(node('p', 'muted', `${dateLabel(dated.start_date)} – ${dateLabel(dated.end_date)}`));
	return article;
}

const definitions = {
	gossip: { file: 'gossip', render: gossipEntry, sort: (a, b) => b.published.value.localeCompare(a.published.value) },
	adw: { file: 'adw', render: adwEntry, sort: (a, b) => b.year - a.year || (b.week || 0) - (a.week || 0) },
	luv: { file: 'i_luv', render: luvEntry, sort: (a, b) => a.order - b.order },
	sms: { file: 'sms', render: smsEntry, sort: (a, b) => b.published.localeCompare(a.published) },
	fsr: { file: 'fsr', render: storyEntry, sort: (a, b) => a.sequence - b.sequence },
	proposals: { file: 'fsr_proposals', render: storyEntry, sort: (a, b) => a.sequence - b.sequence },
	runs: { file: 'fsr_runs', render: runEntry, sort: (a, b) => b.run - a.run },
};

async function setupFeed(container) {
	const kind = container.dataset.feed;
	const definition = definitions[kind];
	try {
		let entries = [...await json(new URL(`${definition.file}.json`, DATA))];
		if (container.dataset.run) entries = entries.filter(entry => entry.run === Number(container.dataset.run));
		entries.sort(definition.sort);
		const size = Number(container.dataset.size) || 10;
		const pages = Math.max(1, Math.ceil(entries.length / size));
		const param = `${kind}_page`;
		const list = node('ol', `entry-list ${kind}-list`);
		const pager = node('nav', 'pagination'); pager.setAttribute('aria-label', `${kind.toUpperCase()} Seiten`);
		const prev = node('button', '', '← prev'); prev.type = 'button'; prev.setAttribute('aria-label', 'Vorherige Seite');
		const next = node('button', '', 'next →'); next.type = 'button'; next.setAttribute('aria-label', 'Nächste Seite');
		const status = node('span', 'page-status'); status.setAttribute('role', 'status');
		pager.append(prev, status, next);
		container.replaceChildren(list, pager);
		container.setAttribute('aria-busy', 'false');
		let current = 1;
		function render() {
			const requested = Number(new URL(location.href).searchParams.get(param));
			current = Number.isSafeInteger(requested) ? Math.min(pages, Math.max(1, requested)) : 1;
			list.replaceChildren();
			list.start = (current - 1) * size + 1;
			for (const entry of entries.slice((current - 1) * size, current * size)) {
				const li = node('li'); li.append(definition.render(entry)); list.append(li);
			}
			if (!entries.length) list.append(node('li', 'notice', 'Keine Beiträge vorhanden.'));
			status.textContent = `${current} / ${pages}`;
			status.title = `${entries.length} Einträge insgesamt`;
			prev.disabled = current === 1; next.disabled = current === pages;
			pager.hidden = pages === 1;
		}
		function move(delta) {
			const url = new URL(location.href);
			const page = Math.min(pages, Math.max(1, current + delta));
			if (page === 1) url.searchParams.delete(param); else url.searchParams.set(param, page);
			history.pushState({}, '', url);
			render();
			const heading = container.closest('section')?.querySelector('h1, h2') || container.closest('details')?.querySelector('summary');
			if (heading) { heading.tabIndex = -1; heading.focus({ preventScroll: true }); heading.scrollIntoView({ block: 'start' }); }
		}
		prev.addEventListener('click', () => move(-1)); next.addEventListener('click', () => move(1));
		controllers.push(render); render();
	} catch (error) {
		container.setAttribute('aria-busy', 'false');
		const notice = node('p', 'notice', 'Die Beiträge konnten nicht geladen werden. Bitte versuche es noch einmal.');
		const retry = node('button', '', 'Erneut laden'); retry.type = 'button';
		retry.addEventListener('click', () => { container.setAttribute('aria-busy', 'true'); setupFeed(container); });
		container.replaceChildren(notice, retry);
		console.error('Archive loading failed:', kind, error);
	}
}

async function start() {
	const legacy = new URL(location.href).searchParams.get('page');
	const route = aliases[legacy] || legacy;
	if (document.body.dataset.page === 'index' && routes.has(route) && route !== 'index') {
		const url = new URL(`${route}.html`, ROOT); url.search = location.search; url.searchParams.delete('page');
		location.replace(url); return;
	}
	document.querySelectorAll('form').forEach(form => form.addEventListener('submit', event => event.preventDefault()));
	try { assets = new Set((await json(new URL('catalog.json', import.meta.url))).paths); }
	catch { console.warn('Asset catalogue unavailable; images will be omitted.'); }
	if (document.querySelector('[data-feed="sms"]')) {
		try { people = new Map((await json(new URL('people.json', DATA))).map(person => [person.id, person])); }
		catch { console.warn('People unavailable; author names remain visible.'); }
	}
	await Promise.all([...document.querySelectorAll('[data-feed]')].map(setupFeed));
	window.addEventListener('popstate', () => controllers.forEach(render => render()));
}

start();
