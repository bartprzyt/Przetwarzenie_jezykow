"""
Generator zdań prostych typu SVO dla języka angielskiego.

Obsługuje:
  * podmiot / dopełnienie: zaimek osobowy albo fraza rzeczownikowa
    ([określnik] [przymiotnik] rzeczownik)
  * czasowniki: przechodnie, nieprzechodnie, zwrotne
  * 16 form czasowo-aspektowych: 4 "czasy" (present, past, future, conditional)
    x 4 aspekty (simple, continuous, perfect, perfect continuous)
  * strony: czynna i bierna (tylko czasowniki przechodnie)
  * tryby: oznajmujący, przeczący, pytający (tak/nie, z przeczeniem,
    pytania o podmiot i o dopełnienie), rozkazujący (twierdzący i przeczący),
    przypuszczający (conditional: would ...)

Użycie:
    python Generator.py --n 20            # 20 losowych zdań
    python Generator.py --n 20 --seed 1   # powtarzalnie
    python Generator.py --demo            # wszystkie formy dla przykładowych zdań
    python Generator.py --stats           # statystyki leksykonu
    python Generator.py --n 20 --contract # skróty: don't, isn't ...
"""
import argparse
import random
from dataclasses import dataclass

NOUN_SPEC = [
    "man/men:m", "boy:m", "king:m", "father:m", "brother:m", "son:m",
    "husband:m", "prince:m",
    "woman/women:f", "girl:f", "queen:f", "mother:f", "sister:f",
    "daughter:f", "wife:f", "princess:f",
    "child/children:h", "teacher:h", "student:h", "doctor:h", "farmer:h",
    "driver:h", "writer:h", "artist:h", "friend:h", "neighbor:h",
    "worker:h", "player:h", "singer:h", "baker:h", "pilot:h", "nurse:h",
    "judge:h", "person/people:h", "thief/thieves:h",
    "policeman/policemen:h",
    "dog:a", "cat:a", "horse:a", "bird:a", "cow:a", "mouse/mice:a",
    "wolf/wolves:a", "lion:a", "rabbit:a", "monkey:a", "sheep/sheep:a",
    "fish/fish:a",
    "book:t", "house:t", "car:t", "table:t", "chair:t", "door:t",
    "window:t", "tree:t", "flower:t", "river:t", "mountain:t", "city:t",
    "street:t", "school:t", "apple:t", "letter:t", "picture:t", "song:t",
    "story:t", "game:t", "ball:t", "key:t", "phone:t", "computer:t",
    "bottle:t", "bag:t", "box:t", "hat:t", "shoe:t", "knife/knives:t",
    "cup:t", "lamp:t", "bridge:t", "garden:t", "road:t", "boat:t",
    "train:t", "clock:t", "bed:t", "ticket:t", "message:t", "idea:t",
    "problem:t", "question:t", "answer:t", "cake:t", "wall:t", "field:t",
    "tooth/teeth:t", "foot/feet:t", "plate:t", "bike:t",
]

ADJECTIVES = """
big small old new young good bad happy sad tall short long fast slow hot cold
warm cool red blue green black white yellow brown beautiful ugly clean dirty
rich poor strong weak heavy light dark bright loud quiet hard soft easy
difficult cheap expensive empty full wet dry sweet sour fresh free busy lazy
clever stupid kind angry brave careful famous friendly funny serious honest
important interesting boring useful dangerous safe healthy hungry tired nice
wide narrow thick thin deep sharp smooth rough round square silent polite
proud lonely modern ancient wild tiny huge great little strange unusual gentle
""".split()

TRANSITIVE = """
see read write eat drink buy sell open close take give find lose make build
break bring carry catch cut draw drive feed hear help hit hold keep kick know
like love meet need paint pull push send show teach throw pay watch want
clean cook follow visit call choose
""".split()

INTRANSITIVE = """
sleep run walk swim fly sing dance laugh cry smile fall arrive come go jump
sit stand wait work live die rise grow shout talk
""".split()

REFLEXIVE = """
hurt enjoy introduce prepare defend blame dress shave behave express burn
amuse protect control forgive calm support educate entertain convince remind
save injure surprise wash
""".split()

