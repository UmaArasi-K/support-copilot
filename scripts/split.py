"""Stratified dev/test split of the hand-labelled tweets, with a fixed seed.

Usage:
    python split_dev_test.py --input labels_clean.csv --dev-frac 0.3 --seed 42

Writes:
    dev_ids.txt, test_ids.txt   (tweet IDs only: safe to commit, makes the split reproducible)
    dev.csv, test.csv           (include tweet text: keep LOCAL)

Use dev freely to tune prompts and pick few-shot examples. Run test once, at the end.
"""
import argparse

import pandas as pd


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="labels_clean.csv")
    ap.add_argument("--dev-frac", type=float, default=0.3)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    df = pd.read_csv(args.input, dtype={"tweet_id": str}, keep_default_na=False)
    df = df[df["topic"] != ""].drop_duplicates("tweet_id")

    dev_parts = []
    for topic, group in df.groupby("topic"):
        n_dev = max(1, round(len(group) * args.dev_frac))
        if n_dev >= len(group):          # keep at least one row in test
            n_dev = len(group) - 1
        dev_parts.append(group.sample(n=n_dev, random_state=args.seed))
    dev = pd.concat(dev_parts)
    test = df[~df["tweet_id"].isin(dev["tweet_id"])]

    dev.to_csv("dev.csv", index=False)
    test.to_csv("test.csv", index=False)
    dev["tweet_id"].to_csv("dev_ids.txt", index=False, header=False)
    test["tweet_id"].to_csv("test_ids.txt", index=False, header=False)

    summary = pd.DataFrame({
        "dev": dev["topic"].value_counts(),
        "test": test["topic"].value_counts(),
    }).fillna(0).astype(int)
    summary.loc["TOTAL"] = summary.sum()
    print(summary.to_string())
    print(f"\nmulti-issue rows: dev {(dev['multi_issue'] == 'yes').sum()}, "
          f"test {(test['multi_issue'] == 'yes').sum()}")
    assert not set(dev["tweet_id"]) & set(test["tweet_id"]), "dev/test overlap!"
    print("No overlap between dev and test.")


if __name__ == "__main__":
    main()
