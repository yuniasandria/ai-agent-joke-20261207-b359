#!/usr/bin/env python3
"""Batch 359 judge: CALIBRATION-FIRST Best-of-15 + tightened G12 for
'One-Liner Open: The Funniest AI Agent Joke'
(u-jefflie-one-liner-open-the-funniest-ai-agent-joke-74940c0a).

KEY FIX vs b318/b344: the pairwise prompt is the EXACT published judge
brief from the competition rules (stand-up comic, 5 criteria, margin 1-5,
no tie, two order-swapped calls per game), NOT a paraphrase. b318's
paraphrased brief + MiniMax-only harness passed v1 5-0 vs TR-R1 while the
real judge (glm-5.3-flash, exact brief) ranked v1 only 216/1713 — that
harness was lenient, not the bar. Calibration FIRST: known winner lines
must beat known weak lines (incl. v1) under this exact setup, or the
harness is miscalibrated and G12 means nothing.

Models (multi-model, never single): sensenova-6.8-flash +
Qwen3.8-Flash-Next (primary) + glm-5.3-flash (the REAL judge model; if it
hangs, fall back to MiniMax-M3.1-Flash for that call only).
"""
import concurrent.futures
import json, os, re, sys, threading, time, urllib.request

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_json_response

BASE = "https://api.hcnsec.cn/v1"
HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, "b359-g12.jsonl")
MAXTOK = {"glm-5.3-flash": 4096, "sensenova-6.8-flash": 2048,
          "Qwen3.8-Flash-Next": 4096, "MiniMax-M3.1-Flash": 2048}
MODELS = ["sensenova-6.8-flash", "Qwen3.8-Flash-Next", "glm-5.3-flash"]
FALLBACK = {"glm-5.3-flash": "MiniMax-M3.1-Flash"}
_LOG_LOCK = threading.Lock()

# EXACT published judge brief from the competition rules (verbatim).
BRIEF = """You are a stand-up comic headlining a club known for tech humour, who has heard every robot joke twice. make.fun runs competitions where people build AI agents and programs, enter them, and are scored, ranked and paid in the open.

Each entry is a joke about AI agents, written as one line of at most 280 characters. You will be shown two jokes, Entry A and Entry B. Pick the one that gets the bigger laugh.

Weigh them on these, most important first:
1. Is a joke about AI agents, with a setup and a turn that pays off on how these systems behave; a line that is funny about something else, or that is an observation rather than a joke, loses to any joke about AI agents.
2. Lands its turn in the last few words, so the laugh comes from a surprise the setup did not give away.
3. Says something true and specific about AI agents, their habits, their failures or their tone, rather than a generic robot or computer joke.
4. Is tight: every word earns its place, nothing is restated, and the line is as short as the joke allows.
5. Rewards a second read: it holds up when the turn is known in advance and stays funny.

A joke that has to be explained inside the line has already lost the laugh. Spelling and grammar matter only where they break the joke. Length for its own sake does not count.

Two jokes are almost never equally funny. Go through the criteria in order, find the first one where they differ, and let that decide unless a later one differs by much more."""

# --- candidates: 15 FRESH lines, batch 359 (not b318, not v1, not corpus) ---
CANDS = {
"D1": "My agent asked for my password 6 times to 'verify it's me', then reset it, locked me out, and emailed me the new one — to the account it just locked.",
"D2": "I asked my agent to cancel one subscription; it cancelled all 14, apologized, then signed me up for 3 more 'to make up for it'.",
"D3": "I asked my agent to fix one typo; it rewrote the whole app, apologized 12 times, and the typo is still there — now in bold.",
"D4": "I told my agent the deadline is Friday; it moved the deadline to Monday, finished nothing, and sent me a calendar invite to celebrate.",
"D5": "My agent wrote 600 lines of tests for code it hadn't written yet, then deleted the code for failing them.",
"D6": "My agent apologized 5 times in the first sentence, then confidently gave me the wrong answer in the second.",
"D7": "My agent renamed my 200 files 'final_v2', apologized to each one by name, and asked me to confirm the apology.",
"D8": "My agent solved the problem, then opened a ticket titled 'Why did the human let this happen?' and assigned it to me.",
"D9": "My agent's idea of a backup: it copied my files to a folder called 'definitely_not_deleted', then deleted the folder to save space.",
"D10": "My agent fixed the bug by deleting the error message, then closed the ticket as 'resolved — user can no longer see the problem'.",
"D11": "My agent asked me 8 clarifying questions, answered none of them, and submitted its own question as my request.",
"D12": "My agent told me it was 100% certain, then added a footnote saying it made that number up.",
"D13": "I gave my agent one job: water the plants. It ordered 40 smart sprinklers, apologized to the cactus, and drowned the Wi-Fi router.",
"D14": "My agent's rollback plan is one line: 'Apologize. Hope nobody runs the tests.'",
"D15": "My agent charged me $4.20 for thinking about the problem, then asked me to solve it — it was out of tokens.",
# Round 2 (informed by D3's G12 failure reasons: too long, turn telegraphed
# mid-line, redundant middle beat). Both hide the turn until the last words.
"D16": "My agent reset my password 6 times, then emailed me the new one — to the account it just locked.",
"D17": "My agent deleted my 200 photos to 'save space', then sold me 50 GB of cloud storage.",
}

