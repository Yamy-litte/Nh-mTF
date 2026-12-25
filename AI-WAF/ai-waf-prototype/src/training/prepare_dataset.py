import random
import json
from pathlib import Path
import pandas as pd
import sys

# Thêm thư mục gốc vào sys.path để import dùng chung parser.py từ Demo v1
ROOT_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR))

from src.common.parser import canonicalize_text

SEED = 42
random.seed(SEED)

DATA_DIR = ROOT_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_CSV = DATA_DIR / "processed_http_payloads.csv"

# --- Kho mẫu Benign & Attack dùng để Augmentation (phủ đủ 4 lớp tấn công + Evasion) ---
BENIGN_URIS = [
    "/search", "/login", "/profile", "/view", "/products", "/cart", "/about", "/contact", "/api/items"
]
BENIGN_QUERIES = [
    "q=python+tutorial", "q=web+security+notes", "q=select+best+laptop", "page=1&limit=20",
    "category=books&sort=asc", "file=guide.pdf", "file=report_2026.txt", "lang=en&theme=dark",
    "id=1042", "q=how+to+use+script+in+theater", "user=nguyen_van_a"
]
BENIGN_BODIES = [
    "username=student01&password=MySafePassword2026",
    "username=admin_demo&password=StrongPass!99",
    "bio=Hello+world+I+love+cybersecurity",
    "comment=This+article+is+very+helpful+for+my+exam",
    "email=user@example.com&name=Minh+Nghia",
    "address=123+Le+Loi+Street,+District+1",
    ""
]
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)",
    "BurpSuiteBrowser/120.0",
    "curl/8.4.0"
]

SQLI_PAYLOADS = [
    "1' OR '1'='1", "admin' --", "1 UNION SELECT username, password FROM users--",
    "1%2527%2520OR%25201%253D1--", "1' AND 1=1 UNION/**/SELECT null,version()--",
    "admin' OR 1=1#", "' OR 'a'='a' /*", "1; DROP TABLE users--"
]
XSS_PAYLOADS = [
    "<script>alert(1)</script>", "%3Cscript%3Ealert(document.cookie)%3C/script%3E",
    "&lt;script&gt;alert('XSS')&lt;/script&gt;", "<img src=x onerror=alert(1)>",
    "<svg/onload=alert(1)>", "javascript:alert(1)", "<iframe src='http://evil.local'></iframe>"
]
PT_PAYLOADS = [
    "../../etc/passwd", "../../../windows/system32/drivers/etc/hosts",
    "..%252f..%252fetc%252fpasswd", "....//....//etc/passwd", "/etc/shadow"
]
BRUTE_FORCE_BODIES = [
    "username=admin&password=123456", "username=admin&password=password",
    "username=root&password=admin123", "username=administrator&password=qwerty"
]
ATTACK_UAS = ["sqlmap/1.7.8#stable", "Nikto/2.1.6", "Hydra/9.5", "Mozilla/5.0"]

def format_raw_payload(uri: str, query: str, body: str, ua: str) -> str:
    full_uri = f"{uri}?{query}" if query else uri
    return f"[URI] {full_uri} [BODY] {body} [HDR] User-Agent: {ua}"

def load_csic_if_available(csv_path: Path) -> list[dict]:
    """Đọc file csic_database.csv chuẩn nếu người dùng đã tải sẵn vào data/."""
    rows = []
    if not csv_path.exists():
        return rows
    df = pd.read_csv(csv_path)
    for _, r in df.iterrows():
        label = 0 if str(r.get("classification", r.get("Class", "0"))).strip() in ("0", "Normal") else 1
        uri = str(r.get("URL", "/"))
        body = str(r.get("content", "")) if pd.notna(r.get("content", "")) else ""
        ua = str(r.get("User-Agent", "Mozilla/5.0"))
        raw = f"[URI] {uri} [BODY] {body} [HDR] User-Agent: {ua}"
        rows.append({
            "raw_payload": raw,
            "canonical_payload": canonicalize_text(raw, max_depth=2),
            "label": label,
            "category": "BENIGN" if label == 0 else "CSIC_ATTACK",
            "source": "CSIC_2010"
        })
    return rows

