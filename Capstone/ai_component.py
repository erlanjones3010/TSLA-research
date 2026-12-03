"""Generative-AI component: reads Tesla's Q3 2026 10-Q and extracts the facts behind the Project 1
triggers. Work the code cannot do: read unstructured filing text and decide which sentence answers
each question. Guard: every answer must quote the filing word for word, every number must appear in
its quote, and values must fall inside set ranges. Anything that fails is rejected, not used.

Route: Purdue GenAI Studio API (OpenAI-compatible). The key is read from .env (never committed).
Without a key the app uses the last saved, guarded result in output/ai_extraction.json.
"""
import hashlib
import html
import json
import re
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
FILING = HERE / "data" / "tsla-20260930.htm"
EXCERPT = HERE / "data" / "tsla-q3-2026-excerpt.txt"
SAVED = HERE / "output" / "ai_extraction.json"
URL = "https://genai.rcac.purdue.edu/api/chat/completions"
SOURCE = ("Tesla, Inc. Form 10-Q for the quarter ended September 30, 2026, filed 2026-10-22, "
          "SEC accession 0001628280-26-066775")
KEYWORDS = ("GWh", "capital expenditures to be", "Cybercab", "Robotaxi", "FSD", "autonomous")
AUTONOMY_STATUS = ["no autonomy service disclosed", "launch or pilot disclosed, no revenue figure",
                   "paid autonomy revenue figure disclosed"]
BOUNDS = {"energy_storage_gwh_ytd": (0, 300), "capex_2026_usd_billion": (0, 200)}

PROMPT = """You are reading an excerpt from Tesla's Form 10-Q for the quarter ended September 30, 2026.
Answer ONLY from the excerpt. Return ONLY a JSON object with exactly these keys:
{{
 "energy_storage_gwh_ytd": number or null,   // energy storage deployed in 2026 through Q3, in GWh
 "energy_quote": string,                     // the exact sentence from the excerpt that states it
 "capex_2026_usd_billion": number or null,   // Tesla's expected 2026 capital expenditures, in USD billions
 "capex_is_minimum": true or false,          // true if the filing says "in excess of" / "at least"
 "capex_quote": string,                      // the exact sentence that states it
 "autonomy_status": one of {statuses},
 "autonomy_quote": string                    // the exact sentence that supports the status
}}
Copy quotes word for word. If the excerpt does not answer a question, use null and an empty quote.

EXCERPT:
{excerpt}"""


# ---------------------------------------------------------------- source text
def filing_text():
    t = FILING.read_text(encoding="utf-8", errors="ignore")
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", t, flags=re.S | re.I)
    t = re.sub(r"</(p|div|tr|li|h\d)>", "\n", t, flags=re.I)
    t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    t = re.sub(r"[ \t\xa0]+", " ", t)
    return re.sub(r"\n\s*\n+", "\n", t)


def build_excerpt():
    """Paragraphs of the filing that mention the trigger topics, in filing order (saved for traceability)."""
    paras = [p.strip() for p in filing_text().split("\n") if len(p.strip()) > 60]
    keep = [p for p in paras if any(k in p for k in KEYWORDS)]
    text = "\n\n".join(keep)
    EXCERPT.write_text(f"Source: {SOURCE}\nParagraphs containing: {', '.join(KEYWORDS)}\n\n{text}\n")
    return text


def norm(s):
    return re.sub(r"\s+", " ", s or "").replace("’", "'").replace("“", '"').replace("”", '"').strip()


# ---------------------------------------------------------------- the AI call
def api_key():
    env = HERE / ".env"
    if not env.exists():
        return None, None
    vals = dict(l.split("=", 1) for l in env.read_text().splitlines() if "=" in l and not l.startswith("#"))
    return vals.get("GENAI_API_KEY", "").strip() or None, vals.get("GENAI_MODEL", "llama3.3:70b").strip()


