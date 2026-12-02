const DATA = new URL('../../data/', import.meta.url);
const ROOT = new URL('../../', import.meta.url);
const routes = new Set(['index', 'gossip', 'adw', 'luv', 'sms', 'contax', 'fsr', 'fsr1', 'fsr2', 'fsr3', 'fsr4', 'fsr5', 'gfx', 'sph', 'blx', 'ttd', 'vsn']);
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

function dateLabel(value) {
	if (!value) return '';
	// Retain the historical displayed clock time, without timezone conversion.
	const match = value.match(/^(\d{4})-(\d{2})-(\d{2})(?:T(\d{2}:\d{2}))?/);
	return match ? `${match[3]}.${match[2]}.${match[1]}${match[4] ? ` · ${match[4]}` : ''}` : value;
}

function styled(tag, style, text) {
	const element = node(tag, '', text);
	element.style.cssText = style;
	return element;
}

function table(cellpadding = 0, cellspacing = 0) {
	const element = node('table');
	element.setAttribute('border', '0');
	element.setAttribute('cellpadding', cellpadding);
	element.setAttribute('cellspacing', cellspacing);
	return element;
}

function breaks(parent, count = 1) {
	for (let i = 0; i < count; i++) parent.append(node('br'));
}

function linkedText(parent, text, links = [], compactLinks = false) {
	let cursor = 0;
	for (const link of [...links].filter(link => Number.isInteger(link.start) && link.start >= 0 && link.length > 0 && link.start + link.length <= text.length).sort((a, b) => a.start - b.start)) {
		if (link.start < cursor) continue;
		parent.append(document.createTextNode(text.slice(cursor, link.start)));
		const a = anchor(compactLinks ? 'LINK' : text.slice(link.start, link.start + link.length), link.url || link.href, 'text-link');
		a.title = link.url || link.href;
		parent.append(a);
		cursor = link.start + link.length;
	}
	parent.append(document.createTextNode(text.slice(cursor)));
}

function signature(entry) {
	const text = JSON.stringify(entry);
	let hash = 2166136261;
	for (let i = 0; i < text.length; i++) hash = Math.imul(hash ^ text.charCodeAt(i), 16777619);
	return String(hash >>> 0);
}

function gossipEntry(entry) {
	const result = node('div');
	result.id = entry.id;
	const date = styled('p', 'font-size:7pt;font-weight:bold;margin-bottom:0px;');
	const stamp = node('time', '', entry.published.raw);
	stamp.dateTime = entry.published.value;
	date.append(stamp); result.append(date);
	if (entry.title) result.append(styled('p', 'font-size:14pt;margin-top:0px;margin-bottom:5px;', entry.title));
	const template = document.querySelector(`template[data-gossip="${entry.id}"]`);
	if (template && template.dataset.signature === signature(entry)) {
		result.append(template.content.cloneNode(true));
	} else {
		const body = styled('div', 'margin-top:0px;margin-bottom:15px;');
		images(body, entry.images, 'gossip');
		linkedText(body, entry.text, entry.links);
		body.style.whiteSpace = 'pre-line';
		result.append(body);
		if (entry.author && !entry.text.trimEnd().endsWith(entry.author)) result.append(document.createTextNode(entry.author));
	}
	breaks(result, 3);
	return result;
}

function label(text) {
	const span = node('span');
	const arrow = node('img'); arrow.src = local('assets/grafik/box-arrow_down.gif'); arrow.alt = '';
	span.append(arrow);
	const path = `assets/grafik/box-titles/${text}.gif`;
	if (assets.has(path)) {
		const img = node('img'); img.src = local(path); img.alt = text; span.append(img);
	} else span.append(node('span', 'missing-label', text));
	return span;
}

