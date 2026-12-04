// MILO Settings - API keys for the AI providers.
// Keys are typed here but saved ONLY on the server (project .env file);
// the page never stores them and only ever receives a masked status.
const PROVIDERS = [
  { id: 'meta',      name: 'Muse (Meta)',   hint: 'dev.meta.ai → API keys · MODEL_API_KEY' },
  { id: 'openai',    name: 'ChatGPT (OpenAI)', hint: 'platform.openai.com → API keys · OPENAI_API_KEY' },
  { id: 'gemini',    name: 'Google Gemini', hint: 'aistudio.google.com → API key · GEMINI_API_KEY' },
  { id: 'anthropic', name: 'Claude (Anthropic)', hint: 'console.anthropic.com → API keys · ANTHROPIC_API_KEY' },
  { id: 'custom',    name: 'Tuỳ chỉnh (OpenAI-compatible)', hint: 'Endpoint bất kỳ tương thích OpenAI' },
];

const list = document.getElementById('providerList');
const activeEl = document.getElementById('activeProvider');

function render(status, active) {
  if (activeEl) activeEl.textContent = active && active !== 'offline'
    ? `Đang dùng: ${active}` : 'Đang dùng: não dự phòng offline (chưa có key nào)';
  if (!list) return;
  list.innerHTML = '';
  for (const p of PROVIDERS) {
    const st = (status && status[p.id]) || {};
    const row = document.createElement('div');
    row.className = 'provider-row';
    row.innerHTML = `
      <div class="provider-head"><b>${p.name}</b>
        <span class="provider-badge">${st.configured ? 'Đã cài ' + (st.masked || '') : 'Chưa cài'}</span></div>
      <p class="tiny-note">${p.hint}</p>
      ${p.id === 'custom' ? '<input class="provider-input" data-f="base_url" type="text" placeholder="Base URL (vd: https://.../v1)"><input class="provider-input" data-f="model" type="text" placeholder="Tên model">' : ''}
      <div class="provider-actions">
        <input class="provider-input" data-f="key" type="password" placeholder="Dán API key vào đây" autocomplete="off">
        <button class="secondary-button" data-act="save">Lưu</button>
        <button class="secondary-button" data-act="use">Dùng cái này</button>
        <button class="secondary-button" data-act="clear">Xoá</button>
      </div>`;
    row.querySelector('[data-act="save"]').addEventListener('click', () => save(p.id, row, false));
    row.querySelector('[data-act="use"]').addEventListener('click', () => save(p.id, row, true));
    row.querySelector('[data-act="clear"]').addEventListener('click', async () => {
      await post({ provider: p.id, key: '' });
    });
    list.appendChild(row);
  }
}

async function post(body) {
  const r = await fetch('/api/settings', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  const d = await r.json();
  render(d.providers, d.active_provider);
  return d;
}

async function save(id, row, force) {
  const body = { provider: id, force };
  row.querySelectorAll('.provider-input').forEach(inp => {
    const v = inp.value.trim();
    if (v) body[inp.dataset.f] = v;
  });
  if (!body.key && id !== 'custom') { /* force-only change */ }
  await post(body);
}

fetch('/api/status').then(r => r.json()).then(d => render(d.providers, d.ai_provider))
  .catch(() => render({}, 'offline'));
