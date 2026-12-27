#!/usr/bin/env python3
"""
Universal US / UK Spelling & Grammar Tagger for English Vocab Filter.
Ensures ALL decks (CET-4/6, CEFR-J, 2022 Compulsory, Oxford 5000 UK/US, and any future deck)
receive consistent, high-precision US / UK spelling, style, semantic, and grammar tagging
instead of only tagging decks whose raw source PDF listed explicit slash pairs.
"""

from __future__ import annotations

import re
from wordfreq import zipf_frequency

# Words ending in -ise/-yse that NEVER take -ize in US English
FIXED_ISE_STEMS = {
    "advise", "advertise", "apprise", "arise", "chastise", "circumcise", "comprise",
    "compromise", "cruise", "demise", "despise", "devise", "disguise", "enterprise",
    "excise", "exercise", "franchise", "guise", "improvise", "incise", "merchandise",
    "noise", "paradise", "poise", "praise", "premise", "promise", "raise", "revise",
    "rise", "supervise", "surmise", "surprise", "televise", "wise", "bruise", "treatise",
    "clockwise", "likewise", "otherwise", "tortoise", "turquoise", "expertise", "franchise",
}

# Explicit high-frequency US <-> UK pure spelling pairs (us_word, uk_word)
EXPLICIT_SPELLING_PAIRS: list[tuple[str, str]] = [
    ("aging", "ageing"),
    ("airplane", "aeroplane"),
    ("aluminum", "aluminium"),
    ("analog", "analogue"),
    ("analyze", "analyse"),
    ("analyzed", "analysed"),
    ("analyzing", "analysing"),
    ("anemia", "anaemia"),
    ("anesthesia", "anaesthesia"),
    ("anesthetic", "anaesthetic"),
    ("appall", "appal"),
    ("archeology", "archaeology"),
    ("armor", "armour"),
    ("armored", "armoured"),
    ("artifact", "artefact"),
    ("ax", "axe"),
    ("behavior", "behaviour"),
    ("behavioral", "behavioural"),
    ("caliber", "calibre"),
    ("canceled", "cancelled"),
    ("canceling", "cancelling"),
    ("catalog", "catalogue"),
    ("catalyze", "catalyse"),
    ("center", "centre"),
    ("centered", "centred"),
    ("centimeter", "centimetre"),
    ("chili", "chilli"),
    ("color", "colour"),
    ("colored", "coloured"),
    ("colorful", "colourful"),
    ("coloring", "colouring"),
    ("colorless", "colourless"),
    ("counseling", "counselling"),
    ("counselor", "counsellor"),
    ("cozy", "cosy"),
    ("defense", "defence"),
    ("dialog", "dialogue"),
    ("diarrhea", "diarrhoea"),
    ("donut", "doughnut"),
    ("edema", "oedema"),
    ("encyclopedia", "encyclopaedia"),
    ("endeavor", "endeavour"),
    ("enroll", "enrol"),
    ("enrollment", "enrolment"),
    ("epilog", "epilogue"),
    ("esophagus", "oesophagus"),
    ("esthetic", "aesthetic"),
    ("estrogen", "oestrogen"),
    ("favor", "favour"),
    ("favorable", "favourable"),
    ("favored", "favoured"),
    ("favorite", "favourite"),
    ("fetus", "foetus"),
    ("fiber", "fibre"),
    ("flavor", "flavour"),
    ("flavored", "flavoured"),
    ("flavoring", "flavouring"),
    ("fueled", "fuelled"),
    ("fueling", "fuelling"),
    ("fulfill", "fulfil"),
    ("fulfillment", "fulfilment"),
    ("gage", "gauge"),
    ("glamor", "glamour"),
    ("gray", "grey"),
    ("gynecology", "gynaecology"),
    ("harbor", "harbour"),
    ("hemoglobin", "haemoglobin"),
    ("hemorrhage", "haemorrhage"),
    ("homeopathy", "homoeopathy"),
    ("honor", "honour"),
    ("honorable", "honourable"),
    ("honored", "honoured"),
    ("humor", "humour"),
    ("humorous", "humorous"),  # skip same
    ("installment", "instalment"),
    ("jeweler", "jeweller"),
    ("jewelry", "jewellery"),
    ("judgment", "judgement"),
    ("kilometer", "kilometre"),
    ("labor", "labour"),
    ("laborer", "labourer"),
    ("labeled", "labelled"),
    ("labeling", "labelling"),
    ("leukemia", "leukaemia"),
    ("leveled", "levelled"),
    ("leveling", "levelling"),
    ("liter", "litre"),
    ("luster", "lustre"),
    ("maneuver", "manoeuvre"),
    ("marveled", "marvelled"),
    ("marveling", "marvelling"),
    ("marvelous", "marvellous"),
    ("math", "maths"),
    ("meager", "meagre"),
    ("medieval", "mediaeval"),
    ("meter", "metre"),
    ("millimeter", "millimetre"),
    ("modeled", "modelled"),
    ("modeling", "modelling"),
    ("mold", "mould"),
    ("molt", "moult"),
    ("mom", "mum"),
    ("mommy", "mummy"),
    ("monolog", "monologue"),
    ("mustache", "moustache"),
    ("neighbor", "neighbour"),
    ("neighborhood", "neighbourhood"),
    ("neighboring", "neighbouring"),
    ("odor", "odour"),
    ("offense", "offence"),
    ("omelet", "omelette"),
    ("orthopedic", "orthopaedic"),
    ("pajamas", "pyjamas"),
    ("paleontology", "palaeontology"),
    ("paralyze", "paralyse"),
    ("parlor", "parlour"),
    ("pediatric", "paediatric"),
    ("plow", "plough"),
    ("pretense", "pretence"),
    ("program", "programme"),
    ("prolog", "prologue"),
    ("quarreled", "quarrelled"),
    ("quarreling", "quarrelling"),
    ("rigor", "rigour"),
    ("rumor", "rumour"),
    ("saber", "sabre"),
    ("savior", "saviour"),
    ("savor", "savour"),
    ("scepter", "sceptre"),
    ("signaled", "signalled"),
    ("signaling", "signalling"),
    ("skeptic", "sceptic"),
    ("skeptical", "sceptical"),
    ("skepticism", "scepticism"),
    ("skillful", "skilful"),
    ("smolder", "smoulder"),
    ("somber", "sombre"),
    ("specialty", "speciality"),
    ("specter", "spectre"),
    ("splendor", "splendour"),
    ("sulfur", "sulphur"),
    ("theater", "theatre"),
    ("tire", "tyre"),
    ("traveled", "travelled"),
    ("traveler", "traveller"),
    ("traveling", "travelling"),
    ("tumor", "tumour"),
    ("valor", "valour"),
    ("vapor", "vapour"),
    ("vigor", "vigour"),
    ("willful", "wilful"),
    ("woolen", "woollen"),
    ("worshiped", "worshipped"),
    ("worshiping", "worshipping"),
    ("yogurt", "yoghurt"),
]

