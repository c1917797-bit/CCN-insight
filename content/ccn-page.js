/* Revalidate this HTML document on return. No storage or cross-origin requests. */
(() => {
  'use strict';
  if (!/^https?:$/.test(location.protocol)) return;
  const {ccnPage: page, ccnVersion: running} = document.currentScript.dataset;
  const key = '_ccn_release';
  const initial = new URL(location.href);
  const incoming = initial.searchParams.get(key);
  const started = Date.now();
  let checking = false, navigating = false, last = -Infinity;

  // A stale response during a rolling release must not create a reload loop.
  if (incoming === running) {
    initial.searchParams.delete(key);
    try { history.replaceState(history.state, '', initial.pathname + initial.search + initial.hash); } catch {}
  }
  async function check(force = false) {
    if (checking || navigating || (!force && Date.now() - last < 5000)) return;
    if (incoming && incoming !== running && Date.now() - started < 30000) return;
    checking = true;
    last = Date.now();
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 6000);
    try {
      const url = new URL('ccn-versions.json', initial);
      url.searchParams.set('_check', last.toString(36));
      const response = await fetch(url.href, {cache:'no-store', credentials:'same-origin',
        signal:controller.signal, redirect:'error'});
      if (!response.ok) return;
      const manifest = await response.json();
      const version = manifest?.pages?.[page];
      if (manifest?.schema !== 'ccn.pages.v1' || typeof version !== 'string' ||
          !/^[a-f0-9]{20}$/.test(version) || version === running) return;
      // Preserve the reader's current filters and anchor even during a slow check.
      const current = new URL(location.href);
      current.searchParams.set(key, version);
      navigating = true;
      location.replace(current.href);
    } catch {
      // Keep reading offline or if publication is incomplete.
    } finally {
      clearTimeout(timer);
      checking = false;
    }
  }
  window.addEventListener('pageshow', event => { if (event.persisted) check(true); });
  window.addEventListener('online', () => check(true));
  document.addEventListener('visibilitychange', () => { if (!document.hidden) check(); });
  window.addEventListener('hashchange', () => check());
  check();
})();
