# AI-WAF + OWASP Juice Shop demo

The demo uses OWASP Juice Shop as an intentionally vulnerable target. Its only
published port is bound to `127.0.0.1:8081`; clients should access it through
the AI-WAF at `127.0.0.1:8080`. The Angular dashboard runs at `localhost:4200`
and can also be hosted by the Node.js server at `127.0.0.1:3000`.

## Start the isolated target

From the `ai-waf-prototype` directory, run Docker once:

```powershell
docker run --detach --name ai-waf-juice-shop `
  --publish 127.0.0.1:8081:3000 `
  --restart unless-stopped `
  bkimminich/juice-shop:v20.5.0
```

If the named container already exists, start it with
`docker start ai-waf-juice-shop`. For manual tests, send requests to the WAF at
`http://127.0.0.1:8080`; the victim container remains isolated on port 8081.

## Train the model

The checked-in CSIC dataset is combined with a small, labeled SecLists subset.
The subset is fetched from pinned SecLists commit
`cb528684b00d838079054b00e7f79b0843d4433a` and stored locally in the ignored
`data/seclists_payloads.csv` file.
SecLists is distributed under the MIT License; this demo uses a small subset
from `Fuzzing/Databases/SQLi/quick-SQLi.txt` and
`Fuzzing/XSS/robot-friendly/XSS-Cheat-Sheet-PortSwigger.txt`. Copyright:
Copyright (c) 2018 Daniel Miessler.

```powershell
python -m pip install -r requirements.txt
python src/training/prepare_seclists_samples.py
python src/training/train_waf_model.py
```

The training command saves `models/ai_waf_pipeline.joblib` and
`models/ai_waf_metadata.json`. The metadata reports test metrics at 0.40,
0.50, and 0.75 thresholds; the online WAF uses 0.40/0.75 for its tri-zone
policy. Treat these initial metrics as a baseline, not a claim that adding
SecLists improves generalization.

## Run the services

Start each service from `ai-waf-prototype` in its own PowerShell terminal:

```powershell
python -m uvicorn src.ml_service.app:app --host 127.0.0.1 --port 8000
python -m uvicorn src.waf_proxy.app:app --host 127.0.0.1 --port 8080
node node-api/server.mjs
```

Then start the Angular dashboard:

```powershell
Set-Location storefront
npm start
```

Open `http://localhost:4200`. Use the dashboard to turn the firewall on/off,
review pending requests, and allow or block them. Send test requests directly
to the WAF URL at `http://127.0.0.1:8080`. Requests at or above 0.75
are automatically blocked with HTTP 403. Scores from 0.40 to below 0.75 wait
for a dashboard decision; if no decision arrives within 30 seconds, the WAF
blocks the request. The dashboard shows pending requests and the latest 50
blocked/reviewed detections, including category, evidence, score, and decision.
Attack signatures such as SQLi are enforced even if the model score is lower
than the block threshold. The dashboard also recommends mitigations by
category. Plain GET/HEAD static files under `/assets/` without a query string
and known frontend bundles are forwarded without ML review to avoid treating
image/font requests as attacks; adding a query string still goes through
inspection. Scores below 0.40 are forwarded. The WAF falls back to its
deterministic rule engine if ML inference is unavailable.

Requests matching the low-confidence suspicious-content rules are sent to
dashboard review even when the ML score is below 0.40. Attack Lab includes a
three-request benign comparison and a non-destructive suspicious search sample;
keep the dashboard open to allow or block the suspicious request. High-confidence
AI detections are still blocked automatically.

The explicit signature rules classify SQL injection, XSS, path traversal, and
known automated scanner User-Agents, and show the matched indicator. Scanner
User-Agent detection is not the same as measuring repeated failed logins;
the proxy counts failed responses from the Juice Shop login endpoint and blocks
the next login attempt after 5 HTTP 401 responses from one IP within 60 seconds.
A successful login clears that IP's failure counter.
To demonstrate this behavior, submit five incorrect logins to the local Juice
Shop through port 8080; the sixth attempt should return HTTP 403 and appear in
the dashboard as Brute Force.

## Demo control menu

Run `.\start_demo_menu.ps1` from PowerShell. The menu provides:

1. Start the ML service, WAF proxy, dashboard servers, and isolated Juice Shop.
2. Check service health and the demo ports.
3. Open the victim through the WAF at `http://127.0.0.1:8080`.
4. Open the firewall dashboard at `http://localhost:4200`.
5. Open the local Attack Lab at `http://localhost:4200/attack-lab.html`, with
   normal, suspicious-review, SQLi, XSS, path traversal, scanner, and
   brute-force test scenarios.
6. Stop the Juice Shop container and close only terminals started by this menu.

The Attack Lab only sends fixed scenarios to the local AI-WAF proxy. It does
not accept arbitrary target URLs or proxy requests to external websites.
Its local API integration can be checked with
`node --test node-api/server.test.mjs`.

## Optional Gmail alerts

Copy `configs/alerts.env.example` to `configs/alerts.env` and fill in the
values on the machine running the WAF. For Gmail, create an App Password and
put it in `WAF_SMTP_APP_PASSWORD`; do not use your normal Gmail password.
Configure `WAF_SMTP_USERNAME`, `WAF_ALERT_FROM`, and `WAF_ALERT_TO` as well.
The local `configs/alerts.env` is ignored by Git. Alert emails include the
decision, category, matched indicator, request ID, timestamp, and endpoint,
but never include the query string, headers, or request body. Email delivery
is optional; dashboard alerts and audit logs remain available without it.

## Safety and limits

This is a local educational lab, not a production WAF. Keep the victim and
dashboard bound to loopback, do not expose the intentionally vulnerable target
to the Internet, and do not send third-party traffic through the proxy. The
proxy handles HTTP request inspection and does not proxy WebSocket upgrades.
Firewall-off mode deliberately bypasses inspection and should only be used
inside the isolated lab.
