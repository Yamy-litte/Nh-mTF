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

function getWafRoute(method, pathname, search) {
  if (method === 'GET' && pathname === '/api/search') return `/search${search}`;
  if (method === 'POST' && pathname === '/api/login') return '/login';
  if (method === 'POST' && pathname === '/api/reviews') return '/profile';
  if (method === 'GET' && pathname === '/api/document') return `/view${search}`;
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

async function forwardToWaf(request, response, targetPath) {
  const body = request.method === 'POST' ? await readRequestBody(request) : undefined;
  const headers = { 'user-agent': 'Morrow-Storefront-Demo/1.0' };
  if (request.headers['content-type']) {
    headers['content-type'] = request.headers['content-type'];
  }

  const upstream = await fetch(`${WAF_BASE_URL}${targetPath}`, {
    method: request.method,
    headers,
    body,
    signal: AbortSignal.timeout(5000),
  });
  const responseHeaders = {
    'content-type': upstream.headers.get('content-type') ?? 'application/json; charset=utf-8',
    'cache-control': 'no-store',
    'x-waf-decision': upstream.headers.get('x-waf-decision') ?? (upstream.status === 403 ? 'BLOCK' : 'ALLOW'),
  };
  for (const name of [
    'x-waf-request-id',
    'x-waf-score',
    'x-waf-source',
    'x-waf-fallback',
    'x-waf-latency-ms',
  ]) {
    const value = upstream.headers.get(name);
    if (value) responseHeaders[name] = value;
  }
  response.writeHead(upstream.status, responseHeaders);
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

  const targetPath = getWafRoute(request.method ?? 'GET', url.pathname, url.search);
  if (targetPath) {
    try {
      await forwardToWaf(request, response, targetPath);
    } catch (error) {
      const statusCode = typeof error === 'object' && error !== null && 'statusCode' in error
        ? Number(error.statusCode)
        : 502;
      if (!response.headersSent) {
        sendJson(response, statusCode, {
          error:
            error instanceof Error
              ? error.message
              : 'Unable to reach the local AI-WAF proxy.',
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
