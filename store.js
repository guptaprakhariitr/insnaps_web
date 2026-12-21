/* Store links for every page: platform-aware download buttons, attribution,
 * and one store_click analytics event.
 *
 * Same rules as _scripts/store_links.py (keep the two in step):
 *   App Store   <base>?ct=<page_type>_<slot>&mt=8[&pt=<provider token>]
 *   Google Play <base>&referrer=utm_source%3Dinsnaps.app%26utm_medium%3D<page_type>%26utm_campaign%3D<slot>
 *
 * .dl-btn: iPhone/iPad/Mac -> App Store, Android -> Google Play, other desktops
 * -> the download modal when the page has one, else the link's own href
 * (/#download).
 *
 * Kept separate from script.js on purpose: script.js also binds the theme
 * toggle and the hamburger, and the generated pages bind those inline, so
 * loading script.js there would flip the theme twice per click.
 *
 * window.InSnapsStore.url('apple'|'play', slot) / .open(store, slot) / .pageType()
 */
(function () {
  'use strict';

  var APP_ID = '6762338049';
  var APP_STORE_BASE = 'https://apps.apple.com/us/app/insnaps-read-share-world-news/id' + APP_ID;
  var PLAY_BASE = 'https://play.google.com/store/apps/details?id=com.prakshaappthree.appthree';
  // App Store Connect › App Analytics › Campaigns shows the provider token.
  // TODO: set it here and in _scripts/store_links.py.
  var APP_STORE_PT = '';

  var ua = navigator.userAgent || '';
  var isAndroid = /Android/i.test(ua);
  var isIPadOS = /Macintosh/i.test(ua) && navigator.maxTouchPoints > 1;
  var isIOS = /iPhone|iPad|iPod/i.test(ua) || isIPadOS;
  var isMac = /Macintosh/i.test(ua) && !isIPadOS;

  function token(s) {
    return String(s || '').toLowerCase().replace(/[^a-z0-9_]+/g, '_').replace(/^_+|_+$/g, '') || 'other';
  }

  function pageType() {
    var forced = document.body && document.body.getAttribute('data-page-type');
    if (forced) return token(forced);
    var segs = location.pathname.split('/').filter(function (s) { return s && !/\.html$/.test(s); });
    if (!segs.length) return 'home';
    var leaf = segs.length > 1;
    var table = { conflicts: ['conflict', 'conflicts_index'], blog: ['blog', 'blog_index'],
                  answers: ['answer', 'answers_index'], news: ['news', 'news_index'] };
    if (table[segs[0]]) return table[segs[0]][leaf ? 0 : 1];
    var named = { live: 'live', pro: 'pro', support: 'support', partner: 'partner',
                  products: 'products', t: 'topic', a: 'article', privacy: 'privacy' };
    return named[segs[0]] || 'other';
  }

  function url(store, slot, type) {
    type = token(type || pageType());
    slot = token(slot);
    if (store === 'play') {
      return PLAY_BASE + '&referrer=utm_source%3Dinsnaps.app%26utm_medium%3D' + type +
        '%26utm_campaign%3D' + slot;
    }
    var u = APP_STORE_BASE + '?ct=' + (type + '_' + slot).slice(0, 40) + '&mt=8';
    if (APP_STORE_PT) u += '&pt=' + APP_STORE_PT;
    return u;
  }

  function track(store, slot) {
    if (typeof window.gtag !== 'function') return;
    try {
      window.gtag('event', 'store_click', { store: store, page_type: pageType(), slot: token(slot) });
    } catch (_) {}
  }

  function platformStore() {
    if (isAndroid) return 'play';
    if (isIOS || isMac) return 'apple';
    return null;
  }

  function open(store, slot) {
    track(store, slot);
    window.location.href = url(store, slot);
  }

  function storeOf(href) {
    if (!href) return null;
    if (href.indexOf('apps.apple.com/') !== -1 && href.indexOf('id' + APP_ID) !== -1) return 'apple';
    if (href.indexOf('play.google.com/store/apps/details') !== -1 &&
        href.indexOf('com.prakshaappthree.appthree') !== -1) return 'play';
    return null;
  }

  function slotOf(a) {
    var s = a.getAttribute('data-slot');
    if (s) return s;
    if (a.closest('nav')) return 'nav';
    if (a.closest('footer')) return 'footer';
    if (a.closest('.dl-modal')) return 'modal';
    return 'body';
  }

  function showModal() {
    var modal = document.getElementById('downloadModal');
    if (!modal) return false;
    modal.classList.add('open');
    document.body.style.overflow = 'hidden';
    return true;
  }

  document.addEventListener('click', function (e) {
    var a = e.target && e.target.closest ? e.target.closest('a') : null;
    if (!a) return;

    if (a.classList.contains('dl-btn')) {
      var slot = slotOf(a);
      var store = platformStore();
      if (store) {
        e.preventDefault();
        open(store, slot);
        return;
      }
      // Desktop: the modal if this page has one, else follow the href.
      if (showModal()) {
        e.preventDefault();
        if (typeof window.gtag === 'function') {
          window.gtag('event', 'download_modal_open', { page_type: pageType(), slot: token(slot) });
        }
      }
      return;
    }

    var which = storeOf(a.href);
    if (!which) return;
    var s = slotOf(a);
    // Links rendered at runtime (or added by hand) still report their source.
    if (a.href.indexOf('ct=') === -1 && a.href.indexOf('referrer=') === -1) {
      a.href = url(which, s);
    }
    track(which, s);
  }, true);

  window.InSnapsStore = {
    url: url,
    open: open,
    track: track,
    pageType: pageType,
    platformStore: platformStore
  };
})();
