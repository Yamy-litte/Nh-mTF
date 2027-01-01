import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { createServer } from 'node:http';
import { after, before, test } from 'node:test';
import { fileURLToPath } from 'node:url';

const serverPath = fileURLToPath(new URL('./server.mjs', import.meta.url));
let mockWaf;
let demoProcess;
let demoBaseUrl;
let loginAttempts = 0;
const receivedRequests = [];

async function listenOnRandomPort(server) {
  server.listen(0, '127.0.0.1');
  await once(server, 'listening');
  return server.address().port;
}

async function waitForDemoServer() {
  const deadline = Date.now() + 10_000;
  while (Date.now() < deadline) {
    if (demoProcess.exitCode !== null) {
      throw new Error(`Demo server exited with code ${demoProcess.exitCode}`);
    }
    try {
      const response = await fetch(`${demoBaseUrl}/api/attack/run`, {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ scenario: 'invalid-startup-probe' }),
      });
      if (response.status === 400) return;
    } catch {
      await new Promise((resolve) => setTimeout(resolve, 50));
    }
  }
  throw new Error('Timed out waiting for the Node demo API to start.');
}

before(async () => {
  mockWaf = createServer(async (request, response) => {
    const chunks = [];
    for await (const chunk of request) chunks.push(chunk);
    const body = Buffer.concat(chunks).toString('utf8');
    receivedRequests.push({ method: request.method, url: request.url, body, userAgent: request.headers['user-agent'] });

    let status = 200;
    let decision = 'ALLOW';
    let category = null;
    let evidence = null;
    let recommendation = null;
    if (request.url === '/rest/user/login' && body.includes("' OR 1=1--")) {
      status = 403;
      decision = 'BLOCK';
      category = 'SQLI';
      evidence = "' OR 1=1--";
      recommendation = 'Use parameterized queries.';
    } else if (request.url.includes('select%20name%20from%20products')) {
      status = 200;
      decision = 'LOG';
      category = 'SUSPICIOUS';
      evidence = 'select name from';
      recommendation = 'Review the request before allowing it.';
    } else if (request.url === '/rest/products/search?q=coffee') {
      decision = 'ALLOW';
    } else if (request.url.startsWith('/rest/products/search')) {
      status = 403;
      decision = 'BLOCK';
      category = 'XSS';
      evidence = 'onload=';
    } else if (request.url.startsWith('/rest/files/download')) {
      status = 403;
      decision = 'BLOCK';
      category = 'PATH_TRAVERSAL';
      evidence = '../';
    } else if (request.headers['user-agent']?.includes('sqlmap')) {
      status = 403;
      decision = 'BLOCK';
      category = 'AUTOMATED_SCANNER';
      evidence = 'sqlmap';
    } else if (request.url === '/rest/user/login') {
      loginAttempts += 1;
      status = loginAttempts <= 5 ? 401 : 403;
      decision = loginAttempts <= 5 ? 'ALLOW' : 'BLOCK';
      if (loginAttempts > 5) {
        category = 'BRUTE_FORCE';
        evidence = '5 failed login attempts';
        recommendation = 'Enable MFA.';
      }
    }

    response.writeHead(status, {
      'content-type': 'application/json',
      'x-waf-decision': decision,
      'x-waf-score': category ? '0.99' : '0.1',
      'x-waf-source': 'MOCK_TEST',
      'x-waf-request-id': `test-${receivedRequests.length}`,
    });
    response.end(JSON.stringify({
      request_id: `test-${receivedRequests.length}`,
      decision,
      category,
      detection_evidence: evidence,
      remediation_advice: recommendation,
    }));
  });

  const wafPort = await listenOnRandomPort(mockWaf);
  const demoPortServer = createServer();
  const demoPort = await listenOnRandomPort(demoPortServer);
  await new Promise((resolve, reject) => demoPortServer.close((error) => error ? reject(error) : resolve()));
  demoBaseUrl = `http://127.0.0.1:${demoPort}`;

  demoProcess = spawn(process.execPath, [serverPath], {
    env: {
      ...process.env,
      HOST: '127.0.0.1',
      PORT: String(demoPort),
      WAF_BASE_URL: `http://127.0.0.1:${wafPort}`,
    },
    stdio: 'ignore',
  });
  await waitForDemoServer();
});

after(async () => {
  if (demoProcess && demoProcess.exitCode === null) {
    demoProcess.kill('SIGTERM');
    await once(demoProcess, 'exit');
  }
  if (mockWaf?.listening) {
    await new Promise((resolve, reject) => mockWaf.close((error) => error ? reject(error) : resolve()));
  }
});

async function runScenario(scenario) {
  const response = await fetch(`${demoBaseUrl}/api/attack/run`, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ scenario }),
  });
  return { response, body: await response.json() };
}

test('fixed scenarios report categorized attack results through the WAF', async () => {
  const expected = [
    ['benign', 'ALLOW', null],
    ['sqli', 'BLOCK', 'SQLI'],
    ['xss', 'BLOCK', 'XSS'],
    ['path_traversal', 'BLOCK', 'PATH_TRAVERSAL'],
    ['scanner', 'BLOCK', 'AUTOMATED_SCANNER'],
  ];
  for (const [scenario, decision, category] of expected) {
    const { response, body } = await runScenario(scenario);
    assert.equal(response.status, 200);
    assert.equal(body.results[0].decision, decision);
    if (category) assert.equal(body.results[0].category, category);
  }
  assert.ok(receivedRequests.some((request) =>
    request.url === '/rest/user/login' && request.body.includes("' OR 1=1--")));
  assert.ok(receivedRequests.some((request) => request.url.startsWith('/rest/products/search?q=')));
  assert.ok(receivedRequests.some((request) => request.url.startsWith('/rest/files/download?file=')));
  assert.ok(receivedRequests.some((request) => request.userAgent?.includes('sqlmap')));
});

test('benign batch sends normal requests and suspicious scenario reaches the review zone', async () => {
  const receivedBefore = receivedRequests.length;
  const benign = await runScenario('benign');
  assert.equal(benign.response.status, 200);
  assert.equal(benign.body.results.length, 3);
  assert.ok(benign.body.results.every((result) => result.decision === 'ALLOW'));
  assert.ok(receivedRequests.slice(receivedBefore).some((request) => request.url === '/api/Products'));
  assert.ok(receivedRequests.slice(receivedBefore).some((request) => request.url === '/rest/user/whoami'));

  const suspicious = await runScenario('suspicious_review');
  assert.equal(suspicious.response.status, 200);
  assert.equal(suspicious.body.results[0].decision, 'LOG');
  assert.equal(suspicious.body.results[0].category, 'SUSPICIOUS');
  assert.equal(suspicious.body.results[0].source, 'MOCK_TEST');
  assert.match(suspicious.body.results[0].evidence, /select name from/);
});

test('brute-force scenario sends six login attempts and returns the final detection', async () => {
  const { response, body } = await runScenario('brute_force');
  assert.equal(response.status, 200);
  assert.equal(body.results.length, 6);
  assert.equal(body.results.at(-1).category, 'BRUTE_FORCE');
  assert.match(body.results.at(-1).evidence, /5 failed login attempts/);
});

test('API rejects arbitrary scenario names and does not expose an arbitrary proxy', async () => {
  const receivedBefore = receivedRequests.length;
  const { response, body } = await runScenario('http://example.com/anything');
  assert.equal(response.status, 400);
  assert.equal(body.error, 'Unknown attack scenario.');
  assert.equal(receivedRequests.length, receivedBefore);
});
