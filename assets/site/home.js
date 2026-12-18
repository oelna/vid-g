function element(tag, className, text) {
	const node = document.createElement(tag);
	if (className) node.className = className;
	if (text != null) node.textContent = text;
	return node;
}

async function fetchJSON(path) {
	const response = await fetch(path);
	if (!response.ok) throw new Error(`${path} (HTTP ${response.status})`);
	return response.json();
}

async function load(selector, file, render) {
	const target = document.querySelector(selector);
	if (!target) return;
	target.setAttribute('aria-busy', 'true');
	try {
		const entries = await fetchJSON(`data/${file}.json`);
		if (!entries.length) {
			target.replaceWith(element('p', 'note', 'Keine Beiträge vorhanden.'));
			return;
		}
		await render(target, entries);
	} catch (error) {
		console.error(error);
		target.replaceWith(element('p', 'note', 'Beiträge konnten nicht geladen werden.'));
	} finally {
		target.removeAttribute('aria-busy');
	}
}

function paginate(target, name, entries, render) {
	const size = Number(target.dataset.size) || 1;
	const pages = Math.ceil(entries.length / size);
	const param = `${name}_page`;
	const controls = element('div', 'pagination');
	controls.setAttribute('role', 'group');
	controls.setAttribute('aria-label', target.closest('section').querySelector('h2').textContent);
	const prev = element('button', '', 'prev');
	const next = element('button', '', 'next');
	const status = element('span', 'page-status');
	status.setAttribute('role', 'status');
	prev.type = next.type = 'button';
	controls.append(prev, status, next);
	if (pages > 1) target.after(controls);

	let page;
	function showPage() {
		const requested = Number(new URLSearchParams(location.search).get(param));
		const selected = Number.isInteger(requested) ? Math.min(pages, Math.max(1, requested)) : 1;
		if (selected === page) return;

		page = selected;
		render(entries.slice((page - 1) * size, page * size));
		status.textContent = `${page} / ${pages}`;
		prev.disabled = page === 1;
		next.disabled = page === pages;
	}

	function move(to) {
		const url = new URL(location.href);
		if (to === 1) url.searchParams.delete(param);
		else url.searchParams.set(param, to);
		history.pushState(null, '', url);
		showPage();
		if (target.getBoundingClientRect().top < 0) target.scrollIntoView();
	}

	prev.addEventListener('click', () => move(page - 1));
	next.addEventListener('click', () => move(page + 1));
	window.addEventListener('popstate', showPage);
	showPage();
}

// The archive names many images that didn't survive the download.
const catalog = fetchJSON('assets/site/catalog.json')
	.then(({ paths }) => new Set(paths))
	.catch(() => new Set());

function image(src, alt = '') {
	const img = element('img');
	img.src = src;
	img.alt = alt ?? '';
	img.loading = 'lazy';
	return img;
}

