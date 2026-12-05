import argparse
import json
import sys
from datetime import date
from pathlib import Path
from typing import get_args

from support_ticket_agent.schemas import Topic, Urgency, Ticket
from support_ticket_agent.triage import classify, TriageError
from support_ticket_agent.provider import ContentFilteredError

from sklearn.metrics import classification_report, confusion_matrix

ROOT = Path(__file__).resolve().parent.parent
TOPICS = list(get_args(Topic))
URGENCIES = list(get_args(Urgency))
ERROR = "__error__"


def parse_args():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["dev", "test"], default="test")
    ap.add_argument("--data", type=Path,
                    default=ROOT / "data" / "golden_with_text.jsonl")
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--min-macro-f1", type=float, default=0.0)
    ap.add_argument("--min-high-recall", type=float, default=0.0)
    ap.add_argument("--limit", type=int, default=None)
    return ap.parse_args()


def load_rows(path: Path, split: str) -> list[dict]:
    lines = path.read_text(encoding="utf-8").splitlines()
    rows = [json.loads(line) for line in lines if line.strip()]
    return [r for r in rows if r["split"] == split]


def predict(text: str, provider, tweet_id: str) -> Ticket | None:
    try:
        return classify(text, provider)
    except (TriageError, ContentFilteredError) as e:
        print(f"[error] {tweet_id}: {type(e).__name__}: {e}")
        return None


def score(gold, pred, labels):
    rep = classification_report(gold, pred, labels=labels,
                                output_dict=True, zero_division=0)
    return {"per_class": {cls: rep[cls] for cls in labels},
            "macro_f1": rep["macro avg"]["f1-score"],
            "weighted_f1": rep["weighted avg"]["f1-score"]}


def print_table(name, result):
    print(f"\n{name}\n| class | P | R | F1 | n |\n|---|---|---|---|---|")
    for cls, m in result["per_class"].items():
        print(f"| {cls} | {m['precision']:.2f} | {m['recall']:.2f} | "
              f"{m['f1-score']:.2f} | {int(m['support'])} |")
    print(f"macro F1 {result['macro_f1']:.2f} · weighted F1 {result['weighted_f1']:.2f}")


def print_misses(field, preds, text_by_id):
    """Print every ticket where gold and prediction differ (terminal only)."""
    severity = {"high": 0, "medium": 1, "low": 2, ERROR: 3}
    misses = [p for p in preds if p[f"gold_{field}"] != p[f"pred_{field}"]]
    if field == "urgency":
        misses.sort(key=lambda p: severity[p["gold_urgency"]])
    print(f"\n{field} misses: {len(misses)}")
    for p in misses:
        print(f"- {p['tweet_id']}: gold {p[f'gold_{field}']} -> pred {p[f'pred_{field}']}")
        print(f"    text:    {text_by_id[p['tweet_id']][:140]}")
        print(f"    summary: {p['summary']}")


def get_values(rows, provider):
    preds = []
    for r in rows:
        t = predict(r["text"], provider, r["tweet_id"])
        preds.append({"tweet_id": r["tweet_id"],
                      "multi_issue": r["multi_issue"],
                      "gold_topic": r["topic"],
                      "pred_topic": t.topic if t else ERROR,
                      "gold_urgency": r["urgency"],
                      "pred_urgency": t.urgency if t else ERROR,
                      "summary": t.summary if t else ""})
    return preds


def main():
    from dotenv import load_dotenv
    from support_ticket_agent.provider import AzureOpenAICompatProvider

    args = parse_args()
    rows = load_rows(args.data, args.split)[:args.limit]

    load_dotenv()
    provider = AzureOpenAICompatProvider()

    preds = get_values(rows, provider)

    gold_t = [p["gold_topic"] for p in preds]
    pred_t = [p["pred_topic"] for p in preds]
    gold_u = [p["gold_urgency"] for p in preds]
    pred_u = [p["pred_urgency"] for p in preds]

    topic = score(gold_t, pred_t, TOPICS)
    urgency = score(gold_u, pred_u, URGENCIES)
    high_recall = urgency["per_class"]["high"]["recall"]
    errors = pred_t.count(ERROR)

    print_table("Topic:", topic)
    print_table("Urgency:", urgency)
    print(f"\nhigh recall {high_recall:.2f} · errors {errors}/{len(preds)}")
    order = ["high", "medium", "low"]
    print("\nUrgency confusion (rows = gold, cols = pred):", order)
    print(confusion_matrix(gold_u, pred_u, labels=order))

    text_by_id = {r["tweet_id"]: r["text"] for r in rows}
    print_misses("urgency", preds, text_by_id)
    print_misses("topic", preds, text_by_id)

    out = args.out or ROOT / "eval_results" / f"triage_{args.split}.json"
    out.parent.mkdir(exist_ok=True)
    meta = {"model": provider.model, "date": str(date.today()),
            "split": args.split, "n": len(preds), "errors": errors,
            "high_recall": high_recall, "topic": topic, "urgency": urgency}

    public = [{k: v for k, v in p.items() if k != "summary"} for p in preds]
    out.write_text(json.dumps(
        {**meta, "preds": public}, indent=2), encoding="utf-8")
    local = out.with_name(out.stem + "_local.json")
    local.write_text(json.dumps(
        {**meta, "preds": preds}, indent=2), encoding="utf-8")
    print(f"\nwrote {out} (commit) and {local} (local only)")

    if topic["macro_f1"] < args.min_macro_f1 or high_recall < args.min_high_recall:
        print("EVAL GATE FAILED")
        sys.exit(1)


if __name__ == "__main__":
    main()
