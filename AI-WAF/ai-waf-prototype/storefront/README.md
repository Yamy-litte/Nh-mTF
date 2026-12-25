# AI-WAF Demo Storefront

Angular demo UI for the ML/DL-based Web Application Firewall project. The
dashboard is the landing view: it shows the request path, the ALLOW/LOG/BLOCK
thresholds, and a live payload inspector. A small Node.js BFF forwards the
store demo's login, search, review, and document requests through the AI-WAF.

## Run locally

Start the existing Python services from the `ai-waf-prototype` folder in
separate PowerShell terminals:

```powershell
python -m uvicorn src.backend_app.app:app --host 127.0.0.1 --port 5000
python -m uvicorn src.ml_service.app:app --host 127.0.0.1 --port 8000
python -m uvicorn src.waf_proxy.app:app --host 127.0.0.1 --port 8080
```

Start the Node.js BFF from the `ai-waf-prototype` folder:

```powershell
node node-api/server.mjs
```

Start Angular in another terminal:

```powershell
Set-Location storefront
npm start
```

Open `http://localhost:4200`. The AI-WAF dashboard appears first; use the
payload inspector to send SQLi, XSS, or path-traversal examples and view the
decision, attack probability, decision source, fallback status, WAF latency,
and request ID. The Angular dev server forwards `/api` to the
Node server on port 3000; Node forwards only the four allowlisted demo routes to
the AI-WAF on port 8080.

For a single Node-hosted production preview, build Angular and start Node:

```powershell
Set-Location storefront
npm run build
Set-Location ..
node node-api/server.mjs
```

Then open `http://127.0.0.1:3000`.

## Store and security demo

The dashboard displays the configured 1D-CNN / CSIC 2010 model profile and
policy thresholds (ALLOW below 0.40, LOG from 0.40 to below 0.75, BLOCK from
0.75). The WAF returns decision metadata in response headers for the UI; the
same prediction details are also written to the audit log.

The catalog, cart, and sample reviews use in-memory demo data. The login form
does not authenticate users or persist passwords. The security lab sends sample
SQLi, XSS, and path-traversal strings to the local AI-WAF so its ALLOW/LOG/BLOCK
decision can be observed. The demo backend does not execute SQL or JavaScript
and does not read requested files. Review text is displayed as escaped Angular
text, not interpreted as HTML.
