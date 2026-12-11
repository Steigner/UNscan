/* UNscan website. Small progressive enhancements; the page works without this file.
 *   1. puts the visitor's system first in the download buttons and cards,
 *   2. shows the version and the download count (from the public GitHub API),
 *   3. replays the hero demo and switches the app screenshots,
 *   4. dismisses the language picker when the visitor moves away. */
(function () {
  'use strict';

  const body = document.body;
  const repo = body.dataset.repo;
  const minimum = Number(body.dataset.min) || 100;
  document.documentElement.classList.add('js');

  /* ----- 1. the visitor's system ----- */
  function detectSystem() {
    const hint = (navigator.userAgentData && navigator.userAgentData.platform) || '';
    const agent = navigator.userAgent || '';
    const text = `${hint} ${agent}`;
    if (/Android|iPhone|iPad|iPod|CrOS/i.test(text) || (/Macintosh/i.test(agent) && navigator.maxTouchPoints > 1)) return 'mobile';
    if (/Win/i.test(text)) return 'windows';
    if (/Mac/i.test(text)) return 'macos';
    if (/Linux|X11/i.test(text)) return 'linux';
    return 'other';
  }

  function label(button, primary) {
    const text = button.querySelector('span');
    text.textContent = primary ? button.dataset.primary : button.dataset.secondary;
    button.classList.toggle('btn-primary', primary);
    button.classList.toggle('btn-tertiary', !primary);
    button.style.order = primary ? '1' : '2';
  }

  const system = detectSystem();
  document.querySelectorAll('[data-dl]').forEach((group) => {
    group.querySelectorAll('[data-os]').forEach((button) => {
      if (system === 'macos' || system === 'linux') label(button, button.dataset.os === system);
      else if (system !== 'mobile') label(button, button.dataset.os === 'windows');
    });
  });
  if (system === 'mobile') document.querySelectorAll('.dl-mobile').forEach((note) => { note.hidden = false; });
  document.querySelectorAll('.os-card').forEach((card) => {
    const yours = card.dataset.os === system;
    card.classList.toggle('is-yours', yours);
    card.querySelector('.os-tag').hidden = !yours;
    if (yours) card.style.order = '-1';
  });

  /* ----- 2. version and download count ----- */
  function show(release, total) {
    const box = document.querySelector('[data-stats]');
    if (!box) return;
    const version = box.querySelector('[data-version]');
    const downloads = box.querySelector('[data-downloads]');
    if (release) version.textContent = version.dataset.version.replace('{v}', release.tag_name.replace(/^v/, ''));
    if (total >= minimum) downloads.textContent = downloads.dataset.downloads.replace('{n}', total.toLocaleString(document.documentElement.lang));
    box.hidden = !(release || total >= minimum);
  }

  function summarize(releases) {
    const published = releases.filter((item) => !item.draft);
    const latest = published.find((item) => !item.prerelease) || published[0];
    const files = [body.dataset.windows, body.dataset.macos, body.dataset.linux];
    let total = 0;
    published.forEach((item) => item.assets.forEach((asset) => {
      if (files.includes(asset.name)) total += asset.download_count;
    }));
    return { latest, total };
  }

  async function loadStats() {
    if (!document.querySelector('[data-stats]')) return;
    const key = 'unscan-stats';
    try {
      const cached = JSON.parse(sessionStorage.getItem(key) || 'null');
      if (cached && Date.now() - cached.time < 3600000) return show(cached.latest, cached.total);
    } catch (error) { /* no storage: fetch again */ }
    try {
      const response = await fetch(`https://api.github.com/repos/${repo}/releases?per_page=100`, { headers: { Accept: 'application/vnd.github+json' } });
      if (!response.ok) return;
      const { latest, total } = summarize(await response.json());
      const slim = latest ? { tag_name: latest.tag_name } : null;
      try { sessionStorage.setItem(key, JSON.stringify({ time: Date.now(), latest: slim, total })); } catch (error) { /* ignore */ }
      show(slim, total);
    } catch (error) { /* offline or rate limited: show nothing */ }
  }
  loadStats();

  /* ----- 3. hero demo and screenshots ----- */
  const demo = document.querySelector('[data-demo]');
  if (demo) {
    const replay = demo.querySelector('[data-replay]');
    replay.addEventListener('click', () => {
      demo.classList.remove('play');
      void demo.offsetWidth;
      demo.classList.add('play');
    });
  }

  document.querySelectorAll('[data-shots]').forEach((shots) => {
    shots.querySelectorAll('button[data-shot]').forEach((button) => button.addEventListener('click', () => {
      shots.dataset.shot = button.dataset.shot;
      shots.querySelectorAll('button[data-shot]').forEach((other) => other.setAttribute('aria-pressed', String(other === button)));
    }));
  });

  /* ----- 4. language picker ----- */
  const picker = document.querySelector('.language-picker');
  if (picker) {
    const trigger = picker.querySelector('summary');
    document.addEventListener('click', (event) => {
      if (!picker.contains(event.target)) picker.open = false;
    });
    picker.addEventListener('focusout', (event) => {
      if (!picker.contains(event.relatedTarget)) picker.open = false;
    });
    picker.addEventListener('keydown', (event) => {
      if (!picker.open || event.key !== 'Escape') return;
      event.preventDefault();
      picker.open = false;
      trigger.focus();
    });
  }
}());