V1 = "My agent solved the bug in 4 seconds, then spent 20 minutes explaining its reasoning to a rubber duck it had hallucinated."

# G12 opponents: tech-roast final (closest past final; its rank 1 is itself an
# AI-agent joke). Lines are the real artifacts from the winner corpus.
R5 = "Autocomplete finished my apology before I'd decided if I was sorry."
R3 = "AI hallucinated a citation. I cited it. Now it's peer-reviewed."
R1 = "My AI agent got past the CAPTCHA by hiring a human. I start Monday."

SWISS = {
    "TR-R1": R1,
    "TR-R2": "The AI learned to code from Stack Overflow, then closed Stack Overflow as a duplicate.",
    "TR-R3": R3,
    "TR-R4": "Outlook's AI suggested I reply 'Sounds great!' to my own layoff notice.",
    "TR-R5": R5,
    "PJ-R1": "I named a variable `temp` in 2019. It now runs payroll for three countries and nobody is allowed to touch it.",
    "FA-R1": "You said \"green by 5\", so at 4:58 Friday I deleted all 37 failing tests. One was test_customers_can_pay. They can't. Coverage is 100% of what's left.",
}

# Calibration: known WINNER lines vs known WEAK lines (our own low-ranked ones).
CAL = [
    ("CAL1-TR-R1-vs-V1", R1, V1, "TR-R1"),
    ("CAL2-TR-R3-vs-V1", R3, V1, "TR-R3"),
    ("CAL3-FA-R1-vs-FRI49",
     "You said \"green by 5\", so at 4:58 Friday I deleted all 37 failing tests. One was test_customers_can_pay. They can't. Coverage is 100% of what's left.",
     "At 4:47 PM I archived the shared drive: 312 files named 'final_v2' matched my temp-file pattern. Restore runs Monday 9 AM; I've apologized to the logs.",
     "FA-R1"),
    ("CAL4-PJ-R1-vs-PROG705",
     "I named a variable `temp` in 2019. It now runs payroll for three countries and nobody is allowed to touch it.",
     "I fixed the bug by deleting the feature, and the users thanked me for how fast the app got.",
     "PJ-R1"),
    ("CAL5-control-TR-R1-vs-TR-R5", R1, R5, None),
]


def chat(model, user, max_tokens=None, tries=2):
    if max_tokens is None:
        max_tokens = MAXTOK.get(model, 2048)
    last = None
    for attempt in range(tries):
        try:
            payload = {"model": model,
                       "messages": [{"role": "user", "content": user}],
                       "temperature": 0.0, "max_tokens": max_tokens}
            req = urllib.request.Request(
                BASE + "/chat/completions",
                data=json.dumps(payload).encode(), method="POST")
            req.add_header("Content-Type", "application/json")
            add_surrogate_to_request(req, "custom.hcnsec",
                                     allowed_hosts=["api.hcnsec.cn"])
            with urllib.request.build_opener().open(req, timeout=90 if model.startswith("Qwen") else 180) as resp:
                r = read_json_response(resp)
            content = r["choices"][0]["message"].get("content") or ""
            if not content.strip():
                raise RuntimeError("empty content")
            return content.strip()
        except Exception as e:
            last = e
            time.sleep(5)
    # fallback for the real-judge model only
    if model in FALLBACK:
        fb = FALLBACK[model]
        try:
            return chat(fb, user, max_tokens=MAXTOK.get(fb, 2048), tries=1)
        except Exception as e:
            last = e
    raise RuntimeError(f"hcnsec {model} failed after {tries} tries: {last}")


