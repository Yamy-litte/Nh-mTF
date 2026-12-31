import json
import random
from pathlib import Path
import sys

import joblib
import pandas as pd
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline


ROOT_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR))
from src.common.parser import build_raw_payload, canonicalize_text

DATA_PATH = ROOT_DIR / "data" / "processed_http_payloads.csv"
SECLISTS_PATH = ROOT_DIR / "data" / "seclists_payloads.csv"
MODELS_DIR = ROOT_DIR / "models"
MODEL_PATH = MODELS_DIR / "ai_waf_pipeline.joblib"
METADATA_PATH = MODELS_DIR / "ai_waf_metadata.json"
SEED = 42


def juice_shop_sample(method: str, path: str, query: str = "", body: str = "") -> str:
    headers = {"user-agent": "Mozilla/5.0"}
    if random.Random(f"{method}:{path}:{query}:{body}").randint(0, 1):
        headers["cookie"] = "language=en; cookieconsent_status=dismiss"
    raw = build_raw_payload(method, path, query, body, headers)
    return canonicalize_text(raw, max_depth=2)


def load_samples() -> pd.DataFrame:
    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"Training dataset not found: {DATA_PATH}. Run prepare_dataset.py first."
        )
    frames = [pd.read_csv(DATA_PATH, usecols=["raw_payload", "canonical_payload", "label", "category", "source"])]
    if SECLISTS_PATH.exists():
        frames.append(pd.read_csv(SECLISTS_PATH))

    data = pd.concat(frames, ignore_index=True)
    randomizer = random.Random(SEED)
    descriptions = [
        "Fast delivery and friendly service",
        "The item arrived in good condition",
        "Please add more colors to the catalog",
        "A useful product for everyday work",
        "Thank you for the helpful information",
        "The search results were easy to browse",
        "The quality matches the product description",
        "I would like to receive order updates",
    ]
    search_terms = ["apple", "headphones", "books", "coffee", "camera", "lamp", "gift", "sale"]
    modern_benign = []
    static_assets = [
        "/main.js",
        "/styles.css",
        "/assets/public/favicon_js.ico",
        "/assets/public/images/products/1.jpg",
    ]
    for index in range(2400):
        choice = index % 10
        if choice == 0:
            query = f"q={randomizer.choice(search_terms)}&sort={randomizer.choice(['price', 'name', 'rating'])}"
            payload = juice_shop_sample("GET", "/rest/products/search", query)
        elif choice == 1:
            body = json.dumps(
                {
                    "email": f"student{index % 97}@example.com",
                    "password": f"SafeDemoPass{index % 1000}!",
                },
                separators=(",", ":"),
            )
            payload = juice_shop_sample("POST", "/rest/user/login", body=body)
        elif choice == 2:
            body = json.dumps(
                {"comment": randomizer.choice(descriptions), "rating": index % 5 + 1},
                separators=(",", ":"),
            )
            payload = juice_shop_sample("POST", "/api/Feedbacks", body=body)
        elif choice == 3:
            payload = juice_shop_sample("GET", f"/api/Products/{index % 100 + 1}")
        else:
            if choice == 4:
                payload = juice_shop_sample("GET", "/rest/user/whoami")
            elif choice == 5:
                payload = juice_shop_sample("GET", "/")
            elif choice == 6:
                payload = juice_shop_sample("GET", randomizer.choice(static_assets))
            elif choice == 7:
                payload = juice_shop_sample("GET", f"/rest/basket/{index % 100 + 1}")
            elif choice == 8:
                payload = juice_shop_sample("GET", "/api/Feedbacks")
            else:
                payload = juice_shop_sample("GET", "/api/Products")
        modern_benign.append(
            {
                "raw_payload": "",
                "canonical_payload": payload,
                "label": 0,
                "category": "BENIGN",
                "source": "JUICE_SHOP_BENIGN_SYNTH",
            }
        )

    seclists_contexts = []
    if SECLISTS_PATH.exists():
        sec_samples = pd.read_csv(SECLISTS_PATH)
        for sample in sec_samples.to_dict(orient="records"):
            raw_payload = str(sample.get("raw_payload", ""))
            prefix = "[URI] /?q="
            if not raw_payload.startswith(prefix):
                continue
            attack_payload = raw_payload[len(prefix):].split(" [BODY]", 1)[0]
            category = str(sample["category"])
            if category == "SQLI":
                contexts = [
                    juice_shop_sample("GET", "/rest/products/search", f"q={attack_payload}"),
                    juice_shop_sample(
                        "POST",
                        "/rest/user/login",
                        body=json.dumps(
                            {"email": attack_payload, "password": "demo"},
                            separators=(",", ":"),
                        ),
                    ),
                ]
            else:
                contexts = [
                    juice_shop_sample("GET", "/rest/products/search", f"q={attack_payload}"),
                    juice_shop_sample(
                        "POST",
                        "/api/Feedbacks",
                        body=json.dumps(
                            {"comment": attack_payload, "rating": 1},
                            separators=(",", ":"),
                        ),
                    ),
                ]
            for payload in contexts:
                seclists_contexts.append(
                    {
                        "raw_payload": "",
                        "canonical_payload": payload,
                        "label": 1,
                        "category": category,
                        "source": f"{sample['source']}:JUICE_SHOP_CONTEXT",
                    }
                )
    additional_attacks = []
    for index in range(180):
        traversal = randomizer.choice(
            [
                "../../../../etc/passwd",
                "..%2f..%2f..%2fetc%2fpasswd",
                "..%252f..%252fetc%252fpasswd",
                "....//....//....//etc/passwd",
                "..\\..\\windows\\win.ini",
            ]
        )
        payload = juice_shop_sample(
            "GET", "/rest/files/download", f"file={traversal}&id={index}"
        )
        additional_attacks.append(
            {
                "raw_payload": "",
                "canonical_payload": payload,
                "label": 1,
                "category": "PATH_TRAVERSAL",
                "source": "SYNTHETIC_ATTACK_CONTEXT",
            }
        )
        password = randomizer.choice(["123456", "password", "admin123", "qwerty", "letmein"])
        headers = {"user-agent": f"Hydra/9.{index % 10}"}
        brute_body = json.dumps(
            {"email": f"admin{index % 31}@example.com", "password": password},
            separators=(",", ":"),
        )
        raw = build_raw_payload("POST", "/rest/user/login", "", brute_body, headers)
        additional_attacks.append(
            {
                "raw_payload": "",
                "canonical_payload": canonicalize_text(raw, max_depth=2),
                "label": 1,
                "category": "BRUTE_FORCE",
                "source": "SYNTHETIC_ATTACK_CONTEXT",
            }
        )
    data = pd.concat(
        [data, pd.DataFrame(modern_benign + seclists_contexts + additional_attacks)],
        ignore_index=True,
    )
    data["canonical_payload"] = data["canonical_payload"].fillna("").astype(str)
    data["label"] = pd.to_numeric(data["label"], errors="raise").astype(int)
    data = data[data["canonical_payload"].str.strip().ne("")]
    if not data["label"].isin([0, 1]).all():
        raise ValueError("Dataset labels must be 0 (benign) or 1 (attack)")

    label_counts = data.groupby("canonical_payload")["label"].nunique()
    conflicts = set(label_counts[label_counts > 1].index)
    if conflicts:
        data = data[~data["canonical_payload"].isin(conflicts)]
    data = data.drop_duplicates(subset=["canonical_payload", "label"]).reset_index(drop=True)
    if data["label"].nunique() != 2:
        raise ValueError("Training requires both benign and attack examples")
    return data


