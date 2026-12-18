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

	// Only this post used a list in the archive. JSON retains its line breaks.
	const list = entry.id === 'gossip-a48785ad10d96e2c3347' ? element('ul') : null;
	let offset = 0;
	for (const line of entry.text.split('\n')) {
		const inList = list && offset > 0 && line !== entry.author;
		const block = element(inList ? 'li' : 'p');
		if (inList && !list.parentNode) post.append(list);
		(inList ? list : post).append(block);

		// Link positions refer to the full, unmodified text, including newlines.
		let cursor = offset;
		const end = offset + line.length;
		for (const { start, length, href, url } of entry.links ?? []) {
			if (!length || start < cursor || start + length > end) continue;
			if (!/^https?:\/\//i.test(url)) continue;
			const link = element('a', '', entry.text.slice(start, start + length));
			link.href = files.has(`assets/${href}`) ? `assets/${href}` : url;
			if (href === '?page=fsr5') link.href = 'fsr5.html';
			block.append(entry.text.slice(cursor, start), link);
			cursor = start + length;
		}
		block.append(entry.text.slice(cursor, end));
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