IRREGULAR = {
    "see": ("saw", "seen"), "read": ("read", "read"),
    "write": ("wrote", "written"), "eat": ("ate", "eaten"),
    "drink": ("drank", "drunk"), "buy": ("bought", "bought"),
    "sell": ("sold", "sold"), "take": ("took", "taken"),
    "give": ("gave", "given"), "find": ("found", "found"),
    "lose": ("lost", "lost"), "make": ("made", "made"),
    "build": ("built", "built"), "break": ("broke", "broken"),
    "bring": ("brought", "brought"), "catch": ("caught", "caught"),
    "cut": ("cut", "cut"), "draw": ("drew", "drawn"),
    "drive": ("drove", "driven"), "feed": ("fed", "fed"),
    "hear": ("heard", "heard"), "hit": ("hit", "hit"),
    "hold": ("held", "held"), "keep": ("kept", "kept"),
    "know": ("knew", "known"), "meet": ("met", "met"),
    "send": ("sent", "sent"), "show": ("showed", "shown"),
    "teach": ("taught", "taught"), "throw": ("threw", "thrown"),
    "choose": ("chose", "chosen"), "pay": ("paid", "paid"),
    "sleep": ("slept", "slept"), "run": ("ran", "run"),
    "swim": ("swam", "swum"), "fly": ("flew", "flown"),
    "sing": ("sang", "sung"), "fall": ("fell", "fallen"),
    "come": ("came", "come"), "go": ("went", "gone"),
    "sit": ("sat", "sat"), "stand": ("stood", "stood"),
    "rise": ("rose", "risen"), "grow": ("grew", "grown"),
    "hurt": ("hurt", "hurt"), "forgive": ("forgave", "forgiven"),
}

STATIVE = {"know", "like", "love", "need", "want", "hear"}

DOUBLE = {"run", "sit", "swim", "cut", "hit", "control"}

POSSESSIVES = ["my", "your", "his", "her", "its", "our", "their"]
DEMO_SG, DEMO_PL = ["this", "that"], ["these", "those"]
OTHER_SG = ["every", "each", "another"]
OTHER_PL = ["some", "many", "several", "both", "all"]

VOWELS = "aeiou"


def plural_regular(sg):
    if sg.endswith(("s", "x", "z", "ch", "sh")):
        return sg + "es"
    if sg.endswith("y") and sg[-2] not in VOWELS:
        return sg[:-1] + "ies"
    return sg + "s"


def third_person(b):
    if b.endswith(("s", "x", "z", "ch", "sh", "o")):
        return b + "es"
    if b.endswith("y") and b[-2] not in VOWELS:
        return b[:-1] + "ies"
    return b + "s"


def past_regular(b):
    if b in DOUBLE:
        return b + b[-1] + "ed"
    if b.endswith("e"):
        return b + "d"
    if b.endswith("y") and b[-2] not in VOWELS:
        return b[:-1] + "ied"
    return b + "ed"


def ing_form(b):
    if b.endswith("ie"):
        return b[:-2] + "ying"
    if b in DOUBLE:
        return b + b[-1] + "ing"
    if b.endswith("e") and not b.endswith(("ee", "ye", "oe")):
        return b[:-1] + "ing"
    return b + "ing"


@dataclass
class Noun:
    sg: str
    pl: str
    cat: str


@dataclass
class Verb:
    base: str
    kind: str
    third: str
    past: str
    pp: str
    ing: str
    stative: bool


def make_noun(spec):
    forms, cat = spec.split(":")
    if "/" in forms:
        sg, pl = forms.split("/")
    else:
        sg, pl = forms, plural_regular(forms)
    return Noun(sg, pl, cat)


def make_verb(base, kind):
    past, pp = IRREGULAR.get(base, (past_regular(base),) * 2)
    return Verb(base, kind, third_person(base), past, pp, ing_form(base),
                base in STATIVE)


NOUNS = [make_noun(s) for s in NOUN_SPEC]
VERBS = ([make_verb(v, "trans") for v in TRANSITIVE]
         + [make_verb(v, "intrans") for v in INTRANSITIVE]
         + [make_verb(v, "refl") for v in REFLEXIVE])


@dataclass
class Phrase:
    subj: str
    obj: str
    agr: str
    cat: str
    refl: str
    key: str = ""


PRONOUNS = {
    "I":    Phrase("I", "me", "1sg", "h", "myself", "I"),
    "you":  Phrase("you", "you", "2", "h", "yourself", "you"),
    "he":   Phrase("he", "him", "3sg", "m", "himself", "he"),
    "she":  Phrase("she", "her", "3sg", "f", "herself", "she"),
    "it":   Phrase("it", "it", "3sg", "t", "itself", "it"),
    "we":   Phrase("we", "us", "pl", "h", "ourselves", "we"),
    "they": Phrase("they", "them", "pl", "h", "themselves", "they"),
}