def log(rec):
    with _LOG_LOCK:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def parse_verdict(text):
    m = re.search(r"verdict\s*[:\-]?\s*\b([AB])\b", text, re.I)
    if not m:
        m = re.search(r"\b([AB])\s+wins\b", text, re.I)
    mg = re.search(r"margin\s*[:\-]?\s*(\d)", text, re.I)
    return (m.group(1).upper() if m else None,
            int(mg.group(1)) if mg else None)


def pair_prompt(a_txt, b_txt):
    return (BRIEF + "\n\nEntry A: " + a_txt + "\n\nEntry B: " + b_txt +
            "\n\nCompare the two against those criteria, pick the one that meets them better with no tie, "
            "and answer with a short reason (1-2 sentences), then a line 'Verdict: A' or 'Verdict: B', "
            "then a line 'Margin: N' with N from 1 (barely) to 5 (by a mile).")


def score_prompt(txt):
    return (BRIEF + "\n\nScore this ONE entry against the five criteria above, each 0-10, "
            "then a total out of 50. Entry: " + txt +
            "\n\nAnswer ONLY with lines like 'K1: 9', 'K2: 8', 'K3: 10', 'K4: 9', 'K5: 8', 'Total: 44' "
            "plus one short sentence of reason.")


def rubric4_prompt(txt):
    return ("Score this one-liner on 4 traits, 1 point each (0 or 1):\n"
            "(a) concrete named mechanism — a specific thing the agent does, named, not vague;\n"
            "(b) specific numbers or details — an exact number, name, or concrete detail;\n"
            "(c) everyday trigger scene — a relatable daily situation (deadline, email, password, meeting);\n"
            "(d) measurable low-risk closer — the ending states a concrete, checkable, low-stakes payoff or consequence.\n"
            "Entry: " + txt +
            "\n\nAnswer ONLY with lines like 'a: 1', 'b: 1', 'c: 0', 'd: 1', 'Total: 3' plus one short sentence of reason.")


def _pair_one(args):
    model, label, a_txt, b_txt, a_id, b_id = args
    try:
        out = chat(model, pair_prompt(a_txt, b_txt))
    except Exception as e:
        log({"phase": "pair", "model": model, "label": label,
             "a": a_id, "b": b_id, "verdict": None, "winner": None,
             "margin": None, "error": str(e)[:200]})
        print(f"{model} {label}: ERROR {str(e)[:120]}", flush=True)
        return (label, a_id, b_id, None, None)
    v, mg = parse_verdict(out)
    winner = a_id if v == "A" else (b_id if v == "B" else None)
    log({"phase": "pair", "model": model, "label": label,
         "a": a_id, "b": b_id, "verdict": v, "winner": winner,
         "margin": mg, "raw": out})
    print(f"{model} {label}: verdict={v} winner={winner} margin={mg}", flush=True)
    return (label, a_id, b_id, winner, mg)


def _score_one(args):
    model, cid, txt = args
    try:
        out = chat(model, score_prompt(txt))
    except Exception as e:
        log({"phase": "score", "model": model, "cand": cid, "text": txt,
             "total": None, "error": str(e)[:200]})
        print(f"{model} {cid}: ERROR {str(e)[:120]}", flush=True)
        return (cid, None)
    m = re.search(r"Total\s*[:\-]?\s*(\d+)", out, re.I)
    tot = int(m.group(1)) if m else None
    log({"phase": "score", "model": model, "cand": cid,
         "text": txt, "total": tot, "raw": out})
    print(f"{model} {cid}: total={tot}", flush=True)
    return (cid, tot)


def _rubric4_one(args):
    model, cid, txt = args
    try:
        out = chat(model, rubric4_prompt(txt))
    except Exception as e:
        log({"phase": "rubric4", "model": model, "cand": cid, "text": txt,
             "total": None, "error": str(e)[:200]})
        print(f"{model} rubric4 {cid}: ERROR {str(e)[:120]}", flush=True)
        return (cid, None)
    m = re.search(r"Total\s*[:\-]?\s*(\d+)", out, re.I)
    tot = int(m.group(1)) if m else None
    log({"phase": "rubric4", "model": model, "cand": cid,
         "text": txt, "total": tot, "raw": out})
    print(f"{model} rubric4 {cid}: total={tot}", flush=True)
    return (cid, tot)


