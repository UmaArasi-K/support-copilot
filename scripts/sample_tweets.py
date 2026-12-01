"""Sample first customer messages from the Customer Support on Twitter dataset
and write a CSV template for hand-labelling.

Usage:
    python sample_tweets.py --input data/raw/twcs.csv --n 100 --seed 42

Output: to_label.csv (keep it LOCAL: it contains tweet text, see README).
"""
import argparse
import re
import warnings

import pandas as pd

# Rough keyword hints used ONLY to pick candidate rows for you to label by hand.
# They are not labels; many matches will be wrong and that is fine.
KEYWORDS = {
    "login_account": r"\b(log ?in|log ?out|sign ?in|password|locked out|can'?t access|account (is )?(locked|hacked|suspended)|verification code|reset)\b",  # noqa: E501
    "payment_billing": r"\b(payment|charged|charge|refund|billing|bill|invoice|overcharged|credit card|debit|subscription|price)\b",  # noqa: E501
    "bug": r"\b(bug|crash(es|ed|ing)?|glitch|not working|doesn'?t work|won'?t (load|open|work)|keeps? (freezing|crashing)|error|broken|stuck)\b",  # noqa: E501
    "order_delivery": r"\b(deliver(y|ed|ies)|parcel|package|shipping|shipped|tracking|courier|my order|order (hasn'?t|still|never|is late)|not (arrived|received)|never (arrived|came))\b",  # noqa: E501
}

warnings.filterwarnings("ignore", message="This pattern is interpreted")

URL_RE = re.compile(r"https?://\S+")
HANDLE_RE = re.compile(r"@\w+")


def clean(text: str) -> str:
    text = URL_RE.sub("<url>", text)
    text = HANDLE_RE.sub("@user", text)
    return re.sub(r"\s+", " ", text).strip()


def mostly_english(text: str) -> bool:
    """Cheap filter: keep texts that are mostly ASCII letters/punctuation."""
    if not text:
        return False
    ascii_chars = sum(c.isascii() for c in text)
    return ascii_chars / len(text) > 0.95


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, help="path to twcs.csv")
    parser.add_argument("--n", type=int, default=100)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", default="to_label.csv")
    parser.add_argument("--per-hint", type=int, default=0,
                        help="if >0: take this many rows per keyword hint "
                             "(login_account, payment_billing, bug, order_delivery) "
                             "plus the same number with no keyword match ('other'); "
                             "overrides --n")
    args = parser.parse_args()

    df = pd.read_csv(args.input, usecols=[
        "tweet_id", "inbound", "text", "in_response_to_tweet_id"])

    # first message of a conversation, written by a customer
    first = df[(df["inbound"] == True)  # noqa: E712
               & (df["in_response_to_tweet_id"].isna())].copy()

    first["text"] = first["text"].astype(str).map(clean)
    first = first[first["text"].str.len().between(40, 400)]
    first = first[first["text"].map(mostly_english)]
    first = first.drop_duplicates(subset="text")

    if args.per_hint > 0:
        first["hint"] = "other"
        for name, pattern in KEYWORDS.items():
            hit = first["text"].str.contains(pattern, case=False, regex=True)
            first.loc[hit & (first["hint"] == "other"), "hint"] = name
        print(first["hint"].value_counts().to_string())
        parts = []
        for name in list(KEYWORDS) + ["other"]:
            pool = first[first["hint"] == name]
            take = min(args.per_hint, len(pool))
            if take < args.per_hint:
                print(f"warning: only {take} rows for hint '{name}'")
            parts.append(pool.sample(n=take, random_state=args.seed))
        sample = pd.concat(parts).sample(frac=1, random_state=args.seed)
        out = sample[["tweet_id", "text", "hint"]].copy()
        for col in ("topic", "urgency", "multi_issue", "notes"):
            out[col] = ""
        out.to_csv(args.out, index=False)
        print(f"Wrote {len(out)} rows to {args.out}. The 'hint' column is only a "
              "sampling aid, not a label. Label by hand before running any model.")
        return

    if len(first) < args.n:
        raise SystemExit(f"Only {len(first)} usable tweets, asked for {args.n}")

    sample = first.sample(n=args.n, random_state=args.seed)
    out = sample[["tweet_id", "text"]].copy()
    for col in ("topic", "urgency", "multi_issue", "notes"):
        out[col] = ""
    out.to_csv(args.out, index=False)
    print(f"Wrote {len(out)} rows to {args.out}. Label them by hand "
          f"(see LABELLING_GUIDE.md) before running any model.")


if __name__ == "__main__":
    main()
