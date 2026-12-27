#!/usr/bin/env python3
"""
8-Class POS Refiner for English Vocab Filter:
  n. / v. / adj. / adv. / prep. / pron. / conj. / other
Splits the former catch-all `other` bucket into high-utility closed classes
(prep., pron., conj.) while keeping articles/numerals/interjections/determiners
in `other`, and ensures multi-POS prepositions/conjunctions/pronouns (e.g. in, on,
about, after, before, while, it, that) also carry their core function-word tag.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

PREPOSITIONS: set[str] = {
    "about", "above", "according to", "across", "after", "against", "along",
    "alongside", "amid", "amidst", "among", "amongst", "around", "as", "at",
    "because of", "before", "behind", "below", "beneath", "beside", "between",
    "beyond", "by", "concerning", "considering", "despite", "down", "during",
    "except", "for", "from", "in", "including", "inside", "instead of", "into",
    "like", "minus", "near", "next to", "of", "off", "on", "on to", "onto",
    "opposite", "out of", "outside", "over", "owing to", "past", "per", "plus",
    "regarding", "round", "since", "than", "through", "throughout", "till",
    "to", "toward", "towards", "under", "underneath", "unlike", "until", "unto",
    "up", "upon", "versus", "via", "with", "within", "without",
}

PRONOUNS: set[str] = {
    "all", "another", "any", "anybody", "anyone", "anything", "both", "each",
    "each other", "either", "everybody", "everyone", "everything", "few",
    "he", "her", "hers", "herself", "him", "himself", "his", "i", "it", "its",
    "itself", "many", "me", "mine", "my", "myself", "neither", "no one",
    "nobody", "none", "nothing", "one", "oneself", "other", "our", "ours",
    "ourselves", "several", "she", "some", "somebody", "someone", "something",
    "that", "their", "theirs", "them", "themselves", "these", "they", "this",
    "those", "us", "we", "what", "whatever", "which", "whichever", "who",
    "whoever", "whom", "whose", "you", "your", "yours", "yourself", "yourselves",
}

CONJUNCTIONS: set[str] = {
    "after", "albeit", "although", "and", "as", "because", "before", "but",
    "either", "for", "if", "lest", "neither", "nor", "once", "or", "provided",
    "since", "so", "than", "that", "though", "till", "unless", "until",
    "when", "whenever", "where", "whereas", "whereby", "wherever", "whether",
    "while", "whilst", "yet",
}

# Stray content words previously misclassified as `other`
STRAY_CONTENT_FIXES: dict[str, list[str]] = {
    "affordability": ["n."],
    "bbq": ["n."],
    "webcast": ["n."],
    "compensatory": ["adj."],
    "microwavable": ["adj."],
    "reconciliatory": ["adj."],
}

POS_ORDER = ["n.", "v.", "adj.", "adv.", "prep.", "pron.", "conj.", "other"]
POS_RANK = {p: i for i, p in enumerate(POS_ORDER)}


def refine_pos_records(records: list[dict]) -> int:
    changed = 0
    for rec in records:
        wl = (rec.get("word") or "").strip().lower()
        if not wl:
            continue
        old_pos = list(rec.get("pos") or [])

        if wl in STRAY_CONTENT_FIXES:
            new_pos = list(STRAY_CONTENT_FIXES[wl])
        else:
            pos_set = set(old_pos)
            added_func = False
            if wl in PREPOSITIONS:
                pos_set.add("prep.")
                added_func = True
            if wl in PRONOUNS:
                pos_set.add("pron.")
                added_func = True
            if wl in CONJUNCTIONS:
                pos_set.add("conj.")
                added_func = True
            if added_func and "other" in pos_set:
                pos_set.discard("other")
            # Ensure `it` is pron. (not mistakenly n. from IT)
            if wl == "it":
                pos_set = {"pron."}
            new_pos = sorted(pos_set, key=lambda p: POS_RANK.get(p, 99))

        if new_pos != old_pos:
            rec["pos"] = new_pos
            changed += 1
    return changed


def main() -> None:
    for fn in ["compulsory2022.json", "cet46.json", "oxford5000_uk.json", "oxford5000_us.json", "cefr_j.json"]:
        p = ROOT / "vocab" / fn
        recs = json.loads(p.read_text(encoding="utf-8"))
        ch = refine_pos_records(recs)
        p.write_text(json.dumps(recs, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        c = Counter(pos for r in recs for pos in (r.get("pos") or []))
        ordered = {k: c[k] for k in POS_ORDER if c[k]}
        print(f"{fn:24s}: updated {ch:3d} | {ordered}")


if __name__ == "__main__":
    main()
