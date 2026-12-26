"""
Phase 1 词典、音标、多义项、多音词与例句离线构建管线：
- 数据源：
  1. pipeline/heteronyms.py（权威精校多音词库，最高优先级）
  2. MIT 开源 ECDICT (/tmp/ecdict/stardict.db) 提供音标与简明中英释义
  3. NLTK WordNet 提供英文释义与语境例句（优先选取包含目标词的短句，便于 L2–L4 自动挖空）
- 按词库生成轻量化按需加载文件 vocab/dict_<deck_id>.json，完全不影响筛词工作台首屏加载。
"""

from __future__ import annotations

import json
import re
import sqlite3
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
VOCAB_DIR = BASE_DIR / "vocab"
sys.path.insert(0, str(BASE_DIR))

from nltk.corpus import wordnet as wn
from pipeline.heteronyms import HETERONYMS

ECDICT_DB = Path("/tmp/ecdict/stardict.db")
TATOEBA_TXT = Path("/tmp/tatoeba/cmn.txt")
TRAD_CHARS_RE = re.compile(r"[這們為個來說時會國學對開關經過還裡點頭樣發車書東見現無與請讓誰嗎麼體實業萬機問長門間電風馬鳥魚黃黑龍齊]")

WN_POS_MAP = {
    "n.": wn.NOUN,
    "v.": wn.VERB,
    "adj.": wn.ADJ,
    "adv.": wn.ADV,
}

POS_PREFIX_RE = re.compile(r"^\s*(n|v|vt|vi|adj|a|adv|ad|prep|conj|pron|int|interj|num|art|aux|modal|det)\.\s*(.+)$", re.I)

POS_NORM = {
    "n": "n.",
    "v": "v.",
    "vt": "v.",
    "vi": "v.",
    "adj": "adj.",
    "a": "adj.",
    "adv": "adv.",
    "ad": "adv.",
    "prep": "other",
    "conj": "other",
    "pron": "other",
    "int": "other",
    "interj": "other",
    "num": "other",
    "art": "other",
    "aux": "v.",
    "modal": "v.",
    "det": "other",
}


def clean_zh_text(s: str) -> str:
    s = re.sub(r"\s+", " ", (s or "").strip())
    # Strip archaic bracket tags like [计], [医], [化], [法]
    s = re.sub(r"\[[^\]]{1,4}\]\s*", "", s)
    # Keep at most 3 concise glosses separated by comma/semicolon
    parts = [p.strip() for p in re.split(r"[,，;；]", s) if p.strip()]
    dedup = []
    for p in parts:
        if p not in dedup:
            dedup.append(p)
        if len(dedup) >= 3:
            break
    return "；".join(dedup)


def parse_ecdict_lines(raw: str) -> dict[str, str]:
    """Parse ECDICT multi-line translation/definition into {norm_pos: concise_text}."""
    out: dict[str, list[str]] = {}
    if not raw:
        return {}
    for line in raw.replace("\\n", "\n").splitlines():
        line = line.strip()
        if not line:
            continue
        m = POS_PREFIX_RE.match(line)
        if m:
            raw_p = m.group(1).lower()
            norm_p = POS_NORM.get(raw_p, "other")
            body = m.group(2).strip()
            if body:
                out.setdefault(norm_p, []).append(body)
        else:
            out.setdefault("_any", []).append(line)
    return {k: clean_zh_text("；".join(v)) for k, v in out.items() if v}


def clean_en_def(s: str) -> str:
    s = re.sub(r"\s+", " ", (s or "").strip())
    s = re.sub(r"^[a-z]{1,4}\.\s*", "", s, flags=re.I)
    if len(s) > 96:
        cut = s[:96].rsplit(" ", 1)[0]
        s = cut.rstrip(",;:") + "…"
    return s


def pick_wordnet_sense(word: str, pos_tag: str) -> tuple[str, str]:
    """Return (concise_en_definition, natural_example) for word+pos from WordNet."""
    wn_pos = WN_POS_MAP.get(pos_tag)
    query = word.lower().replace(" ", "_")
    synsets = wn.synsets(query, pos=wn_pos) if wn_pos else wn.synsets(query)
    if not synsets:
        return "", ""

    w_low = word.lower()
    # Prefer a synset that has a clean example containing the word (or its stem)
    stem = w_low[:-1] if len(w_low) > 4 and w_low.endswith(("e", "y")) else w_low
    best_def = clean_en_def(synsets[0].definition())
    best_ex = ""

    for ss in synsets[:4]:
        exs = ss.examples() or []
        for ex in exs:
            ex_clean = ex.strip()
            words_cnt = len(ex_clean.split())
            if words_cnt < 4 or words_cnt > 18:
                continue
            if w_low in ex_clean.lower() or (len(stem) >= 4 and stem in ex_clean.lower()):
                ex_fmt = ex_clean[0].upper() + ex_clean[1:]
                if ex_fmt[-1] not in ".!?":
                    ex_fmt += "."
                best_ex = ex_fmt
                if ss != synsets[0] and not best_def:
                    best_def = clean_en_def(ss.definition())
                break
        if best_ex:
            break

    # Fallback: take first reasonable example from top 3 synsets even if inflected
    if not best_ex:
        for ss in synsets[:3]:
            for ex in (ss.examples() or []):
                ex_clean = ex.strip()
                if 4 <= len(ex_clean.split()) <= 18:
                    ex_fmt = ex_clean[0].upper() + ex_clean[1:]
                    if ex_fmt[-1] not in ".!?":
                        ex_fmt += "."
                    best_ex = ex_fmt
                    break
            if best_ex:
                break

    return best_def, best_ex


