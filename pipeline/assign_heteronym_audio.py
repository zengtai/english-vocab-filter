#!/usr/bin/env python3
"""
Assign unified KeySeki v3 double-underscore audio slugs (<word>__<tag>.mp3)
to all 61 curated heteronyms across all 6 vocab/dict_*.json files, and export
ready-to-generate manifests:
  - data/heteronym_audio_manifest.csv
  - data/heteronym_audio_manifest.json

Naming convention (collision-free with single-underscore phrases like according_to.mp3):
  - Standard single-reading words : <word>.mp3
  - Heteronym by POS              : <word>__n.mp3, <word>__v.mp3, <word>__adj.mp3
  - Same-POS distinct readings    : <word>__n1.mp3, <word>__n2.mp3
  - Irregular verb past/pp trap   : <word>__past.mp3 (read__past, wound__past, dove__past, learned__past)
Senses of the same word that share identical (us, uk) IPA automatically reuse the same slug.
"""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path

try:
    from pipeline.heteronyms import HETERONYMS
except ImportError:
    from heteronyms import HETERONYMS

ROOT = Path(__file__).resolve().parent.parent
CDN_BASE = "https://audio.keyseki.com/v3"


def normalize_pos_tag(pos: str) -> str:
    p = (pos or "").strip().lower()
    if "past" in p or "pp" in p:
        return "past"
    if p.startswith("adj"):
        return "adj"
    if p.startswith("adv"):
        return "adv"
    if p.startswith("n"):
        return "n"
    if p.startswith("v"):
        return "v"
    clean = re.sub(r"[^a-z0-9]+", "", p)
    return clean or "alt"


def build_heteronym_slug_map() -> tuple[dict[str, list[dict]], list[dict]]:
    """
    For each heteronym in HETERONYMS, compute deterministic <word>__<tag> slug per sense,
    deduplicating senses with identical (us, uk) IPA.
    Returns:
      - per_word_senses: word -> list of sense dicts enriched with `audio` (and optional `audioFallback`)
      - manifest_rows: flat deduplicated list of unique audio files to generate for KeySeki v3 CDN
    """
    per_word: dict[str, list[dict]] = {}
    manifest_by_slug: dict[str, dict] = {}

    for word, senses in sorted(HETERONYMS.items()):
        wl = word.lower().strip()
        # First pass: group distinct (us, uk) pronunciations and count tag collisions
        distinct_ipa_to_tag: dict[tuple[str, str], str] = {}
        tag_counts: dict[str, int] = {}
        raw_tags: list[tuple[tuple[str, str], str]] = []

        for sn in senses:
            ipa_key = ((sn.get("us") or "").strip(), (sn.get("uk") or "").strip())
            if ipa_key in distinct_ipa_to_tag:
                continue
            base_tag = normalize_pos_tag(sn.get("pos", ""))
            # Explicit alignment with irregular verb homograph slugs
            if wl == "read" and ipa_key[0] == "/red/":
                base_tag = "past"
            if wl == "wound" and base_tag == "v" and "waʊnd" in ipa_key[0]:
                base_tag = "past"
            if wl == "dove" and base_tag == "v" and "doʊv" in ipa_key[0]:
                base_tag = "past"
            tag_counts[base_tag] = tag_counts.get(base_tag, 0) + 1
            distinct_ipa_to_tag[ipa_key] = base_tag
            raw_tags.append((ipa_key, base_tag))

        # Second pass: resolve collisions (e.g. bow n. /baʊ/ vs n. /boʊ/ -> n1, n2)
        used_idx: dict[str, int] = {}
        ipa_to_slug: dict[tuple[str, str], str] = {}
        for ipa_key, base_tag in raw_tags:
            if tag_counts[base_tag] > 1:
                used_idx[base_tag] = used_idx.get(base_tag, 0) + 1
                final_tag = f"{base_tag}{used_idx[base_tag]}"
            else:
                final_tag = base_tag
            ipa_to_slug[ipa_key] = f"{wl}__{final_tag}"

        enriched_senses = []
        for sn in senses:
            ipa_key = ((sn.get("us") or "").strip(), (sn.get("uk") or "").strip())
            slug = ipa_to_slug[ipa_key]
            item = dict(sn)
            item["audio"] = slug
            if slug == "read__past":
                item["audioFallback"] = "red"
            enriched_senses.append(item)

            if slug not in manifest_by_slug:
                tag = slug.split("__", 1)[1]
                manifest_by_slug[slug] = {
                    "slug": slug,
                    "word": wl,
                    "tag": tag,
                    "pos": sn.get("pos", ""),
                    "us_ipa": sn.get("us", ""),
                    "uk_ipa": sn.get("uk", ""),
                    "zh": sn.get("zh", ""),
                    "context_en": sn.get("ex", ""),
                    "us_url": f"{CDN_BASE}/en-US/{slug}.mp3",
                    "uk_url": f"{CDN_BASE}/en-GB/{slug}.mp3",
                }

        per_word[wl] = enriched_senses

    # Ensure learned__past (not in HETERONYMS headword list) is also included in the manifest
    if "learned__past" not in manifest_by_slug:
        manifest_by_slug["learned__past"] = {
            "slug": "learned__past",
            "word": "learned",
            "tag": "past",
            "pos": "v. (past/pp)",
            "us_ipa": "/lɜːrnd/",
            "uk_ipa": "/lɜːnd/",
            "zh": "学习（过去式/过去分词，区别于形容词 /ˈlɜːrnɪd/ 博学的）",
            "context_en": "I learned how to bake sourdough bread last weekend.",
            "us_url": f"{CDN_BASE}/en-US/learned__past.mp3",
            "uk_url": f"{CDN_BASE}/en-GB/learned__past.mp3",
        }

    manifest_rows = [manifest_by_slug[k] for k in sorted(manifest_by_slug)]
    return per_word, manifest_rows


