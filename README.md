# Generator zdań SVO (angielski)
## Uruchamianie

pip install datasets numpy matplotlib zeyrek - do analizy statystycznej

```bash
# Pobieranie słów tureckich
python Pobieranie_slow.py

# pobranie korpusu + pełna analiza
python Analiza_statystyczna.py

# losowe zdania
python svo_generator.py --n 20

# powtarzalne wyniki (stały seed)
python svo_generator.py --n 20 --seed 1

# tylko wybrany tryb
python svo_generator.py --n 10 --mood question

# skróty (don't, isn't, won't...)
python svo_generator.py --n 20 --contract

# wszystkie formy (czasy, tryby, strony) dla przykładowych zdań
python svo_generator.py --demo

# statystyki leksykonu (liczba rzeczowników, czasowników, przymiotników)
python svo_generator.py --stats
```

## Opcje

| Opcja | Opis |
|---|---|
| `--n N` | liczba losowych zdań do wygenerowania |
| `--seed S` | ziarno losowania (powtarzalność wyników) |
| `--mood M` | wymusza tryb: `declarative`, `negative`, `question`, `negative_question`, `wh_subject`, `wh_object`, `imperative`, `negative_imperative` |
| `--contract` | używa skrótów (don't, isn't...) |
| `--demo` | wypisuje wszystkie formy dla 4 przykładowych zdań |
| `--stats` | wypisuje liczebność leksykonu |
