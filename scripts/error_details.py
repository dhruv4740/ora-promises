"""Join every scored error with its message text and gold label, and count errors by type.

Writes results/error_details.md so the write-up copies exact counts and real examples
instead of recounting them. Run after run_eval.py:
    python scripts/error_details.py [backend ...]
"""
import collections
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKENDS = sys.argv[1:] or ["ollama", "ollama_fewshot", "ollama_decide", "gemini"]

msgs = {}
for line in (ROOT / "data" / "messages.jsonl").read_text(encoding="utf-8").splitlines():
    if line.strip():
        m = json.loads(line)
        msgs[m["id"]] = m
labels = json.loads((ROOT / "data" / "labels.json").read_text(encoding="utf-8"))
gold_p = {p["pid"]: p for p in labels["promises"]}
gold_by_msg = collections.defaultdict(list)
for p in labels["promises"]:
    gold_by_msg[p["msg_id"]].append(p)
not_p = {n["msg_id"]: n for n in labels["not_promises"]}
gold_c = collections.defaultdict(list)
for c in labels["closures"]:
    gold_c[c["msg_id"]].append(c)


def text(mid, n=180):
    t = msgs[mid]["text"].replace("\n", " ").replace("|", "/")
    return t if len(t) <= n else t[: n - 3] + "..."


def promise_str(p):
    due = f", due \"{p.get('due_text')}\"" if p.get("due_text") else ""
    return f"{p.get('owner')} to {p.get('counterparty')}: \"{p.get('action')}\" ({p.get('kind')}{due})"


def cross(c):
    p = gold_p.get(c["pid"])
    return bool(p) and msgs[c["msg_id"]]["source"] != msgs[p["msg_id"]]["source"]


def closure_str(c):
    p = gold_p.get(c["pid"])
    what = f"{c['pid']} ({p['owner']}: \"{p['action']}\")" if p else c["pid"]
    moved = f", new due {c['new_due']}" if c.get("new_due") else ""
    return f"{c['type']} {what}{moved}"