function adwEntry(entry, home) {
	if (!home) {
		const fragment = document.createDocumentFragment();
		const row = node('tr'); row.id = entry.id; row.bgColor = '#FDF7F7';
		for (const [i, value] of [entry.text, entry.submitted_by || '', entry.week || '', entry.year].entries()) {
			const td = styled('td', 'color:#B21C1C;border-top:7px solid #FFFFFF;'); td.vAlign = 'top';
			if (i === 0) td.append(node('b', '', value)); else td.textContent = value;
			if (i > 1) td.align = 'right';
			row.append(td);
		}
		fragment.append(row);
		if (entry.explanation || entry.award_years.length) {
			const explanation = node('tr'); explanation.bgColor = '#FDF7F7';
			const td = styled('td', 'color:#B21C1C;font-size:7pt;padding-left:20px;padding-right:20px;', [entry.explanation, entry.award_years.length ? `Ausdruck des Jahres ${entry.award_years.join(', ')}` : null].filter(Boolean).join(' · '));
			td.colSpan = 4; explanation.append(td); fragment.append(explanation);
		}
		return fragment;
	}
	const outer = table(10); outer.width = '90%'; outer.id = entry.id;
	const cell = outer.insertRow().insertCell();
	const inner = table(1); inner.width = '100%'; cell.append(inner);
	let td = inner.insertRow().insertCell(); td.colSpan = 2; td.append(label('ausdruck'));
	td = inner.insertRow().insertCell(); td.colSpan = 2; td.bgColor = '#F9EFF1'; td.align = 'center'; td.style.cssText = 'color:#AB1C2B;padding:7px;'; td.append(node('b', '', `"${entry.text}"`));
	if (entry.explanation) {
		td = inner.insertRow().insertCell(); td.colSpan = 2; td.style.paddingTop = '2px'; td.append(label('erklaerung'));
		td = inner.insertRow().insertCell(); td.colSpan = 2; td.bgColor = '#F9EFF1'; td.style.cssText = 'color:#AB1C2B;font-size:7pt;padding-bottom:3px;'; td.textContent = entry.explanation;
	}
	const labels = inner.insertRow(); labels.insertCell().append(label('einsender')); labels.insertCell().append(label('woche'));
	const values = inner.insertRow();
	td = values.insertCell(); td.bgColor = '#F9EFF1'; td.style.cssText = 'color:#AB1C2B;text-transform:uppercase;font-weight:bold;font-size:7pt;padding-right:5px;'; td.textContent = entry.submitted_by || '';
	td = values.insertCell(); td.bgColor = '#F9EFF1'; td.style.cssText = 'color:#AB1C2B;font-size:7pt;'; td.textContent = `${entry.week || '?'}/${entry.year}`;
	return outer;
}

function luvEntry(entry, home) {
	const result = node('div'); result.id = entry.id;
	const media = node(home ? 'center' : 'td');
	for (const item of entry.images) {
		const path = imagePath(item.src, 'luv');
		let img;
		if (path) {
			img = node('img'); img.src = local(path); img.alt = item.alt || ''; img.width = 100; img.height = 100;
		} else {
			img = styled('span', 'width:100px;height:100px;', 'Bild nicht erhalten'); img.className = 'missing-image'; img.title = item.src;
		}
		if (!home) img.style.marginRight = '20px';
		media.append(img);
	}
	const body = node(home ? 'div' : 'td');
	body.append(node('b', '', entry.title + '.'), document.createTextNode(' '));
	const prefix = `${entry.title}.`;
	body.append(document.createTextNode(entry.text.startsWith(prefix) ? entry.text.slice(prefix.length).trimStart() : entry.text));
	if (home) { result.append(media); breaks(result); result.append(body); }
	else {
		const layout = table(); const tr = layout.insertRow(); tr.append(media, body); result.append(layout); breaks(result, 2);
	}
	return result;
}

function smsEntry(entry, home, index) {
	const row = node('tr'); row.id = entry.id;
	const background = index % 2 ? '#FFFFFF' : home ? '#F9EFF1' : '#FDF7F7';
	const picture = node('td'); picture.bgColor = background; picture.vAlign = 'top';
	const person = people.get(entry.person_id);
	const avatarPath = person && imagePath(person.avatar_url, 'sms');
	if (avatarPath) {
		const img = styled('img', 'margin-top:8px;margin-bottom:8px;'); img.src = local(avatarPath); img.alt = ''; picture.append(img);
	} else {
		const unknown = styled('img', 'margin-top:8px;margin-bottom:8px;'); unknown.src = local('assets/grafik/sms/unknown.jpg'); unknown.alt = ''; unknown.title = 'Kein erhaltenes Profilbild'; picture.append(unknown);
	}
	const body = styled('td', `padding:9px;padding-top:4px;color:${index % 2 ? '#000000' : home ? '#AB1C2B' : '#B21C1C'};`);
	body.bgColor = background; body.vAlign = 'middle';
	const p = styled('p', 'margin:0px;text-indent:5px;');
	const author = node('span', 'smallfont', `${entry.author} >`);
	if (person) author.title = `Auch bekannt als: ${person.aliases.join(', ')}`;
	p.append(author, document.createTextNode(' '));
	const links = [...entry.text.matchAll(/https?:\/\/[^\s<>]+/g)].map(match => {
		const url = match[0].replace(/[.,;!?)\]]+$/, '');
		return { start: match.index, length: url.length, url };
	});
	linkedText(p, entry.text, links, true);
	const date = entry.published.match(/^(\d{4})-(\d{2})-(\d{2})T(\d{2}:\d{2})/);
	const months = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'];
	const stamp = styled('time', 'font-size:7pt;', date ? ` [${months[Number(date[2])-1]}${date[3]} ${date[4]}]` : entry.published);
	stamp.dateTime = entry.published; stamp.title = dateLabel(entry.published);
	p.append(stamp); body.append(p); row.append(picture, body);
	return row;
}