function gossipLink({ href, url }, label, files) {
	if (!/^https?:\/\//i.test(url)) return label;
	const link = element('a', '', label);
	link.href = files.has(`assets/${href}`) ? `assets/${href}` : url;
	if (href === '?page=fsr5') link.href = 'fsr5.html';
	return link;
}

function gossipLine(block, entry, offset, end, files) {
	// Link positions refer to the full, unmodified text, including newlines.
	let cursor = offset;
	for (const link of entry.links ?? []) {
		const { start, length } = link;
		if (!length || start < cursor || start + length > end) continue;
		const label = entry.text.slice(start, start + length);
		block.append(entry.text.slice(cursor, start), gossipLink(link, label, files));
		cursor = start + length;
	}
	block.append(entry.text.slice(cursor, end));
}

function gossipPost(entry, files) {
	const post = element('li');
	post.dataset.id = entry.id;
	const time = element('time', '', entry.published.raw);
	time.dateTime = entry.published.value;
	post.append(time);
	if (entry.title) post.append(element('h3', '', entry.title));

	for (const { src, alt } of entry.images ?? []) {
		const path = `assets/grafik/aktuell/${src}`;
		if (files.has(path)) post.append(image(path, alt));
		else if (alt) post.append(element('p', '', alt));
	}

	// Two posts consisted of a linked image and a signature. Only the URL survived.
	if (entry.text === entry.author && !post.querySelector('img')) {
		const fallback = element('p', '', 'Bild nicht erhalten. ');
		for (const link of entry.links ?? []) fallback.append(gossipLink(link, 'Link', files));
		post.append(fallback);
	}

	// Only this post used a list in the archive. JSON retains its line breaks.
	const list = entry.id === 'gossip-a48785ad10d96e2c3347' ? element('ul') : null;
	let offset = 0;
	for (const line of entry.text.split('\n')) {
		const inList = list && offset > 0 && line !== entry.author;
		const block = element(inList ? 'li' : 'p');
		if (inList && !list.parentNode) post.append(list);
		(inList ? list : post).append(block);

		const end = offset + line.length;
		gossipLine(block, entry, offset, end, files);
		offset = end + 1;
	}
	return post;
}

load('.gossip .entries', 'gossip', async (target, entries) => {
	const files = await catalog;
	paginate(target, 'gossip', entries.reverse(), posts => {
		target.replaceChildren(...posts.map(post => gossipPost(post, files)));
	});
});

load('.current-adw', 'adw', (target, entries) => {
	// Keep undated weeks after the known weeks of the same year.
	entries.sort((a, b) => b.year - a.year || (b.week ?? 0) - (a.week ?? 0));
	paginate(target, 'adw', entries, ([entry]) => {
		target.querySelector('.phrase').textContent = `"${entry.text}"`;
		target.querySelector('.description').textContent = entry.explanation ?? '—';
		target.querySelector('.author').textContent = entry.submitted_by ?? '—';

		const time = target.querySelector('time');
		const week = String(entry.week).padStart(2, '0');
		time.textContent = entry.week ? `${week}/${entry.year}` : entry.year;
		time.dateTime = entry.week ? `${entry.year}-W${week}` : entry.year;
	});
});

load('.iluv .note', 'i_luv', async (target, entries) => {
	const files = await catalog;
	const media = document.querySelector('.iluv .centered');
	// These four pictures were renamed in the later I LUV archive.
	const renamed = {
		'001.gif': '0001.jpg',
		'002.jpg': '0002.jpg',
		'003.jpg': '0003.jpg',
		'004.jpg': '0004.jpg'
	};

	paginate(target, 'luv', entries, ([entry]) => {
		media.replaceChildren();
		for (const { src, alt } of entry.images) {
			const path = `assets/grafik/luv/${renamed[src] ?? src}`;
			if (files.has(path)) media.append(image(path, alt));
		}
		media.hidden = !media.childElementCount;

		const title = `${entry.title}.`;
		const body = entry.text.startsWith(title) ? entry.text.slice(title.length) : ` ${entry.text}`;
		target.replaceChildren(element('strong', '', title), body);
	});
});

load('.fsr .quote', 'fsr', (target, entries) => {
	// The archive is ordered by run, then sequence.
	const { text, author } = entries.at(-1);
	const cut = text.lastIndexOf(' ', 135);
	const excerpt = text.length > 135 && cut > 0 ? text.slice(0, cut) + ' […]' : text;
	target.querySelector('blockquote p').textContent = excerpt;
	target.querySelector('.author').textContent = author;
});

const months = 'JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC'.split(' ');

function smsText(text) {
	const span = element('span', 'text');
	let cursor = 0;
	for (const match of text.matchAll(/https?:\/\/[^\s/<>]+\.[^\s<>]+/gi)) {
		const url = match[0].replace(/[.,;!?)\]]+$/, '');
		const link = element('a', '', 'LINK');
		link.href = link.title = url;
		span.append(text.slice(cursor, match.index), link);
		cursor = match.index + url.length;
	}
	span.append(text.slice(cursor));
	return span;
}

function smsEntry(entry, person, files) {
	const item = element('li');
	item.dataset.id = entry.id;
	const profile = element('div', 'profile-pic');
	const avatar = `assets/grafik/sms/${person?.avatar_url}`;
	profile.append(image(files.has(avatar) ? avatar : 'assets/grafik/sms/unknown.jpg'));

	const message = element('div', 'message');
	const author = element('span', 'author', entry.author);
	if (person) author.title = person.aliases.join(', ');

	// Keep the clock time printed on the site, regardless of the reader's timezone.
	const date = entry.published;
	const month = months[Number(date.slice(5, 7)) - 1];
	const time = element('time', 'pubdate', `${month}${date.slice(8, 10)} ${date.slice(11, 16)}`);
	time.dateTime = date;
	time.title = date.slice(0, 10);

	const body = element('div');
	body.append(smsText(entry.text), ' ', time);
	message.append(author, ' ', body);
	item.append(profile, message);
	return item;
}

const people = fetchJSON('data/people.json').catch(() => []);
load('.sms ol', 'sms', async (target, entries) => {
	const files = await catalog;
	const byId = new Map((await people).map(person => [person.id, person]));
	paginate(target, 'sms', entries.reverse(), messages => {
		target.replaceChildren(...messages.map(entry => smsEntry(entry, byId.get(entry.person_id), files)));
	});
});
