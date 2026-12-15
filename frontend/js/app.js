const API = window.__PAVILION_API_URL__ || 'http://127.0.0.1:8000/api';
const qParam = (k) => new URLSearchParams(location.search).get(k);
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const fmtDate = (iso) => (iso ? new Date(iso).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' }) : 'Draft');
const coverUrl = (u) => (u && u.trim() ? u : './images/cover-leather-willow.jpg');

const Token = {
  access: () => localStorage.getItem('pavilion_auth_token'),
  user: () => { try { return JSON.parse(localStorage.getItem('pavilion_user')); } catch { return null; } },
  save({ token, user }) {
    if (token) localStorage.setItem('pavilion_auth_token', token);
    if (user) localStorage.setItem('pavilion_user', JSON.stringify(user));
  },
  clear() { ['pavilion_auth_token', 'pavilion_user', 'pavilion_access_token', 'pavilion_refresh_token'].forEach((k) => localStorage.removeItem(k)); },
};

async function api(path, { method = 'GET', body = null } = {}) {
  const headers = {};
  const isForm = body instanceof FormData;
  if (body && !isForm) headers['Content-Type'] = 'application/json';
  if (Token.access()) headers.Authorization = `Token ${Token.access()}`;

  const res = await fetch(`${API}${path}`, { method, headers, body: body ? (isForm ? body : JSON.stringify(body)) : undefined });
  if (res.status === 401 && Token.access()) Token.clear();
  if (res.status === 204) return null;
  const data = (res.headers.get('content-type') || '').includes('json') ? await res.json().catch(() => null) : null;
  if (!res.ok) {
    const first = data && typeof data === 'object' ? Object.entries(data)[0] : null;
    const msg = typeof data === 'string' ? data : data?.detail || (first ? `${first[0]}: ${Array.isArray(first[1]) ? first[1][0] : first[1]}` : `Error (${res.status})`);
    throw Object.assign(new Error(msg), { status: res.status });
  }
  return data;
}

function toast(msg, type = 'success') {
  let box = document.getElementById('toast-box');
  if (!box) box = document.body.appendChild(Object.assign(document.createElement('div'), { id: 'toast-box', className: 'toast-container position-fixed bottom-0 end-0 p-3' }));
  const el = box.appendChild(Object.assign(document.createElement('div'), { className: `toast align-items-center text-bg-${type} border-0` }));
  el.innerHTML = `<div class="d-flex"><div class="toast-body">${esc(msg)}</div><button class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button></div>`;
  window.bootstrap?.Toast ? new bootstrap.Toast(el, { delay: 3000 }).show() : setTimeout(() => el.remove(), 3000);
}

const mdHtml = (raw) => esc(raw).replace(/\r\n/g, '\n').split(/\n{2,}/).map((blk) => {
  const b = blk.trim();
  if (b.startsWith('### ')) return `<h4 class="mt-4 fw-bold">${b.slice(4)}</h4>`;
  if (b.startsWith('## ') || b.startsWith('# ')) return `<h3 class="mt-4 fw-bold">${b.replace(/^#+\s/, '')}</h3>`;
  if (b.startsWith('&gt; ')) return `<blockquote class="blockquote border-start border-4 border-primary ps-3 my-3">${b.slice(5)}</blockquote>`;
  return `<p class="mb-3 lh-lg">${b.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>').replace(/\*(.+?)\*/g, '<em>$1</em>').replace(/\n/g, '<br>')}</p>`;
}).join('');

function setTheme(m) {
  const mode = m === 'dark' ? 'dark' : 'light';
  document.documentElement.setAttribute('data-bs-theme', mode);
  localStorage.setItem('indian_crease_theme', mode);
  const btn = document.getElementById('theme-toggle-btn');
  if (btn) btn.innerHTML = `<i class="bi ${mode === 'dark' ? 'bi-sun-fill' : 'bi-moon-stars-fill'}"></i>`;
}
setTheme(localStorage.getItem('indian_crease_theme') || 'light');

const requireAuth = () => Token.access() ? true : ((location.href = `./auth.html?next=${encodeURIComponent(location.pathname + location.search)}`), false);

const cardHtml = (a) => `
  <div class="card h-100 shadow-sm blog-card">
    <a href="./article.html?slug=${encodeURIComponent(a.slug)}" class="blog-card-media">
      <img src="${esc(coverUrl(a.cover_url))}" class="cover-img" alt="${esc(a.title)}">
      <span class="badge rounded-pill card-cat-badge" style="background:${esc(a.category?.accent_color || '#1d4ed8')}">${esc(a.category?.name || 'Cricket')}</span>
      <span class="card-read-pill"><i class="bi bi-clock me-1"></i>${a.read_time_minutes} min read</span>
    </a>
    <div class="card-body p-4 d-flex flex-column">
      <h5 class="mb-2"><a href="./article.html?slug=${encodeURIComponent(a.slug)}" class="text-decoration-none text-body blog-card-title">${esc(a.title)}</a></h5>
      <p class="card-text text-body-secondary small flex-grow-1 mb-0 blog-card-excerpt">${esc(a.excerpt)}</p>
    </div>
    <div class="card-footer bg-transparent px-4 py-3 d-flex justify-content-between align-items-center">
      <div class="d-flex align-items-center gap-2">
        <span class="avatar-circle" style="width:32px;height:32px;font-size:0.75rem;background:${esc(a.author?.avatar_color || '#1d4ed8')}">${esc(a.author?.initials || 'YJ')}</span>
        <div class="small lh-sm"><div class="fw-semibold">${esc(a.author?.full_name || 'Yash Joshi')}</div><span class="text-body-secondary" style="font-size:0.75rem">${esc(fmtDate(a.published_at))}</span></div>
      </div>
      <div class="d-flex gap-1">
        <button class="btn btn-sm rounded-pill px-2 ${a.is_liked ? 'btn-danger' : 'btn-outline-secondary'} js-like" data-slug="${esc(a.slug)}"><i class="bi ${a.is_liked ? 'bi-heart-fill' : 'bi-heart'}"></i> ${a.likes_count || 0}</button>
        <button class="btn btn-sm rounded-pill px-2 ${a.is_bookmarked ? 'btn-primary' : 'btn-outline-secondary'} js-bm" data-slug="${esc(a.slug)}"><i class="bi ${a.is_bookmarked ? 'bi-bookmark-fill' : 'bi-bookmark'}"></i></button>
      </div>
    </div>
  </div>`;

function bindCardActions(root, onUnbm) {
  root.querySelectorAll('.js-like').forEach((b) => b.addEventListener('click', async () => {
    if (!requireAuth()) return;
    try { const r = await api(`/articles/${encodeURIComponent(b.dataset.slug)}/like/`, { method: 'POST' }); b.className = `btn btn-sm rounded-pill px-2 ${r.liked ? 'btn-danger' : 'btn-outline-secondary'} js-like`; b.innerHTML = `<i class="bi ${r.liked ? 'bi-heart-fill' : 'bi-heart'}"></i> ${r.likes_count}`; }
    catch (e) { toast(e.message, 'danger'); }
  }));
  root.querySelectorAll('.js-bm').forEach((b) => b.addEventListener('click', async () => {
    if (!requireAuth()) return;
    try { const r = await api(`/articles/${encodeURIComponent(b.dataset.slug)}/bookmark/`, { method: 'POST' }); b.className = `btn btn-sm rounded-pill px-2 ${r.bookmarked ? 'btn-primary' : 'btn-outline-secondary'} js-bm`; b.innerHTML = `<i class="bi ${r.bookmarked ? 'bi-bookmark-fill' : 'bi-bookmark'}"></i>`; toast(r.bookmarked ? 'Saved.' : 'Removed.'); if (!r.bookmarked && onUnbm) onUnbm(); }
    catch (e) { toast(e.message, 'danger'); }
  }));
}

async function initNav() {
  if (Token.access()) { try { Token.save({ user: await api('/auth/me/') }); } catch (e) { if (e.status === 401 || e.status === 403) Token.clear(); } }
  const u = Token.user(), logged = Boolean(Token.access() && u);
  const page = location.pathname.split('/').pop() || 'index.html';
  const nav = (file, label) => `<li class="nav-item"><a class="nav-link ${page === file ? 'active fw-semibold' : ''}" href="./${file}">${label}</a></li>`;
  document.getElementById('site-header').innerHTML = `
    <nav class="navbar navbar-expand-lg bg-body-tertiary border-bottom sticky-top"><div class="container">
      <a class="navbar-brand d-flex align-items-center gap-2 fw-bold" href="./index.html"><img src="./images/logo-crest.svg" width="32" height="32" class="rounded">The Indian Crease</a>
      <button class="navbar-toggler" data-bs-toggle="collapse" data-bs-target="#nav"><span class="navbar-toggler-icon"></span></button>
      <div class="collapse navbar-collapse" id="nav">
        <ul class="navbar-nav me-auto">${nav('index.html', 'Explore')}${nav('editor.html', 'Write Story')}${nav('dashboard.html', 'Author Desk')}${nav('bookmarks.html', 'Saved List')}</ul>
        <div class="d-flex align-items-center gap-2">
          <button id="theme-toggle-btn" class="btn btn-outline-secondary btn-sm rounded-circle" style="width:34px;height:34px;" type="button"></button>
          ${logged ? `<a href="./editor.html" class="btn btn-primary btn-sm">New Post</a><div class="dropdown"><button class="btn btn-outline-secondary btn-sm dropdown-toggle" data-bs-toggle="dropdown">${esc(u.full_name || u.username)}</button><ul class="dropdown-menu dropdown-menu-end"><li><a class="dropdown-item" href="./dashboard.html">Author Desk</a></li><li><a class="dropdown-item" href="./bookmarks.html">Saved Articles</a></li><li><a class="dropdown-item" href="./profile.html">Profile &amp; Password</a></li><li><hr class="dropdown-divider"></li><li><button class="dropdown-item text-danger" id="logout-btn" type="button">Sign Out</button></li></ul></div>` : `<a href="./auth.html" class="btn btn-outline-primary btn-sm">Sign In</a><a href="./auth.html?tab=register" class="btn btn-primary btn-sm">Register</a>`}
        </div>
      </div>
    </div></nav>`;
  document.getElementById('logout-btn')?.addEventListener('click', async () => { try { await api('/auth/logout/', { method: 'POST' }); } catch {} Token.clear(); location.href = './index.html'; });
  document.getElementById('theme-toggle-btn')?.addEventListener('click', () => setTheme(document.documentElement.getAttribute('data-bs-theme') === 'dark' ? 'light' : 'dark'));
  setTheme(localStorage.getItem('indian_crease_theme') || 'light');
  const foot = document.getElementById('site-footer');
  if (foot) foot.innerHTML = `<footer class="bg-body-tertiary border-top py-4 mt-5"><div class="container d-flex justify-content-between small text-body-secondary"><span><strong>The Indian Crease</strong> &mdash; Cricket Magazine</span><a href="./profile.html" class="text-decoration-none text-body-secondary">Profile</a></div></footer>`;
  document.querySelectorAll('.js-toggle-pw').forEach((b) => b.addEventListener('click', () => { const i = document.getElementById(b.dataset.target); if (i) { i.type = i.type === 'password' ? 'text' : 'password'; b.innerHTML = `<i class="bi ${i.type === 'text' ? 'bi-eye-slash' : 'bi-eye'}"></i>`; } }));
  return u;
}

async function initHome() {
  let cat = '', page = 1, heroIdx = 0, cats = [];
  const renderHero = (stories) => {
    const h = document.getElementById('hero-section');
    if (!stories.length || cat || page > 1) { h.innerHTML = ''; return; }
    const top = stories.slice(0, 3), a = top[heroIdx] || top[0];
    h.innerHTML = `<div class="card hero-card"><div class="row g-0"><div class="col-lg-6 p-4 p-lg-5 d-flex flex-column justify-content-between"><div>
      <div class="d-flex justify-content-between align-items-center mb-2"><span class="badge rounded-pill text-bg-primary">${esc(a.category?.name || 'Cricket')}</span><small class="hero-sub fw-medium">${a.read_time_minutes} min &bull; ${a.views_count} views</small></div>
      <h1 class="h3 fw-bold mb-2"><a href="./article.html?slug=${encodeURIComponent(a.slug)}" class="hero-title">${esc(a.title)}</a></h1>
      <p class="hero-sub mb-3">${esc(a.subtitle || a.excerpt)}</p>
      <div class="d-flex justify-content-between align-items-center mb-3"><small class="fw-semibold">${esc(a.author?.full_name || 'Yash Joshi')} &bull; <span class="hero-sub fw-normal">${esc(fmtDate(a.published_at))}</span></small><a href="./article.html?slug=${encodeURIComponent(a.slug)}" class="btn btn-primary btn-sm rounded-pill px-3 fw-semibold">Read Story</a></div>
      </div><div class="pt-3 border-top border-secondary-subtle d-flex flex-wrap gap-2">${top.map((s, i) => `<button class="btn btn-sm rounded-pill ${i === heroIdx ? 'btn-primary fw-semibold' : 'btn-outline-secondary'} js-hb" data-i="${i}">0${i + 1} &bull; ${esc(s.category?.name || 'Story')}</button>`).join('')}</div></div>
      <div class="col-lg-6"><a href="./article.html?slug=${encodeURIComponent(a.slug)}"><img src="${esc(coverUrl(a.cover_url))}" class="w-100 hero-img" alt="${esc(a.title)}"></a></div></div></div>`;
    h.querySelectorAll('.js-hb').forEach((b) => b.addEventListener('click', () => { heroIdx = +b.dataset.i; renderHero(top); }));
  };
  const renderCats = () => {
    const host = document.getElementById('category-pills');
    host.innerHTML = [`<button class="btn btn-sm ${!cat ? 'btn-primary' : 'btn-outline-secondary'} js-c" data-c="">All Blogs</button>`, ...cats.map((c) => `<button class="btn btn-sm ${cat === c.slug ? 'btn-primary' : 'btn-outline-secondary'} js-c" data-c="${esc(c.slug)}">${esc(c.name)} (${c.articles_count})</button>`)].join('');
    host.querySelectorAll('.js-c').forEach((b) => b.addEventListener('click', () => { cat = b.dataset.c; page = 1; renderCats(); load(); }));
  };
  const load = async () => {
    const q = new URLSearchParams({ page, ordering: '-published_at' });
    if (cat) q.set('category', cat);
    const data = await api(`/articles/?${q}`), items = data.results || [], grid = document.getElementById('articles-grid');
    renderHero(items);
    document.getElementById('feed-status').textContent = `${data.count || 0} blogs`;
    grid.innerHTML = items.length ? items.map((a) => `<div class="col-md-6 col-lg-4">${cardHtml(a)}</div>`).join('') : '<div class="col-12"><div class="card card-body text-center">No stories found.</div></div>';
    bindCardActions(grid);
    const total = Math.ceil((data.count || 0) / 9);
    document.getElementById('pagination-controls').innerHTML = total > 1 ? `<div class="d-flex justify-content-center gap-3 mt-4"><button id="pp" class="btn btn-sm btn-outline-secondary" ${!data.previous ? 'disabled' : ''}>Previous</button><span class="small">Page ${page} of ${total}</span><button id="np" class="btn btn-sm btn-outline-secondary" ${!data.next ? 'disabled' : ''}>Next</button></div>` : '';
    document.getElementById('pp')?.addEventListener('click', () => { page--; load(); });
    document.getElementById('np')?.addEventListener('click', () => { page++; load(); });
  };
  cats = await api('/categories/').catch(() => []);
  renderCats();
  await load();
}

async function initArticle() {
  const slug = qParam('slug'), host = document.getElementById('article-container');
  window.addEventListener('scroll', () => { const h = document.documentElement.scrollHeight - innerHeight; document.getElementById('reading-progress-bar').style.width = `${h > 0 ? Math.min(100, (scrollY / h) * 100) : 0}%`; }, { passive: true });
  if (!slug) { host.innerHTML = '<div class="alert alert-warning">No article specified.</div>'; return; }
  const loadComments = async () => {
    const list = document.getElementById('comments-list'), comments = await api(`/articles/${encodeURIComponent(slug)}/comments/`).catch(() => []);
    document.getElementById('comments-count-badge').textContent = comments.length;
    list.innerHTML = comments.length ? comments.map((c) => `<div class="card comment-card mb-3"><div class="card-body p-3"><div class="d-flex justify-content-between align-items-center mb-2"><div class="d-flex align-items-center gap-2"><span class="avatar-circle" style="width:32px;height:32px;font-size:0.74rem;background:${esc(c.author?.avatar_color || '#1d4ed8')}">${esc(c.author?.initials || 'YJ')}</span><div class="small lh-sm"><div class="fw-bold">${esc(c.author?.full_name || c.author?.username)}</div><span class="text-body-secondary">${esc(fmtDate(c.created_at))}</span></div></div>${c.can_delete ? `<button class="btn btn-sm btn-outline-danger rounded-pill js-dc" data-id="${c.id}"><i class="bi bi-trash"></i></button>` : ''}</div><p class="mb-0">${esc(c.body)}</p></div></div>`).join('') : '<p class="text-body-secondary">No comments yet.</p>';
    list.querySelectorAll('.js-dc').forEach((b) => b.addEventListener('click', async () => { await api(`/articles/${encodeURIComponent(slug)}/comments/${b.dataset.id}/`, { method: 'DELETE' }); toast('Comment deleted.', 'info'); loadComments(); }));
  };
  const render = (a) => {
    document.title = `${a.title} — The Indian Crease`;
    const draft = a.status === 'draft';
    host.innerHTML = `<div class="article-reader-shell">${draft ? `<div class="alert alert-warning d-flex justify-content-between align-items-center mb-4"><span><strong>Draft:</strong> Not published.</span><div class="d-flex gap-2"><a href="./editor.html?slug=${encodeURIComponent(a.slug)}" class="btn btn-sm btn-outline-dark">Edit</a><button id="pub-now" class="btn btn-sm btn-primary">Publish</button></div></div>` : ''}
      <div class="d-flex flex-wrap align-items-center gap-2 mb-3"><span class="badge rounded-pill px-3 py-2" style="background:${esc(a.category?.accent_color || '#1d4ed8')}">${esc(a.category?.name || 'Cricket')}</span><small class="text-body-secondary fw-medium">${a.read_time_minutes} min read &bull; ${a.views_count} reads &bull; ${esc(fmtDate(a.published_at || a.created_at))}</small></div>
      <h1 class="display-6 fw-bold mb-3">${esc(a.title)}</h1>${a.subtitle ? `<p class="lead text-body-secondary mb-4">${esc(a.subtitle)}</p>` : ''}
      <div class="d-flex flex-wrap justify-content-between align-items-center gap-3 py-3 mb-4 border-top border-bottom">
        <div class="d-flex align-items-center gap-2"><span class="avatar-circle" style="width:44px;height:44px;background:${esc(a.author?.avatar_color || '#1d4ed8')}">${esc(a.author?.initials || 'YJ')}</span><div class="small lh-sm"><div class="fw-bold fs-6">${esc(a.author?.full_name || 'Yash Joshi')}</div><div class="text-body-secondary">${esc(a.author?.byline_title || 'Writer')}</div></div></div>
        <div class="d-flex gap-2">${!draft ? `<button id="dl" class="btn btn-sm rounded-pill px-3 ${a.is_liked ? 'btn-danger' : 'btn-outline-secondary'}"><i class="bi ${a.is_liked ? 'bi-heart-fill' : 'bi-heart'}"></i> ${a.likes_count || 0}</button><button id="db" class="btn btn-sm rounded-pill px-3 ${a.is_bookmarked ? 'btn-primary' : 'btn-outline-secondary'}"><i class="bi ${a.is_bookmarked ? 'bi-bookmark-fill' : 'bi-bookmark'}"></i> ${a.is_bookmarked ? 'Saved' : 'Save'}</button><button id="ds" class="btn btn-sm rounded-pill px-3 btn-outline-secondary"><i class="bi bi-share"></i></button>` : ''}${a.is_owner ? `<a href="./editor.html?slug=${encodeURIComponent(a.slug)}" class="btn btn-sm rounded-pill px-3 btn-outline-primary">Edit</a>` : ''}</div>
      </div>
      <div class="article-hero-frame mb-4"><img src="${esc(coverUrl(a.cover_url))}" class="article-cover" alt="${esc(a.title)}"></div>
      <div class="article-prose mb-4">${mdHtml(a.content)}</div>
      ${(a.tags_list || []).length ? `<div class="d-flex flex-wrap gap-2 mb-4">${a.tags_list.map((t) => `<span class="article-tag">#${esc(t)}</span>`).join('')}</div>` : ''}
      ${!draft ? `<section class="pt-4 border-top"><h4 class="fw-bold mb-3">Discussion (<span id="comments-count-badge">${a.comments_count || 0}</span>)</h4><div id="c-box" class="mb-3"></div><div id="comments-list"></div></section>` : ''}</div>`;
    document.getElementById('pub-now')?.addEventListener('click', async () => { render(await api(`/articles/${encodeURIComponent(a.slug)}/publish/`, { method: 'POST' })); toast('Published!'); });
    document.getElementById('ds')?.addEventListener('click', () => navigator.clipboard?.writeText(location.href).then(() => toast('Link copied!', 'info')));
    document.getElementById('dl')?.addEventListener('click', async () => { if (!requireAuth()) return; const r = await api(`/articles/${encodeURIComponent(a.slug)}/like/`, { method: 'POST' }); const b = document.getElementById('dl'); b.className = `btn btn-sm rounded-pill px-3 ${r.liked ? 'btn-danger' : 'btn-outline-secondary'}`; b.innerHTML = `<i class="bi ${r.liked ? 'bi-heart-fill' : 'bi-heart'}"></i> ${r.likes_count}`; });
    document.getElementById('db')?.addEventListener('click', async () => { if (!requireAuth()) return; const r = await api(`/articles/${encodeURIComponent(a.slug)}/bookmark/`, { method: 'POST' }); const b = document.getElementById('db'); b.className = `btn btn-sm rounded-pill px-3 ${r.bookmarked ? 'btn-primary' : 'btn-outline-secondary'}`; b.innerHTML = `<i class="bi ${r.bookmarked ? 'bi-bookmark-fill' : 'bi-bookmark'}"></i> ${r.bookmarked ? 'Saved' : 'Save'}`; toast(r.bookmarked ? 'Saved!' : 'Removed.'); });
    if (!draft) {
      const box = document.getElementById('c-box');
      if (Token.access()) {
        box.innerHTML = `<form id="cf" class="card card-body"><textarea id="cb" class="form-control mb-2" rows="2" placeholder="Write a comment..." required></textarea><div class="text-end"><button class="btn btn-primary btn-sm">Post Comment</button></div></form>`;
        document.getElementById('cf').addEventListener('submit', async (e) => { e.preventDefault(); await api(`/articles/${encodeURIComponent(a.slug)}/comments/`, { method: 'POST', body: { body: document.getElementById('cb').value.trim() } }); document.getElementById('cb').value = ''; toast('Comment posted!'); loadComments(); });
      } else box.innerHTML = `<div class="alert alert-secondary d-flex justify-content-between align-items-center"><span>Sign in to comment.</span><a href="./auth.html?next=${encodeURIComponent(location.pathname + location.search)}" class="btn btn-sm btn-primary">Sign In</a></div>`;
      loadComments();
    }
  };
  const art = await api(`/articles/${encodeURIComponent(slug)}/`);
  render(art);
  const rel = ((await api('/articles/')).results || []).filter((x) => x.slug !== art.slug).slice(0, 3);
  if (rel.length) { document.getElementById('related-dispatches-section').classList.remove('d-none'); const g = document.getElementById('related-dispatches-grid'); g.innerHTML = rel.map((x) => `<div class="col-md-4">${cardHtml(x)}</div>`).join(''); bindCardActions(g); }
}

async function initEditor() {
  if (!requireAuth()) return;
  const PRESETS = [['SG Leather & Willow', './images/cover-leather-willow.jpg'], ['Wankhede Floodlights', './images/cover-t20-floodlights.jpg'], ['Wagon Wheel Tactics', './images/cover-tactics-wagon.jpg']];
  const slug = qParam('slug'); let preset = PRESETS[0][1];
  const setPreviewCover = (src) => { const img = document.getElementById('preview-cover'); if (img) img.src = coverUrl(src); };
  const renderP = () => {
    const h = document.getElementById('preset-covers-grid');
    h.innerHTML = PRESETS.map(([l, u]) => `<div class="col-4"><div class="preset-cover-option ${preset === u ? 'selected' : ''}" data-u="${u}"><img src="${u}" alt="${l}"><div class="small text-center py-1 text-truncate px-1">${l}</div></div></div>`).join('');
    h.querySelectorAll('.preset-cover-option').forEach((el) => el.addEventListener('click', () => { preset = el.dataset.u; document.getElementById('cover-url-input').value = preset; document.getElementById('cover-file-input').value = ''; setPreviewCover(preset); renderP(); }));
  };
  const preview = () => {
    document.getElementById('preview-title').textContent = document.getElementById('title-input').value.trim() || 'Your Cricket Headline Appears Here';
    document.getElementById('preview-subtitle').textContent = document.getElementById('subtitle-input').value.trim();
    const b = document.getElementById('content-input').value.trim(), words = b ? b.split(/\s+/).length : 0;
    document.getElementById('preview-stats').textContent = `${words} words • ${Math.max(1, Math.ceil(words / 210))} min`;
    document.getElementById('preview-prose').innerHTML = b ? mdHtml(b) : '<p class="text-body-secondary">Start writing to see preview.</p>';
  };
  renderP();
  const cats = await api('/categories/').catch(() => []);
  document.getElementById('category-select').innerHTML = '<option value="">Select category...</option>' + cats.map((c) => `<option value="${c.id}">${esc(c.name)}</option>`).join('');
  if (slug) {
    document.getElementById('editor-page-heading').textContent = 'Edit Dispatch';
    const a = await api(`/articles/${encodeURIComponent(slug)}/?no_count=1`);
    if (!a.is_owner) { location.href = './dashboard.html'; return; }
    ['title', 'subtitle', 'excerpt', 'tags', 'content'].forEach((k) => { document.getElementById(`${k}-input`).value = a[k] || ''; });
    document.getElementById('category-select').value = a.category ? String(a.category.id) : '';
    document.getElementById('featured-checkbox').checked = Boolean(a.is_featured);
    document.getElementById('cover-url-input').value = a.cover_url || '';
    setPreviewCover(a.cover_url);
  } else { document.getElementById('cover-url-input').value = preset; setPreviewCover(preset); }
  document.getElementById('cover-url-input').addEventListener('input', (e) => setPreviewCover(e.target.value.trim() || preset));
  document.getElementById('cover-file-input').addEventListener('change', (e) => { if (e.target.files[0]) { preset = ''; renderP(); setPreviewCover(URL.createObjectURL(e.target.files[0])); } });
  document.querySelectorAll('.js-fmt').forEach((b) => b.addEventListener('click', () => { const ta = document.getElementById('content-input'), pos = ta.selectionStart || 0; ta.value = ta.value.slice(0, pos) + b.dataset.ins + ta.value.slice(pos); ta.focus(); preview(); }));
  const save = async (status) => {
    const fd = new FormData(), err = document.getElementById('editor-error-box'); err.classList.add('d-none');
    ['title', 'subtitle', 'excerpt', 'tags', 'content'].forEach((k) => fd.append(k, document.getElementById(`${k}-input`).value.trim()));
    if (document.getElementById('category-select').value) fd.append('category_id', document.getElementById('category-select').value);
    fd.append('status', status); fd.append('is_featured', document.getElementById('featured-checkbox').checked ? 'true' : 'false');
    const f = document.getElementById('cover-file-input').files[0];
    f ? fd.append('cover_image', f) : fd.append('cover_image_url', document.getElementById('cover-url-input').value.trim() || preset);
    try { const s = await api(slug ? `/articles/${encodeURIComponent(slug)}/` : '/articles/', { method: slug ? 'PATCH' : 'POST', body: fd }); toast(status === 'published' ? 'Published!' : 'Draft saved!'); setTimeout(() => { location.href = status === 'published' ? `./article.html?slug=${encodeURIComponent(s.slug)}` : './dashboard.html'; }, 450); }
    catch (e) { err.textContent = e.message; err.classList.remove('d-none'); }
  };
  ['title-input', 'subtitle-input', 'content-input'].forEach((id) => document.getElementById(id).addEventListener('input', preview));
  document.getElementById('save-draft-btn').addEventListener('click', () => save('draft'));
  document.getElementById('publish-btn').addEventListener('click', () => save('published'));
  preview();
}

async function initDashboard(u) {
  if (!requireAuth()) return;
  if (u?.full_name) document.getElementById('desk-welcome-title').textContent = `${u.full_name}'s Author Desk`;
  let filter = '';
  const load = async () => {
    const items = (await api('/articles/my/')).results || [], pub = items.filter((a) => a.status === 'published').length;
    document.getElementById('desk-stats').innerHTML = [['Published', pub, 'text-success', 'stat-green'], ['Drafts', items.length - pub, 'text-warning', 'stat-orange'], ['Total Reads', items.reduce((s, a) => s + (a.views_count || 0), 0), 'text-primary', 'stat-blue'], ['Likes', items.reduce((s, a) => s + (a.likes_count || 0), 0), 'text-danger', 'stat-red']].map(([l, v, c, t]) => `<div class="col-6 col-md-3"><div class="card card-body text-center shadow-sm stat-tile ${t}"><div class="fs-3 fw-bold ${c}">${v}</div><small class="text-body-secondary">${l}</small></div></div>`).join('');
    const vis = filter ? items.filter((a) => a.status === filter) : items, list = document.getElementById('desk-articles-list');
    list.innerHTML = vis.length ? vis.map((a) => `<div class="card mb-3"><div class="card-body"><div class="row g-3 align-items-center"><div class="col-auto"><img src="${esc(coverUrl(a.cover_url))}" class="rounded thumb-img"></div><div class="col"><div class="mb-1"><span class="badge ${a.status === 'published' ? 'text-bg-success' : 'text-bg-warning'} me-2">${a.status}</span><small class="text-body-secondary">${esc(fmtDate(a.updated_at))}</small></div><a href="./article.html?slug=${encodeURIComponent(a.slug)}" class="h6 fw-bold text-decoration-none text-body d-block mb-1">${esc(a.title)}</a><small class="text-body-secondary">${a.views_count} reads &bull; ${a.likes_count} likes &bull; ${a.comments_count} comments</small></div><div class="col-md-auto d-flex gap-2"><a href="./editor.html?slug=${encodeURIComponent(a.slug)}" class="btn btn-sm btn-outline-secondary">Edit</a><button class="btn btn-sm ${a.status === 'published' ? 'btn-outline-secondary' : 'btn-primary'} js-tg" data-s="${esc(a.slug)}" data-p="${a.status === 'published'}">${a.status === 'published' ? 'Move to Draft' : 'Publish'}</button><button class="btn btn-sm btn-outline-danger js-dl" data-s="${esc(a.slug)}" data-t="${esc(a.title)}"><i class="bi bi-trash"></i></button></div></div></div></div>`).join('') : '<div class="card card-body text-center py-4">No stories found.</div>';
    list.querySelectorAll('.js-tg').forEach((b) => b.addEventListener('click', async () => { await api(`/articles/${encodeURIComponent(b.dataset.s)}/${b.dataset.p === 'true' ? 'unpublish' : 'publish'}/`, { method: 'POST' }); toast('Updated!'); load(); }));
    list.querySelectorAll('.js-dl').forEach((b) => b.addEventListener('click', async () => { if (!confirm(`Delete "${b.dataset.t}"?`)) return; await api(`/articles/${encodeURIComponent(b.dataset.s)}/`, { method: 'DELETE' }); toast('Deleted.', 'info'); load(); }));
  };
  document.querySelectorAll('.js-desk-filter').forEach((b) => b.addEventListener('click', () => { document.querySelectorAll('.js-desk-filter').forEach((x) => { x.className = 'btn btn-outline-primary js-desk-filter'; }); b.className = 'btn btn-primary js-desk-filter'; filter = b.dataset.status || ''; load(); }));
  load();
}

async function initBookmarks() {
  if (!requireAuth()) return;
  const load = async () => {
    const items = (await api('/articles/bookmarks/')).results || [], g = document.getElementById('bookmarks-grid');
    g.innerHTML = items.length ? items.map((a) => `<div class="col-md-6 col-lg-4">${cardHtml(a)}</div>`).join('') : '<div class="col-12"><div class="card card-body text-center">Your reading list is empty.</div></div>';
    bindCardActions(g, load);
  };
  load();
}

async function initProfile(u) {
  if (!requireAuth() || !u) return;
  const renderC = (sel) => { const h = document.getElementById('avatar-color-choices'); h.innerHTML = ['#0d6efd', '#ea580c', '#198754', '#6f42c1', '#dc3545', '#212529'].map((c) => `<button type="button" class="btn rounded-circle p-0 border-2 ${sel === c ? 'border-dark' : 'border-white'}" style="width:30px;height:30px;background:${c}" data-c="${c}"></button>`).join(''); h.querySelectorAll('button').forEach((b) => b.addEventListener('click', () => { document.getElementById('profile-avatar-color').value = b.dataset.c; renderC(b.dataset.c); })); };
  document.getElementById('profile-first-name').value = u.first_name || ''; document.getElementById('profile-last-name').value = u.last_name || ''; document.getElementById('profile-email').value = u.email || '';
  document.getElementById('profile-byline').value = u.byline_title || ''; document.getElementById('profile-team').value = u.favorite_team || ''; document.getElementById('profile-bio').value = u.bio || '';
  document.getElementById('profile-avatar-color').value = u.avatar_color || '#0d6efd'; renderC(u.avatar_color || '#0d6efd');
  document.getElementById('profile-badge-summary').innerHTML = `<div class="d-flex align-items-center gap-3"><span class="avatar-circle" style="width:46px;height:46px;background:${esc(u.avatar_color || '#0d6efd')}">${esc(u.initials || 'YJ')}</span><div><h4 class="fw-bold mb-0">${esc(u.full_name)}</h4><small class="text-body-secondary">@${esc(u.username)}</small></div></div>`;
  document.getElementById('profile-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    try { Token.save({ user: await api('/auth/me/', { method: 'PATCH', body: { first_name: document.getElementById('profile-first-name').value.trim(), last_name: document.getElementById('profile-last-name').value.trim(), email: document.getElementById('profile-email').value.trim(), byline_title: document.getElementById('profile-byline').value.trim(), favorite_team: document.getElementById('profile-team').value.trim(), bio: document.getElementById('profile-bio').value.trim(), avatar_color: document.getElementById('profile-avatar-color').value } }) }); await initNav(); toast('Profile updated!'); }
    catch (err) { toast(err.message, 'danger'); }
  });
  document.getElementById('change-password-form').addEventListener('submit', async (e) => {
    e.preventDefault(); const err = document.getElementById('password-error'); err.classList.add('d-none');
    const np = document.getElementById('new-password').value, npc = document.getElementById('new-password-confirm').value;
    if (np !== npc) { err.textContent = 'New passwords do not match.'; err.classList.remove('d-none'); return; }
    try { Token.save(await api('/auth/change-password/', { method: 'POST', body: { current_password: document.getElementById('current-password').value, new_password: np, new_password_confirm: npc } })); e.target.reset(); toast('Password updated!'); }
    catch (ex) { err.textContent = ex.message; err.classList.remove('d-none'); }
  });
}

