import assert from 'node:assert/strict';
import { test } from 'node:test';
import { handleRequest } from '../backend/http.js';

test('stateless MCP initializes, discovers and calls ask in both formats', async () => {
  delete process.env.FPT_API_KEY;
  delete process.env.DEMO_ACCESS_TOKEN;
  const url = 'http://nlweb.test/mcp';
  const headers = {
    Accept: 'application/json, text/event-stream',
    'Content-Type': 'application/json',
  };
  async function call(id, method, params) {
    const response = await handleRequest(new Request(url, {
      method: 'POST',
      headers,
      body: JSON.stringify({ jsonrpc: '2.0', id, method, params }),
    }));
    assert.equal(response.status, 200);
    const body = await response.json();
    assert.ok(body.result, JSON.stringify(body));
    return body.result;
  }
  const initialized = await call(1, 'initialize', {
    protocolVersion: '2025-03-26', capabilities: {}, clientInfo: { name: 'test', version: '1' },
  });
  headers['MCP-Protocol-Version'] = initialized.protocolVersion;
  assert.ok((await call(2, 'tools/list', {})).tools.some(tool => tool.name === 'ask'));
  const basic = await call(3, 'tools/call', { name: 'ask', arguments: { query: 'ERP' } });
  assert.ok(!basic.isError);
  assert.equal(basic.structuredContent.results[0].id, 'erp');
  const structured = await call(4, 'tools/call', {
    name: 'ask', arguments: { query: { text: 'ERP' }, prefer: { mode: 'list' } },
  });
  assert.ok(!structured.isError);
  assert.equal(structured.structuredContent._meta.version, '0.55');
});
