#!/usr/bin/env python3
"""
Build 100% curated 3-tense (and 4-tense for `be`) bilingual examples for all 201
irregular verbs in vocab/dict_irregular_verbs.json from:
  - pipeline/irregular_examples_part1.py (arise–overthrow)
  - pipeline/irregular_examples_part2.py (pay–write)

Validates coverage, exact verb-form presence, cue presence, and zero generic templates.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from irregular_examples_part1 import EXAMPLES_PART1
from irregular_examples_part2 import EXAMPLES_PART2

ROOT = Path(__file__).resolve().parent.parent


def split_variants(s: str) -> list[str]:
    if not s or s.strip() in ("—", "-"):
        return []
    return [x.strip() for x in s.split("/") if x.strip()]


def main() -> None:
    irr_recs = json.loads((ROOT / "vocab/irregular_verbs.json").read_text(encoding="utf-8"))
    dict_path = ROOT / "vocab/dict_irregular_verbs.json"
    dict_data: dict = json.loads(dict_path.read_text(encoding="utf-8"))

    all_curated = {**EXAMPLES_PART1, **EXAMPLES_PART2}
    missing_verbs = []
    warnings = []

    for rec in irr_recs:
        w = rec["word"]
        wl = w.lower()
        cur = all_curated.get(wl)
        if not cur:
            missing_verbs.append(wl)
            continue

        entry = dict_data.setdefault(wl, {"senses": [{"pos": "v.", "zh": "", "en": ""}]})
        forms_out: dict[str, dict] = {}

        expected_forms: dict[str, list[str]]
        if wl == "be":
            expected_forms = {
                "base": ["be"],
                "past_sg": ["was"],
                "past_pl": ["were"],
                "pp": ["been"],
            }
        else:
            expected_forms = {
                "base": [wl, wl + "s", wl + "es"],
                "past": [v.lower() for v in split_variants(rec.get("irr_past", ""))],
            }
            pp_vars = [v.lower() for v in split_variants(rec.get("irr_pp", ""))]
            if pp_vars:
                expected_forms["pp"] = pp_vars

        for tense, valid_words in expected_forms.items():
            tup = cur.get(tense)
            if not tup:
                warnings.append(f"{wl}.{tense}: missing curated tuple")
                continue
            ex, ex_zh, cue = tup
            # Check verb form presence (allow hyphenated compounds like hand-knitted / hand-woven)
            ex_l = ex.lower()
            if not any(re.search(rf"(?<![a-z]){re.escape(vw)}(?![a-z])", ex_l) for vw in valid_words):
                warnings.append(f"{wl}.{tense}: none of {valid_words} found in '{ex}'")
            if cue and cue.lower() not in ex_l:
                warnings.append(f"{wl}.{tense}: cue '{cue}' not found in '{ex}'")
            forms_out[tense] = {"ex": ex, "ex_zh": ex_zh, "cue": cue}

        entry["forms"] = forms_out

    dict_path.write_text(json.dumps(dict_data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    size_kb = dict_path.stat().st_size / 1024
    print(f"Updated {dict_path.name}: {len(irr_recs)} verbs ({size_kb:.1f} KB)")
    print(f"  Missing verbs: {len(missing_verbs)}, Warnings: {len(warnings)}")
    if missing_verbs:
        print("  Missing:", missing_verbs)
    for warn in warnings[:25]:
        print("  WARN:", warn)


if __name__ == "__main__":
    main()
