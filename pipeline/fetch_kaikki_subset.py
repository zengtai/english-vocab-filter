#!/usr/bin/env python3
"""
Stream-extract our 10,067 target English words from Kaikki.org's English Wiktionary
JSONL.gz dump directly into /tmp/kaikki_subset.json without storing the 3.2 GB raw file.

v2 improvements after full corpus audit:
  - Use leaf sense gloss (`glosses[-1]`) instead of parent header stubs (`glosses[0]`)
  - Preserve natural Wiktionary sense order (most common modern meanings first)
    instead of letting secondary senses with examples/translations jump to #0
  - Strictly reject Initialism/Abbreviation/Acronym/Ellipsis/NATO/parent-header/NSFW/taboo senses
  - Reject weak/unstressed/allegro pronunciations so closed-class words keep strong IPA (/ɪn/, not /ən/)
  - Smarter Simplified Chinese translation matching with stop-word filtering
  - Up to 12 clean senses per (word, pos)
"""

from __future__ import annotations

import gzip
import json
import re
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = Path("/tmp/kaikki_subset.json")
DUMP_URL = "https://kaikki.org/dictionary/English/kaikki.org-dictionary-English.jsonl.gz"

POS_MAP = {
    "noun": "n.",
    "verb": "v.",
    "adj": "adj.",
    "adv": "adv.",
    "prep": "prep.",
    "pron": "pron.",
    "conj": "conj.",
    "det": "other",
    "article": "other",
    "num": "other",
    "intj": "other",
    "prep_phrase": "prep.",
    "phrase": "other",
}

BAD_SENSE_TAGS = {
    "slang", "vulgar", "offensive", "derogatory", "pejorative", "taboo",
    "obsolete", "archaic", "historical", "nonce-word", "nonstandard",
    "eye-dialect", "misspelling", "rare", "dated", "dialectal",
    "cryptocurrencies", "video-games", "internet-slang", "childish",
}

BAD_IPA_TAGS = {
    "weak", "weak-form", "unstressed", "allegro", "fast", "casual",
    "obsolete", "archaic", "nonstandard", "dialectal", "eye-dialect",
    "humorous", "jocular", "old-fashioned", "dated", "rare",
    "AAVE", "Cockney", "Scouse", "Geordie", "Scotland", "Scottish",
    "Ireland", "Irish", "Australia", "Australian", "New-Zealand",
    "Canada", "Canadian", "Southern-US", "Boston", "NYC", "Texas",
}

# Explicit NSFW/junk/cross-ref filter
BAD_GLOSS_RE = re.compile(
    r"(\b(glans penis|penis|vagina|anus|semen|masturbat|fellate|cunnilingus|"
    r"fuck|shit|bitch|cunt|nigger|faggot|slut|whore|prostitut|orgasm|erection|"
    r"pitman shorthand|morse code|nato phonetic|icao phonetic|phonetic alphabet|"
    r"terms relating to|cryptocurrenc|cryptocoin|"
    r"alternative spelling of|alternative form of|alternative letter-case form of|"
    r"misspelling of|pronunciation spelling of|eye dialect|clipping of|"
    r"initialism of|abbreviation of|acronym of|ellipsis of|contraction of|"
    r"plural of|synonym of|antonym of|short for|see also|see the note under)\b"
    r"|;\s*e\.g\.,|;\s*cf\.|\bSee\s+\w+\s+and\b)",
    re.I,
)

# Deprioritize (push to bottom, don't necessarily delete) scatological / anatomical secondary senses
DEMOTE_GLOSS_RE = re.compile(
    r"\b(excrement|feces|faeces|urine|urinate|defecate|buttocks?|genitals?|"
    r"sexual intercourse|breastfeed|suckle|lieutenant|first officer|"
    r"obscene|vulgar|slur|profanity|expletive|swear word|pinch in the)\b",
    re.I,
)

STOP_WORDS = {
    "the", "and", "for", "with", "from", "that", "this", "into", "onto",
    "some", "any", "one", "two", "used", "make", "have", "has", "very",
    "more", "most", "such", "also", "other", "than", "then", "when", "where",
    "who", "whom", "which", "what", "will", "would", "can", "could", "not",
    "its", "his", "her", "their", "our", "your", "are", "was", "were", "been",
    "being", "about", "over", "under", "between", "through", "like", "someone",
    "something", "person", "thing", "act", "process", "state", "quality",
}


def extract_simp_zh(raw_word: str) -> str:
    w = (raw_word or "").strip()
    if not w:
        return ""
    if "/" in w:
        parts = [p.strip() for p in w.split("/") if p.strip()]
        if len(parts) >= 2:
            w = parts[-1]
    if not re.search(r"[\u4e00-\u9fff]", w):
        return ""
    return w