def starts_with_vowel_sound(word):
    w = word.lower()
    if w.startswith(("hour", "honest", "honor", "heir")):
        return True
    if w.startswith(("uni", "use", "usu", "eu", "one", "once", "uti")):
        return False
    return w[0] in VOWELS


def make_np(rng, noun, is_plural=False, adj=None, det=None):
    """Buduje frazę rzeczownikową: [określnik] [przymiotnik] rzeczownik."""
    if det is None:
        if is_plural:
            det = rng.choices(["bare", "def", "poss", "dem", "other"],
                              [2, 3, 2, 2, 2])[0]
        else:
            det = rng.choices(["indef", "def", "poss", "dem", "other"],
                              [3, 3, 2, 2, 1])[0]
    head = noun.pl if is_plural else noun.sg
    core = ([adj] if adj else []) + [head]

    if det == "bare":
        pre = []
    elif det == "indef":
        pre = ["an" if starts_with_vowel_sound(core[0]) else "a"]
    elif det == "def":
        pre = ["the"]
    elif det == "poss":
        pre = [rng.choice(POSSESSIVES)]
    elif det == "dem":
        pre = [rng.choice(DEMO_PL if is_plural else DEMO_SG)]
    else:
        pre = [rng.choice(OTHER_PL if is_plural else OTHER_SG)]

    text = " ".join(pre + core)

    if is_plural:
        refl = "themselves"
    elif noun.cat == "m":
        refl = "himself"
    elif noun.cat == "f":
        refl = "herself"
    elif noun.cat == "h":
        refl = rng.choice(["himself", "herself"])
    else:
        refl = "itself"
    return Phrase(text, text, "pl" if is_plural else "3sg", noun.cat, refl, text)


def random_np(rng, p_adj=0.4):
    noun = rng.choice(NOUNS)
    adj = rng.choice(ADJECTIVES) if rng.random() < p_adj else None
    return make_np(rng, noun, rng.random() < 0.4, adj)


def random_phrase(rng, p_pronoun):
    if rng.random() < p_pronoun:
        return PRONOUNS[rng.choice(list(PRONOUNS))]
    return random_np(rng)


TIMES = ["present", "past", "future", "conditional"]
ASPECTS = ["simple", "continuous", "perfect", "perfect_continuous"]
MOODS = ["declarative", "negative", "question", "negative_question",
         "wh_subject", "wh_object", "imperative", "negative_imperative"]


@dataclass
class Item:
    lemma: str
    role: str
    form: str


def build_chain(verb, time, aspect, passive):
    """Ciąg: [modal] [have] [be (ciągły)] [be (bierny)] czasownik główny.
    Forma każdego elementu zależy od poprzedniego:
    modal -> base, have -> pp, be(ciągły) -> ing, be(bierny) -> pp."""
    roles = []
    if aspect in ("perfect", "perfect_continuous"):
        roles.append("have")
    if aspect in ("continuous", "perfect_continuous"):
        roles.append("prog")
    if passive:
        roles.append("pass")
    roles.append("main")

    chain, prev = [], None
    if time in ("future", "conditional"):
        chain.append(Item("will" if time == "future" else "would",
                          "modal", "modal"))
        prev = "modal"
    after = {"modal": "base", "have": "pp", "prog": "ing", "pass": "pp"}
    for r in roles:
        form = "fin" if prev is None else after[prev]
        lemma = {"have": "have", "prog": "be", "pass": "be",
                 "main": verb.base}[r]
        chain.append(Item(lemma, r, form))
        prev = r
    return chain


def finite(lemma, time, agr):
    """Forma osobowa czasownika pomocniczego w present / past."""
    past = time == "past"
    if lemma == "be":
        if past:
            return "was" if agr in ("1sg", "3sg") else "were"
        return {"1sg": "am", "3sg": "is"}.get(agr, "are")
    if lemma == "have":
        return "had" if past else ("has" if agr == "3sg" else "have")
    if lemma == "do":
        return "did" if past else ("does" if agr == "3sg" else "do")
    raise ValueError(lemma)


