#!/usr/bin/env python3
"""
English Vocab Filter — Automated Repository Self-Check (Zero-dependency Python stdlib).
Validates data integrity, dictionary quality, POS/affix/irregular invariants,
heteronym audio naming, DOM ID contracts, version sync, and JS/CSS syntax balance.

Usage:
  .venv/bin/python3 pipeline/self_check.py
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DECKS = ["compulsory2022", "cet46", "oxford5000_uk", "oxford5000_us", "cefr_j", "irregular_verbs"]
VALID_POS = {"n.", "v.", "adj.", "adv.", "prep.", "pron.", "conj.", "other"}
VALID_IRR_PATTERNS = {"AAA", "ABB", "ABA", "AAB", "ABC", "Modal"}
CJK_RE = re.compile(r"[\u4e00-\u9fff]")

POISON_SUBSTRINGS = (
    "累加器", "加法器", "卸载；下栽",
    "娆洪獥", "& auxiliary", "; e.g.,", "[Commonly written", "See the Note under",
    "卡片编程计算器", "电子耦合振荡器", "网络编码调制", "相位编码；磷脂酰",
    "美国微软公司", "信息论；输入终端", "存储器回收程序",
    "Initialism of ", "Abbreviation of ", "Acronym of ", "Ellipsis of ",
    "NATO/ICAO Phonetic", "Terms relating to ",
)

WORD_SPECIFIC_POISON = {
    "at": "radioactive element",
    "who": "United Nations agency",
    "us": "North American republic",
    "despite": "lack of respect accompanied",
    "deposit": "sediment or gravel",
    "ending": "inflectional ending",
    "away": "`forth' is obsolete",
    "off": "`forth' is obsolete",
    "a": "累加器",
    "cat": "catapult",
    "ad": "assistant director",
    "coin": "cryptocoin",
    "waste": "Excrement or urine",
    "stool": "Feces; excrement",
}

NARROW_IPA_RE = re.compile(r"[\u031a\u031f\u031e\u032f\u02b0\u026b\u0250\u032a\u0318\u0319\u0320\u0330\u0303]|\(ː\)")

LEARNER_REQUIRED_ZH = {
    "tip": "小费",
    "gay": "同性恋",
    "saw": "see 的过去式",
    "deposit": "存款",
    "bank": "银行",
    "charge": "费用",
    "cat": "猫",
    "ad": "广告",
    "waste": "浪费",
    "stool": "凳子",
    "gas": "气体",
}


class Checker:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def err(self, scope: str, msg: str) -> None:
        self.errors.append(f"[ERR] {scope}: {msg}")

    def warn(self, scope: str, msg: str) -> None:
        self.warnings.append(f"[WARN] {scope}: {msg}")

    def check_decks_and_dicts(self) -> None:
        manifest = json.loads((ROOT / "vocab/manifest.json").read_text(encoding="utf-8"))
        manifest_ids = [d["id"] for d in manifest.get("decks", [])]
        if set(manifest_ids) != set(DECKS):
            self.err("manifest", f"Deck IDs mismatch: {manifest_ids} vs {DECKS}")

        core_js = (ROOT / "js/core.js").read_text(encoding="utf-8")
        affix_labels = set(re.findall(r'label:\s*"([^"]+)"', core_js))

        for dn in DECKS:
            recs = json.loads((ROOT / f"vocab/{dn}.json").read_text(encoding="utf-8"))
            dct = json.loads((ROOT / f"vocab/dict_{dn}.json").read_text(encoding="utf-8"))

            seen_words = set()
            dup_cnt = 0
            bad_pos = []
            bad_affix = []
            bad_irr = []
            missing_dict = 0
            empty_en = 0
            empty_zh = 0
            en_cjk = 0
            poison_hits = []

            for r in recs:
                w = (r.get("word") or "").strip()
                if not w:
                    self.err(dn, "Empty word entry found")
                    continue
                wl = w.lower()
                if wl in seen_words:
                    dup_cnt += 1
                seen_words.add(wl)

                # POS check
                for p in (r.get("pos") or []):
                    if p not in VALID_POS:
                        bad_pos.append((w, p))

                # Affix labels check
                for af in (r.get("affixes") or []):
                    if af not in affix_labels:
                        bad_affix.append((w, af))

                # Irregular pattern check
                if r.get("is_irregular"):
                    pat = r.get("irr_pattern")
                    if pat not in VALID_IRR_PATTERNS:
                        bad_irr.append((w, pat))

                # Dictionary checks
                e = dct.get(wl)
                if not e:
                    missing_dict += 1
                    continue
                senses = e.get("senses") or []
                s0 = senses[0] if senses else {}
                en_t = (s0.get("en") or "").strip()
                zh_t = (s0.get("zh") or "").strip()
                if not en_t:
                    empty_en += 1
                elif CJK_RE.search(en_t):
                    en_cjk += 1
                if not zh_t:
                    empty_zh += 1
                combined = en_t + " | " + zh_t
                for bad in POISON_SUBSTRINGS:
                    if bad in combined:
                        poison_hits.append((w, bad))
                if wl in WORD_SPECIFIC_POISON and WORD_SPECIFIC_POISON[wl] in combined:
                    poison_hits.append((w, WORD_SPECIFIC_POISON[wl]))
                if en_t.endswith((",", ";", ":", "(")):
                    poison_hits.append((w, "trailing punct"))
                if dn != "irregular_verbs":
                    us_i = (e.get("us") or "").strip()
                    uk_i = (e.get("uk") or "").strip()
                    if NARROW_IPA_RE.search(us_i + uk_i):
                        poison_hits.append((w, f"narrow IPA: {us_i}/{uk_i}"))
                    if wl in LEARNER_REQUIRED_ZH and LEARNER_REQUIRED_ZH[wl] not in zh_t:
                        poison_hits.append((w, f"missing core zh '{LEARNER_REQUIRED_ZH[wl]}' in '{zh_t}'"))
                    seen_pz = set()
                    for sn_chk in senses:
                        pz_key = ((sn_chk.get("pos") or "").strip().lower(), (sn_chk.get("zh") or "").strip())
                        if pz_key[1] and pz_key in seen_pz:
                            poison_hits.append((w, f"dup (pos,zh): {pz_key}"))
                            break
                        seen_pz.add(pz_key)

            if dup_cnt:
                self.err(dn, f"{dup_cnt} duplicate words")
            if bad_pos:
                self.err(dn, f"{len(bad_pos)} invalid POS tags: {bad_pos[:5]}")
            if bad_affix:
                self.err(dn, f"{len(bad_affix)} unknown affix labels: {bad_affix[:5]}")
            if bad_irr:
                self.err(dn, f"{len(bad_irr)} invalid irr_pattern: {bad_irr[:5]}")
            if missing_dict:
                self.err(dn, f"{missing_dict} words missing from dict_{dn}.json")
            if empty_en:
                self.err(dn, f"{empty_en} words missing English definition (senses[0].en)")
            if empty_zh:
                self.err(dn, f"{empty_zh} words missing Chinese definition (senses[0].zh)")
            if en_cjk:
                self.err(dn, f"{en_cjk} words have CJK characters in English definition")
            if poison_hits:
                self.err(dn, f"{len(poison_hits)} poisoned dict glosses: {poison_hits[:5]}")

            # Report POS distribution for sanity
            pos_dist = Counter(p for r in recs for p in (r.get("pos") or []))
            if dn == "oxford5000_us" and (pos_dist["prep."] < 50 or pos_dist["pron."] < 50 or pos_dist["conj."] < 20):
                self.err(dn, f"Unexpectedly low closed-class POS counts: {dict(pos_dist)}")

            print(
                f"  OK {dn:16s} | N={len(recs):4d} | empty_en={empty_en} empty_zh={empty_zh} "
                f"pos_classes={len(pos_dist)} poison={len(poison_hits)}"
            )

    def check_irregular_verbs(self) -> None:
        irr = json.loads((ROOT / "vocab/irregular_verbs.json").read_text(encoding="utf-8"))
        dct = json.loads((ROOT / "vocab/dict_irregular_verbs.json").read_text(encoding="utf-8"))
        bad_forms = []
        pat_counts = Counter()

        for r in irr:
            w = r["word"]
            wl = w.lower()
            pat_counts[r.get("irr_pattern")] += 1
            forms = (dct.get(wl) or {}).get("forms") or {}
            if wl == "be":
                req = ["base", "past_sg", "past_pl", "pp"]
            elif r.get("irr_pp") in (None, "", "—", "-"):
                req = ["base", "past"]
            else:
                req = ["base", "past", "pp"]
            for t in req:
                f = forms.get(t) or {}
                if not f.get("ex") or not f.get("ex_zh") or not f.get("us") or not f.get("uk"):
                    bad_forms.append((wl, t))

        if bad_forms:
            self.err("irregular_verbs", f"{len(bad_forms)} incomplete form entries: {bad_forms[:5]}")
        print(f"  OK irregular_forms  | verbs={len(irr)} | patterns={dict(pat_counts)}")

        # Cross-deck consistency check
        for dn in ["compulsory2022", "cet46", "oxford5000_uk", "cefr_j"]:
            deck_recs = json.loads((ROOT / f"vocab/{dn}.json").read_text(encoding="utf-8"))
            actual_irr = sum(1 for r in deck_recs if r.get("is_irregular"))
            tagged_in_irr = sum(1 for r in irr if any(d.get("id") == dn for d in (r.get("in_decks") or [])))
            if actual_irr != tagged_in_irr:
                self.warn("cross_deck", f"{dn}: deck is_irregular={actual_irr} vs irregular in_decks={tagged_in_irr}")

    def check_heteronym_manifest(self) -> None:
        man_path = ROOT / "data/heteronym_audio_manifest.json"
        if not man_path.exists():
            self.err("audio_manifest", "Missing data/heteronym_audio_manifest.json")
            return
        rows = json.loads(man_path.read_text(encoding="utf-8"))
        bad_slugs = [r["slug"] for r in rows if "__" not in r["slug"] or " " in r["slug"]]
        dups = [k for k, v in Counter(r["slug"] for r in rows).items() if v > 1]
        if bad_slugs:
            self.err("audio_manifest", f"Slugs missing double-underscore: {bad_slugs[:5]}")
        if dups:
            self.err("audio_manifest", f"Duplicate audio slugs: {dups[:5]}")
        print(f"  OK audio_manifest   | slugs={len(rows)} (all double-underscore)")

    def check_frontend_contracts(self) -> None:
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        html_ids = set(re.findall(r'id="([^"]+)"', html))

        # 1. Practice overlay DOM IDs
        prac_js = (ROOT / "js/practice.js").read_text(encoding="utf-8")
        prac_refs = set(re.findall(r'getElementById\(["\']([^"\']+)["\']\)', prac_js))
        prac_refs |= set(re.findall(r'\$\(["\']([^"\']+)["\']\)', prac_js))
        missing_prac = sorted(prac_refs - html_ids)
        if missing_prac:
            self.err("practice_dom", f"Missing DOM IDs in index.html: {missing_prac}")

        # 2. Practice overlay static HTML must not hardcode CET-4/6 deck name
        m_ov = re.search(r'<section class="practice-overlay"[\s\S]*?</section>', html)
        if m_ov and "CET-4/6" in m_ov.group(0):
            self.err("practice_html", "Hardcoded 'CET-4/6' deck label found inside #practiceOverlay")

        # 3. app.js posCounts must be driven by POS_DEFS (no hardcoded 5-class object)
        app_js = (ROOT / "js/app.js").read_text(encoding="utf-8")
        if 'const posCounts = { ALL: posBase.length, "n.": 0, "v.": 0, "adj.": 0, "adv.": 0, other: 0 };' in app_js:
            self.err("pos_counts", "Hardcoded 5-class posCounts detected in js/app.js")
        if "POS_DEFS.forEach((d) => { posCounts[d.value] = 0; });" not in app_js:
            self.warn("pos_counts", "Verify posCounts initializes all POS_DEFS dynamically")

        # 4. Version sync across index.html, js/app.js, js/practice.js
        m_app_ver = re.search(r'const APP_VERSION = "v([^"]+)";', app_js)
        m_data_ver = re.search(r'const DATA_VERSION = "([^"]+)";', app_js)
        m_html_css = re.search(r'styles/app\.css\?v=([^"]+)"', html)
        m_html_js = re.search(r'js/app\.js\?v=([^"]+)"', html)
        m_html_tag = re.search(r'id="brandVersionTag"[^>]*>v([^<]+)<', html)
        m_prac_imp = re.search(r'core\.js\?v=([^"]+)"', prac_js)

        versions = {
            "APP_VERSION": m_app_ver.group(1) if m_app_ver else "",
            "DATA_VERSION": m_data_ver.group(1) if m_data_ver else "",
            "index.css": m_html_css.group(1) if m_html_css else "",
            "index.js": m_html_js.group(1) if m_html_js else "",
            "brandTag": m_html_tag.group(1) if m_html_tag else "",
            "practice.core": m_prac_imp.group(1) if m_prac_imp else "",
        }
        if len(set(versions.values())) != 1:
            self.err("version_sync", f"Mismatched versions: {versions}")

        # 5. Brace & paren balance across all JS and CSS files
        for fn in ["js/core.js", "js/i18n.js", "js/themes.js", "js/practice.js", "js/app.js", "styles/app.css"]:
            code = (ROOT / fn).read_text(encoding="utf-8")
            if code.count("{") != code.count("}"):
                self.err("syntax", f"{fn} brace mismatch: {code.count('{')}/{code.count('}')}")
            if code.count("(") != code.count(")"):
                self.err("syntax", f"{fn} paren mismatch: {code.count('(')}/{code.count(')')}")

        # 6. Check closed-class sense coverage for POS-linked practice in Oxford 5000 US
        ox = json.loads((ROOT / "vocab/oxford5000_us.json").read_text(encoding="utf-8"))
        ox_d = json.loads((ROOT / "vocab/dict_oxford5000_us.json").read_text(encoding="utf-8"))
        missing_func = []
        for r in ox:
            for p_tag in ("prep.", "pron.", "conj."):
                if p_tag in (r.get("pos") or []):
                    senses = (ox_d.get(r["word"].lower()) or {}).get("senses") or []
                    if not any((s.get("pos") or "").strip().lower() == p_tag for s in senses):
                        missing_func.append((r["word"], p_tag))
        if missing_func:
            self.err("pos_sense_link", f"{len(missing_func)} Oxford US function-word senses missing: {missing_func[:6]}")

        # 7. Ensure applyStaticI18n() is NOT called immediately after await selectDeckById()
        if re.search(r"await selectDeckById\([^)]+\);\s*applyStaticI18n\(\);", app_js):
            self.err("init_state", "applyStaticI18n() called right after selectDeckById() — overwrites KPI sub-labels!")

        print(f"  OK frontend_checks  | version={versions['APP_VERSION']} | prac_ids={len(prac_refs)}")

    def run(self) -> int:
        print("=== English Vocab Filter Self-Check ===")
        self.check_decks_and_dicts()
        self.check_irregular_verbs()
        self.check_heteronym_manifest()
        self.check_frontend_contracts()

        for w in self.warnings:
            print(w)
        if self.errors:
            print("\nFAILED:")
            for e in self.errors:
                print(" ", e)
            return 1
        print(f"\nALL CHECKS PASSED ({len(self.warnings)} warnings, 0 errors).")
        return 0


if __name__ == "__main__":
    sys.exit(Checker().run())
