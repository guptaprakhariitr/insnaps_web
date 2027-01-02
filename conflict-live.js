/* Latest reports on a conflict page. Reads the site live snapshot, so the
   list changes when the feed build refreshes. The explanation on the page
   does not claim today's strike status. */
(function () {
  var section = document.getElementById('conflictLive');
  var list = document.getElementById('conflictLiveList');
  if (!section || !list) return;

  var broad = {'united states':1, 'israel':1, 'russia':1, 'china':1, 'india':1, 'pakistan':1};
  var terms = (section.getAttribute('data-terms') || '')
    .toLowerCase()
    .split('|')
    .map(function (t) { return t.trim(); })
    .filter(function (t) { return t.length >= 4 && !broad[t]; });

  function httpUrl(u) {
    var s = String(u || '');
    return /^https?:\/\//i.test(s) ? s : '';
  }

  function when(iso) {
    if (!iso) return '';
    var then = Date.parse(iso);
    if (isNaN(then)) return '';
    var mins = Math.max(0, Math.round((Date.now() - then) / 60000));
    if (mins < 60) return mins + 'm ago';
    var h = Math.round(mins / 60);
    if (h < 48) return h + 'h ago';
    return Math.round(h / 24) + 'd ago';
  }

  function hit(text) {
    var t = String(text || '').toLowerCase();
    for (var i = 0; i < terms.length; i++) {
      if (t.indexOf(terms[i]) !== -1) return true;
    }
    return false;
  }

  function add(out, seen, item) {
    var url = httpUrl(item && item.url);
    var title = String((item && item.title) || '').trim();
    if (!url || !title || seen[url]) return;
    if (!hit(title + ' ' + (item.topic || '') + ' ' + (item.slug || ''))) return;
    seen[url] = true;
    out.push({
      title: title,
      url: url,
      source: String(item.source || ''),
      publishedAt: item.publishedAt || ''
    });
  }

  function getJson(path) {
    return fetch(path, { cache: 'no-store' }).then(function (r) {
      if (!r.ok) throw new Error(String(r.status));
      return r.json();
    });
  }

  Promise.all([
    getJson('/_data/live/world.json').catch(function () { return null; }),
    getJson('/_data/live/trending.json').catch(function () { return null; })
  ]).then(function (pair) {
    var out = [];
    var seen = {};
    var world = pair[0];
    (world && world.cards ? world.cards : []).forEach(function (c) { add(out, seen, c); });
    var trend = pair[1];
    var geos = trend && trend.geos ? trend.geos : {};
    Object.keys(geos).forEach(function (g) {
      (geos[g] || []).forEach(function (c) {
        add(out, seen, c);
        (c.headlines || []).forEach(function (h) {
          add(out, seen, {
            title: h.title,
            url: h.url,
            source: h.source || c.source,
            publishedAt: h.publishedAt || c.publishedAt,
            topic: c.topic,
            slug: c.slug
          });
        });
      });
    });
    out.sort(function (a, b) {
      return Date.parse(b.publishedAt || 0) - Date.parse(a.publishedAt || 0);
    });
    out = out.slice(0, 8);
    list.textContent = '';
    if (!out.length) {
      var empty = document.createElement('li');
      empty.textContent = 'The feed has no matching headline in this snapshot. Open the conflict topic or the live page for the newest reports.';
      list.appendChild(empty);
      return;
    }
    out.forEach(function (item) {
      var li = document.createElement('li');
      var a = document.createElement('a');
      a.href = item.url;
      a.target = '_blank';
      a.rel = 'noopener';
      a.textContent = item.title;
      li.appendChild(a);
      var meta = [item.source, when(item.publishedAt)].filter(Boolean).join(' · ');
      if (meta) {
        var span = document.createElement('span');
        span.className = 'conflict-live-meta';
        span.textContent = ' ' + meta;
        li.appendChild(span);
      }
      list.appendChild(li);
    });
    var stamp = document.getElementById('conflictLiveStamp');
    var gen = (world && world.generatedAt) || (trend && trend.generatedAt) || '';
    if (stamp && gen) stamp.textContent = 'Feed snapshot: ' + gen.replace('T', ' ').replace(/\.\d+/, '') + ' UTC.';
  }).catch(function () {
    list.textContent = '';
    var li = document.createElement('li');
    li.textContent = 'The live list did not load. Open the live page for the newest reports.';
    list.appendChild(li);
  });
})();
