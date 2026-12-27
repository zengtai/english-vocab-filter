#!/usr/bin/env python3
"""
Clean up notorious ECDICT abbreviation / computer-science / wrong-POS noise on
ultra-high-frequency short words & abbreviations across ALL vocab/dict_*.json files.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# word_lower -> { us?, uk?, pos?, zh, en? }
CORE_DICT_FIXES: dict[str, dict[str, str]] = {
    "a": {
        "us": "/ə; eɪ/",
        "uk": "/ə; eɪ/",
        "pos": "art.",
        "zh": "一；一个；某一个（不定冠词）",
        "en": "used before a singular noun to refer to any single one (indefinite article)",
    },
    "an": {
        "us": "/ən; æn/",
        "uk": "/ən; æn/",
        "pos": "art.",
        "zh": "一；一个（用于元音音素前）",
        "en": "form of the indefinite article 'a' used before a vowel sound",
    },
    "the": {
        "us": "/ðə; ðiː/",
        "uk": "/ðə; ðiː/",
        "pos": "art.",
        "zh": "这；那（定冠词）",
        "en": "used before nouns to refer to specific or already-known things (definite article)",
    },
    "it": {
        "us": "/ɪt/",
        "uk": "/ɪt/",
        "pos": "pron.",
        "zh": "它（代指事物、动物或情况）",
        "en": "used to refer to a thing, animal, or situation previously mentioned",
    },
    "is": {
        "us": "/ɪz/",
        "uk": "/ɪz/",
        "pos": "v.",
        "zh": "是（be 的第三人称单数现在式）",
        "en": "third-person singular present tense of 'be'",
    },
    "am": {
        "us": "/æm; əm/",
        "uk": "/æm; əm/",
        "pos": "v.",
        "zh": "是（be 的第一人称单数现在式）",
        "en": "first-person singular present tense of 'be'",
    },
    "are": {
        "us": "/ɑːr; ər/",
        "uk": "/ɑː(r); ə(r)/",
        "pos": "v.",
        "zh": "是（be 的复数及第二人称现在式）",
        "en": "second-person singular and plural present tense of 'be'",
    },
    "a.m.": {
        "us": "/ˌeɪˈem/",
        "uk": "/ˌeɪˈem/",
        "pos": "adv.",
        "zh": "上午；午前",
        "en": "before noon; in the morning",
    },
    "p.m.": {
        "us": "/ˌpiːˈem/",
        "uk": "/ˌpiːˈem/",
        "pos": "adv.",
        "zh": "下午；午后",
        "en": "after noon; in the afternoon or evening",
    },
    "pm": {
        "us": "/ˌpiːˈem/",
        "uk": "/ˌpiːˈem/",
        "pos": "adv.",
        "zh": "下午；午后（同 p.m.）",
        "en": "after noon; in the afternoon or evening",
    },
    "mr": {
        "us": "/ˈmɪstər/",
        "uk": "/ˈmɪstə(r)/",
        "pos": "n.",
        "zh": "先生（用于男子姓氏前）",
        "en": "a polite title used before a man's surname or full name",
    },
    "ms": {
        "us": "/mɪz/",
        "uk": "/mɪz/",
        "pos": "n.",
        "zh": "女士（不指明婚否）",
        "en": "a polite title used before a woman's surname regardless of marital status",
    },
    "mrs": {
        "us": "/ˈmɪsɪz/",
        "uk": "/ˈmɪsɪz/",
        "pos": "n.",
        "zh": "太太；夫人",
        "en": "a polite title used before a married woman's surname",
    },
    "dr": {
        "us": "/ˈdɑːktər/",
        "uk": "/ˈdɒktə(r)/",
        "pos": "n.",
        "zh": "医生；博士",
        "en": "abbreviation for Doctor (medical doctor or PhD holder)",
    },
    "pe": {
        "us": "/ˌpiːˈiː/",
        "uk": "/ˌpiːˈiː/",
        "pos": "n.",
        "zh": "体育课（Physical Education）",
        "en": "Physical Education (sports and exercise as a school subject)",
    },
    "id": {
        "us": "/ˌaɪˈdiː/",
        "uk": "/ˌaɪˈdiː/",
        "pos": "n.",
        "zh": "身份证；身份证明；编号",
        "en": "identification; an official document proving who you are",
    },
    "ai": {
        "us": "/ˌeɪˈaɪ/",
        "uk": "/ˌeɪˈaɪ/",
        "pos": "n.",
        "zh": "人工智能（Artificial Intelligence）",
        "en": "Artificial Intelligence; computer systems capable of intelligent tasks",
    },
    "pc": {
        "us": "/ˌpiːˈsiː/",
        "uk": "/ˌpiːˈsiː/",
        "pos": "n.",
        "zh": "个人电脑（Personal Computer）",
        "en": "Personal Computer",
    },
    "tv": {
        "us": "/ˌtiːˈviː/",
        "uk": "/ˌtiːˈviː/",
        "pos": "n.",
        "zh": "电视；电视机",
        "en": "television",
    },
    "cd": {
        "us": "/ˌsiːˈdiː/",
        "uk": "/ˌsiːˈdiː/",
        "pos": "n.",
        "zh": "光盘；激光唱片",
        "en": "Compact Disc",
    },
    "cv": {
        "us": "/ˌsiːˈviː/",
        "uk": "/ˌsiːˈviː/",
        "pos": "n.",
        "zh": "个人简历（Curriculum Vitae）",
        "en": "Curriculum Vitae; a summary of education and work experience",
    },
    "dj": {
        "us": "/ˌdiːˈdʒeɪ/",
        "uk": "/ˌdiːˈdʒeɪ/",
        "pos": "n.",
        "zh": "唱片骑师；电台音乐主持人",
        "en": "Disc Jockey; a person who introduces and plays recorded music",
    },
    "dvd": {
        "us": "/ˌdiːviːˈdiː/",
        "uk": "/ˌdiːviːˈdiː/",
        "pos": "n.",
        "zh": "数字光盘（DVD）",
        "en": "Digital Versatile Disc",
    },
    "app": {
        "us": "/æp/",
        "uk": "/æp/",
        "pos": "n.",
        "zh": "应用程序；手机软件",
        "en": "a software application, especially for a smartphone or tablet",
    },
    "dna": {
        "us": "/ˌdiːenˈeɪ/",
        "uk": "/ˌdiːenˈeɪ/",
        "pos": "n.",
        "zh": "脱氧核糖核酸（DNA）",
        "en": "deoxyribonucleic acid; the molecule carrying genetic information",
    },
    "pa": {
        "us": "/pɑː/",
        "uk": "/pɑː/",
        "pos": "n.",
        "zh": "爸爸；扩音系统",
        "en": "informal word for father; or Public Address (sound) system",
    },
    "on": {
        "us": "/ɑːn/",
        "uk": "/ɒn/",
        "pos": "prep.",
        "zh": "在……上；关于；继续；开着",
        "en": "supported by or touching a surface; continuing or operating",
    },
    "can": {
        "us": "/kæn; kən/",
        "uk": "/kæn; kən/",
        "pos": "modal v.",
        "zh": "能；能够；可以（名词义：罐头）",
        "en": "used to express ability, possibility, or permission",
    },
    "may": {
        "us": "/meɪ/",
        "uk": "/meɪ/",
        "pos": "modal v.",
        "zh": "可能；可以（大写 May 表五月）",
        "en": "used to express possibility or ask/give permission",
    },
    "say": {
        "us": "/seɪ/",
        "uk": "/seɪ/",
        "pos": "v.",
        "zh": "说；讲；表达",
        "en": "to speak words to express a thought, opinion, or fact",
    },
    "try": {
        "us": "/traɪ/",
        "uk": "/traɪ/",
        "pos": "v.",
        "zh": "尝试；努力；试验",
        "en": "to make an attempt or effort to do something",
    },
    "way": {
        "us": "/weɪ/",
        "uk": "/weɪ/",
        "pos": "n.",
        "zh": "方法；方式；道路；方向",
        "en": "a method, style, manner, or route for doing or going somewhere",
    },
    "go": {
        "us": "/ɡoʊ/",
        "uk": "/ɡəʊ/",
        "pos": "v.",
        "zh": "去；走；变得；进行",
        "en": "to move or travel from one place to another",
    },
}


def main() -> None:
    for p in sorted((ROOT / "vocab").glob("dict_*.json")):
        data: dict = json.loads(p.read_text(encoding="utf-8"))
        updated = 0
        for k, fix in CORE_DICT_FIXES.items():
            if k not in data:
                continue
            entry = data[k]
            if fix.get("us"):
                entry["us"] = fix["us"]
            if fix.get("uk"):
                entry["uk"] = fix["uk"]
            senses = entry.get("senses") or []
            if senses:
                s0 = dict(senses[0])
                if fix.get("pos"):
                    s0["pos"] = fix["pos"]
                s0["zh"] = fix["zh"]
                if fix.get("en"):
                    s0["en"] = fix["en"]
                if fix.get("us"):
                    s0["us"] = fix["us"]
                if fix.get("uk"):
                    s0["uk"] = fix["uk"]
                entry["senses"] = [s0] + senses[1:]
            else:
                entry["senses"] = [dict(fix)]
            updated += 1
        p.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print(f"{p.name:28s}: patched {updated:2d} core entries")


if __name__ == "__main__":
    main()
