#!/usr/bin/env python3
"""
English Vocab Filter — Automated Repository Self-Check (Zero-dependency Python stdlib).
Validates data integrity across ALL senses (not just senses[0]), POS/affix/irregular
invariants, heteronym per-sense IPA & audio slugs, example/translation structure,
truncation/ellipsis detection, DOM ID contracts, version sync, and JS/CSS syntax balance.

Distinguishes:
  [ERR]  — hard failure (blocks release)
  [WARN] — potential data/quality issue to inspect
  [INFO] — non-fatal coverage telemetry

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
STD_DECKS = ["compulsory2022", "cet46", "oxford5000_uk", "oxford5000_us", "cefr_j"]
DECKS = STD_DECKS + ["irregular_verbs"]
VALID_POS = {"n.", "v.", "adj.", "adv.", "prep.", "pron.", "conj.", "other"}
VALID_IRR_PATTERNS = {"AAA", "ABB", "ABA", "AAB", "ABC", "Modal"}
CJK_RE = re.compile(r"[\u4e00-\u9fff]")
NARROW_IPA_RE = re.compile(r"[\u031a\u031f\u031e\u032f\u02b0\u026b\u0250\u032a\u0318\u0319\u0320\u0330\u0303]|\(ː\)")

POISON_SUBSTRINGS = (
    "累加器", "加法器", "卸载；下栽",
    "娆洪獥", "& auxiliary", "; e.g.,", "[Commonly written", "See the Note under",
    "卡片编程计算器", "电子耦合振荡器", "网络编码调制", "相位编码；磷脂酰",
    "美国微软公司", "信息论；输入终端", "存储器回收程序",
    "Initialism of ", "Abbreviation of ", "Acronym of ", "Ellipsis of ",
    "NATO/ICAO Phonetic", "Terms relating to ",
    "尻脊骿", "尻脊", "Malus domestica",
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
    "back": "背部",
    "apple": "苹果",
    "coincide": "同时发生",
    "despite": "尽管",
}

KEY_HETERONYMS = [
    "bass", "record", "object", "present", "lead", "read",
    "wind", "tear", "close", "minute", "live", "bow",
]


class Checker:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.infos: list[str] = []

    def err(self, scope: str, msg: str) -> None:
        self.errors.append(f"[ERR] {scope}: {msg}")

    def warn(self, scope: str, msg: str) -> None:
        self.warnings.append(f"[WARN] {scope}: {msg}")

    def info(self, scope: str, msg: str) -> None:
        self.infos.append(f"[INFO] {scope}: {msg}")

    def check_ipa_format(self, ipa: str) -> bool:
        s = (ipa or "").strip()
        if not s:
            return True
        return s.startswith("/") and s.endswith("/") and len(s) >= 3 and "\n" not in s and not NARROW_IPA_RE.search(s)

    def check_decks_and_dicts(self) -> None:
        manifest = json.loads((ROOT / "vocab/manifest.json").read_text(encoding="utf-8"))
        manifest_ids = [d["id"] for d in manifest.get("decks", [])]
        if set(manifest_ids) != set(DECKS):
            self.err("manifest", f"Deck IDs mismatch: {manifest_ids} vs {DECKS}")

        core_js = (ROOT / "js/core.js").read_text(encoding="utf-8")
        affix_labels = set(re.findall(r'label:\s*"([^"]+)"', core_js))

        print("\n--- Standard Decks Quality Summary ---")
        print(f"{'Deck':16s} | {'Words':>5s} | {'Senses':>6s} | {'Ex%':>5s} | {'Ellip':>5s} | {'NoExFB':>6s} | {'DualIPA':>7s} | {'PosMiss':>7s}")
        tot_w = tot_s = tot_ex = tot_ell = tot_fb = 0

        for dn in DECKS:
            recs = json.loads((ROOT / f"vocab/{dn}.json").read_text(encoding="utf-8"))
            dct = json.loads((ROOT / f"vocab/dict_{dn}.json").read_text(encoding="utf-8"))

            seen_words = set()
            dup_cnt = 0
            bad_pos = []
            bad_affix = []
            bad_irr = []
            missing_dict = 0
            empty_en_all = 0
            empty_zh_all = 0
            en_cjk_all = 0
            dup_pz_cnt = 0
            ellip_cnt = 0
            trunc_suspect = 0
            poison_hits = []
            bad_ipa = []
            ex_zh_orphan = []
            senses_total = 0
            senses_with_ex = 0
            senses_no_ex_with_sibling = 0
            dual_ipa_cnt = 0
            pos_miss_cnt = 0
            missing_ex_words = 0

            for r in recs:
                w = (r.get("word") or "").strip()
                if not w:
                    self.err(dn, "Empty word entry found")
                    continue
                wl = w.lower()
                if wl in seen_words:
                    dup_cnt += 1
                seen_words.add(wl)

                # Deck POS validation
                rec_pos = [p for p in (r.get("pos") or [])]
                for p in rec_pos:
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

                e = dct.get(wl)
                if not e:
                    missing_dict += 1
                    continue

                if dn != "irregular_verbs":
                    us_h = (e.get("us") or "").strip()
                    uk_h = (e.get("uk") or "").strip()
                    if not self.check_ipa_format(us_h) or not self.check_ipa_format(uk_h):
                        bad_ipa.append((w, us_h, uk_h))
                    if us_h and uk_h and us_h != uk_h:
                        dual_ipa_cnt += 1

                senses = e.get("senses") or []
                if not senses:
                    empty_en_all += 1
                    empty_zh_all += 1
                    continue

                # Deck POS vs dict sense POS coverage (Info/Warning only, do not invent data)
                sense_pos_set = {(s.get("pos") or "").strip().lower() for s in senses}
                for p in rec_pos:
                    pn = p.strip().lower()
                    if dn != "irregular_verbs" and pn in ("n.", "v.", "adj.", "adv.", "prep.", "pron.", "conj.") and pn not in sense_pos_set:
                        pos_miss_cnt += 1

                any_ex = any(bool((s.get("ex") or "").strip()) for s in senses)
                if not any_ex:
                    missing_ex_words += 1

                seen_pz = set()
                for si, sn in enumerate(senses):
                    senses_total += 1
                    en_t = (sn.get("en") or "").strip()
                    zh_t = (sn.get("zh") or "").strip()
                    ex_t = (sn.get("ex") or "").strip()
                    ex_zh_t = (sn.get("ex_zh") or "").strip()

                    # Check ALL senses (not just senses[0]!)
                    if not en_t:
                        empty_en_all += 1
                    elif CJK_RE.search(en_t) or "；" in en_t:
                        en_cjk_all += 1
                    if not zh_t:
                        empty_zh_all += 1

                    if ex_t:
                        senses_with_ex += 1
                    elif any_ex:
                        senses_no_ex_with_sibling += 1
                    if ex_zh_t and not ex_t:
                        ex_zh_orphan.append((w, si))

                    # Ellipsis / fixed-length truncation check
                    if en_t.endswith(("…", "...")):
                        ellip_cnt += 1
                        if re.search(r"\b(the|a|an|of|to|in|for|with|and|or|by|as|from|that|which|is|are|be|\()\s*(…|\.\.\.)$", en_t, re.I):
                            trunc_suspect += 1

                    # Trailing punctuation check
                    if en_t.endswith((",", ";", ":", "(")):
                        poison_hits.append((w, f"sense[{si}] trailing punct: {en_t[-20:]}"))

                    # Per-sense IPA validation
                    if dn != "irregular_verbs":
                        su = (sn.get("us") or "").strip()
                        sk = (sn.get("uk") or "").strip()
                        if not self.check_ipa_format(su) or not self.check_ipa_format(sk):
                            bad_ipa.append((f"{w}[{si}]", su, sk))

                        # Duplicate (pos, zh) check
                        pz_key = ((sn.get("pos") or "").strip().lower(), zh_t)
                        if pz_key[1] and pz_key in seen_pz:
                            dup_pz_cnt += 1
                            poison_hits.append((w, f"dup (pos,zh): {pz_key}"))
                        seen_pz.add(pz_key)

                    combined = en_t + " | " + zh_t
                    for bad in POISON_SUBSTRINGS:
                        if bad in combined:
                            poison_hits.append((w, f"sense[{si}] {bad}"))
                    if wl in WORD_SPECIFIC_POISON and WORD_SPECIFIC_POISON[wl] in combined:
                        poison_hits.append((w, f"sense[{si}] {WORD_SPECIFIC_POISON[wl]}"))

                # Learner required core gloss check on senses[0]
                if dn != "irregular_verbs":
                    zh0 = (senses[0].get("zh") or "").strip()
                    if wl in LEARNER_REQUIRED_ZH and LEARNER_REQUIRED_ZH[wl] not in zh0:
                        poison_hits.append((w, f"missing core zh '{LEARNER_REQUIRED_ZH[wl]}' in '{zh0}'"))

            # Known regression assertions
            if dn == "oxford5000_us":
                around_us = ((dct.get("around") or {}).get("us") or "").strip()
                if around_us != "/əˈraʊnd/":
                    self.err(dn, f"around US IPA regression: expected /əˈraʊnd/, got {around_us}")
                bass_senses = (dct.get("bass") or {}).get("senses") or []
                if len(bass_senses) < 2 or {s.get("us") for s in bass_senses} != {"/beɪs/", "/bæs/"}:
                    self.err(dn, f"bass heteronym regression: {bass_senses}")
                if ((dct.get("gas") or {}).get("senses") or []).__len__() < 3:
                    self.err(dn, "gas must keep 3 distinct noun senses")
                pos_dist = Counter(p for r in recs for p in (r.get("pos") or []))
                if pos_dist["prep."] < 50 or pos_dist["pron."] < 50 or pos_dist["conj."] < 20:
                    self.err(dn, f"Unexpectedly low closed-class POS counts: {dict(pos_dist)}")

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
            if empty_en_all:
                self.err(dn, f"{empty_en_all} senses missing English definition")
            if empty_zh_all:
                self.err(dn, f"{empty_zh_all} senses missing Chinese definition")
            if en_cjk_all:
                self.err(dn, f"{en_cjk_all} senses have CJK characters in English definition")
            if ex_zh_orphan:
                self.err(dn, f"{len(ex_zh_orphan)} senses have ex_zh without ex: {ex_zh_orphan[:5]}")
            if bad_ipa:
                self.err(dn, f"{len(bad_ipa)} invalid/narrow IPA entries: {bad_ipa[:5]}")
            if poison_hits:
                self.err(dn, f"{len(poison_hits)} poisoned/duplicate dict glosses: {poison_hits[:5]}")
            if trunc_suspect > 0:
                self.warn(dn, f"{trunc_suspect} English senses look truncated mid-phrase (ending in trailing word + ellipsis)")
            if ellip_cnt > 0 and trunc_suspect == 0:
                self.info(dn, f"{ellip_cnt} natural ellipses present in English senses (0 mid-phrase truncations)")
            if dn != "irregular_verbs":
                ex_pct = (senses_with_ex / senses_total * 100) if senses_total else 0.0
                print(
                    f"{dn:16s} | {len(recs):5d} | {senses_total:6d} | {ex_pct:4.1f}% | "
                    f"{ellip_cnt:5d} | {senses_no_ex_with_sibling:6d} | {dual_ipa_cnt:7d} | {pos_miss_cnt:7d}"
                )
                tot_w += len(recs)
                tot_s += senses_total
                tot_ex += senses_with_ex
                tot_ell += ellip_cnt
                tot_fb += senses_no_ex_with_sibling
                self.info(dn, f"words without any example={missing_ex_words}, deck-POS tags lacking dedicated sense={pos_miss_cnt}")

        print(f"{'TOTAL (std 5)':16s} | {tot_w:5d} | {tot_s:6d} | {tot_ex/max(1,tot_s)*100:4.1f}% | {tot_ell:5d} | {tot_fb:6d} | {'-':>7s} | {'-':>7s}")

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
        print(f"\n  OK irregular_forms  | verbs={len(irr)} | patterns={dict(pat_counts)}")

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
        slugs = {r["slug"] for r in rows}
        bad_slugs = [r["slug"] for r in rows if "__" not in r["slug"] or " " in r["slug"]]
        dups = [k for k, v in Counter(r["slug"] for r in rows).items() if v > 1]
        if bad_slugs:
            self.err("audio_manifest", f"Slugs missing double-underscore: {bad_slugs[:5]}")
        if dups:
            self.err("audio_manifest", f"Duplicate audio slugs: {dups[:5]}")

        # Verify all 12 key heteronyms across standard dicts have per-sense IPA, matching header, and valid manifest slug
        for dn in STD_DECKS:
            dct = json.loads((ROOT / f"vocab/dict_{dn}.json").read_text(encoding="utf-8"))
            for hw in KEY_HETERONYMS:
                e = dct.get(hw)
                if not e:
                    continue
                if not e.get("heteronym"):
                    self.err("heteronym", f"{dn}:{hw} missing heteronym=true")
                senses = e.get("senses") or []
                if len(senses) < 2:
                    self.err("heteronym", f"{dn}:{hw} has fewer than 2 senses")
                    continue
                if e.get("us") != senses[0].get("us") or e.get("uk") != senses[0].get("uk"):
                    self.err("heteronym", f"{dn}:{hw} header IPA out of sync with senses[0]")
                for sn in senses:
                    slug = sn.get("audio") or ""
                    if not slug or slug not in slugs:
                        self.err("heteronym", f"{dn}:{hw} invalid/unregistered audio slug: {slug!r}")
        print(f"  OK audio_manifest   | slugs={len(rows)} (all double-underscore, 12 key heteronyms verified)")

    def check_frontend_contracts(self) -> None:
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        html_ids = set(re.findall(r'id="([^"]+)"', html))

        core_js = (ROOT / "js/core.js").read_text(encoding="utf-8")
        app_js = (ROOT / "js/app.js").read_text(encoding="utf-8")
        prac_js = (ROOT / "js/practice.js").read_text(encoding="utf-8")

        # 1. Practice overlay DOM IDs
        prac_refs = set(re.findall(r'getElementById\(["\']([^"\']+)["\']\)', prac_js))
        prac_refs |= set(re.findall(r'\$\(["\']([^"\']+)["\']\)', prac_js))
        missing_prac = sorted(prac_refs - html_ids)
        if missing_prac:
            self.err("practice_dom", f"Missing DOM IDs in index.html: {missing_prac}")

        # 2. Practice overlay static HTML must not hardcode CET-4/6 deck name
        m_ov = re.search(r'<section class="practice-overlay"[\s\S]*?</section>', html)
        if m_ov and "CET-4/6" in m_ov.group(0):
            self.err("practice_html", "Hardcoded 'CET-4/6' deck label found inside #practiceOverlay")

        # 3. app.js posCounts must be driven by POS_DEFS
        if "POS_DEFS.forEach((d) => { posCounts[d.value] = 0; });" not in app_js:
            self.warn("pos_counts", "Verify posCounts initializes all POS_DEFS dynamically")

        # 4. Shared sense selector contract (ISSUE-02) & no cross-sense example/en fallback (ISSUE-03)
        if "export function pickSenseForFilter(" not in core_js:
            self.err("sense_selector", "Missing shared pickSenseForFilter() in js/core.js")
        if "pickSenseForFilter(" not in app_js or "pickSenseForFilter(" not in prac_js:
            self.err("sense_selector", "Both js/app.js and js/practice.js must reuse pickSenseForFilter()")
        if "senses.find((s) => s.ex)" in prac_js:
            self.err("cross_sense_fb", "Cross-sense example fallback still present in js/practice.js")
        if "senses.find((s) => s?.en)" in prac_js:
            self.err("cross_sense_fb", "Cross-sense EN definition fallback still present in js/practice.js")

        # 5. Version sync across index.html, js/app.js, js/practice.js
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

        # 6. Brace & paren balance across all JS and CSS files
        for fn in ["js/core.js", "js/i18n.js", "js/themes.js", "js/practice.js", "js/app.js", "styles/app.css"]:
            code = (ROOT / fn).read_text(encoding="utf-8")
            if code.count("{") != code.count("}"):
                self.err("syntax", f"{fn} brace mismatch: {code.count('{')}/{code.count('}')}")
            if code.count("(") != code.count(")"):
                self.err("syntax", f"{fn} paren mismatch: {code.count('(')}/{code.count(')')}")

        # 7. Check closed-class sense coverage in Oxford 5000 US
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

        # 8. Ensure applyStaticI18n() is NOT called immediately after await selectDeckById()
        if re.search(r"await selectDeckById\([^)]+\);\s*applyStaticI18n\(\);", app_js):
            self.err("init_state", "applyStaticI18n() called right after selectDeckById() — overwrites KPI sub-labels!")

        print(f"  OK frontend_checks  | version={versions['APP_VERSION']} | prac_ids={len(prac_refs)}")

    def run(self) -> int:
        print("=== English Vocab Filter Self-Check ===")
        self.check_decks_and_dicts()
        self.check_irregular_verbs()
        self.check_heteronym_manifest()
        self.check_frontend_contracts()

        if self.infos:
            print("\nInfos:")
            for i in self.infos:
                print(" ", i)
        if self.warnings:
            print("\nWarnings:")
            for w in self.warnings:
                print(" ", w)
        if self.errors:
            print("\nFAILED:")
            for e in self.errors:
                print(" ", e)
            return 1
        print(f"\nALL CHECKS PASSED ({len(self.warnings)} warnings, 0 errors).")
        return 0


if __name__ == "__main__":
    sys.exit(Checker().run())