def load_ecdict_map(words: set[str]) -> dict[str, dict]:
    if not ECDICT_DB.exists():
        print(f"WARN: {ECDICT_DB} not found, falling back to WordNet-only definitions.")
        return {}
    conn = sqlite3.connect(str(ECDICT_DB))
    cur = conn.cursor()
    result: dict[str, dict] = {}
    word_list = list(words)
    batch_size = 500
    for i in range(0, len(word_list), batch_size):
        chunk = word_list[i : i + batch_size]
        placeholders = ",".join("?" for _ in chunk)
        cur.execute(
            f"SELECT word, phonetic, definition, translation FROM stardict WHERE sw IN ({placeholders}) OR word IN ({placeholders})",
            chunk + chunk,
        )
        for w, ph, df, tr in cur.fetchall():
            k = (w or "").strip().lower()
            if not k:
                continue
            # Prefer exact lowercase match or entry with phonetic+translation
            prev = result.get(k)
            score = (2 if w == k else 1) + (2 if ph else 0) + (2 if tr else 0)
            if not prev or score > prev["_score"]:
                result[k] = {
                    "phonetic": (ph or "").strip(),
                    "definition": (df or "").strip(),
                    "translation": (tr or "").strip(),
                    "_score": score,
                }
    conn.close()
    return result


def build_entry(rec: dict, ecdict_map: dict[str, dict]) -> dict:
    word = rec["word"]
    k = word.lower()

    # 1. Authoritative curated heteronym override (exact UK/US IPA + senses + examples)
    if k in HETERONYMS:
        senses = HETERONYMS[k]
        return {
            "uk": senses[0]["uk"],
            "us": senses[0]["us"],
            "heteronym": True,
            "senses": senses,
        }

    ec = ecdict_map.get(k) or {}
    raw_ph = ec.get("phonetic", "")
    ipa = f"/{raw_ph.strip('/')}/" if raw_ph else ""

    zh_by_pos = parse_ecdict_lines(ec.get("translation", ""))
    en_by_pos = parse_ecdict_lines(ec.get("definition", ""))

    # Align senses with the deck's learner-tightened POS (max 3 senses)
    deck_pos = [p for p in (rec.get("pos") or []) if p in ("n.", "v.", "adj.", "adv.", "other")]
    if not deck_pos:
        deck_pos = ["other"]

    senses = []
    for p in deck_pos[:3]:
        zh = zh_by_pos.get(p) or zh_by_pos.get("_any") or ""
        if not zh and zh_by_pos:
            zh = next(iter(zh_by_pos.values()))
        wn_en, wn_ex = pick_wordnet_sense(word, p)
        en = wn_en or clean_en_def(en_by_pos.get(p) or en_by_pos.get("_any") or "")
        if not zh and not en:
            continue
        sense = {"pos": p}
        if zh:
            sense["zh"] = zh
        if en:
            sense["en"] = en
        if wn_ex:
            sense["ex"] = wn_ex
        senses.append(sense)

    # Fallback if POS alignment produced no sense
    if not senses:
        fallback_zh = next(iter(zh_by_pos.values()), "")
        wn_en, wn_ex = pick_wordnet_sense(word, "")
        fallback_en = wn_en or clean_en_def(next(iter(en_by_pos.values()), ""))
        sense = {"pos": deck_pos[0]}
        if fallback_zh:
            sense["zh"] = fallback_zh
        if fallback_en:
            sense["en"] = fallback_en
        if wn_ex:
            sense["ex"] = wn_ex
        senses.append(sense)

    entry = {"senses": senses}
    if ipa:
        entry["uk"] = ipa
        entry["us"] = ipa
    return entry


