import assert from 'node:assert/strict';
import { access } from 'node:fs/promises';
import { test } from 'node:test';
import { handleRequest } from '../backend/http.js';
import { ask } from '../backend/agent.js';
import { complete, ProviderError } from '../backend/provider.js';

const base = 'http://nlweb.test';
delete process.env.FPT_API_KEY;
delete process.env.DEMO_ACCESS_TOKEN;

function call(path, body, headers = {}) {
  return handleRequest(new Request(base + path, {
    method: body === undefined ? 'GET' : 'POST',
    headers: { 'Content-Type': 'application/json', ...headers },
    body: JSON.stringify(body),
  }));
}

async function json(path, body) {
  const response = await call(path, body);
  assert.equal(response.status, 200);
  return response.json();
}

test('serves the frontend, health, catalog and JSON-LD', async () => {
  for (const path of ['/', '/nlweb', '/demo', '/docs', '/robots.txt']) {
    assert.equal((await call(path)).status, 200);
  }
  assert.equal((await call('/missing')).status, 404);
  const page = await (await call('/solutions/erp')).text();
  assert.match(page, /"@type":"Service"/);
  assert.match(page, /\/assets\/app\.js/);
  assert.match(page, /http:\/\/nlweb.test\/solutions\/erp/);
  for (const name of ['app.js', 'favicon.svg', 'hero.svg', 'style.css']) {
    await access(new URL('../public/assets/' + name, import.meta.url));
  }
  const health = await json('/api/health');
  assert.equal(health.status, 'ok');
  assert.equal(health.configured, false);
  const catalog = await json('/api/catalog');
  assert.equal(catalog.length, 25);
  assert.equal(catalog.filter(doc => doc.source).length, 22);
  for (const doc of catalog.filter(doc => doc.source)) assert.equal(doc.schema.isBasedOn, doc.source);
});

test('finds solutions, compares products and navigates within the catalog', async () => {
  const data = await json('/ask', { query: 'Tôi muốn giảm thời gian xử lý hóa đơn đầu vào' });
  assert.equal(data.engine, 'local-demo');
  assert.equal(data.action, null);
  assert.equal(data.results[0].id, 'fda');
  assert.equal(data.results[0].schema_object['@type'], 'SoftwareApplication');
  const followUp = await json('/ask', { query: 'Mở kết quả đầu tiên', previous_ids: ['fda'] });
  assert.equal(followUp.action.path, '/products/digital-accounting');
  const comparison = await json('/api/ask', { query: 'So sánh FPT.eInvoice và FPT Digital Accounting' });
  assert.equal(comparison.intent, 'compare');
  assert.deepEqual(new Set(comparison.results.map(item => item.id)), new Set(['fda', 'invoice']));
  const cases = await json('/ask', { query: 'Cho tôi xem câu chuyện thành công' });
  assert.deepEqual(new Set(cases.results.map(item => item.id)), new Set(['case-bibica', 'case-gelex', 'case-mb']));
  const bibica = await json('/ask', { query: 'Cho tôi xem câu chuyện thành công của Bibica' });
  assert.equal(bibica.action.path, '/insights/bibica');
  const policy = await json('/ask', { query: 'Nhân viên FPT IS được nghỉ phép bao nhiêu ngày?' });
  assert.equal(policy.intent, 'unavailable');
  assert.deepEqual(policy.results, []);
});

test('uses the selected solution in a simulated consultation', async () => {
  const form = await json('/ask', { query: 'Mở biểu mẫu tư vấn giải pháp', previous_ids: ['fda'] });
  assert.equal(form.action.path, '/contact');
  assert.equal(form.action.context_id, 'fda');
  assert.equal(form.trace.provider_called, false);
  for (const [query, path] of [['Mở biểu mẫu hỗ trợ', '/support'], ['Mở biểu mẫu hợp tác', '/partner']]) {
    assert.equal((await json('/ask', { query })).action.path, path);
  }
  const ticket = await json('/api/demo-request', {
    kind: 'consultation', topic: 'FDA', scenario: 'Nhu cầu giả định',
  });
  assert.equal(ticket.status, 'simulated');
  assert.match(ticket.reference, /^DEMO-[A-F0-9]{8}$/);
});