def main() -> None:
    per_word, manifest_rows = build_heteronym_slug_map()

    # Patch all 6 vocab/dict_*.json files
    for p in sorted((ROOT / "vocab").glob("dict_*.json")):
        data: dict = json.loads(p.read_text(encoding="utf-8"))
        patched = 0
        for wl, ref_senses in per_word.items():
            if wl not in data:
                continue
            entry = data[wl]
            senses = entry.get("senses") or []
            # Build (us, uk) -> (audio, audioFallback) lookup from ref_senses
            ipa_audio = {}
            pos_audio = {}
            for rs in ref_senses:
                ak = ((rs.get("us") or "").strip(), (rs.get("uk") or "").strip())
                aud = (rs["audio"], rs.get("audioFallback", ""))
                ipa_audio[ak] = aud
                pos_audio.setdefault(normalize_pos_tag(rs.get("pos", "")), aud)

            changed = False
            for sn in senses:
                ak = ((sn.get("us") or "").strip(), (sn.get("uk") or "").strip())
                hit = ipa_audio.get(ak) or pos_audio.get(normalize_pos_tag(sn.get("pos", "")))
                if hit:
                    slug, fb = hit
                    sn["audio"] = slug
                    if fb:
                        sn["audioFallback"] = fb
                    else:
                        sn.pop("audioFallback", None)
                    changed = True
            if changed:
                patched += 1
            if entry.get("heteronym") and senses:
                if senses[0].get("us"):
                    entry["us"] = senses[0]["us"]
                if senses[0].get("uk"):
                    entry["uk"] = senses[0]["uk"]

        p.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print(f"{p.name:28s}: attached heteronym audio slugs to {patched:2d} words")

    # Export manifests to data/
    out_dir = ROOT / "data"
    out_dir.mkdir(exist_ok=True)
    json_path = out_dir / "heteronym_audio_manifest.json"
    csv_path = out_dir / "heteronym_audio_manifest.csv"

    json_path.write_text(json.dumps(manifest_rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    fieldnames = ["slug", "word", "tag", "pos", "us_ipa", "uk_ipa", "zh", "context_en", "us_url", "uk_url"]
    with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(manifest_rows)

    print(f"Exported {len(manifest_rows)} unique audio slugs -> {json_path.name} & {csv_path.name}")


if __name__ == "__main__":
    main()
