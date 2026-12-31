import { createServer } from 'node:http';
import { readFile, stat } from 'node:fs/promises';
import { extname, isAbsolute, relative, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

const HOST = process.env.HOST ?? '127.0.0.1';
const PORT = Number(process.env.PORT ?? 3000);
const WAF_BASE_URL = (process.env.WAF_BASE_URL ?? 'http://127.0.0.1:8080').replace(/\/+$/, '');
const FRONTEND_DIST = resolve(
  process.env.FRONTEND_DIST ??
    fileURLToPath(new URL('../storefront/dist/storefront/browser', import.meta.url)),
);
const MAX_BODY_BYTES = 1024 * 1024;

const contentTypes = new Map([
  ['.css', 'text/css; charset=utf-8'],
  ['.html', 'text/html; charset=utf-8'],
  ['.ico', 'image/x-icon'],
  ['.js', 'text/javascript; charset=utf-8'],
  ['.json', 'application/json; charset=utf-8'],
  ['.png', 'image/png'],
  ['.svg', 'image/svg+xml'],
  ['.webp', 'image/webp'],
  ['.woff2', 'font/woff2'],
]);

function sendJson(response, statusCode, body) {
  response.writeHead(statusCode, { 'content-type': 'application/json; charset=utf-8' });
  response.end(JSON.stringify(body));
}

function getWafAdminRoute(method, pathname) {
  if (method === 'GET' && pathname === '/api/waf/status') return '/__waf/admin/status';
  if (method === 'PUT' && pathname === '/api/waf/status') return '/__waf/admin/status';
  if (method === 'GET' && pathname === '/api/waf/requests') return '/__waf/admin/requests';
  if (method === 'GET' && pathname === '/api/waf/alerts') return '/__waf/admin/alerts';
  const decisionMatch = pathname.match(/^\/api\/waf\/requests\/([A-Za-z0-9-]+)\/decision$/);
  if (method === 'POST' && decisionMatch) {
    return `/__waf/admin/requests/${encodeURIComponent(decisionMatch[1])}/decision`;
  }
  return null;
}

async function readRequestBody(request) {
  const chunks = [];
  let size = 0;
  for await (const chunk of request) {
    size += chunk.length;
    if (size > MAX_BODY_BYTES) {
      const error = new Error('Request body exceeds the 1 MB demo limit.');
      error.statusCode = 413;
      throw error;
    }
    chunks.push(chunk);
  }
  return Buffer.concat(chunks);
}

async function forwardWafAdmin(request, response, targetPath) {
  const body = ['POST', 'PUT'].includes(request.method ?? '') ? await readRequestBody(request) : undefined;
  const upstream = await fetch(`${WAF_BASE_URL}${targetPath}`, {
    method: request.method,
    headers: { 'content-type': 'application/json' },
    body,
    signal: AbortSignal.timeout(5000),
  });
  response.writeHead(upstream.status, {
    'content-type': upstream.headers.get('content-type') ?? 'application/json; charset=utf-8',
    'cache-control': 'no-store',
  });
  response.end(Buffer.from(await upstream.arrayBuffer()));
}

async function serveFrontend(request, response, pathname) {
  if (request.method !== 'GET' && request.method !== 'HEAD') {
    sendJson(response, 405, { error: 'Method not allowed.' });
    return;
  }

  let requestedPath;
  try {
    requestedPath = decodeURIComponent(pathname);
  } catch {
    sendJson(response, 400, { error: 'Invalid URL path.' });
    return;
  }

  const candidate = resolve(FRONTEND_DIST, `.${requestedPath}`);
  const relativePath = relative(FRONTEND_DIST, candidate);
  if (relativePath.startsWith('..') || isAbsolute(relativePath)) {
    sendJson(response, 403, { error: 'Path is outside the storefront assets.' });
    return;
  }

  let filePath = candidate;
  try {
    if (!(await stat(filePath)).isFile()) filePath = resolve(FRONTEND_DIST, 'index.html');
  } catch {
    filePath = resolve(FRONTEND_DIST, 'index.html');
  }

  try {
    const content = await readFile(filePath);
    response.writeHead(200, {
      'content-type': contentTypes.get(extname(filePath)) ?? 'application/octet-stream',
      'x-content-type-options': 'nosniff',
    });
    response.end(request.method === 'HEAD' ? undefined : content);
  } catch {
    sendJson(response, 503, {
      error: 'Storefront build not found. Run npm run build in the storefront folder.',
    });
  }
}

const server = createServer(async (request, response) => {
  let url;
  try {
    url = new URL(request.url ?? '/', `http://${request.headers.host ?? 'localhost'}`);
  } catch {
    sendJson(response, 400, { error: 'Invalid request URL.' });
    return;
  }

  const adminPath = getWafAdminRoute(request.method ?? 'GET', url.pathname);
  if (adminPath) {
    try {
      await forwardWafAdmin(request, response, adminPath);
    } catch (error) {
      if (!response.headersSent) {
        sendJson(response, 502, {
          error: error instanceof Error ? error.message : 'Unable to reach local AI-WAF controls.',
        });
      } else {
        response.destroy(error instanceof Error ? error : undefined);
      }
    }
    return;
  }

  if (url.pathname.startsWith('/api/')) {
    sendJson(response, 404, { error: 'Unknown demo API endpoint.' });
    return;
  }

  await serveFrontend(request, response, url.pathname);
});

server.listen(PORT, HOST, () => {
  console.log(`Morrow Node server listening at http://${HOST}:${PORT}`);
  console.log(`Forwarding demo requests to AI-WAF at ${WAF_BASE_URL}`);
});

server.on('error', (error) => {
  console.error('Morrow Node server failed:', error);
  process.exitCode = 1;
});
