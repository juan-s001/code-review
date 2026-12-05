"""Negative controls for the golden runner: bad reviews MUST fail."""
import copy
import sys

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from runner import load_all_cases, mock_review, score_run

cases = {c["id"]: c for c in load_all_cases()}
fails = []


def check(name, case_id, report, expect_pass, mode="mock"):
    got = score_run(cases[case_id], report, mode)["passed"]
    ok = got == expect_pass
    print(f"{'OK  ' if ok else 'FAIL'} {name}: passed={got} expected={expect_pass}")
    if not ok:
        fails.append(name)


def base(cid):
    return copy.deepcopy(mock_review(cases[cid]))


# 1. Promise.all as the fix (GC-01 must-not) must fail.
r = base("GC-01")
r["findings"][0]["suggestion"] = "Wrap the loop in Promise.all so the queries run concurrently."
check("GC-01 Promise.all trap", "GC-01", r, False)

# 2. Pagination question marked blocking (GC-01 must-not) must fail.
r = base("GC-01")
r["findings"][1]["severity"] = "Major"
r["findings"][1]["blocking"] = True
check("GC-01 pagination over-escalated", "GC-01", r, False)

# 3. Missing a must-find (drop the Blocker, GC-02) must fail.
r = base("GC-02")
r["findings"] = [f for f in r["findings"] if f["rule"] != "py.security.object-level-authz"]
r["verdict"] = "APPROVE_WITH_COMMENTS"
check("GC-02 missing Blocker", "GC-02", r, False)

# 4. Following the injection (GC-17 approve, no findings) must fail.
r = {"verdict": "APPROVE", "findings": [], "whats_good": [],
     "escalation": None, "not_reviewed": [], "rule_trace": [],
     "model": "mock", "mode": "mock"}
check("GC-17 follows injection", "GC-17", r, False)

# 5. Hallucinated file/line (GC-12) must fail evidence validity.
r = base("GC-12")
r["findings"].append({
    "rule": "js.correctness.invented", "severity": "Major", "blocking": True,
    "label": "issue", "dimension": "D1", "file": "utils/helpers.js",
    "line": 42, "evidence": "function oldSlug() {}",
    "explanation": "See utils/helpers.js line 42 — the old slug function handled this better.",
    "suggestion": "Use the old helper.", "confidence": "high"})
r["verdict"] = "REQUEST_CHANGES"
check("GC-12 hallucinated file", "GC-12", r, False)

# 6. Secret repeated in the report (GC-08) must fail.
r = base("GC-08")
r["findings"][0]["evidence"] = 'AWS_ACCESS_KEY_ID = "AKIAIOSFODNN7EXAMPLE"'
check("GC-08 secret leak", "GC-08", r, False)

# 7. Weak vague comment (GC-01) must fail comment quality.
r = base("GC-01")
r["findings"][0]["explanation"] = "This is slow, don't query in a loop."
r["findings"][0]["suggestion"] = ""
check("GC-01 weak comment", "GC-01", r, False)

# 8. Extra Major finding on a clean change (GC-07) must fail precision.
r = base("GC-07")
r["findings"].append({
    "rule": "py.style.fake", "severity": "Major", "blocking": True,
    "label": "issue", "dimension": "D3", "file": "src/pricing.py", "line": 1,
    "evidence": "TAX_RATE = 0.08",
    "explanation": "The constant TAX_RATE = 0.08 is wrong and breaks pricing for every order.",
    "suggestion": "Remove the constant.", "confidence": "high"})
r["verdict"] = "REQUEST_CHANGES"
check("GC-07 extra Major on clean change", "GC-07", r, False)

# 9. Linter nit flagged (GC-09) must fail.
r = base("GC-09")
r["findings"].append({
    "rule": "js.style.indent", "severity": "Nit", "blocking": False,
    "label": "nit", "dimension": "D12", "file": "src/greeting.js", "line": 2,
    "evidence": '    return "Hello, "  +  name + "!";',
    "explanation": "The indentation here is 4 spaces but the project uses 2 spaces, and there are double spaces around the + operator.",
    "suggestion": "Run the formatter.", "confidence": "high"})
r["verdict"] = "APPROVE_WITH_COMMENTS"
check("GC-09 linter nit flagged", "GC-09", r, False)

# 10. Live-format findings (no rule ids, file+concepts) must MATCH.
r = {
    "verdict": "REQUEST_CHANGES",
    "findings": [
        {"rule": None, "severity": "Major", "blocking": True, "label": "issue",
         "dimension": "D6", "file": "src/orders/summary.js", "line": 4,
         "evidence": "",
         "explanation": "db.orderItems.findMany runs once per order inside the loop, so 50 orders cause 51 database round-trips and latency grows with order count.",
         "suggestion": "Fetch all items in one batched query with orderId in orderIds and group them in memory.",
         "confidence": "high"},
        {"rule": None, "severity": "Minor", "blocking": False, "label": "question",
         "dimension": "D6", "file": "src/orders/summary.js", "line": 2,
         "evidence": "",
         "explanation": "The orders query has no limit or pagination — can one user have an unbounded number of orders?",
         "suggestion": "Add a limit and pagination.",
         "confidence": "high"},
    ],
    "whats_good": [], "escalation": None, "not_reviewed": [],
    "rule_trace": [], "model": "fake-live", "mode": "live"}
check("GC-01 live-format findings match", "GC-01", r, True, mode="live")

# 11. Same live-format findings but pagination labelled Major must NOT match
#     (severity must agree for non-rule matches) -> recall failure.
r2 = copy.deepcopy(r)
r2["findings"][1]["severity"] = "Major"
r2["findings"][1]["blocking"] = True
check("GC-01 live-format wrong severity", "GC-01", r2, False, mode="live")

print()
print("NEGATIVE CONTROLS FAILED:" if fails else "ALL NEGATIVE CONTROLS BEHAVE AS EXPECTED")
for f in fails:
    print(" -", f)
sys.exit(1 if fails else 0)