def call_model(prompt, key, model):
    body = json.dumps({"model": model, "messages": [{"role": "user", "content": prompt}],
                       "stream": False, "temperature": 0}).encode()
    req = urllib.request.Request(URL, data=body, headers={"Authorization": f"Bearer {key}",
                                                          "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.load(r)["choices"][0]["message"]["content"]


def parse_json(raw):
    m = re.search(r"\{.*\}", raw or "", flags=re.S)
    if not m:
        raise ValueError("no JSON object in the model output")
    return json.loads(re.sub(r"//[^\n]*", "", m.group(0)))


# ---------------------------------------------------------------- the guard
def num_in(value, quote):
    if value is None:
        return False
    v = float(value)
    forms = {f"{v:g}", f"{v:.1f}", f"{v:,.1f}", f"{v:,.0f}" if v == int(v) else f"{v:g}"}
    q = norm(quote)
    return any(re.search(r"(?<![\d.])" + re.escape(f) + r"(?![\d])", q) for f in forms)


def guard(ans, excerpt):
    """Return (accepted dict, list of checks). A field is used only if all its checks pass."""
    src = norm(excerpt)
    checks, accepted = [], {}

    def chk(field, name, ok, detail=""):
        checks.append({"field": field, "check": name, "pass": bool(ok), "detail": detail})
        return bool(ok)

    # energy
    q = ans.get("energy_quote", "")
    v = ans.get("energy_storage_gwh_ytd")
    lo, hi = BOUNDS["energy_storage_gwh_ytd"]
    a = chk("energy", "quote appears word for word in the 10-Q", q and norm(q) in src)
    b = chk("energy", "number appears in the quote", num_in(v, q), f"value {v}")
    c = chk("energy", f"value within {lo}-{hi} GWh", v is not None and lo <= float(v) <= hi)
    if a and b and c:
        accepted["energy_storage_gwh_ytd"] = float(v)
    # capex
    q = ans.get("capex_quote", "")
    v = ans.get("capex_2026_usd_billion")
    lo, hi = BOUNDS["capex_2026_usd_billion"]
    a = chk("capex", "quote appears word for word in the 10-Q", q and norm(q) in src)
    b = chk("capex", "number appears in the quote", num_in(v, q), f"value {v}")
    c = chk("capex", f"value within ${lo}-{hi}B", v is not None and lo <= float(v) <= hi)
    d = chk("capex", "'in excess of' flag matches the quote",
            bool(ans.get("capex_is_minimum")) == bool(re.search(r"in excess of|at least|more than", q or "", re.I)))
    if a and b and c and d:
        accepted["capex_2026_usd_billion"] = float(v)
        accepted["capex_is_minimum"] = bool(ans.get("capex_is_minimum"))
    # autonomy
    q = ans.get("autonomy_quote", "")
    st = ans.get("autonomy_status")
    a = chk("autonomy", "status is one of the allowed answers", st in AUTONOMY_STATUS, f"status {st!r}")
    b = chk("autonomy", "quote appears word for word in the 10-Q", q and norm(q) in src)
    c = chk("autonomy", "'paid revenue' status needs a $ figure in the quote",
            st != AUTONOMY_STATUS[2] or bool(re.search(r"\$\s?\d", q or "")))
    if a and b and c:
        accepted["autonomy_status"] = st
    return accepted, checks


# ---------------------------------------------------------------- run + save, or load the saved result
def run_extraction():
    key, model = api_key()
    if not key:
        raise RuntimeError("No GENAI_API_KEY in .env; using the saved result instead.")
    excerpt = build_excerpt()
    prompt = PROMPT.format(statuses=json.dumps(AUTONOMY_STATUS), excerpt=excerpt)
    raw = call_model(prompt, key, model)
    try:
        ans = parse_json(raw)
        accepted, checks = guard(ans, excerpt)
        error = None
    except Exception as e:  # unparseable output is rejected as a whole
        ans, accepted, checks, error = None, {}, [{"field": "all", "check": "output is valid JSON",
                                                  "pass": False, "detail": str(e)}], str(e)
    record = {"run_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
              "route": "Purdue GenAI Studio API", "model": model, "source": SOURCE,
              "excerpt_file": str(EXCERPT.relative_to(HERE)),
              "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest()[:16],
              "raw_output": raw, "parsed": ans, "accepted": accepted, "checks": checks, "error": error}
    SAVED.parent.mkdir(exist_ok=True)
    SAVED.write_text(json.dumps(record, indent=2))
    return record


def load_saved():
    return json.loads(SAVED.read_text()) if SAVED.exists() else None


if __name__ == "__main__":
    rec = run_extraction()
    print("model:", rec["model"], "| run:", rec["run_at_utc"])
    print("RAW OUTPUT:\n", rec["raw_output"])
    print("\nGUARD:")
    for c in rec["checks"]:
        print(" ", "PASS" if c["pass"] else "FAIL", c["field"], "-", c["check"], c["detail"])
    print("\nACCEPTED:", rec["accepted"])
