import re
from dataclasses import dataclass
from typing import Optional, Tuple


@dataclass
class RuleMatchResult:
    decision: str                 # "ALLOW" | "LOG" | "BLOCK"
    simulated_score: float        # Điểm rủi ro ước lượng từ rule (dùng cho v1 & fallback v2)
    matched_rule: Optional[str]
    category: str                 # "BENIGN" | "SUSPICIOUS" | "SQLI" | "XSS" | "PATH_TRAVERSAL" | "AUTOMATED_SCANNER"
    matched_indicator: Optional[str] = None


BLOCK_RULES: Tuple[Tuple[str, str, re.Pattern], ...] = (
    (
        "RULE-SQLI-001",
        "SQLI",
        re.compile(
            r"('\s*or\s*1\s*=\s*1\s*--?|\bunion\b\s+(all\s+)?\bselect\b|\bor\b\s+['\"]?\d+['\"]?\s*=\s*['\"]?\d+(?:\s*--)?|'\s*or\s*'1'\s*=\s*'1|--\s*$|;\s*drop\s+table|\bsleep\s*\(\s*\d+\s*\))",
            re.IGNORECASE,
        ),
    ),
    (
        "RULE-XSS-001",
        "XSS",
        re.compile(
            r"(<\s*script\b[^>]*>|javascript\s*:|\bon[a-z]+\s*=|<\s*(svg|iframe|object|embed)\b[^>]*>|srcdoc\s*=|data\s*:\s*text/html)",
            re.IGNORECASE,
        ),
    ),
    (
        "RULE-PT-001",
        "PATH_TRAVERSAL",
        re.compile(
            r"(\.\.[/\\]|/(?:etc/(?:passwd|shadow)|proc/self/environ)|\b(?:boot|win)\.ini\b|web-inf|meta-inf)",
            re.IGNORECASE,
        ),
    ),
    (
        "RULE-BF-001",
        "AUTOMATED_SCANNER",
        re.compile(
            r"(hydra|sqlmap|nikto|gobuster|wfuzz|burpintruder)",
            re.IGNORECASE,
        ),
    ),
)


LOG_RULES: Tuple[Tuple[str, str, re.Pattern], ...] = (
    (
        "RULE-WARN-SQL-KW",
        "SUSPICIOUS",
        re.compile(
            r"(\bselect\b.+\bfrom\b|\binsert\b.+\binto\b|\bupdate\b.+\bset\b|\bdelete\b.+\bfrom\b)",
            re.IGNORECASE,
        ),
    ),
    (
        "RULE-WARN-HTML-TAG",
        "SUSPICIOUS",
        re.compile(
            r"(<\s*(b|i|u|div|span|img|a)\b[^>]*>|&#\d+;|&lt;|&gt;)",
            re.IGNORECASE,
        ),
    ),
    (
        "RULE-WARN-SINGLE-TRAVERSAL",
        "SUSPICIOUS",
        re.compile(
            r"(\.\./|\.\.\\)",
            re.IGNORECASE,
        ),
    ),
)


def evaluate_rules(canonical_payload: str) -> RuleMatchResult:
    """
    Đánh giá payload đã chuẩn hóa qua tập luật tĩnh v1.
    Ánh xạ vào Tri-Zone Policy:
      - BLOCK: simulated_score >= 0.75 (mặc định 0.95)
      - LOG  : 0.40 <= simulated_score < 0.75 (mặc định 0.55)
      - ALLOW: simulated_score < 0.40 (mặc định 0.05)
    """
    for rule_id, category, pattern in BLOCK_RULES:
        match = pattern.search(canonical_payload)
        if match:
            return RuleMatchResult(
                decision="BLOCK",
                simulated_score=0.95,
                matched_rule=rule_id,
                category=category,
                matched_indicator=match.group(0)[:120],
            )

    for rule_id, category, pattern in LOG_RULES:
        match = pattern.search(canonical_payload)
        if match:
            return RuleMatchResult(
                decision="LOG",
                simulated_score=0.55,
                matched_rule=rule_id,
                category=category,
                matched_indicator=match.group(0)[:120],
            )

    return RuleMatchResult(
        decision="ALLOW",
        simulated_score=0.05,
        matched_rule=None,
        category="BENIGN",
    )
