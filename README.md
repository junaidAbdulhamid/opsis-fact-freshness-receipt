# Fact Freshness Receipt

A tiny independent, offline portfolio prototype inspired by [Opsis](https://opsis.app/autocomplete), whose autocomplete uses working context to suggest text. A plausible suggestion can still cite an earlier revision of a fact after the underlying information changes. This is a design hypothesis, not a claim that Opsis has this defect.

The fixture is an entirely fictional bookstore team's supplied fact history. There is no screen capture, monitoring, data collection, account access, model call, integration, or generated completion. The script receives candidate **explicit fact references**, not arbitrary prose. It does not infer whether prose is supported or find missing citations.

## Run

Python 3.10+; standard library only.

```sh
python3 main.py demo.json
python3 -m unittest -v
```

The demo reports HOLD: 1 pass, 1 stale (May 8 superseded by May 15), 1 conflict (two values at same highest revision), 1 missing. Exit code 1 means evidence requires review, not a crash.

## Contract

Input is JSON with `facts` and `claims` arrays. Every fact contains non-blank, whitespace-trimmed strings `fact_id`, `value`, and positive integer `revision`. Each claim contains those same fields plus a unique non-blank `claim_id`. Facts and claims are supplied by the caller. Higher revision is assumed more recent; the script never invents authority or uses wall-clock time. Multiple distinct values at the latest revision are unresolved; exact duplicate fact records or duplicate claim identifiers make the input malformed. Duplicate JSON object keys are also rejected.

Each claim is compared against its latest available fact revision. Latest-revision conflict takes precedence; absent referenced revisions are missing, ambiguous referenced revisions are conflicts, exact values must agree, and a superseded matching revision is stale even if its value happens to recur. The output includes the latest revision and all its distinct candidate values for explanation, plus per-status counts. A stale claim is never silently changed. The result is sorted by claim ID and independent of array ordering. PASS (exit 0) requires at least one claim and every reference passing. HOLD (exit 1) includes empty claims and incomplete/conflicting evidence. INVALID (exit 2) is malformed or unreadable input. No external actions are taken.

## Limitations

Input provenance and authority are caller responsibilities. A value can be syntactically valid but semantically wrong; the check is deliberately exact and conservative, not a semantic equivalence judge. Do not interpret this as a real integration, an Opsis bug report, or a complete solution to factual accuracy.