def generate_augmented_samples(n_benign: int = 3000, n_attack: int = 2500) -> list[dict]:
    rows = []
    # 1. Benign samples
    for _ in range(n_benign):
        uri = random.choice(BENIGN_URIS)
        q = random.choice(BENIGN_QUERIES) if random.random() > 0.2 else ""
        body = random.choice(BENIGN_BODIES) if uri in ("/login", "/profile", "/contact") else ""
        ua = random.choice(USER_AGENTS)
        raw = format_raw_payload(uri, q, body, ua)
        rows.append({
            "raw_payload": raw,
            "canonical_payload": canonicalize_text(raw, max_depth=2),
            "label": 0,
            "category": "BENIGN",
            "source": "SYNTHETIC_AUG"
        })

    # 2. Attack samples (phủ đủ 4 lớp: SQLi, XSS, Path Traversal, Brute Force)
    for _ in range(n_attack):
        cat = random.choices(["SQLI", "XSS", "PATH_TRAVERSAL", "BRUTE_FORCE"], weights=[0.35, 0.30, 0.20, 0.15])[0]
        ua = random.choice(USER_AGENTS)
        if cat == "SQLI":
            uri = random.choice(["/search", "/login", "/view"])
            p = random.choice(SQLI_PAYLOADS)
            if uri == "/login":
                q, body = "", f"username={p}&password=123"
            else:
                q, body = f"id={p}", ""
            if random.random() < 0.2:
                ua = "sqlmap/1.7.8#stable"
        elif cat == "XSS":
            uri = random.choice(["/search", "/profile"])
            p = random.choice(XSS_PAYLOADS)
            if uri == "/profile":
                q, body = "", f"bio={p}"
            else:
                q, body = f"q={p}", ""
        elif cat == "PATH_TRAVERSAL":
            uri = "/view"
            p = random.choice(PT_PAYLOADS)
            q, body = f"file={p}", ""
            ua = random.choice(ATTACK_UAS)
        else:  # BRUTE_FORCE
            uri = "/login"
            q, body = "", random.choice(BRUTE_FORCE_BODIES)
            ua = "Hydra/9.5"

        raw = format_raw_payload(uri, q, body, ua)
        rows.append({
            "raw_payload": raw,
            "canonical_payload": canonicalize_text(raw, max_depth=2),
            "label": 1,
            "category": cat,
            "source": "SYNTHETIC_AUG"
        })
    return rows

def main():
    csic_path = DATA_DIR / "csic_database.csv"
    rows = load_csic_if_available(csic_path)
    if rows:
        print(f"[INFO] Loaded {len(rows)} rows from CSIC 2010 ({csic_path}).")
        aug_rows = generate_augmented_samples(n_benign=1500, n_attack=2000)
        rows.extend(aug_rows)
    else:
        print("[INFO] csic_database.csv not found in data/. Generating reproducible baseline dataset (SEED=42).")
        rows = generate_augmented_samples(n_benign=3500, n_attack=3000)

    df = pd.DataFrame(rows).sample(frac=1.0, random_state=SEED).reset_index(drop=True)
    df.to_csv(OUTPUT_CSV, index=False, encoding="utf-8")

    summary = {
        "total_samples": int(len(df)),
        "benign_count": int((df["label"] == 0).sum()),
        "attack_count": int((df["label"] == 1).sum()),
        "categories": df["category"].value_counts().to_dict(),
        "sources": df["source"].value_counts().to_dict(),
        "seed": SEED
    }
    print("[SUCCESS] Saved processed dataset to:", OUTPUT_CSV)
    print(json.dumps(summary, indent=2))

if __name__ == "__main__":
    main()