def section(out, title, buckets, render):
    out.append(f"### {title}\n")
    if not buckets:
        out.append("None.\n")
        return
    order = sorted(buckets.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    out.append("| Type | Count |\n| --- | --- |")
    out.extend(f"| {name} | {len(items)} |" for name, items in order)
    out.append("")
    for name, items in order:
        out.append(f"**{name}** ({len(items)}); first 3 by message id:\n")
        for it in sorted(items, key=lambda x: x["msg_id"])[:3]:
            m = msgs[it["msg_id"]]
            out.append(f"- `{it['msg_id']}` ({m['source']}, {m['sender']}): \"{text(it['msg_id'])}\"  \n  {render(it)}")
        out.append("")


def fp_type(e):
    if e["msg_id"] in not_p:
        return "hard negative counted as a promise: " + not_p[e["msg_id"]]["category"]
    if e["msg_id"] in gold_by_msg:
        return "extra promise on a message that has a gold promise (split, duplicate or wrong owner)"
    return "promise found in a message with no promise"


def fp_render(e):
    gold = "; ".join(promise_str(p) for p in gold_by_msg.get(e["msg_id"], []))
    why = not_p[e["msg_id"]]["why"] if e["msg_id"] in not_p else ""
    label = gold or (f"not a promise ({why})" if why else "no promise")
    return f"model: {promise_str(e)}, confidence {e.get('confidence')}; label: {label}"


def date_type(e):
    if e.get("gold_due") is None and e.get("pred_due") is not None:
        return "deadline invented where the label has none"
    if not e.get("pred_due_text"):
        return "time phrase dropped by the model"
    if e.get("pred_due") is None:
        return "time phrase not resolved by the date code"
    return "resolved to a different time"


def date_render(e):
    return f"label: \"{e.get('due_text')}\" = {e.get('gold_due')}; model: \"{e.get('pred_due_text')}\" = {e.get('pred_due')}"


def write_backend(out, b):
    path = ROOT / "results" / f"errors_{b}.json"
    if not path.exists():
        out.append(f"## {b}\n\nNo errors file.\n")
        return
    err = json.loads(path.read_text(encoding="utf-8"))
    out.append(f"## {b}\n")
    fps, fns = err["false_positives"], err["false_negatives"]
    low = sum(1 for e in fps if (e.get("confidence") or 0) < 0.5)
    out.append(f"Extraction: {len(fps)} false positives ({low} with confidence below 0.5), {len(fns)} false negatives, {len(err['wrong_dates'])} wrong dates on matched promises.\n")

    b_fp = collections.defaultdict(list)
    for e in fps:
        b_fp[fp_type(e)].append(e)
    section(out, "Extraction false positives", b_fp, fp_render)

    fp_by_msg = collections.defaultdict(list)
    for e in fps:
        fp_by_msg[e["msg_id"]].append(e)
    b_fn = collections.defaultdict(list)
    for e in fns:
        b_fn[f"missed {e['kind']} promise"].append(e)
    src = collections.Counter(msgs[e["msg_id"]]["source"] for e in fns)
    section(out, "Extraction false negatives", b_fn, lambda e: f"label: {promise_str(e)}; model on this message: " + ("; ".join(promise_str(x) for x in fp_by_msg[e["msg_id"]]) or "nothing"))
    out.append(f"False negatives by source: {dict(sorted(src.items()))}\n")

    b_d = collections.defaultdict(list)
    for e in err["wrong_dates"]:
        b_d[date_type(e)].append(e)
    section(out, "Wrong due dates on matched promises", b_d, date_render)

    for mode in ("oracle", "e2e"):
        cfp, cfn = err[f"closure_{mode}_fp"], err[f"closure_{mode}_fn"]
        fp_msgs = {e["msg_id"] for e in cfp}
        b_cfp = collections.defaultdict(list)
        for e in cfp:
            g = gold_c.get(e["msg_id"], [])
            if not g:
                k = "closed something when the message closes nothing"
            elif mode == "e2e":
                k = "closure on a message that has a gold closure (predicted promise did not match)"
            elif any(c["pid"] == e["pid"] and c["type"] == e["type"] for c in g):
                k = "right promise and type, new due differs"
            elif any(c["pid"] == e["pid"] for c in g):
                k = "right promise, wrong type"
            else:
                k = "closed the wrong promise"
            b_cfp[k].append(e)
        b_cfn = collections.defaultdict(list)
        for e in cfn:
            b_cfn[f"missed {e['type']}"].append(e)
        n_cross = sum(1 for e in cfn if cross(e))
        n_other = sum(1 for e in cfn if e["msg_id"] in fp_msgs)
        title = "oracle (gold promises given)" if mode == "oracle" else "end to end (on predicted promises)"
        out.append(f"Closing {title}: {len(cfp)} false positives, {len(cfn)} false negatives; {n_cross} of the misses are cross source, and on {n_other} of the missed messages the model predicted a different closure.\n")
        render_fp = (lambda e: f"model: {closure_str(e)}; label: " + ("; ".join(closure_str(c) for c in gold_c.get(e["msg_id"], [])) or "no closure"))
        render_fn = (lambda e: f"label: {closure_str(e)}{' (cross source)' if cross(e) else ''}")
        section(out, f"Closing {mode} false positives", b_cfp, render_fp)
        section(out, f"Closing {mode} false negatives", b_cfn, render_fn)


def main():
    multi = sum(1 for v in gold_c.values() if len(v) > 1)
    cats = collections.Counter(n["category"] for n in labels["not_promises"])
    out = [
        "# Error details (generated)\n",
        "Generated by scripts/error_details.py from results/errors_<backend>.json, data/messages.jsonl and data/labels.json. "
        "Counts are exact. Examples are the first three by message id, not hand picked.\n",
        f"Dataset: {len(msgs)} messages, {len(labels['promises'])} gold promises, {len(labels['closures'])} gold closures, "
        f"{multi} messages with more than one gold closure (the closer returns at most one per message), "
        f"hard negatives by category: {dict(sorted(cats.items()))}.\n",
    ]
    for b in BACKENDS:
        write_backend(out, b)
    (ROOT / "results" / "error_details.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("wrote results/error_details.md for", ", ".join(BACKENDS))


if __name__ == "__main__":
    main()
