import os

os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
os.makedirs("korpus", exist_ok=True)

from datasets import load_dataset

ds = load_dataset("wikimedia/wikipedia", "20231101.tr", split="train", streaming=True)

words = 0
with open("korpus/wiki_tr.txt", "w", encoding="utf-8") as f:
    for article in ds:
        f.write(article["text"] + "\n")
        words += len(article["text"].split())
        if words >= 300_000:
            break

print(words)