# Pre-build lookup map for explicit pure spelling pairs
EXPLICIT_SPELLING_MAP: dict[str, dict] = {}
for _us, _uk in EXPLICIT_SPELLING_PAIRS:
    if _us == _uk:
        continue
    _pair = f"{_us} / {_uk}"
    EXPLICIT_SPELLING_MAP[_us] = {"pair": _pair, "type": "spelling", "region": "US", "note": f"美式常见拼写（英式多作 {_uk}）"}
    EXPLICIT_SPELLING_MAP[_uk] = {"pair": _pair, "type": "spelling", "region": "UK", "note": f"英式常见拼写（美式多作 {_us}）"}

# Regex rules for productive -ize/-ise family (verified via wordfreq on BOTH sides)
IZE_ISE_RULES: list[tuple[re.Pattern, str, str]] = [
    (re.compile(r"^([a-z]{3,})ize$"), "ize", "ise"),
    (re.compile(r"^([a-z]{3,})ise$"), "ize", "ise"),
    (re.compile(r"^([a-z]{3,})ized$"), "ized", "ised"),
    (re.compile(r"^([a-z]{3,})ised$"), "ized", "ised"),
    (re.compile(r"^([a-z]{3,})izing$"), "izing", "ising"),
    (re.compile(r"^([a-z]{3,})ising$"), "izing", "ising"),
    (re.compile(r"^([a-z]{3,})ization$"), "ization", "isation"),
    (re.compile(r"^([a-z]{3,})isation$"), "ization", "isation"),
    (re.compile(r"^([a-z]{3,})izer$"), "izer", "iser"),
    (re.compile(r"^([a-z]{3,})iser$"), "izer", "iser"),
    (re.compile(r"^([a-z]{3,})izable$"), "izable", "isable"),
    (re.compile(r"^([a-z]{3,})isable$"), "izable", "isable"),
]