def render_item(item, verb, time, agr):
    if item.form == "modal":
        return item.lemma
    if item.role in ("have", "prog", "pass"):        # have / be pomocnicze
        if item.form == "fin":
            return finite(item.lemma, time, agr)
        return {"base": item.lemma,
                "pp": {"have": "had", "be": "been"}[item.lemma],
                "ing": {"have": "having", "be": "being"}[item.lemma]}[item.form]
    # czasownik główny
    return {"fin": (verb.past if time == "past"
                    else (verb.third if agr == "3sg" else verb.base)),
            "base": verb.base, "pp": verb.pp, "ing": verb.ing}[item.form]


CONTR = {"do": "don't", "does": "doesn't", "did": "didn't", "is": "isn't",
         "are": "aren't", "was": "wasn't", "were": "weren't",
         "has": "hasn't", "have": "haven't", "had": "hadn't",
         "will": "won't", "would": "wouldn't"}


def negate(op, contract, question=False):
    """Zwraca (operator, słowo_not lub None)."""
    if contract and op in CONTR:
        return CONTR[op], None
    if contract and op == "am" and question:
        return "aren't", None
    return op, "not"


def non_affirmative(text):
    """'some' -> 'any' w przeczeniach i pytaniach."""
    return " ".join("any" if w == "some" else w for w in text.split())


def wh_word(p, obj=False):
    if p.cat in ("m", "f", "h"):
        return "whom" if obj else "who"
    return "what"


def capitalize(s):
    return s[0].upper() + s[1:]


def realize(S, V, O=None, time="present", aspect="simple", voice="active",
            mood="declarative", contract=False):
    """Buduje jedno zdanie. S, O: Phrase, V: Verb."""
    passive = voice == "passive"
    if passive and V.kind != "trans":
        raise ValueError("strona bierna tylko dla czasowników przechodnich")
    if mood == "wh_object" and V.kind != "trans":
        raise ValueError("pytanie o dopełnienie tylko dla przechodnich")
    if mood == "wh_subject" and V.kind == "refl":
        raise ValueError("brak pytania o podmiot dla zwrotnych")
    if V.kind == "trans" and O is None:
        raise ValueError("czasownik przechodni wymaga dopełnienia")

    if V.kind == "refl":
        O = Phrase(S.refl, S.refl, S.agr, S.cat, S.refl, S.refl)
    na = non_affirmative if mood not in ("declarative", "imperative") else (lambda x: x)

    if mood in ("imperative", "negative_imperative"):
        return _imperative(S, V, O, passive, mood.startswith("negative"),
                           na, contract)

    if passive:
        GS, agent = O, S
    else:
        GS, agent = S, None
    agr = "3sg" if mood == "wh_subject" else GS.agr

    chain = build_chain(V, time, aspect, passive)
    words = [render_item(it, V, time, agr) for it in chain]

    # operator (pierwszy element) do inwersji / przeczenia; do-support
    if chain[0].role == "main" and chain[0].form == "fin":
        op = finite("do", time, agr)
        rest = [V.base]
    else:
        op, rest = words[0], words[1:]

    tail = []
    if passive:
        tail = ["by", na(S.obj)]
    elif V.kind in ("trans", "refl"):
        tail = [na(O.obj)]
    subj = na(GS.subj)

    if mood == "declarative":
        parts = [subj] + words + tail
    elif mood == "negative":
        op2, nt = negate(op, contract)
        parts = [subj, op2] + ([nt] if nt else []) + rest + tail
    elif mood == "question":
        parts = [op, subj] + rest + tail
    elif mood == "negative_question":
        op2, nt = negate(op, contract, question=True)
        parts = ([op2, subj] if nt is None else [op, subj, nt]) + rest + tail
    elif mood == "wh_subject":
        parts = [wh_word(GS)] + words + tail
    elif mood == "wh_object":
        head = ["by", wh_word(S, obj=True)] if passive else [wh_word(O, obj=True)]
        parts = head + [op, subj] + rest
    else:
        raise ValueError(mood)

    end = "?" if mood in ("question", "negative_question",
                          "wh_subject", "wh_object") else "."
    return capitalize(" ".join(parts)) + end


def _imperative(S, V, O, passive, negative, na, contract):
    """Tryb rozkazujący. Do 'you' bezpośrednio, dla innych osób: Let ..."""
    if passive:
        parts = ["let", na(O.obj)] + (["not"] if negative else []) \
                + ["be", V.pp, "by", na(S.obj)]
        return capitalize(" ".join(parts)) + "!"

    tail = [na(O.obj)] if V.kind in ("trans", "refl") else []
    if S.key == "you":
        if negative:
            parts = ["don't" if contract else "do not", V.base] + tail
        else:
            parts = [V.base] + tail
    elif S.key == "we":
        parts = ["let's"] + (["not"] if negative else []) + [V.base] + tail
    else:
        parts = ["let", S.obj] + (["not"] if negative else []) + [V.base] + tail
    return capitalize(" ".join(parts)) + "!"