def clean_ipa(raw: str) -> str:
    s = (raw or "").strip()
    if not s:
        return ""
    if not (s.startswith("/") and s.endswith("/")):
        s = "/" + s.strip("/[]") + "/"
    s = s.replace("\u0361", "").replace("\u035c", "").replace("ɹ", "r")
    # Remove internal whitespace issues
    s = re.sub(r"\s+", " ", s).strip()
    if len(s) < 3 or " " in s:
        # Ignore multi-word or broken IPA phrases
        if " " in s:
            return ""
    return s


def pick_best_ipa(sounds: list[dict], existing_us: str, existing_uk: str, us_prio: int, uk_prio: int) -> tuple[str, str, int, int]:
    """Select strong/stressed General-American & RP IPA with priority scoring.
    Higher priority beats lower: 3=strong+region, 2=region, 1=strong/untagged, 0=none."""
    us, uk = existing_us, existing_uk
    for s in sounds or []:
        ipa = clean_ipa(s.get("ipa", ""))
        if not ipa:
            continue
        tags = set(s.get("tags") or [])
        if tags & BAD_IPA_TAGS:
            continue
        # Also skip ultra-weak schwa reductions like /ən/, /ə/, /ðə/ if tag wasn't explicitly set
        note = (s.get("note") or "").lower()
        if any(k in note for k in ("weak", "unstressed", "reduced", "fast", "casual", "slang")):
            continue
        is_strong = bool(tags & {"strong", "strong-form", "stressed"}) or "strong" in note or "stressed" in note
        is_us = bool(tags & {"US", "General-American"})
        is_uk = bool(tags & {"UK", "Received-Pronunciation"})
        if is_us:
            p = 3 if is_strong else 2
            if p > us_prio:
                us, us_prio = ipa, p
        if is_uk:
            p = 3 if is_strong else 2
            if p > uk_prio:
                uk, uk_prio = ipa, p
        if not is_us and not is_uk and not tags:
            p = 1
            if p > us_prio:
                us, us_prio = ipa, p
            if p > uk_prio:
                uk, uk_prio = ipa, p
    return us, uk, us_prio, uk_prio