def detect_us_uk_spelling(word: str) -> dict | None:
    """Detect US/UK pure spelling variant for any English word via explicit map + productive -ize/-ise check."""
    wl = (word or "").strip().lower()
    if not wl or not wl.isalpha():
        return None
    if wl in EXPLICIT_SPELLING_MAP:
        return EXPLICIT_SPELLING_MAP[wl]

    for rx, us_suf, uk_suf in IZE_ISE_RULES:
        m = rx.match(wl)
        if not m:
            continue
        stem = m.group(1)
        # Skip fixed -ise words (advise, promise, surprise, exercise, etc.)
        if (stem + "ise") in FIXED_ISE_STEMS or wl in FIXED_ISE_STEMS:
            return None
        us_w = stem + us_suf
        uk_w = stem + uk_suf
        # Require BOTH forms to exist in real English usage (wordfreq Zipf >= 2.0)
        if zipf_frequency(us_w, "en") >= 2.0 and zipf_frequency(uk_w, "en") >= 2.0:
            pair = f"{us_w} / {uk_w}"
            if wl == us_w:
                return {"pair": pair, "type": "spelling", "region": "US", "note": f"美式拼写（英式亦作 {uk_w}）"}
            return {"pair": pair, "type": "spelling", "region": "UK", "note": f"英式拼写（美式作 {us_w}）"}
    return None


def enrich_us_uk_fields(records: list[dict], base_map: dict[str, dict] | None = None) -> int:
    """
    Populate/upgrade US/UK spelling fields on records in-place.
    Preserves existing grammar/semantic/style tags (e.g. practice/practise, check/cheque, toward/towards)
    while filling in all missing -ize/-ise, -or/-our, -er/-re, -ll- spelling pairs.
    """
    updated = 0
    for rec in records:
        wl = (rec.get("word") or "").strip().lower()
        if not wl:
            continue
        # Keep existing higher-specificity tags (grammar / semantic / style)
        if rec.get("is_us_uk") and rec.get("us_uk_type") in ("grammar", "semantic", "style"):
            continue
        info = (base_map or {}).get(wl)
        if not info and not rec.get("is_us_uk"):
            info = detect_us_uk_spelling(wl)
        if info:
            changed = (
                not rec.get("is_us_uk")
                or rec.get("us_uk_region") != info.get("region", "")
                or rec.get("us_uk_pair") != info.get("pair", "")
            )
            rec["is_us_uk"] = True
            rec["us_uk_type"] = info.get("type", "spelling")
            rec["us_uk_region"] = info.get("region", "")
            rec["us_uk_pair"] = info.get("pair", "")
            rec["us_uk_note"] = info.get("note", "")
            if changed:
                updated += 1
    return updated
