#!/usr/bin/env python3
"""Metagraph Lens — offline health analyzer for Bittensor subnet snapshots.

Reads an exported metagraph JSON snapshot (no keys, no network, stdlib only)
and reports subnet health: emission concentration, inactive-but-staked
neurons, trust/consensus outliers, and validator weight-copying similarity
when a weights matrix is present.

Snapshot format (all fields optional except uid):
{
  "netuid": 1, "block": 1234567,
  "neurons": [{"uid":0,"hotkey":"5...","stake":1000.0,"incentive":0.02,
               "emission":12.3,"trust":0.9,"consensus":0.8,
               "dividends":0.01,"active":true,"validator_permit":true}],
  "weights": {"0": {"1": 0.5, "2": 0.5}}   // validator uid -> {miner uid: w}
}
Field names follow the public Bittensor metagraph terminology
(uid/hotkey/stake/incentive/emission/trust/consensus/dividends).
"""
import argparse, json, math, sys
from collections import Counter


def load_snapshot(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, list):
        data = {"neurons": data}
    neurons = data.get("neurons") or []
    if not neurons:
        raise ValueError("snapshot has no neurons")
    seen = Counter(n.get("uid") for n in neurons)
    dupes = [u for u, c in seen.items() if c > 1]
    if dupes:
        raise ValueError(f"duplicate uids in snapshot: {dupes}")
    return data


def gini(values):
    xs = sorted(v for v in values if v >= 0)
    if not xs:
        return 0.0
    n, total = len(xs), sum(xs)
    return (2 * sum((i + 1) * x for i, x in enumerate(xs))) / (n * total) - (n + 1) / n


def cosine(a, b):
    keys = set(a) | set(b)
    dot = sum(a.get(k, 0.0) * b.get(k, 0.0) for k in keys)
    na = math.sqrt(sum(v * v for v in a.values()))
    nb = math.sqrt(sum(v * v for v in b.values()))
    return dot / (na * nb) if na and nb else 0.0


def analyze(data, copy_threshold=0.98):
    neurons = data["neurons"]
    total_emission = sum(float(n.get("emission", 0) or 0) for n in neurons)
    total_stake = sum(float(n.get("stake", 0) or 0) for n in neurons)
    active = [n for n in neurons if n.get("active", True)]
    validators = [n for n in neurons if n.get("validator_permit")]
    ranked = sorted(neurons, key=lambda n: float(n.get("emission", 0) or 0), reverse=True)
    top10_share = (sum(float(n.get("emission", 0) or 0) for n in ranked[:10]) / total_emission
                   if total_emission else 0.0)
    anomalies = []
    for n in neurons:
        stake = float(n.get("stake", 0) or 0)
        if not n.get("active", True) and total_stake and stake / total_stake > 0.01:
            anomalies.append(f"uid {n['uid']}: inactive but holds {stake/total_stake:.1%} of stake")
        trust, cons = n.get("trust"), n.get("consensus")
        if trust is not None and cons is not None and abs(float(trust) - float(cons)) > 0.5:
            anomalies.append(f"uid {n['uid']}: trust {trust} vs consensus {cons} diverge >0.5")
        if n.get("validator_permit") and float(n.get("dividends", 0) or 0) == 0 and stake > 0:
            anomalies.append(f"uid {n['uid']}: validator with stake but zero dividends")
    weights = {str(k): {str(m): float(w) for m, w in v.items()}
               for k, v in (data.get("weights") or {}).items()}
    copy_pairs = []
    vuids = sorted(weights)
    for i, a in enumerate(vuids):
        for b in vuids[i + 1:]:
            sim = cosine(weights[a], weights[b])
            if sim >= copy_threshold:
                copy_pairs.append((a, b, round(sim, 4)))
    return {
        "netuid": data.get("netuid"), "block": data.get("block"),
        "neurons": len(neurons), "active": len(active), "validators": len(validators),
        "total_stake": round(total_stake, 4), "total_emission": round(total_emission, 4),
        "emission_gini": round(gini([float(n.get("emission", 0) or 0) for n in neurons]), 4),
        "top10_emission_share": round(top10_share, 4),
        "top_miners": [{"uid": n["uid"], "emission": n.get("emission"),
                        "incentive": n.get("incentive"), "active": n.get("active", True)}
                       for n in ranked[:10]],
        "anomalies": anomalies,
        "weight_copy_pairs": [{"a": a, "b": b, "cosine": s} for a, b, s in copy_pairs],
    }


def render(r):
    lines = [f"Metagraph Lens — netuid={r['netuid']} block={r['block']}",
             f"neurons={r['neurons']} active={r['active']} validators={r['validators']}",
             f"total_stake={r['total_stake']} total_emission={r['total_emission']}",
             f"emission_gini={r['emission_gini']} top10_share={r['top10_emission_share']:.1%}",
             "top miners by emission:"]
    lines += [f"  uid {m['uid']}: emission={m['emission']} incentive={m['incentive']} active={m['active']}"
              for m in r["top_miners"]]
    lines.append(f"anomalies ({len(r['anomalies'])}):")
    lines += [f"  ! {a}" for a in r["anomalies"]] or ["  none"]
    lines.append(f"weight-copy pairs cosine>=0.98 ({len(r['weight_copy_pairs'])}):")
    lines += [f"  ! validators {p['a']} ~ {p['b']} cosine={p['cosine']}"
              for p in r["weight_copy_pairs"]] or ["  none"]
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("snapshot", help="metagraph snapshot JSON")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    ap.add_argument("--copy-threshold", type=float, default=0.98)
    a = ap.parse_args(argv)
    report = analyze(load_snapshot(a.snapshot), a.copy_threshold)
    print(json.dumps(report, indent=2) if a.json else render(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
