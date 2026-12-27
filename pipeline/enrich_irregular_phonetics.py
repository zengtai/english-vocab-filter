#!/usr/bin/env python3
"""
Enrich vocab/dict_irregular_verbs.json with:
1. Per-form US & UK IPA for all 201 irregular verbs (base, past, pp, and dual variants).
2. Verb-sense phonetic fixes for homographs (tear, wind, read, dove, wound, learned).
3. Optional KeySeki CDN custom audio slugs (e.g. read_past, wound_past, wind_v, tear_v,
   dove_past, learned_past) + safe homophone fallback (red for read_past) so pronunciation
   switches cleanly across tenses.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Complete US/UK IPA table for all inflected irregular verb forms not in dict_*.json
# plus explicit verb-sense overrides for homographs.
# Format: word_lower -> (us_ipa, uk_ipa)
FORM_IPA: dict[str, tuple[str, str]] = {
    # --- Homograph verb-sense overrides ---
    "read_base": ("/riːd/", "/riːd/"),
    "read_past": ("/red/", "/red/"),
    "tear_base": ("/ter/", "/teə(r)/"),
    "wind_base": ("/waɪnd/", "/waɪnd/"),
    "wound_past": ("/waʊnd/", "/waʊnd/"),
    "dove_past": ("/doʊv/", "/dəʊv/"),
    "learned_past": ("/lɜːrnd/", "/lɜːnd/"),
    "lead_base": ("/liːd/", "/liːd/"),
    "sow_base": ("/soʊ/", "/səʊ/"),
    "upset": ("/ʌpˈset/", "/ʌpˈset/"),
    "was": ("/wɑːz/", "/wɒz/"),
    "were": ("/wɜːr/", "/wɜː(r)/"),

    # --- 220 inflected forms + missing base (babysit) ---
    "arisen": ("/əˈrɪzn/", "/əˈrɪzn/"),
    "arose": ("/əˈroʊz/", "/əˈrəʊz/"),
    "ate": ("/eɪt/", "/et/"),
    "awoke": ("/əˈwoʊk/", "/əˈwəʊk/"),
    "awoken": ("/əˈwoʊkən/", "/əˈwəʊkən/"),
    "babysat": ("/ˈbeɪbisæt/", "/ˈbeɪbisæt/"),
    "babysit": ("/ˈbeɪbisɪt/", "/ˈbeɪbisɪt/"),
    "beaten": ("/ˈbiːtn/", "/ˈbiːtn/"),
    "became": ("/bɪˈkeɪm/", "/bɪˈkeɪm/"),
    "began": ("/bɪˈɡæn/", "/bɪˈɡæn/"),
    "begun": ("/bɪˈɡʌn/", "/bɪˈɡʌn/"),
    "bitten": ("/ˈbɪtn/", "/ˈbɪtn/"),
    "bled": ("/bled/", "/bled/"),
    "blew": ("/bluː/", "/bluː/"),
    "blown": ("/bloʊn/", "/bləʊn/"),
    "borne": ("/bɔːrn/", "/bɔːn/"),
    "bought": ("/bɔːt/", "/bɔːt/"),
    "bred": ("/bred/", "/bred/"),
    "brought": ("/brɔːt/", "/brɔːt/"),
    "built": ("/bɪlt/", "/bɪlt/"),
    "burned": ("/bɜːrnd/", "/bɜːnd/"),
    "burnt": ("/bɜːrnt/", "/bɜːnt/"),
    "came": ("/keɪm/", "/keɪm/"),
    "caught": ("/kɔːt/", "/kɔːt/"),
    "chose": ("/tʃoʊz/", "/tʃəʊz/"),
    "chosen": ("/ˈtʃoʊzn/", "/ˈtʃəʊzn/"),
    "clad": ("/klæd/", "/klæd/"),
    "clothed": ("/kloʊðd/", "/kləʊðd/"),
    "clung": ("/klʌŋ/", "/klʌŋ/"),
    "crept": ("/krept/", "/krept/"),
    "dealt": ("/delt/", "/delt/"),
    "dived": ("/daɪvd/", "/daɪvd/"),
    "drank": ("/dræŋk/", "/dræŋk/"),
    "drawn": ("/drɔːn/", "/drɔːn/"),
    "dreamed": ("/driːmd/", "/driːmd/"),
    "dreamt": ("/dremt/", "/dremt/"),
    "drew": ("/druː/", "/druː/"),
    "driven": ("/ˈdrɪvn/", "/ˈdrɪvn/"),
    "drove": ("/droʊv/", "/drəʊv/"),
    "dug": ("/dʌɡ/", "/dʌɡ/"),
    "dwelled": ("/dweld/", "/dweld/"),
    "dwelt": ("/dwelt/", "/dwelt/"),
    "eaten": ("/ˈiːtn/", "/ˈiːtn/"),
    "fed": ("/fed/", "/fed/"),
    "fell": ("/fel/", "/fel/"),
    "felt": ("/felt/", "/felt/"),
    "fled": ("/fled/", "/fled/"),
    "flew": ("/fluː/", "/fluː/"),
    "flown": ("/floʊn/", "/fləʊn/"),
    "flung": ("/flʌŋ/", "/flʌŋ/"),
    "forbade": ("/fərˈbæd/", "/fəˈbæd/"),
    "foresaw": ("/fɔːrˈsɔː/", "/fɔːˈsɔː/"),
    "foreseen": ("/fɔːrˈsiːn/", "/fɔːˈsiːn/"),
    "forgave": ("/fərˈɡeɪv/", "/fəˈɡeɪv/"),
    "forgiven": ("/fərˈɡɪvn/", "/fəˈɡɪvn/"),
    "forgot": ("/fərˈɡɑːt/", "/fəˈɡɒt/"),
    "forgotten": ("/fərˈɡɑːtn/", "/fəˈɡɒtn/"),
    "forsaken": ("/fərˈseɪkən/", "/fəˈseɪkən/"),
    "forsook": ("/fərˈsʊk/", "/fəˈsʊk/"),
    "fought": ("/fɔːt/", "/fɔːt/"),
    "froze": ("/froʊz/", "/frəʊz/"),
    "gave": ("/ɡeɪv/", "/ɡeɪv/"),
    "gone": ("/ɡɔːn/", "/ɡɒn/"),
    "got": ("/ɡɑːt/", "/ɡɒt/"),
    "gotten": ("/ˈɡɑːtn/", "/ˈɡɒtn/"),
    "grew": ("/ɡruː/", "/ɡruː/"),
    "grown": ("/ɡroʊn/", "/ɡrəʊn/"),
    "heard": ("/hɜːrd/", "/hɜːd/"),
    "held": ("/held/", "/held/"),
    "hid": ("/hɪd/", "/hɪd/"),
    "hung": ("/hʌŋ/", "/hʌŋ/"),
    "kept": ("/kept/", "/kept/"),
    "kneeled": ("/niːld/", "/niːld/"),
    "knelt": ("/nelt/", "/nelt/"),
    "knew": ("/nuː/", "/njuː/"),
    "knitted": ("/ˈnɪtɪd/", "/ˈnɪtɪd/"),
    "laid": ("/leɪd/", "/leɪd/"),
    "lain": ("/leɪn/", "/leɪn/"),
    "leaned": ("/liːnd/", "/liːnd/"),
    "leant": ("/lent/", "/lent/"),
    "leaped": ("/liːpt/", "/liːpt/"),
    "leapt": ("/lept/", "/lept/"),
    "learnt": ("/lɜːrnt/", "/lɜːnt/"),
    "led": ("/led/", "/led/"),
    "lent": ("/lent/", "/lent/"),
    "lighted": ("/ˈlaɪtɪd/", "/ˈlaɪtɪd/"),
    "lit": ("/lɪt/", "/lɪt/"),
    "made": ("/meɪd/", "/meɪd/"),
    "meant": ("/ment/", "/ment/"),
    "met": ("/met/", "/met/"),
    "misled": ("/ˌmɪsˈled/", "/ˌmɪsˈled/"),
    "mistook": ("/mɪˈstʊk/", "/mɪˈstʊk/"),
    "misunderstood": ("/ˌmɪsʌndərˈstʊd/", "/ˌmɪsʌndəˈstʊd/"),
    "mowed": ("/moʊd/", "/məʊd/"),
    "mown": ("/moʊn/", "/məʊn/"),
    "outgrew": ("/ˌaʊtˈɡruː/", "/ˌaʊtˈɡruː/"),
    "outgrown": ("/ˌaʊtˈɡroʊn/", "/ˌaʊtˈɡrəʊn/"),
    "overcame": ("/ˌoʊvərˈkeɪm/", "/ˌəʊvəˈkeɪm/"),
    "overdid": ("/ˌoʊvərˈdɪd/", "/ˌəʊvəˈdɪd/"),
    "overdone": ("/ˌoʊvərˈdʌn/", "/ˌəʊvəˈdʌn/"),
    "overheard": ("/ˌoʊvərˈhɜːrd/", "/ˌəʊvəˈhɜːd/"),
    "overridden": ("/ˌoʊvərˈrɪdn/", "/ˌəʊvəˈrɪdn/"),
    "overrode": ("/ˌoʊvərˈroʊd/", "/ˌəʊvəˈrəʊd/"),
    "oversaw": ("/ˌoʊvərˈsɔː/", "/ˌəʊvəˈsɔː/"),
    "overseen": ("/ˌoʊvərˈsiːn/", "/ˌəʊvəˈsiːn/"),
    "overtaken": ("/ˌoʊvərˈteɪkən/", "/ˌəʊvəˈteɪkən/"),
    "overthrew": ("/ˌoʊvərˈθruː/", "/ˌəʊvəˈθruː/"),
    "overthrown": ("/ˌoʊvərˈθroʊn/", "/ˌəʊvəˈθrəʊn/"),
    "overtook": ("/ˌoʊvərˈtʊk/", "/ˌəʊvəˈtʊk/"),
    "proved": ("/pruːvd/", "/pruːvd/"),
    "ran": ("/ræn/", "/ræn/"),
    "rang": ("/ræŋ/", "/ræŋ/"),
    "rebuilt": ("/ˌriːˈbɪlt/", "/ˌriːˈbɪlt/"),
    "redid": ("/ˌriːˈdɪd/", "/ˌriːˈdɪd/"),
    "redone": ("/ˌriːˈdʌn/", "/ˌriːˈdʌn/"),
    "remade": ("/ˌriːˈmeɪd/", "/ˌriːˈmeɪd/"),
    "repaid": ("/rɪˈpeɪd/", "/rɪˈpeɪd/"),
    "retold": ("/ˌriːˈtoʊld/", "/ˌriːˈtəʊld/"),
    "rewritten": ("/ˌriːˈrɪtn/", "/ˌriːˈrɪtn/"),
    "rewrote": ("/ˌriːˈroʊt/", "/ˌriːˈrəʊt/"),
    "ridden": ("/ˈrɪdn/", "/ˈrɪdn/"),
    "risen": ("/ˈrɪzn/", "/ˈrɪzn/"),
    "rode": ("/roʊd/", "/rəʊd/"),
    "rung": ("/rʌŋ/", "/rʌŋ/"),
    "said": ("/sed/", "/sed/"),
    "sang": ("/sæŋ/", "/sæŋ/"),
    "sank": ("/sæŋk/", "/sæŋk/"),
    "sat": ("/sæt/", "/sæt/"),
    "sawed": ("/sɔːd/", "/sɔːd/"),
    "sawn": ("/sɔːn/", "/sɔːn/"),
    "seen": ("/siːn/", "/siːn/"),
    "sent": ("/sent/", "/sent/"),
    "sewed": ("/soʊd/", "/səʊd/"),
    "sewn": ("/soʊn/", "/səʊn/"),
    "shone": ("/ʃoʊn/", "/ʃɒn/"),
    "shook": ("/ʃʊk/", "/ʃʊk/"),
    "showed": ("/ʃoʊd/", "/ʃəʊd/"),
    "shown": ("/ʃoʊn/", "/ʃəʊn/"),
    "shrank": ("/ʃræŋk/", "/ʃræŋk/"),
    "shrunk": ("/ʃrʌŋk/", "/ʃrʌŋk/"),
    "slain": ("/sleɪn/", "/sleɪn/"),
    "slept": ("/slept/", "/slept/"),
    "slew": ("/sluː/", "/sluː/"),
    "slid": ("/slɪd/", "/slɪd/"),
    "slung": ("/slʌŋ/", "/slʌŋ/"),
    "smelled": ("/smeld/", "/smeld/"),
    "smelt": ("/smelt/", "/smelt/"),
    "sold": ("/soʊld/", "/səʊld/"),
    "sought": ("/sɔːt/", "/sɔːt/"),
    "sowed": ("/soʊd/", "/səʊd/"),
    "sown": ("/soʊn/", "/səʊn/"),
    "spat": ("/spæt/", "/spæt/"),
    "sped": ("/sped/", "/sped/"),
    "speeded": ("/ˈspiːdɪd/", "/ˈspiːdɪd/"),
    "spelled": ("/speld/", "/speld/"),
    "spelt": ("/spelt/", "/spelt/"),
    "spent": ("/spent/", "/spent/"),
    "spoiled": ("/spɔɪld/", "/spɔɪld/"),
    "spoilt": ("/spɔɪlt/", "/spɔɪlt/"),
    "spoke": ("/spoʊk/", "/spəʊk/"),
    "sprang": ("/spræŋ/", "/spræŋ/"),
    "sprung": ("/sprʌŋ/", "/sprʌŋ/"),
    "spun": ("/spʌn/", "/spʌn/"),
    "stank": ("/stæŋk/", "/stæŋk/"),
    "stole": ("/stoʊl/", "/stəʊl/"),
    "stolen": ("/ˈstoʊlən/", "/ˈstəʊlən/"),
    "stood": ("/stʊd/", "/stʊd/"),
    "stridden": ("/ˈstrɪdn/", "/ˈstrɪdn/"),
    "striven": ("/ˈstrɪvn/", "/ˈstrɪvn/"),
    "strode": ("/stroʊd/", "/strəʊd/"),
    "strove": ("/stroʊv/", "/strəʊv/"),
    "struck": ("/strʌk/", "/strʌk/"),
    "strung": ("/strʌŋ/", "/strʌŋ/"),
    "stung": ("/stʌŋ/", "/stʌŋ/"),
    "stunk": ("/stʌŋk/", "/stʌŋk/"),
    "sung": ("/sʌŋ/", "/sʌŋ/"),
    "sunk": ("/sʌŋk/", "/sʌŋk/"),
    "swam": ("/swæm/", "/swæm/"),
    "swelled": ("/sweld/", "/sweld/"),
    "swept": ("/swept/", "/swept/"),
    "swore": ("/swɔːr/", "/swɔː(r)/"),
    "sworn": ("/swɔːrn/", "/swɔːn/"),
    "swum": ("/swʌm/", "/swʌm/"),
    "swung": ("/swʌŋ/", "/swʌŋ/"),
    "taken": ("/ˈteɪkən/", "/ˈteɪkən/"),
    "taught": ("/tɔːt/", "/tɔːt/"),
    "threw": ("/θruː/", "/θruː/"),
    "thrown": ("/θroʊn/", "/θrəʊn/"),
    "told": ("/toʊld/", "/təʊld/"),
    "took": ("/tʊk/", "/tʊk/"),
    "tore": ("/tɔːr/", "/tɔː(r)/"),
    "torn": ("/tɔːrn/", "/tɔːn/"),
    "trod": ("/trɑːd/", "/trɒd/"),
    "trodden": ("/ˈtrɑːdn/", "/ˈtrɒdn/"),
    "undergone": ("/ˌʌndərˈɡɔːn/", "/ˌʌndəˈɡɒn/"),
    "underlain": ("/ˌʌndərˈleɪn/", "/ˌʌndəˈleɪn/"),
    "underlay": ("/ˌʌndərˈleɪ/", "/ˌʌndəˈleɪ/"),
    "understood": ("/ˌʌndərˈstʊd/", "/ˌʌndəˈstʊd/"),
    "undertaken": ("/ˌʌndərˈteɪkən/", "/ˌʌndəˈteɪkən/"),
    "undertook": ("/ˌʌndərˈtʊk/", "/ˌʌndəˈtʊk/"),
    "underwent": ("/ˌʌndərˈwent/", "/ˌʌndəˈwent/"),
    "undid": ("/ʌnˈdɪd/", "/ʌnˈdɪd/"),
    "undone": ("/ʌnˈdʌn/", "/ʌnˈdʌn/"),
    "unwound": ("/ʌnˈwaʊnd/", "/ʌnˈwaʊnd/"),
    "upheld": ("/ʌpˈheld/", "/ʌpˈheld/"),
    "went": ("/went/", "/went/"),
    "wept": ("/wept/", "/wept/"),
    "wetted": ("/ˈwetɪd/", "/ˈwetɪd/"),
    "withdrawn": ("/wɪðˈdrɔːn/", "/wɪðˈdrɔːn/"),
    "withdrew": ("/wɪðˈdruː/", "/wɪðˈdruː/"),
    "withheld": ("/wɪðˈheld/", "/wɪðˈheld/"),
    "withstood": ("/wɪðˈstʊd/", "/wɪðˈstʊd/"),
    "woke": ("/woʊk/", "/wəʊk/"),
    "woken": ("/ˈwoʊkən/", "/ˈwəʊkən/"),
    "won": ("/wʌn/", "/wʌn/"),
    "wore": ("/wɔːr/", "/wɔː(r)/"),
    "wove": ("/woʊv/", "/wəʊv/"),
    "woven": ("/ˈwoʊvn/", "/ˈwəʊvn/"),
    "wrote": ("/roʊt/", "/rəʊt/"),
    "wrung": ("/rʌŋ/", "/rʌŋ/"),
}

# Custom KeySeki CDN audio overrides for homograph verb forms whose default
# <word>.mp3 on a general vocabulary CDN would play a different pronunciation.
# Format: (base_lower, tense_key, form_lower) -> (audio_slug, optional_fallback_word)
HOMOGRAPH_AUDIO: dict[tuple[str, str, str], tuple[str, str]] = {
    ("read", "past", "read"): ("read__past", "red"),
    ("read", "pp", "read"): ("read__past", "red"),
    ("wind", "base", "wind"): ("wind__v", ""),
    ("wind", "past", "wound"): ("wound__past", ""),
    ("wind", "pp", "wound"): ("wound__past", ""),
    ("tear", "base", "tear"): ("tear__v", ""),
    ("dive", "past", "dove"): ("dove__past", ""),
    ("learn", "past", "learned"): ("learned__past", ""),
    ("learn", "pp", "learned"): ("learned__past", ""),
}

# Explicit verb-sense IPA override keys for homograph forms
HOMOGRAPH_IPA_KEY: dict[tuple[str, str, str], str] = {
    ("read", "base", "read"): "read_base",
    ("read", "past", "read"): "read_past",
    ("read", "pp", "read"): "read_past",
    ("tear", "base", "tear"): "tear_base",
    ("wind", "base", "wind"): "wind_base",
    ("wind", "past", "wound"): "wound_past",
    ("wind", "pp", "wound"): "wound_past",
    ("dive", "past", "dove"): "dove_past",
    ("learn", "past", "learned"): "learned_past",
    ("learn", "pp", "learned"): "learned_past",
    ("lead", "base", "lead"): "lead_base",
    ("sow", "base", "sow"): "sow_base",
}


# Ensure primary sense (senses[0]) in dict_irregular_verbs.json is always the
# clean modern irregular verb meaning (fixing noun/adj-first, archaic, or truncated ECDICT/WordNet entries).
VERB_SENSE_FIXES: dict[str, dict[str, str]] = {
    "babysit": {"pos": "v.", "zh": "临时照看（小孩）", "en": "to take care of children while their parents are away"},
    "bear": {"pos": "v.", "zh": "承受；承担；忍受（注：被动 be born 表「出生」）", "en": "to carry, support, or endure something difficult"},
    "bid": {"pos": "v.", "zh": "出价；投标；祝愿", "en": "to offer a price at an auction or submit a tender"},
    "break": {"pos": "v.", "zh": "打破；弄坏；中断", "en": "to separate into pieces, crack, or stop working"},
    "breed": {"pos": "v.", "zh": "饲养；培育；繁殖", "en": "to keep animals to produce young, or to reproduce"},
    "can": {"pos": "modal v.", "zh": "能；能够；可以（情态动词）", "en": "used to express ability, possibility, or permission"},
    "catch": {"pos": "v.", "zh": "抓住；赶上；染上（感冒）", "en": "to grab something moving, board transport in time, or get an illness"},
    "deal": {"pos": "v.", "zh": "处理；应付；做生意", "en": "to handle a situation or problem, or do business"},
    "do": {"pos": "v.", "zh": "做；干；完成", "en": "to perform an action, task, or activity"},
    "draw": {"pos": "v.", "zh": "画；拉；吸引", "en": "to make a picture with a pen or pencil, or to pull/attract"},
    "dwell": {"pos": "v.", "zh": "居住；老是想着（dwell on）", "en": "to live in a place, or focus on a thought for too long"},
    "hold": {"pos": "v.", "zh": "握住；拿住；举办", "en": "to grasp or support in your hands, or organize an event"},
    "keep": {"pos": "v.", "zh": "保持；保存；保留", "en": "to continue to have, retain, or remain in a certain state"},
    "lend": {"pos": "v.", "zh": "借出；借给", "en": "to give someone something temporarily expecting it back"},
    "lie": {"pos": "v.", "zh": "躺；平放；位于（表「说谎」时为规则动词 lied）", "en": "to be in or move into a flat horizontal position"},
    "make": {"pos": "v.", "zh": "制作；做；使成为", "en": "to create, build, prepare, or cause something"},
    "may": {"pos": "modal v.", "zh": "可能；可以（情态动词）", "en": "used to express possibility or ask/give permission"},
    "mow": {"pos": "v.", "zh": "修剪（草坪）；割草", "en": "to cut grass using a lawn mower or blade"},
    "must": {"pos": "modal v.", "zh": "必须；一定（情态动词）", "en": "used to express necessity, strong obligation, or certainty"},
    "oversee": {"pos": "v.", "zh": "监督；监管；统筹管理", "en": "to watch over and direct work or operations"},
    "read": {"pos": "v.", "zh": "阅读；朗读（原形 /riːd/，过去式与分词 /red/）", "en": "to look at and understand written words"},
    "retell": {"pos": "v.", "zh": "重述；再讲一遍", "en": "to tell a story again, often in a different way"},
    "ring": {"pos": "v.", "zh": "响铃；按铃；打电话", "en": "to make a clear resonant sound like a bell, or call by phone"},
    "shall": {"pos": "modal v.", "zh": "将要；……好吗（情态动词）", "en": "used to make a suggestion, offer, or express future intent"},
    "stick": {"pos": "v.", "zh": "粘贴；卡住；坚持", "en": "to attach with glue/adhesion, or remain fixed in place"},
    "stink": {"pos": "v.", "zh": "发臭；散发难闻气味", "en": "to have a very strong, unpleasant smell"},
    "take": {"pos": "v.", "zh": "拿；带；乘坐；花费", "en": "to carry, bring, grab, or use transport/time"},
    "tear": {"pos": "v.", "zh": "撕裂；撕破；扯下", "en": "to pull or rip something apart into pieces"},
    "tread": {"pos": "v.", "zh": "踩；踏；小心行走", "en": "to walk or step on something"},
    "unwind": {"pos": "v.", "zh": "放松；解开；展开", "en": "to relax after stress, or uncoil something wound up"},
    "uphold": {"pos": "v.", "zh": "维护；维持（裁决/原则）；坚持", "en": "to support, maintain, or confirm a principle or ruling"},
    "upset": {"pos": "v.", "zh": "使心烦；打乱；弄翻", "en": "to make someone worried/unhappy, or to disrupt a plan"},
    "will": {"pos": "modal v.", "zh": "将；会；愿意（情态动词）", "en": "used to express future tense, willingness, or determination"},
    "wind": {"pos": "v.", "zh": "缠绕；上发条；蜿蜒", "en": "to wrap around, twist, or turn a key/mechanism"},
    "withhold": {"pos": "v.", "zh": "隐瞒；扣留；拒不提供", "en": "to hold back or refuse to give information or something"},
}


def split_variants(s: str) -> list[str]:
    if not s or s.strip() in ("—", "-"):
        return []
    return [x.strip() for x in s.split("/") if x.strip()]


def main() -> None:
    irr_recs = json.loads((ROOT / "vocab/irregular_verbs.json").read_text(encoding="utf-8"))
    dict_path = ROOT / "vocab/dict_irregular_verbs.json"
    dict_data: dict = json.loads(dict_path.read_text(encoding="utf-8"))

    # Collect existing phonetics from all vocab/dict_*.json
    base_phon: dict[str, tuple[str, str]] = {}
    for p in sorted((ROOT / "vocab").glob("dict_*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        for k, v in d.items():
            us = (v.get("us") or "").strip()
            uk = (v.get("uk") or "").strip()
            if us or uk:
                base_phon[k.lower()] = (us or uk, uk or us)

    def lookup_ipa(base_l: str, tense: str, form_l: str) -> tuple[str, str]:
        override_k = HOMOGRAPH_IPA_KEY.get((base_l, tense, form_l))
        if override_k and override_k in FORM_IPA:
            return FORM_IPA[override_k]
        if form_l in FORM_IPA:
            return FORM_IPA[form_l]
        if form_l in base_phon:
            return base_phon[form_l]
        return ("", "")

    missing = []
    audio_overrides_applied = 0

    for rec in irr_recs:
        w = rec["word"]
        wl = w.lower()
        entry = dict_data.get(wl)
        if not entry or "forms" not in entry:
            continue

        # Fix top-level base verb IPA for homographs (e.g. tear, wind, babysit)
        b_us, b_uk = lookup_ipa(wl, "base", wl)
        if b_us:
            entry["us"] = b_us
        if b_uk:
            entry["uk"] = b_uk

        # Fix primary sense when ECDICT put a noun/adj/archaic meaning first
        if wl in VERB_SENSE_FIXES:
            fix = VERB_SENSE_FIXES[wl]
            senses = entry.get("senses") or []
            if senses:
                s0 = dict(senses[0])
                s0["pos"] = fix["pos"]
                s0["zh"] = fix["zh"]
                s0["en"] = fix["en"]
                if b_us:
                    s0["us"] = b_us
                if b_uk:
                    s0["uk"] = b_uk
                # Move previous non-verb sense to senses[1] if it was a heteronym contrast (wind/tear/upset)
                if wl in ("wind", "tear", "upset") and len(senses) > 1:
                    entry["senses"] = [s0, senses[0]]
                else:
                    entry["senses"] = [s0] + senses[1:]
            else:
                entry["senses"] = [dict(fix)]

        if wl == "be":
            tense_variants = {
                "base": ["be"],
                "past_sg": ["was"],
                "past_pl": ["were"],
                "pp": ["been"],
            }
        else:
            tense_variants = {
                "base": [w],
                "past": split_variants(rec.get("irr_past", "")),
                "pp": split_variants(rec.get("irr_pp", "")),
            }

        for tense, variants in tense_variants.items():
            fobj = entry["forms"].get(tense)
            if not fobj or not variants:
                continue

            # Clean previous phonetic/audio keys before re-writing
            for old_k in ("us", "uk", "ipa", "audio", "audioFallback", "audioMap"):
                fobj.pop(old_k, None)

            ipa_map = {}
            audio_map = {}
            fallback_map = {}

            for v in variants:
                vl = v.lower()
                us, uk = lookup_ipa(wl, tense, vl)
                if not us and not uk:
                    missing.append((wl, tense, vl))
                ipa_map[vl] = {"us": us, "uk": uk}

                aud = HOMOGRAPH_AUDIO.get((wl, tense, vl))
                if aud:
                    slug, fb = aud
                    audio_map[vl] = slug
                    if fb:
                        fallback_map[vl] = fb
                    audio_overrides_applied += 1

            first_l = variants[0].lower()
            fobj["us"] = ipa_map[first_l]["us"]
            fobj["uk"] = ipa_map[first_l]["uk"]
            if len(variants) > 1:
                fobj["ipa"] = ipa_map

            if audio_map:
                if len(variants) == 1:
                    fobj["audio"] = audio_map[first_l]
                    if first_l in fallback_map:
                        fobj["audioFallback"] = fallback_map[first_l]
                else:
                    fobj["audioMap"] = audio_map

    dict_path.write_text(json.dumps(dict_data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    size_kb = dict_path.stat().st_size / 1024
    print(f"Enriched {dict_path.name} ({size_kb:.1f} KB)")
    print(f"  Missing IPA count: {len(missing)}")
    if missing:
        print("  Missing:", missing[:20])
    print(f"  Homograph audio rules attached: {audio_overrides_applied}")


if __name__ == "__main__":
    main()