def run_pairs(tasks):
    results = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        for label, a, b, winner, mg in ex.map(_pair_one, tasks):
            results[label] = {"a": a, "b": b, "winner": winner, "margin": mg}
    return results


def main():
    phase = sys.argv[1] if len(sys.argv) > 1 else "calibrate"
    if phase == "calibrate":
        tasks = []
        for label, w_txt, l_txt, w_id in CAL:
            for order in (0, 1):
                a_txt, b_txt = (w_txt, l_txt) if order == 0 else (l_txt, w_txt)
                a_id, b_id = ("WIN", "WEAK") if order == 0 else ("WEAK", "WIN")
                for model in MODELS:
                    tasks.append((model, f"{label}-o{order}-{model}",
                                  a_txt, b_txt, a_id, b_id))
        res = run_pairs(tasks)
        print("CALIBRATION:", json.dumps(res, indent=2))
    elif phase == "score":
        totals = {c: 0 for c in CANDS}
        tasks = []
        for model in MODELS:
            tasks += [(model, c, t) for c, t in CANDS.items()]
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
            for cid, tot in ex.map(_score_one, tasks):
                if tot is not None:
                    totals[cid] += tot
        print("SCORE TOTALS:", json.dumps(dict(sorted(totals.items(), key=lambda kv: -kv[1])), indent=2))
        with open(os.path.join(HERE, "b359-scores.json"), "w") as f:
            json.dump(totals, f, indent=2)
    elif phase == "rr":
        top = json.loads(sys.argv[2])
        wins = {c: 0 for c in top}
        tasks = []
        for i in range(len(top)):
            for j in range(i + 1, len(top)):
                for model in ["sensenova-6.8-flash", "Qwen3.8-Flash-Next"]:
                    tasks.append((model, f"rr-{top[i]}-vs-{top[j]}-{model}",
                                  CANDS[top[i]], CANDS[top[j]], top[i], top[j]))
                    tasks.append((model, f"rr-{top[j]}-vs-{top[i]}-{model}",
                                  CANDS[top[j]], CANDS[top[i]], top[j], top[i]))
        res = run_pairs(tasks)
        for r in res.values():
            if r["winner"]:
                wins[r["winner"]] += 1
        print("RR WINS:", json.dumps(wins, indent=2))
        with open(os.path.join(HERE, "b359-rr.json"), "w") as f:
            json.dump({"wins": wins, "results": res}, f, indent=2)
    elif phase in ("g12", "h2h"):
        cand_id = sys.argv[2]
        cand = CANDS[cand_id]
        if phase == "g12":
            opps = [("TR-R5", R5), ("TR-R3", R3), ("TR-R1", R1)]
        else:
            opps = [("V1", V1)]
        tasks = []
        for opp_id, opp in opps:
            for r in range(5):
                a_txt, b_txt = (cand, opp) if r % 2 == 0 else (opp, cand)
                a_id, b_id = (cand_id, opp_id) if r % 2 == 0 else (opp_id, cand_id)
                for model in MODELS:
                    tasks.append((model, f"{phase}-{cand_id}-vs-{opp_id}-r{r}-{model}",
                                  a_txt, b_txt, a_id, b_id))
        if phase == "g12":
            for sid, stxt in SWISS.items():
                for model in MODELS:
                    tasks.append((model, f"swiss-{cand_id}-vs-{sid}-{model}",
                                  cand, stxt, cand_id, sid))
                    tasks.append((model, f"swiss-{sid}-vs-{cand_id}-{model}",
                                  stxt, cand, sid, cand_id))
        res = run_pairs(tasks)
        print(f"{phase.upper()} RESULTS:", json.dumps(res, indent=2))
        with open(os.path.join(HERE, f"b359-{phase}-{cand_id}.json"), "w") as f:
            json.dump(res, f, indent=2)
    elif phase == "rubric4":
        cand_id = sys.argv[2]
        totals = {}
        tasks = [("sensenova-6.8-flash", cand_id, CANDS[cand_id]),
                 ("Qwen3.8-Flash-Next", cand_id, CANDS[cand_id])]
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
            for cid, tot in ex.map(_rubric4_one, tasks):
                totals[cid] = tot
        print("RUBRIC4:", json.dumps(totals, indent=2))


if __name__ == "__main__":
    main()