async function initAuth(u) {
  const n = qParam('next'), next = n && n.startsWith('/') && !n.startsWith('//') ? n : './index.html';
  if (u) { location.href = next; return; }
  if (qParam('tab') === 'register' && window.bootstrap) new bootstrap.Tab(document.getElementById('register-tab-btn')).show();
  const showE = (id, m) => { const el = document.getElementById(id); el.textContent = m || ''; el.classList.toggle('d-none', !m); };
  document.getElementById('login-form').addEventListener('submit', async (e) => {
    e.preventDefault(); showE('login-error', '');
    try { const d = await api('/auth/login/', { method: 'POST', body: { username: document.getElementById('login-identifier').value.trim(), password: document.getElementById('login-password').value } }); Token.save(d); toast(`Welcome back, ${d.user.full_name}!`); setTimeout(() => { location.href = next; }, 350); }
    catch (ex) { showE('login-error', ex.message); }
  });
  document.getElementById('register-form').addEventListener('submit', async (e) => {
    e.preventDefault(); showE('register-error', '');
    try { const d = await api('/auth/register/', { method: 'POST', body: { username: document.getElementById('reg-username').value.trim(), email: document.getElementById('reg-email').value.trim(), first_name: document.getElementById('reg-first-name').value.trim(), last_name: document.getElementById('reg-last-name').value.trim(), byline_title: document.getElementById('reg-byline').value.trim(), favorite_team: document.getElementById('reg-team').value.trim(), password: document.getElementById('reg-password').value, password_confirm: document.getElementById('reg-password-confirm').value } }); Token.save(d); toast('Account created!'); setTimeout(() => { location.href = next; }, 350); }
    catch (ex) { showE('register-error', ex.message); }
  });
}

(async () => {
  const u = await initNav();
  if (document.getElementById('articles-grid')) return initHome();
  if (document.getElementById('article-container')) return initArticle();
  if (document.getElementById('title-input')) return initEditor();
  if (document.getElementById('desk-articles-list')) return initDashboard(u);
  if (document.getElementById('bookmarks-grid')) return initBookmarks();
  if (document.getElementById('profile-form')) return initProfile(u);
  if (document.getElementById('login-form')) return initAuth(u);
})().catch((e) => toast(e.message, 'danger'));