function storyEntry(entry, home, index) {
	const template = document.querySelector(`template[data-story="${entry.id}"]`);
	if (template && template.dataset.signature === signature(entry)) {
		const fragment = template.content.cloneNode(true);
		if (fragment.firstElementChild) fragment.firstElementChild.id = entry.id;
		return fragment;
	}
	const result = entry.run >= 4 ? node('tr') : node('div'); result.id = entry.id;
	let body = result;
	if (entry.run >= 4) {
		body = styled('td', entry.run === 5 ? `padding:20px;color:${index % 2 ? '#000000' : '#B21C1C'};` : 'padding:0px;');
		if (entry.run === 5) body.bgColor = index % 2 ? '#FFFFFF' : '#FDF7F7';
		result.append(body);
	}
	const p = styled('p', entry.run >= 4 ? 'margin:0px;white-space:pre-line;' : 'margin-top:7px;margin-bottom:0px;white-space:pre-line;', entry.text);
	body.append(p);
	if (entry.run === 1) p.append(document.createTextNode(' '), node('i', '', `(${entry.author || '?'})`));
	else body.append(styled('p', 'text-align:right;margin-top:3px;margin-bottom:0px;font-size:7pt;font-weight:bold;', entry.author || '?'));
	return result;
}

const definitions = {
	gossip: { file: 'gossip', render: gossipEntry, sort: (a, b) => b.published.value.localeCompare(a.published.value) },
	adw: { file: 'adw', render: adwEntry, sort: (a, b) => b.year - a.year || (b.week || 0) - (a.week || 0) },
	luv: { file: 'i_luv', render: luvEntry, sort: (a, b) => a.order - b.order },
	sms: { file: 'sms', render: smsEntry, sort: (a, b) => b.published.localeCompare(a.published) },
	fsr: { file: 'fsr', render: storyEntry, sort: (a, b) => a.sequence - b.sequence },
	proposals: { file: 'fsr_proposals', render: storyEntry, sort: (a, b) => a.sequence - b.sequence },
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
		const home = document.body.dataset.page === 'index';
		const tabular = kind === 'sms' || (kind === 'adw' && !home) || (['fsr', 'proposals'].includes(kind) && Number(container.dataset.run) >= 4);
		const list = tabular ? table(kind === 'sms' ? 2 : 1) : node('div');
		if (['fsr', 'proposals'].includes(kind) && tabular) { list.removeAttribute('cellpadding'); list.removeAttribute('cellspacing'); }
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
			let year;
			const parent = tabular ? list.createTBody() : list;
			for (const [index, entry] of entries.slice((current - 1) * size, current * size).entries()) {
				if (kind === 'adw' && !home && year !== entry.year) {
					year = entry.year;
					const title = parent.insertRow().insertCell(); title.colSpan = 4;
					title.append(styled('p', 'text-align:center;margin:7px;font-weight:bold;', `${year}...`));
					const labels = parent.insertRow();
					const first = labels.insertCell(); first.append(label('ausdruck')); breaks(first); first.append(label('erklaerung'));
					labels.insertCell().append(label('einsender')); labels.insertCell(); labels.insertCell();
				}
				parent.append(definition.render(entry, home, index));
			}
			if (!entries.length) list.append(node('p', '', 'Keine Beiträge vorhanden.'));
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
			container.scrollIntoView({ block: 'start' });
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