def aspects_for(V):
    if V.stative:
        return ["simple", "perfect"]
    return ASPECTS


def random_sentence(rng, mood=None, contract=False):
    while True:
        V = rng.choice(VERBS)
        S = random_phrase(rng, 0.4)
        O = random_phrase(rng, 0.3) if V.kind == "trans" else None
        if O and S.key == O.key and S.key in PRONOUNS:
            continue                       # *"I see me"
        voice = "passive" if (V.kind == "trans" and rng.random() < 0.25) else "active"
        time = rng.choice(TIMES)
        aspect = rng.choice(aspects_for(V))
        m = mood or rng.choices(
            MOODS, [5, 3, 3, 1, 2, 2, 1, 1])[0]
        if m.endswith("imperative"):
            time, aspect = "present", "simple"
        try:
            return realize(S, V, O, time, aspect, voice, m, contract)
        except ValueError:
            continue


def all_forms(S, V, O=None, contract=False):
    """Wszystkie formy dla jednego zestawu S-V-O: (opis, zdanie)."""
    rows = []
    voices = ["active"] + (["passive"] if V.kind == "trans" else [])
    moods = ["declarative", "negative", "question", "negative_question"]
    if V.kind != "refl":
        moods.append("wh_subject")
    if V.kind == "trans":
        moods.append("wh_object")
    for voice in voices:
        for t in TIMES:
            for a in aspects_for(V):
                for m in moods:
                    rows.append((f"{voice:7} {t:11} {a:19} {m:20}",
                                 realize(S, V, O, t, a, voice, m, contract)))
        for m in ("imperative", "negative_imperative"):
            rows.append((f"{voice:7} {'-':11} {'-':19} {m:20}",
                         realize(S, V, O, "present", "simple", voice, m, contract)))
    return rows


def print_stats():
    print(f"Rzeczowniki:   {len(NOUNS)}")
    print(f"Przymiotniki:  {len(ADJECTIVES)}")
    print(f"Czasowniki:    {len(VERBS)} "
          f"(przechodnie: {len(TRANSITIVE)}, nieprzechodnie: {len(INTRANSITIVE)}, "
          f"zwrotne: {len(REFLEXIVE)})")
    print(f"Zaimki osobowe: {len(PRONOUNS)}")


def demo(contract):
    rng = random.Random(7)
    boy = make_np(rng, next(n for n in NOUNS if n.sg == "boy"), False, "tall", "def")
    book = make_np(rng, next(n for n in NOUNS if n.sg == "book"), False, "old", "indef")
    examples = [
        ("PRZECHODNI", boy, next(v for v in VERBS if v.base == "read"), book),
        ("PRZECHODNI (zaimki)", PRONOUNS["she"], next(v for v in VERBS if v.base == "see"), PRONOUNS["they"]),
        ("NIEPRZECHODNI", PRONOUNS["we"], next(v for v in VERBS if v.base == "sleep"), None),
        ("ZWROTNY", PRONOUNS["he"], next(v for v in VERBS if v.base == "hurt"), None),
    ]
    for title, S, V, O in examples:
        print("\n" + "=" * 78)
        o_txt = O.obj if O else ("(zaimek zwrotny)" if V.kind == "refl" else "-")
        print(f"{title}: S = {S.subj} | V = {V.base} | O = {o_txt}")
        print("=" * 78)
        rows = all_forms(S, V, O, contract)
        for label, sent in rows:
            print(f"{label} {sent}")
        print(f"-> liczba form: {len(rows)}")


def main():
    ap = argparse.ArgumentParser(description="Generator zdań SVO (angielski)")
    ap.add_argument("--n", type=int, default=0, help="liczba losowych zdań")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--mood", choices=MOODS, default=None)
    ap.add_argument("--contract", action="store_true", help="skróty don't, isn't")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--stats", action="store_true")
    args = ap.parse_args()

    if args.stats:
        print_stats()
    if args.demo:
        demo(args.contract)
    if args.n:
        rng = random.Random(args.seed)
        for _ in range(args.n):
            print(random_sentence(rng, args.mood, args.contract))
    if not (args.stats or args.demo or args.n):
        ap.print_help()


if __name__ == "__main__":
    main()