def main() -> None:
    t0 = time.time()
    target_words: set[str] = set()
    for dn in ["compulsory2022", "cet46", "oxford5000_uk", "oxford5000_us", "cefr_j", "irregular_verbs"]:
        recs = json.loads((ROOT / f"vocab/{dn}.json").read_text(encoding="utf-8"))
        for r in recs:
            w = (r.get("word") or "").strip().lower()
            if w:
                target_words.add(w)
    print(f"Target unique words: {len(target_words)}", flush=True)

    subset: dict[str, dict] = {}
    ipa_prio: dict[str, list[int]] = {}
    scanned = 0
    matched_entries = 0

    curl = subprocess.Popen(
        ["curl", "-sL", "--fail", DUMP_URL],
        stdout=subprocess.PIPE,
        bufsize=1024 * 1024,
    )
    assert curl.stdout is not None

    with gzip.GzipFile(fileobj=curl.stdout, mode="rb") as gz:
        for raw_line in gz:
            scanned += 1
            if scanned % 100000 == 0:
                elapsed = time.time() - t0
                print(
                    f"  scanned {scanned:,} lines | matched {matched_entries:,} entries "
                    f"| words {len(subset):,}/{len(target_words):,} | {elapsed:.1f}s",
                    flush=True,
                )
            if b'"lang_code": "en"' not in raw_line and b'"lang_code":"en"' not in raw_line:
                continue
            try:
                ent = json.loads(raw_line)
            except Exception:
                continue
            word_raw = (ent.get("word") or "").strip()
            wl = word_raw.lower()
            if wl not in target_words:
                continue
            # Prefer matching exact lowercase entries for common words (avoid proper-noun overrides like India/November NATO)
            raw_etym = ent.get("etymology_number")
            try:
                etym_idx = int(raw_etym) if raw_etym not in (None, "") else 1
            except (TypeError, ValueError):
                etym_idx = 9
            is_upper_proper = word_raw[:1].isupper() and wl not in ("i",)
            pos_raw = ent.get("pos", "")
            norm_pos = POS_MAP.get(pos_raw)
            if not norm_pos:
                continue

            matched_entries += 1
            rec = subset.setdefault(wl, {"us": "", "uk": "", "by_pos": {}, "form_of": []})
            prios = ipa_prio.setdefault(wl, [0, 0])

            # Extract strong US & UK IPA (ignore proper-noun entries when lowercase exists)
            if not is_upper_proper or (not rec["us"] and not rec["uk"]):
                us, uk, prios[0], prios[1] = pick_best_ipa(
                    ent.get("sounds", []) or [], rec["us"], rec["uk"], prios[0], prios[1]
                )
                rec["us"], rec["uk"] = us, uk

            # Skip uppercase proper-noun entries for dictionary senses (keep standard word meanings)
            if is_upper_proper and rec["by_pos"].get(norm_pos):
                continue

            # Map Simplified Chinese translations by sense gloss
            tr_map: list[tuple[set[str], str]] = []
            for tr in ent.get("translations", []) or []:
                if tr.get("code") not in ("cmn", "zh"):
                    continue
                tr_sense = (tr.get("sense") or "").strip()
                if BAD_GLOSS_RE.search(tr_sense):
                    continue
                zh_w = extract_simp_zh(tr.get("word", ""))
                if zh_w:
                    toks = {t for t in re.findall(r"[a-z]{3,}", tr_sense.lower()) if t not in STOP_WORDS}
                    if toks:
                        tr_map.append((toks, zh_w))

            pos_bucket: list[dict] = rec["by_pos"].setdefault(norm_pos, [])

            for sn_idx, sn in enumerate(ent.get("senses", []) or []):
                tags = set(sn.get("tags") or [])
                glosses = [g.strip() for g in (sn.get("glosses") or []) if (g or "").strip()]
                if not glosses:
                    continue
                # CRITICAL: use leaf gloss (glosses[-1]), NOT parent stub (glosses[0])!
                gl = glosses[-1]
                if not gl:
                    continue

                # Capture form-of inflection notes (e.g. saw -> simple past of see)
                if "form-of" in tags:
                    gl_low = gl.lower()
                    if any(k in gl_low for k in ("simple past of", "past participle of", "past tense of")):
                        note = gl.split(".")[0].strip()
                        if note not in rec["form_of"] and len(rec["form_of"]) < 3:
                            rec["form_of"].append(note)
                    continue

                if tags & BAD_SENSE_TAGS:
                    continue
                # Reject parent headers ending in :, ,, ;, or (
                if gl.endswith((":", ",", ";", "(")):
                    continue
                if BAD_GLOSS_RE.search(gl):
                    continue
                # Reject stub single-word cross-refs or ultra-short non-definitions
                if len(gl) < 6:
                    continue
                gl_key = re.sub(r"[^a-z0-9]+", " ", gl.lower()).strip()
                if not gl_key or any(re.sub(r"[^a-z0-9]+", " ", x["en"].lower()).strip() == gl_key for x in pos_bucket):
                    continue

                # Pick a clean inline example (type == "example", NOT historical quotation)
                best_ex = ""
                for exobj in sn.get("examples", []) or []:
                    if exobj.get("type") != "example":
                        continue
                    txt = (exobj.get("text") or "").strip()
                    if not txt or BAD_GLOSS_RE.search(txt):
                        continue
                    wc = len(txt.split())
                    if 4 <= wc <= 18:
                        ex_fmt = txt[0].upper() + txt[1:]
                        if ex_fmt[-1] not in ".!?":
                            ex_fmt += "."
                        best_ex = ex_fmt
                        break

                # Match Simplified Chinese translation(s) using filtered tokens
                zh_hits: list[str] = []
                gl_tokens = {t for t in re.findall(r"[a-z]{3,}", gl.lower()) if t not in STOP_WORDS}
                if gl_tokens:
                    scored_zh: list[tuple[int, str]] = []
                    for tr_toks, zh_w in tr_map:
                        overlap = len(gl_tokens & tr_toks)
                        if overlap >= 2 or (overlap == 1 and len(tr_toks) <= 2):
                            scored_zh.append((overlap, zh_w))
                    scored_zh.sort(key=lambda x: x[0], reverse=True)
                    for _, zw in scored_zh:
                        if zw not in zh_hits:
                            zh_hits.append(zw)
                        if len(zh_hits) >= 2:
                            break

                # Trim verbose gloss cleanly at ~115 chars without trailing punctuation
                en_clean = gl
                if len(en_clean) > 115:
                    en_clean = en_clean[:115].rsplit(" ", 1)[0].rstrip(",;:( ") + "…"
                en_clean = en_clean.rstrip(",;:")

                # Demote scatological/anatomical/awkward senses, prefer etymology 1 & original sense order!
                demoted = 1 if (DEMOTE_GLOSS_RE.search(gl) or is_upper_proper) else 0
                pos_bucket.append({
                    "en": en_clean,
                    "zh": "；".join(zh_hits),
                    "ex": best_ex,
                    "demoted": demoted,
                    "etym": etym_idx,
                    "ord": sn_idx,
                })

            # Preserve Wiktionary's natural learner order: non-demoted first, earlier etymology first, original sense order!
            pos_bucket.sort(key=lambda s: (int(s["demoted"]), int(s["etym"]), int(s["ord"])))
            del pos_bucket[12:]

    curl.wait()
    # Strip internal sort keys before writing
    for rec in subset.values():
        for lst in rec["by_pos"].values():
            for s in lst:
                s.pop("demoted", None)
                s.pop("etym", None)
                s.pop("ord", None)

    OUT_PATH.write_text(json.dumps(subset, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    size_mb = OUT_PATH.stat().st_size / (1024 * 1024)
    print(
        f"DONE in {time.time() - t0:.1f}s | scanned {scanned:,} lines | "
        f"extracted {len(subset):,}/{len(target_words):,} words -> {OUT_PATH} ({size_mb:.1f} MB)",
        flush=True,
    )


if __name__ == "__main__":
    main()