#!/usr/bin/env python3
"""Aggregate b359 judge results: calibration tallies, G12 per-model tallies,
swiss win rate, per-call game scores (real-judge rule) and judge_low.
Usage: aggregate.py <phase-json> [cand_id]
For calibration the phase json is printed by the judge itself; this script
reads the jsonl log for full detail."""
import json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, "b359-g12.jsonl")

def load_log():
    recs = []
    if os.path.exists(LOG):
        for line in open(LOG, encoding="utf-8"):
            line = line.strip()
            if line:
                recs.append(json.loads(line))
    return recs

def call_score(winner, margin, me):
    """Real-judge rule: winner gets 0.5 + margin/10 per call, loser the rest."""
    if winner is None or margin is None:
        return None
    w = 0.5 + margin / 10.0
    return w if me == winner else 1.0 - w

def summarize_pairs(recs, label_prefix, me):
    """recs: pair records whose label starts with label_prefix.
    Returns per-model tallies + overall + per-call scores for `me`."""
    sub = [r for r in recs if r.get("phase") == "pair"
           and r.get("label", "").startswith(label_prefix)]
    per_model, overall, scores = {}, {"win": 0, "loss": 0, "err": 0}, []
    for r in sub:
        model = r["model"]
        per_model.setdefault(model, {"win": 0, "loss": 0, "err": 0})
        if r.get("winner") is None:
            per_model[model]["err"] += 1
            overall["err"] += 1
            continue
        won = (r["winner"] == me)
        per_model[model]["win" if won else "loss"] += 1
        overall["win" if won else "loss"] += 1
        s = call_score(r["winner"], r.get("margin"), me)
        if s is not None:
            scores.append(s)
    return per_model, overall, scores

def judge_low(scores):
    if len(scores) < 5:
        return None
    mean = sum(scores) / len(scores)
    var = sum((x - mean) ** 2 for x in scores) / len(scores)
    return mean - math.sqrt(var), mean, math.sqrt(var), len(scores)

if __name__ == "__main__":
    mode = sys.argv[1]
    recs = load_log()
    if mode == "calibrate":
        for label, expect in [("CAL1-TR-R1-vs-V1", "WIN"),
                              ("CAL2-TR-R3-vs-V1", "WIN"),
                              ("CAL3-FA-R1-vs-FRI49", "WIN"),
                              ("CAL4-PJ-R1-vs-PROG705", "WIN"),
                              ("CAL5-control-TR-R1-vs-TR-R5", None)]:
            pm, ov, sc = summarize_pairs(recs, label, "WIN")
            print(f"{label}: WIN {ov['win']}-{ov['loss']} (err {ov['err']}) per-model={pm}")
        # position-bias check across all calibration calls
        pos = {"A": 0, "B": 0}
        for r in recs:
            if r.get("phase") == "pair" and r.get("label", "").startswith("CAL") and r.get("verdict"):
                pos[r["verdict"]] += 1
        print("CAL position verdicts A/B:", pos)
    elif mode in ("g12", "h2h"):
        cand = sys.argv[2]
        opps = ["TR-R5", "TR-R3", "TR-R1"] if mode == "g12" else ["V1"]
        all_scores = []
        for opp in opps:
            pm, ov, sc = summarize_pairs(recs, f"{mode}-{cand}-vs-{opp}", cand)
            all_scores += sc
            print(f"{cand} vs {opp}: {ov['win']}-{ov['loss']} (err {ov['err']}) per-model={pm}")
        if mode == "g12":
            pm, ov, sc = summarize_pairs(recs, f"swiss-{cand}-vs-", cand)
            # swiss labels are swiss-<cand>-vs-<opp> and swiss-<opp>-vs-<cand>
            pm2, ov2, sc2 = summarize_pairs(recs, "swiss-", cand)
            # the second call double-counts the first set; recompute properly:
            sw = [r for r in recs if r.get("phase") == "pair"
                  and r.get("label", "").startswith("swiss-")
                  and (cand in (r.get("a"), r.get("b")))]
            w = sum(1 for r in sw if r.get("winner") == cand)
            l = sum(1 for r in sw if r.get("winner") and r["winner"] != cand)
            e = sum(1 for r in sw if not r.get("winner"))
            sc_sw = [call_score(r["winner"], r.get("margin"), cand) for r in sw
                     if r.get("winner") is not None and r.get("margin") is not None]
            print(f"SWISS {cand}: {w}-{l} (err {e}) winrate={w/max(1,w+l):.3f}")
            all_scores += sc_sw
        jl = judge_low(all_scores)
        print("JUDGE_LOW (mean-std over per-call scores):", jl)
