/* Analytics loader for insnaps.app: Google Analytics + Microsoft Clarity.
 *
 * Visitors in the EU/EEA, UK and Switzerland: nothing loads and no analytics
 * cookie is set until they press "Accept". "Reject" is as easy as "Accept".
 * Everyone else: both load at once, as before (owner decision, 2026-12-24).
 *
 * The site is static, so the region comes from the browser time zone. If the
 * zone is unknown or plain UTC, we ask. The choice is kept in localStorage
 * (insnaps-consent = granted | denied) and can be changed from "Cookie choices"
 * in the footer or on /privacy/ (any element with data-cookie-choices).
 *
 * <script data-manage-only> loads the controls without any tracking (/privacy/).
 */
(function () {
  'use strict';

  var GA_ID = 'G-HQQCZ7SLN5';
  var CLARITY_ID = 'zy5lm1l1ob';
  var KEY = 'insnaps-consent';
  var self = document.currentScript;
  var manageOnly = !!(self && self.hasAttribute('data-manage-only'));

  // Europe/* zones that are outside the EU/EEA, UK and Switzerland. Zones that
  // are aliases of a covered country (Belgrade = Zagreb, Ljubljana) stay in.
  var NOT_COVERED = /^Europe\/(Moscow|Istanbul|Minsk|Kiev|Kyiv|Uzhgorod|Zaporozhye|Simferopol|Samara|Saratov|Volgograd|Ulyanovsk|Astrakhan|Kirov|Kaliningrad|Chisinau|Tiraspol|Tirane)$/;
  // Covered places whose zone does not start with Europe/.
  var ALSO_COVERED = /^(Atlantic\/(Canary|Madeira|Azores|Reykjavik|Faroe|Faeroe|Jan_Mayen)|Arctic\/Longyearbyen|Asia\/(Nicosia|Famagusta)|Africa\/Ceuta|America\/(Martinique|Guadeloupe|Cayenne|Marigot)|Indian\/(Reunion|Mayotte)|Iceland|Eire|GB|GB-Eire|Poland|Portugal|WET|CET|MET|EET)$/;

  function needsConsent() {
    var tz = '';
    try { tz = Intl.DateTimeFormat().resolvedOptions().timeZone || ''; } catch (_) {}
    if (!tz || /^(Etc\/|UTC$|GMT$|UCT$)/.test(tz)) return true;
    if (ALSO_COVERED.test(tz)) return true;
    return tz.indexOf('Europe/') === 0 && !NOT_COVERED.test(tz);
  }

  function read() { try { return localStorage.getItem(KEY); } catch (_) { return null; } }
  function write(v) { try { localStorage.setItem(KEY, v); } catch (_) {} }

  var loaded = false;
  function load() {
    if (loaded || manageOnly) return;
    loaded = true;
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { window.dataLayer.push(arguments); };
    window.gtag('js', new Date());
    window.gtag('config', GA_ID);
    window.clarity = window.clarity || function () {
      (window.clarity.q = window.clarity.q || []).push(arguments);
    };
    ['https://www.googletagmanager.com/gtag/js?id=' + GA_ID,
     'https://www.clarity.ms/tag/' + CLARITY_ID].forEach(function (src) {
      var s = document.createElement('script');
      s.async = true;
      s.src = src;
      document.head.appendChild(s);
    });
  }

  function clearCookies() {
    try { sessionStorage.removeItem('_cltk'); } catch (_) {}
    var host = location.hostname;
    var domains = ['', host, '.' + host, '.' + host.split('.').slice(-2).join('.')];
    document.cookie.split(';').forEach(function (c) {
      var name = c.split('=')[0].trim();
      if (!/^(_ga|_gid|_gat|_clck|_clsk)/.test(name)) return;
      domains.forEach(function (d) {
        document.cookie = name + '=; Max-Age=0; path=/' + (d ? '; domain=' + d : '');
      });
    });
  }

  function choose(value) {
    var before = read();
    write(value);
    close();
    if (value === 'granted') { load(); return; }
    clearCookies();
    // Scripts that already run cannot be unloaded: start the page again.
    if (before === 'granted' || loaded) location.reload();
  }

  var bar = null;
  function close() {
    if (bar && bar.parentNode) bar.parentNode.removeChild(bar);
    bar = null;
  }

  var CSS = '.ck-bar{position:fixed;left:12px;right:12px;bottom:12px;z-index:9000;max-width:720px;margin:0 auto;' +
    'padding:14px 16px;border-radius:14px;background:#121820;color:#f5f7fa;border:1px solid rgba(255,255,255,.16);' +
    'box-shadow:0 8px 40px rgba(0,0,0,.35);font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif;' +
    'display:flex;flex-wrap:wrap;gap:12px;align-items:center}' +
    '.ck-bar p{margin:0;flex:1 1 300px;color:#f5f7fa;font-size:15px}' +
    '.ck-bar a{color:#ff8c5a;text-decoration:underline}' +
    '.ck-btns{display:flex;gap:10px;flex:0 0 auto}' +
    '.ck-btns button{min-width:104px;min-height:44px;padding:0 16px;border-radius:10px;cursor:pointer;' +
    'border:1px solid #f5f7fa;background:#f5f7fa;color:#0a0e17;font:600 15px system-ui,-apple-system,sans-serif}' +
    '.ck-btns button:focus-visible{outline:3px solid #ff8c5a;outline-offset:2px}' +
    '@media(max-width:520px){.ck-btns{flex:1 1 100%}.ck-btns button{flex:1}}';

  function show() {
    if (bar) return;
    if (!document.getElementById('ck-css')) {
      var st = document.createElement('style');
      st.id = 'ck-css';
      st.textContent = CSS;
      document.head.appendChild(st);
    }
    bar = document.createElement('div');
    bar.className = 'ck-bar';
    bar.setAttribute('role', 'region');
    bar.setAttribute('aria-label', 'Cookie choices');
    bar.innerHTML = '<p>Can we use analytics cookies? Google Analytics and Microsoft Clarity ' +
      '(clicks, scrolling and session replays) show us how people use this site. ' +
      'The site works the same if you reject. <a href="/privacy/#website-analytics">Details</a></p>' +
      '<div class="ck-btns"><button type="button" data-v="denied">Reject</button>' +
      '<button type="button" data-v="granted">Accept</button></div>';
    bar.addEventListener('click', function (e) {
      var v = e.target.getAttribute && e.target.getAttribute('data-v');
      if (v) choose(v);
    });
    document.body.appendChild(bar);
  }

  function addFooterLink() {
    var foot = document.querySelector('footer .footer-bottom') || document.querySelector('footer');
    if (!foot || document.querySelector('[data-cookie-choices]')) return;
    var p = document.createElement('p');
    p.innerHTML = '<a href="/privacy/#website-analytics" data-cookie-choices>Cookie choices</a>';
    foot.appendChild(p);
  }

  function ready(fn) {
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', fn);
    else fn();
  }

  document.addEventListener('click', function (e) {
    var a = e.target && e.target.closest ? e.target.closest('[data-cookie-choices]') : null;
    if (!a) return;
    e.preventDefault();
    show();
  });

  // An explicit "no" counts everywhere, also outside the covered region.
  var choice = read();
  var ask = needsConsent();
  if (choice !== 'denied' && (choice === 'granted' || !ask)) load();
  ready(function () {
    if (ask) addFooterLink();
    if (ask && !choice && !manageOnly) show();
  });
})();
