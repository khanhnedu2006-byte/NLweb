import { randomUUID, timingSafeEqual } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import path from 'node:path';
import { ask, askStructured } from './agent.js';
import { askInput, demoInput, legacyAsk } from './contracts.js';
import { settings } from './provider.js';
import { BY_PATH, CATALOG, schema } from './retrieval.js';

const pages = new Set([
  '/', '/nlweb', '/solutions', '/products', '/insights', '/industries', '/careers',
  '/contact', '/support', '/partner', '/about', '/official-contact', '/demo',
]);
const protectedPaths = new Set(['/ask', '/api/ask', '/mcp', '/api/demo-request']);
const bodyLimit = 24_000;
const htmlOptions = { headers: { 'Content-Type': 'text/html; charset=utf-8' } };

function error(status, detail) {
  return Response.json({ detail }, { status });
}

function publicOrigin(request, url) {
  const onVercel = process.env.VERCEL === '1';
  // Use the edge-provided host on Vercel, where the app may see an internal URL.
  const forwardedHost = onVercel ? request.headers.get('x-forwarded-host') : null;
  const protocol = onVercel ? 'https:' : url.protocol;
  for (const host of [forwardedHost, request.headers.get('host'), url.host]) {
    if (!host || !/^[a-z0-9.:[\]-]+$/i.test(host)) continue;
    try {
      return new URL(protocol + '//' + host).origin;
    } catch {
      // Try the next authority when the edge did not supply a valid one.
    }
  }
  return url.origin;
}

function protect(request, origin, access) {
  const incoming = request.headers.get('origin');
  if (incoming && incoming !== origin) return error(403, 'Origin not allowed');
  if (access) {
    const authorization = request.headers.get('authorization') ?? '';
    const supplied = request.headers.get('x-demo-token') || authorization.replace(/^Bearer /i, '');
    const actual = Buffer.from(supplied);
    const expected = Buffer.from(access);
    if (actual.length !== expected.length || !timingSafeEqual(expected, actual)) {
      return error(401, 'Cần mã truy cập demo.');
    }
  }
  return null;
}

async function readJson(request) {
  const announced = request.headers.get('content-length');
  if (announced && (!/^\d+$/.test(announced) || Number(announced) > bodyLimit)) {
    return { failure: error(413, 'Request too large') };
  }
  if (!request.body) return { failure: error(422, 'Expected a JSON request body') };

  const reader = request.body.getReader();
  const chunks = [];
  let bytes = 0;
  try {
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      bytes += value.length;
      if (bytes > bodyLimit) {
        await reader.cancel();
        return { failure: error(413, 'Request too large') };
      }
      chunks.push(value);
    }
    return { body: JSON.parse(Buffer.concat(chunks, bytes).toString('utf8')) };
  } catch {
    return { failure: error(422, 'Expected a valid JSON request body') };
  } finally {
    reader.releaseLock();
  }
}

function invalid(parsed) {
  return error(422, parsed.error.issues.map(issue => ({
    loc: issue.path, msg: issue.message, type: issue.code,
  })));
}

async function website(pathname, origin) {
  const doc = BY_PATH.get(pathname);
  if (!doc && !pages.has(pathname)) return error(404, 'Page not found');
  const template = await readFile(path.join(process.cwd(), 'frontend', 'index.html'), 'utf8');
  const data = doc ? schema(doc, origin) : {
    '@context': 'https://schema.org', '@type': 'WebSite',
    name: 'Nexora Digital Demo', url: origin,
  };
  const title = doc ? doc.title + ' | Nexora' : 'Nexora Digital - NLWeb Demo';
  const escaped = title.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');
  const jsonld = JSON.stringify(data).replaceAll('<', '\\u003c');
  return new Response(template.replace('__PAGE_TITLE__', () => escaped)
    .replace('__JSON_LD__', () => jsonld), htmlOptions);
}

