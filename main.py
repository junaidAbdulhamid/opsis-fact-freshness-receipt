"""Compare supplied candidate fact references with supplied revision evidence."""
import argparse
import json
from pathlib import Path
import sys


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON object key")
        result[key] = value
    return result


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate(document):
    require(isinstance(document, dict) and set(document) == {"facts", "claims"},
            "expected facts and claims")
    require(type(document["facts"]) is list and type(document["claims"]) is list,
            "facts and claims must be arrays")
    seen = set()
    for fact in document["facts"]:
        require(isinstance(fact, dict) and set(fact) == {"fact_id", "revision", "value"},
                "invalid fact fields")
        fields(fact)
        key = (fact["fact_id"], fact["revision"], fact["value"])
        require(key not in seen, "duplicate fact record")
        seen.add(key)
    seen = set()
    for claim in document["claims"]:
        require(isinstance(claim, dict)
                and set(claim) == {"claim_id", "fact_id", "revision", "value"},
                "invalid claim fields")
        fields(claim)
        require(text(claim["claim_id"]), "invalid claim_id")
        require(claim["claim_id"] not in seen, "duplicate claim_id")
        seen.add(claim["claim_id"])


def text(value):
    return type(value) is str and bool(value.strip()) and value == value.strip()


def fields(row):
    require(text(row["fact_id"]), "invalid fact_id")
    require(type(row["revision"]) is int and row["revision"] > 0, "invalid revision")
    require(text(row["value"]), "invalid value")


def receipt(document):
    validate(document)
    index = {}
    for row in document["facts"]:
        index.setdefault(row["fact_id"], {}).setdefault(row["revision"], set()).add(row["value"])
    items = []
    counts = {key: 0 for key in ("pass", "stale", "conflict", "missing", "value_mismatch")}
    for claim in sorted(document["claims"], key=lambda row: row["claim_id"]):
        fact_id, revision, value = claim["fact_id"], claim["revision"], claim["value"]
        revisions = index.get(fact_id, {})
        latest = max(revisions, default=None)
        effective_values = sorted(revisions.get(latest, set()))
        if latest is None:
            status = "missing"
        elif len(effective_values) != 1:
            status = "conflict"
        elif revision not in revisions:
            status = "missing"
        elif len(revisions[revision]) != 1:
            status = "conflict"
        elif value not in revisions[revision]:
            status = "value_mismatch"
        elif revision != latest:
            status = "stale"
        else:
            status = "pass"
        counts[status] += 1
        items.append({**claim, "effective_revision": latest,
                      "effective_values": effective_values, "status": status})
    verdict = "PASS" if items and counts["pass"] == len(items) else "HOLD"
    return {"verdict": verdict, "counts": counts, "claims": items,
            "reason": "no claims supplied" if not items else None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    args = parser.parse_args()
    try:
        def reject_constant(_):
            raise ValueError("nonfinite JSON number")
        data = json.loads(args.fixture.read_text(encoding="utf-8"),
                          object_pairs_hook=unique_pairs, parse_constant=reject_constant)
        report = receipt(data)
    except (ValueError, OSError, RecursionError) as exc:
        print(json.dumps({"verdict": "INVALID", "reason": str(exc)}, sort_keys=True))
        return 2
    print(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=True))
    return 0 if report["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