test('supports legacy list mode and structured NLWeb responses', async () => {
  const list = await json('/ask?query=ERP&mode=list');
  assert.equal(list.results[0].id, 'erp');
  const answer = await json('/ask', { query: { text: 'ERP' }, prefer: { streaming: false } });
  assert.equal(answer._meta.version, '0.55');
  assert.equal(answer.results[0]['@type'], 'SearchSummary');
  assert.equal(answer.results[1]['@type'], 'Service');
  assert.match(answer.results[1].grounding.url, /^https:\/\/fpt-is\.com\//);
  const structuredList = await json('/ask', { query: { text: 'ERP' }, prefer: { mode: 'list' } });
  assert.equal(structuredList.results[0]['@type'], 'Service');
});

test('enforces input validation, size limits, origin and access token', async () => {
  assert.equal((await call('/ask?query=%20')).status, 422);
  assert.equal((await call('/ask', { query: ' ' })).status, 422);
  assert.equal((await call('/ask', { query: { text: 'ERP' }, prefer: { streaming: true } })).status, 422);
  assert.equal((await call('/ask', { query: 'x'.repeat(24_001) })).status, 413);
  assert.equal((await call('/ask', { query: 'ERP' }, { Origin: 'https://example.org' })).status, 403);
  process.env.DEMO_ACCESS_TOKEN = 'test-only';
  try {
    const denied = await call('/ask?query=ERP');
    assert.equal(denied.status, 401);
    assert.equal(denied.headers.get('cache-control'), 'no-store');
    assert.equal((await call('/ask?query=ERP', undefined, { Authorization: 'Bearer test-only' })).status, 200);
  } finally {
    delete process.env.DEMO_ACCESS_TOKEN;
  }
});

test('uses the public HTTPS origin behind the Vercel proxy', async () => {
  const previous = process.env.VERCEL;
  const headers = {
    Host: 'localhost:3000',
    'X-Forwarded-Host': 'nlweb.example.com',
    Origin: 'https://nlweb.example.com',
  };
  process.env.VERCEL = '1';
  try {
    const response = await call('/ask', { query: 'ERP', mode: 'list' }, headers);
    assert.equal(response.status, 200);
    const data = await response.json();
    assert.equal(data.results[0].url, 'https://nlweb.example.com/solutions/erp');
    const blocked = await call('/ask', { query: 'ERP' }, { ...headers, Origin: 'https://other.example.com' });
    assert.equal(blocked.status, 403);
    delete process.env.VERCEL;
    const local = await call('/ask', { query: 'ERP' }, headers);
    assert.equal(local.status, 403);
  } finally {
    if (previous === undefined) delete process.env.VERCEL;
    else process.env.VERCEL = previous;
  }
});

test('LLM output only uses catalog IDs, and provider failure falls back', async () => {
  const input = { query: 'Tìm ERP', mode: 'generate', history: [], previous_ids: [] };
  const config = { key: 'mock', model: 'mock' };
  const output = await ask(input, base, {
    config, provider: async () => 'Result: {"answer":"Đề xuất ERP","selected_ids":["erp","invented"],"action_id":"invented"}',
  });
  assert.equal(output.engine, 'fpt-llm');
  assert.deepEqual(output.results.map(item => item.id), ['erp']);
  assert.equal(output.action, null);
  const fallback = await ask(input, base, {
    config, provider: async () => { throw new ProviderError('Provider unavailable'); },
  });
  assert.equal(fallback.engine, 'local-demo');
  assert.equal(fallback.warning, 'Provider unavailable');
});

test('FPT Cloud retries the v1 endpoint and reads wrapped output', async () => {
  const endpoints = [];
  const response = await complete([], { base: 'https://provider.test', key: 'mock', model: 'mock' },
    async (url, options) => {
      endpoints.push(url);
      assert.equal(options.headers.Authorization, 'Bearer mock');
      if (endpoints.length === 1) return new Response(null, { status: 404 });
      return Response.json({ data: { choices: [{ message: { content: 'ok' } }] } });
    });
  assert.deepEqual(endpoints, ['https://provider.test/chat/completions', 'https://provider.test/v1/chat/completions']);
  assert.equal(response, 'ok');
});
