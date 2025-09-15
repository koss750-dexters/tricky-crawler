(() => {
  const $ = (s) => document.querySelector(s);
  const API = '/dashboard';

  async function jsonFetch(url, opts={}) {
    const res = await fetch(API + url, {
      headers: { 'Content-Type': 'application/json' },
      ...opts,
    });
    if (!res.ok) throw new Error('Request failed');
    return res.json();
  }

  async function loadQueue() {
    const data = await jsonFetch('/api/queue');
    const body = $('#queue-body');
    body.innerHTML = '';
    for (const item of (data.items||[])) {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td class="px-3 py-2">${item.url}</td>
        <td class="px-3 py-2">${item.frequency}</td>
        <td class="px-3 py-2">${item.use_proxy ? 'Yes' : 'No'}</td>
        <td class="px-3 py-2">${item.search_term ?? ''}</td>
        <td class="px-3 py-2 text-right">
          <button class="text-red-600 text-sm" data-url="${item.url}">Delete</button>
        </td>
      `;
      body.appendChild(tr);
    }
    body.querySelectorAll('button[data-url]').forEach(btn => {
      btn.addEventListener('click', async () => {
        const url = btn.getAttribute('data-url');
        await jsonFetch('/api/queue?url=' + encodeURIComponent(url), { method: 'DELETE' });
        await loadQueue();
      });
    });
  }

  async function loadDomains() {
    const data = await jsonFetch('/api/logs/domains');
    const sel = $('#domain-select');
    const prev = sel.value;
    sel.innerHTML = '';
    for (const d of data.domains) {
      const opt = document.createElement('option');
      opt.value = d.domain;
      opt.textContent = `${d.domain} (${Math.round(d.size/1024)} KB)`;
      sel.appendChild(opt);
    }
    if (prev) sel.value = prev;
  }

  function parseLogLine(line) {
    // Example line:
    // 15-09-2025 02:27:34 session with proxy=http://... size=1440x900 took 39.53s, clicks=0, scrolls=2, final=http://domain/ screenshot=/dashboard/proof/.../15-09-2025-02.27.34.jpg
    const result = {
      time: '', proxy: '', size: '', took: '', clicks: '', scrolls: '', final: '', screenshot: ''
    };
    try {
      const timeMatch = line.match(/^(\d{2}-\d{2}-\d{4} \d{2}:\d{2}:\d{2})/);
      if (timeMatch) result.time = timeMatch[1];
      const proxyMatch = line.match(/proxy=([^\s]+)/);
      if (proxyMatch) result.proxy = proxyMatch[1];
      const sizeMatch = line.match(/size=([^\s]+)/);
      if (sizeMatch) result.size = sizeMatch[1];
      const tookMatch = line.match(/took\s+([\d.]+)s/);
      if (tookMatch) result.took = tookMatch[1];
      const clicksMatch = line.match(/clicks=(\d+)/);
      if (clicksMatch) result.clicks = clicksMatch[1];
      const scrollsMatch = line.match(/scrolls=(\d+)/);
      if (scrollsMatch) result.scrolls = scrollsMatch[1];
      const finalMatch = line.match(/final=([^\s]+)/);
      if (finalMatch) result.final = finalMatch[1];
      const shotMatch = line.match(/screenshot=(\S+)/);
      if (shotMatch) result.screenshot = shotMatch[1];
    } catch {}
    return result;
  }

  async function loadLogs() {
    const dom = $('#domain-select').value;
    const body = $('#logs-body');
    if (!dom) { body.innerHTML = '<tr><td class="px-3 py-2" colspan="8">Pick a domain</td></tr>'; return; }
    const limit = $('#limit').value || 200;
    const contains = $('#filter-text').value || '';
    const params = new URLSearchParams({ domain: dom, limit, contains });
    const data = await jsonFetch('/api/logs?' + params.toString());
    const lines = (data.lines||[]);
    body.innerHTML = '';
    for (const ln of lines) {
      const row = parseLogLine(ln);
      if (!row.time && !row.final) continue;
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td class="px-3 py-2 whitespace-nowrap">${row.time || ''}</td>
        <td class="px-3 py-2">${row.proxy ? `<span title="${row.proxy}">${row.proxy.length>40?row.proxy.slice(0,40)+'…':row.proxy}</span>` : ''}</td>
        <td class="px-3 py-2">${row.size || ''}</td>
        <td class="px-3 py-2">${row.took || ''}</td>
        <td class="px-3 py-2">${row.clicks || ''}</td>
        <td class="px-3 py-2">${row.scrolls || ''}</td>
        <td class="px-3 py-2"><a class="text-blue-600 underline" href="${row.final || '#'}" target="_blank">${row.final ? (row.final.length>40?row.final.slice(0,40)+'…':row.final) : ''}</a></td>
        <td class="px-3 py-2">${row.screenshot ? `<a href="${row.screenshot}" target="_blank"><img src="${row.screenshot}" alt="screenshot" class="h-24 w-auto rounded border" loading="lazy"></a>` : ''}</td>
      `;
      body.appendChild(tr);
    }
  }

  // Form submit
  $('#queue-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    let enteredUrl = (fd.get('url')||'').trim();
    if (enteredUrl.startsWith('@')) enteredUrl = enteredUrl.slice(1);
    const payload = {
      url: enteredUrl,
      frequency: Number(fd.get('frequency')||1),
      use_proxy: fd.get('use_proxy') === 'on',
      search_term: fd.get('search_term') || null,
    };
    try {
      const res = await jsonFetch('/api/queue', { method: 'POST', body: JSON.stringify(payload) });
      $('#queue-form-msg').textContent = res.updated ? 'Updated.' : 'Added.';
      await loadQueue();
    } catch {
      $('#queue-form-msg').textContent = 'Failed to save.';
    }
  });

  // Recompute today button
  $('#recompute-btn').addEventListener('click', async () => {
    try { await jsonFetch('/api/recompute', { method: 'POST' }); } catch {}
  });

  $('#refresh-queue').addEventListener('click', loadQueue);
  $('#refresh-logs').addEventListener('click', loadLogs);

  let auto = false, timer = null;
  $('#auto-refresh-toggle').addEventListener('click', () => {
    auto = !auto;
    $('#auto-refresh-toggle').textContent = 'Auto Refresh: ' + (auto ? 'On' : 'Off');
    if (timer) { clearInterval(timer); timer = null; }
    if (auto) timer = setInterval(loadLogs, 5000);
  });

  async function loadHealth() {
    try {
      const data = await jsonFetch('/api/health/full');
      
      // Update summary cards
      const summary = data.summary || {};
      $('#total-domains').textContent = summary.total_domains || 0;
      $('#success-rate').textContent = (summary.avg_success_rate * 100 || 0).toFixed(1) + '%';
      $('#visits-24h').textContent = summary.visits_last_24h || 0;
      $('#healthy-proxies').textContent = `${summary.healthy_proxies || 0}/${summary.total_proxies || 0}`;
      
      // Update domain health list
      const domainList = $('#domain-health-list');
      domainList.innerHTML = '';
      const domains = data.domains || {};
      for (const [domain, health] of Object.entries(domains)) {
        const successRate = (health.success_rate * 100 || 0).toFixed(1);
        const recentRate = (health.recent_success_rate * 100 || 0).toFixed(1);
        const statusColor = health.success_rate >= 0.8 ? 'green' : health.success_rate >= 0.5 ? 'yellow' : 'red';
        
        const div = document.createElement('div');
        div.className = `flex items-center justify-between p-3 bg-${statusColor}-50 rounded border-l-4 border-${statusColor}-400`;
        div.innerHTML = `
          <div>
            <div class="font-medium">${domain}</div>
            <div class="text-sm text-slate-600">${health.total_visits} visits total, ${health.recent_visits_24h || 0} recent</div>
          </div>
          <div class="text-right">
            <div class="font-medium text-${statusColor}-600">${successRate}%</div>
            <div class="text-sm text-slate-500">24h: ${recentRate}%</div>
          </div>
        `;
        domainList.appendChild(div);
      }
      
      // Update proxy health list
      const proxyList = $('#proxy-health-list');
      proxyList.innerHTML = '';
      const proxies = data.proxies || {};
      for (const [proxy, health] of Object.entries(proxies)) {
        const successRate = (health.success_rate * 100 || 0).toFixed(1);
        const statusColor = health.is_healthy ? 'green' : 'red';
        
        const div = document.createElement('div');
        div.className = `flex items-center justify-between p-3 bg-${statusColor}-50 rounded border-l-4 border-${statusColor}-400`;
        div.innerHTML = `
          <div>
            <div class="font-medium text-sm">${proxy.length > 30 ? proxy.substring(0, 30) + '...' : proxy}</div>
            <div class="text-sm text-slate-600">${health.domains_count} domains</div>
          </div>
          <div class="text-right">
            <div class="font-medium text-${statusColor}-600">${successRate}%</div>
            <div class="text-sm text-slate-500">${health.success_count}/${health.success_count + health.fail_count}</div>
          </div>
        `;
        proxyList.appendChild(div);
      }
    } catch (error) {
      console.error('Failed to load health data:', error);
    }
  }

  // Tab switching
  document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const targetTab = btn.getAttribute('data-tab');
      
      // Update button styles
      document.querySelectorAll('.tab-btn').forEach(b => {
        b.className = 'tab-btn px-4 py-2 font-medium text-slate-500 hover:text-slate-700';
      });
      btn.className = 'tab-btn px-4 py-2 font-medium text-blue-600 border-b-2 border-blue-600';
      
      // Show/hide tab content
      document.querySelectorAll('.tab-content').forEach(content => {
        content.classList.add('hidden');
      });
      document.getElementById(targetTab + '-tab').classList.remove('hidden');
      
      // Load data for specific tabs
      if (targetTab === 'health') {
        loadHealth();
      }
    });
  });

  $('#refresh-health').addEventListener('click', loadHealth);

  (async function init(){
    await loadQueue();
    await loadDomains();
    setInterval(loadDomains, 15000);
  })();
})();


