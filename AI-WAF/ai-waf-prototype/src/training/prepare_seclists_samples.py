import csv
import urllib.request
from pathlib import Path

import sys

ROOT_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR))

from src.common.parser import canonicalize_text


SECLISTS_COMMIT = "cb528684b00d838079054b00e7f79b0843d4433a"
SOURCES = {
    "SQLI": (
        "Fuzzing/Databases/SQLi/quick-SQLi.txt",
        150,
    ),
    "XSS": (
        "Fuzzing/XSS/robot-friendly/XSS-Cheat-Sheet-PortSwigger.txt",
        150,
    ),
}
OUTPUT_PATH = ROOT_DIR / "data" / "seclists_payloads.csv"


def fetch_payloads(category: str, relative_path: str, limit: int) -> list[dict[str, str]]:
    url = f"https://raw.githubusercontent.com/danielmiessler/SecLists/{SECLISTS_COMMIT}/{relative_path}"
    request = urllib.request.Request(url, headers={"User-Agent": "AI-WAF-training-demo"})
    with urllib.request.urlopen(request, timeout=20) as response:
        lines = response.read().decode("utf-8", errors="replace").splitlines()

    rows = []
    for line in lines:
        payload = line.strip()
        if not payload or payload.startswith("#"):
            continue
        raw = f"[URI] /?q={payload} [BODY] [HDR]"
        rows.append(
            {
                "raw_payload": raw,
                "canonical_payload": canonicalize_text(raw, max_depth=2),
                "label": "1",
                "category": category,
                "source": f"SecLists@{SECLISTS_COMMIT}:{relative_path}",
            }
        )
        if len(rows) >= limit:
            break
    return rows


def main() -> None:
    rows = []
    for category, (relative_path, limit) in SOURCES.items():
        selected = fetch_payloads(category, relative_path, limit)
        if not selected:
            raise RuntimeError(f"No payloads found in SecLists source: {relative_path}")
        rows.extend(selected)
        print(f"[INFO] {category}: selected {len(selected)} payloads from {relative_path}")

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_PATH.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=("raw_payload", "canonical_payload", "label", "category", "source")
        )
        writer.writeheader()
        writer.writerows(rows)
    print(f"[SUCCESS] Saved {len(rows)} curated SecLists samples to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