const apiGuide = '<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="robots" content="noindex"><title>Nexora API</title><h1>Nexora NLWeb API</h1><p><a href="/nlweb">Mở demo</a></p><ul><li><a href="/api/health">GET /api/health</a> — cấu hình backend</li><li><a href="/api/catalog">GET /api/catalog</a> — dữ liệu và Schema.org</li><li>GET /ask?query=ERP&amp;mode=list — tìm kiếm</li><li>POST /ask hoặc /api/ask — JSON với query dạng chuỗi hoặc object NLWeb v0.55</li><li>POST /mcp — MCP Streamable HTTP, tool ask</li><li>POST /api/demo-request — biểu mẫu mô phỏng</li></ul><p>Ví dụ NLWeb</p><pre>{"query":{"text":"ERP"},"prefer":{"mode":"list","streaming":false}}</pre><p>Nếu demo bật mã truy cập, gửi Authorization: Bearer &lt;DEMO_ACCESS_TOKEN&gt;.</p></html>';

async function route(request, url, origin, config) {
  const pathname = url.pathname.replace(/\/+$/, '') || '/';
  if (pathname === '/mcp') {
    let body;
    if (request.method === 'POST') {
      const parsed = await readJson(request);
      if (parsed.failure) return parsed.failure;
      body = parsed.body;
    }
    const { handleMcp } = await import('./mcp.js');
    return handleMcp(request, origin, body);
  }
  if (request.method === 'GET' || request.method === 'HEAD') {
    if (pathname === '/api/health') {
      return Response.json({
        status: 'ok', configured: Boolean(config.key), model: config.model,
        access_required: Boolean(config.access), implementation: 'custom NLWeb-inspired demo',
        catalog_count: CATALOG.length,
      });
    }
    if (pathname === '/api/catalog') {
      return Response.json(CATALOG.map(doc => ({ ...doc, schema: schema(doc, origin) })));
    }
    if (pathname === '/docs') return new Response(apiGuide, htmlOptions);
    if (pathname === '/robots.txt') {
      return new Response('User-agent: *\nDisallow: /\n', { headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
    }
    if (pathname === '/ask') {
      if (request.method === 'HEAD') return new Response(null, { status: 200 });
      const parsed = legacyAsk.safeParse({
        query: url.searchParams.get('query'), mode: url.searchParams.get('mode') ?? undefined,
      });
      return parsed.success ? Response.json(await ask(parsed.data, origin)) : invalid(parsed);
    }
    if (pathname === '/api/ask' || pathname === '/api/demo-request') {
      return new Response(null, { status: 405, headers: { Allow: 'POST' } });
    }
    return website(pathname, origin);
  }
  if (request.method === 'POST' && protectedPaths.has(pathname)) {
    const { body, failure } = await readJson(request);
    if (failure) return failure;
    if (pathname === '/api/demo-request') {
      const parsed = demoInput.safeParse(body);
      if (!parsed.success) return invalid(parsed);
      return Response.json({
        status: 'simulated', reference: 'DEMO-' + randomUUID().slice(0, 8).toUpperCase(),
        message: 'Phiếu mô phỏng đã được tạo. Không gửi thông tin cho bên ngoài.',
      });
    }
    const parsed = askInput.safeParse(body);
    if (!parsed.success) return invalid(parsed);
    const data = typeof parsed.data.query === 'string'
      ? await ask(parsed.data, origin)
      : await askStructured(parsed.data, origin);
    return Response.json(data);
  }
  return new Response(null, { status: 405, headers: { Allow: 'GET, HEAD' } });
}

export async function handleRequest(request) {
  const url = new URL(request.url);
  const origin = publicOrigin(request, url);
  const config = settings();
  const protectedRoute = protectedPaths.has(url.pathname.replace(/\/+$/, ''));
  const blocked = protectedRoute ? protect(request, origin, config.access) : null;
  const response = blocked ?? await route(request, url, origin, config);
  const headers = new Headers(response.headers);
  if (protectedRoute) headers.set('Cache-Control', 'no-store');
  if (request.method === 'HEAD') await response.body?.cancel();
  return new Response(request.method === 'HEAD' ? null : response.body, {
    status: response.status, statusText: response.statusText, headers,
  });
}
