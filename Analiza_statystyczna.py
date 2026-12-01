import re
from collections import Counter, defaultdict
import numpy as np
import matplotlib.pyplot as plt

def tr_lower(s):
    return s.replace("İ", "i").replace("I", "ı").lower()

TOKEN_RE = re.compile(r"[a-zçğıöşüâîû]+")

lines = []
with open("korpus/wiki_tr.txt", encoding="utf-8") as f:
    for line in f:
        toks = TOKEN_RE.findall(tr_lower(line))
        if toks:
            lines.append(toks)

tokens = [t for line in lines for t in line]
print("Liczba wyrazów:", len(tokens))
print("Liczba unikalnych form:", len(set(tokens)))

import zeyrek
analyzer = zeyrek.MorphAnalyzer()

lemma_cache = {}
for i, w in enumerate(set(tokens)):
    try:
        res = analyzer.lemmatize(w)
        lemma = res[0][1][0] if res and res[0][1] else w
    except Exception:
        lemma = w
    lemma = w if lemma == "Unk" else tr_lower(lemma)
    lemma_cache[w] = lemma

lemma_lines = [[lemma_cache[t] for t in line] for line in lines]

def zipf_analysis(freq, name):
    sorted_freq = freq.most_common()
    ranks = np.arange(1, len(sorted_freq) + 1)
    freqs = np.array([f for _, f in sorted_freq])
    log_r, log_f = np.log(ranks), np.log(freqs)

    slope, intercept = np.polyfit(log_r, log_f, 1)
    r2 = np.corrcoef(log_r, log_f)[0, 1] ** 2

    hi = min(1000, len(ranks))
    mask = (ranks >= 10) & (ranks <= hi)
    slope_m, intercept_m = np.polyfit(log_r[mask], log_f[mask], 1)
    r2_m = np.corrcoef(log_r[mask], log_f[mask])[0, 1] ** 2

    print(f"[{name}] Zipf całość:  nachylenie={slope:.3f}, R^2={r2:.3f}")
    print(f"[{name}] Zipf 10-{hi}: nachylenie={slope_m:.3f}, R^2={r2_m:.3f}")

    plt.figure(figsize=(8, 6))
    plt.loglog(ranks, freqs, label="korpus")
    plt.loglog(ranks, np.exp(intercept) * ranks ** slope, "--",
               label=f"całość (α={-slope:.2f})")
    plt.loglog(ranks, np.exp(intercept_m) * ranks ** slope_m, ":",
               label=f"rangi 10-{hi} (α={-slope_m:.2f})")
    plt.xlabel("ranga"); plt.ylabel("częstość")
    plt.title(f"Prawo Zipfa ({name})"); plt.legend()
    plt.savefig(f"zipf_{name}.png", dpi=150)
    plt.close()
    return sorted_freq, freqs

def coverage_analysis(sorted_freq, freqs, name, p=0.90):
    cum = np.cumsum(freqs) / freqs.sum()
    n = int(np.searchsorted(cum, p)) + 1
    print(f"[{name}] Do zrozumienia {p:.0%} tekstu trzeba znać {n} wyrazów "
          f"({n / len(freqs):.1%} wszystkich unikalnych)")
    with open(f"slowa_90_{name}.txt", "w", encoding="utf-8") as f:
        for w, c in sorted_freq[:n]:
            f.write(f"{w}\t{c}\n")

    plt.figure(figsize=(8, 5))
    plt.plot(np.arange(1, len(cum) + 1), cum)
    plt.axhline(p, color="r", linestyle="--")
    plt.axvline(n, color="r", linestyle="--")
    plt.xscale("log")
    plt.xlabel("liczba najczęstszych wyrazów"); plt.ylabel("pokrycie tekstu")
    plt.title(f"Pokrycie tekstu ({name})")
    plt.savefig(f"pokrycie_{name}.png", dpi=150)
    plt.close()
    return n

def core_analysis(token_lines, name, window=1, top=100):
    neighbors = defaultdict(set)
    for line in token_lines:
        for i, w in enumerate(line):
            for j in range(max(0, i - window), min(len(line), i + window + 1)):
                if j != i:
                    neighbors[w].add(line[j])
    core = sorted(neighbors.items(), key=lambda x: len(x[1]), reverse=True)[:top]
    with open(f"rdzen_{name}_okno{window}.txt", "w", encoding="utf-8") as f:
        for w, n in core:
            f.write(f"{w}\t{len(n)}\n")
    print(f"[{name}] Rdzeń (okno ±{window}), top 20:",
          [(w, len(n)) for w, n in core[:20]])
    return [w for w, _ in core]

results = {}
for name, tok_lines in [("formy", lines), ("lematy", lemma_lines)]:
    flat = [t for line in tok_lines for t in line]
    print(f"\n===== {name.upper()} =====")
    print("Unikalnych:", len(set(flat)))
    freq = Counter(flat)
    sorted_freq, freqs = zipf_analysis(freq, name)
    n90 = coverage_analysis(sorted_freq, freqs, name)
    core1 = core_analysis(tok_lines, name, window=1)
    core2 = core_analysis(tok_lines, name, window=2)
    results[name] = (n90, set(core1), set(core2))

print("\n===== PORÓWNANIE =====")
print("n90 formy vs lematy:", results["formy"][0], "vs", results["lematy"][0])
common = results["formy"][1] & results["lematy"][1]
print("Wspólnych słów w rdzeniu (formy vs lematy, okno ±1):", len(common))
top100_freq = {w for w, _ in Counter(tokens).most_common(100)}
print("Część wspólna rdzenia i 100 najczęstszych (formy):",
      len(results["formy"][1] & top100_freq))