def main() -> None:
    data = load_samples()
    train_texts, test_texts, y_train, y_test = train_test_split(
        data["canonical_payload"],
        data["label"],
        test_size=0.20,
        stratify=data["label"],
        random_state=SEED,
    )
    pipeline = Pipeline(
        [
            (
                "tfidf",
                TfidfVectorizer(
                    analyzer="char",
                    ngram_range=(2, 5),
                    max_features=150_000,
                    sublinear_tf=True,
                    min_df=2,
                ),
            ),
            (
                "classifier",
                LogisticRegression(
                    C=4.0,
                    class_weight="balanced",
                    max_iter=1000,
                    random_state=SEED,
                ),
            ),
        ]
    )
    pipeline.fit(train_texts, y_train)
    probabilities = pipeline.predict_proba(test_texts)[:, 1]
    metrics = {}
    for threshold in (0.40, 0.50, 0.75):
        predictions = (probabilities >= threshold).astype(int)
        metrics[str(threshold)] = {
            "accuracy": round(float(accuracy_score(y_test, predictions)), 4),
            "precision": round(float(precision_score(y_test, predictions, zero_division=0)), 4),
            "recall": round(float(recall_score(y_test, predictions, zero_division=0)), 4),
            "f1_score": round(float(f1_score(y_test, predictions, zero_division=0)), 4),
            "confusion_matrix": confusion_matrix(y_test, predictions).tolist(),
        }
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipeline, MODEL_PATH)
    metadata = {
        "model": "scikit-learn TfidfVectorizer(char 2-5) + LogisticRegression",
        "scikit_learn_version": sklearn.__version__,
        "seed": SEED,
        "sample_count": len(data),
        "train_count": len(y_train),
        "test_count": len(y_test),
        "class_counts": {
            "benign": int((data["label"] == 0).sum()),
            "attack": int((data["label"] == 1).sum()),
        },
        "sources": {str(key): int(value) for key, value in data["source"].value_counts().items()},
        "attack_categories": {
            str(key): int(value)
            for key, value in data.loc[data["label"] == 1, "category"].value_counts().items()
        },
        "metrics_test_set_by_threshold": metrics,
        "decision_thresholds": {"allow_below": 0.40, "review_below": 0.75, "block_at_or_above": 0.75},
    }
    METADATA_PATH.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(json.dumps(metadata, indent=2))
    print(f"[SUCCESS] Model saved to {MODEL_PATH}")


if __name__ == "__main__":
    main()