def main():
    manifest = json.loads((VOCAB_DIR / "manifest.json").read_text(encoding="utf-8"))
    decks = manifest.get("decks", [])

    # Collect all unique lowercase words across all 6 decks for one fast SQLite pass
    all_words: set[str] = set()
    deck_records: dict[str, list[dict]] = {}
    for d in decks:
        fp = BASE_DIR / d["file"].lstrip("./")
        recs = json.loads(fp.read_text(encoding="utf-8"))
        deck_records[d["id"]] = recs
        for r in recs:
            w = r["word"].strip().lower()
            all_words.add(w)
            # Also query alphanumeric stripped key for ECDICT sw index
            sw = re.sub(r"[^a-z0-9]", "", w)
            if sw:
                all_words.add(sw)

    print(f"Querying ECDICT for {len(all_words)} unique keys across {len(decks)} decks...")
    ecdict_map = load_ecdict_map(all_words)
    print(f"ECDICT matched: {len(ecdict_map)} words")

    for d in decks:
        did = d["id"]
        recs = deck_records[did]
        dict_out = {}
        het_cnt = 0
        ex_cnt = 0
        zh_cnt = 0
        ph_cnt = 0
        for r in recs:
            entry = build_entry(r, ecdict_map)
            dict_out[r["word"].lower()] = entry
            if entry.get("heteronym"):
                het_cnt += 1
            if entry.get("uk") or entry.get("us"):
                ph_cnt += 1
            if any(s.get("zh") for s in entry["senses"]):
                zh_cnt += 1
            if any(s.get("ex") for s in entry["senses"]):
                ex_cnt += 1

        out_path = VOCAB_DIR / f"dict_{did}.json"
        out_path.write_text(json.dumps(dict_out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        size_kb = out_path.stat().st_size / 1024
        print(
            f"  {out_path.name}: {len(dict_out)} words ({size_kb:.0f} KB) | "
            f"IPA={ph_cnt} ({ph_cnt*100/len(dict_out):.1f}%), ZH={zh_cnt} ({zh_cnt*100/len(dict_out):.1f}%), "
            f"EX={ex_cnt} ({ex_cnt*100/len(dict_out):.1f}%), Heteronyms={het_cnt}"
        )


def load_tatoeba_index(path: Path = TATOEBA_TXT) -> dict[str, tuple[str, str]]:
    """Build {word_lower: (en_sentence, zh_sentence)} preferring 6–14 word Simplified Chinese pairs."""
    if not path.exists():
        return {}
    best: dict[str, tuple[float, str, str]] = {}
    token_re = re.compile(r"[a-zA-Z]+(?:['-][a-zA-Z]+)*")

    with path.open("r", encoding="utf-8") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 2:
                continue
            en, zh = parts[0].strip(), parts[1].strip()
            if not en or not zh:
                continue
            words = en.split()
            wc = len(words)
            if wc < 5 or wc > 16:
                continue
            # Prefer Simplified Chinese and 7–12 word sentences
            trad_penalty = len(TRAD_CHARS_RE.findall(zh)) * 6.0
            len_penalty = abs(wc - 9.5) * 0.6
            # Penalize sentences with names like "Tom" slightly so examples feel more general
            tom_penalty = 1.5 if re.search(r"\b(Tom|Mary|Sami|Layla)\b", en) else 0.0
            score = 20.0 - trad_penalty - len_penalty - tom_penalty

            seen_in_sent = set()
            for tok in token_re.findall(en):
                k = tok.lower()
                if len(k) < 2 or k in seen_in_sent:
                    continue
                seen_in_sent.add(k)
                prev = best.get(k)
                if not prev or score > prev[0]:
                    best[k] = (score, en, zh)

    return {k: (v[1], v[2]) for k, v in best.items()}


def enrich_existing_dicts_with_tatoeba():
    tat = load_tatoeba_index()
    print(f"Loaded Tatoeba index: {len(tat)} unique words")
    if not tat:
        print("No Tatoeba file found.")
        return
    manifest = json.loads((VOCAB_DIR / "manifest.json").read_text(encoding="utf-8"))
    for d in manifest.get("decks", []):
        did = d["id"]
        fp = VOCAB_DIR / f"dict_{did}.json"
        if not fp.exists():
            continue
        data = json.loads(fp.read_text(encoding="utf-8"))
        upgraded = 0
        total_ex = 0
        total_ex_zh = 0
        for k, entry in data.items():
            if entry.get("heteronym"):
                total_ex += 1
                total_ex_zh += 1
                continue
            pair = tat.get(k)
            # Also try matching space phrase inside Tatoeba? Only exact single/hyphen word in index
            if pair and entry.get("senses"):
                en_s, zh_s = pair
                entry["senses"][0]["ex"] = en_s
                entry["senses"][0]["ex_zh"] = zh_s
                upgraded += 1
            if any(s.get("ex") for s in entry.get("senses", [])):
                total_ex += 1
            if any(s.get("ex_zh") for s in entry.get("senses", [])):
                total_ex_zh += 1
        fp.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        size_kb = fp.stat().st_size / 1024
        n = len(data)
        print(f"  {fp.name}: {n} words ({size_kb:.0f} KB) | Tatoeba={upgraded} ({upgraded*100/n:.1f}%), Total EX={total_ex} ({total_ex*100/n:.1f}%), EX_ZH={total_ex_zh} ({total_ex_zh*100/n:.1f}%)")


if __name__ == "__main__":
    if "--enrich-tatoeba" in sys.argv:
        enrich_existing_dicts_with_tatoeba()
    else:
        main()
