#!/usr/bin/env python3
"""
Merge Kaikki.org modern Wiktionary subset (/tmp/kaikki_subset.json) into all
5 standard vocab/dict_*.json files (preserving curated heteronyms, closed-class
function words, core short words, and irregular_verbs 3-form data).

v2 improvements after full corpus audit:
  - Strict guard against cross-ref/stub/trailing-punct/NSFW senses
  - Only reuse an old example if it semantically matches the chosen Kaikki sense
    (prevents mismatched examples like 'found' = 'start an institution' + 'found $20 in the street')
  - Keep clean baseline HEAD sense whenever Kaikki lacks a usable modern sense for a POS
  - Protect strong IPA for short/closed-class words (avoid weak schwa forms like /ən/ for 'in')
  - Automatic irregular verb inflection cross-references (e.g. saw -> 亦为 see 的过去式)
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from pipeline.heteronyms import HETERONYMS
from pipeline.patch_dict_core_words import CORE_DICT_FIXES
from pipeline.patch_dict_quality import ALL_FIXES
from pipeline.patch_learner_senses import EXTRA_FUNC_SENSES, LEARNER_FIRST_SENSES

KAIKKI_SUBSET = Path("/tmp/kaikki_subset.json")
IPA_US_PATH = Path("/tmp/ipa_en_US.txt")
IPA_UK_PATH = Path("/tmp/ipa_en_UK.txt")
STD_DECKS = ["compulsory2022", "cet46", "oxford5000_uk", "oxford5000_us", "cefr_j"]
CJK_RE = re.compile(r"[\u4e00-\u9fff]")

BAD_EN_RE = re.compile(
    r"(\b(initialism of|abbreviation of|acronym of|ellipsis of|alternative letter-case form of|"
    r"alternative spelling of|alternative form of|misspelling of|clipping of|terms relating to|"
    r"nato phonetic|icao phonetic|phonetic alphabet|cryptocoin|cryptocurrenc|"
    r"see the note under)\b|;\s*e\.g\.,|\bSee\s+\w+\s+and\b|^See\s+[\w\s]+\.?$)",
    re.I,
)

WEAK_IPA_GUARD = {"in", "on", "at", "of", "to", "for", "from", "by", "as", "an", "a", "the", "and", "or", "but", "be", "is", "are", "was", "were", "that", "this", "do"}
IPA_OVERRIDES: dict[str, tuple[str, str]] = {
    "do": ("/duː/", "/duː/"),
    "come": ("/kʌm/", "/kʌm/"),
    "have": ("/hæv/", "/hæv/"),
}
NARROW_IPA_RE = re.compile(r"[\u031a\u031f\u031e\u032f\u02b0\u026b\u0250\u032a\u0318\u0319\u0320\u0330\u0303]|\(r\)|\(ː\)")

STOP_WORDS = {
    "the", "and", "for", "with", "from", "that", "this", "into", "onto",
    "some", "any", "one", "two", "used", "make", "have", "has", "very",
    "more", "most", "such", "also", "other", "than", "then", "when", "where",
    "who", "whom", "which", "what", "will", "would", "can", "could", "not",
    "its", "his", "her", "their", "our", "your", "are", "was", "were", "been",
    "being", "about", "over", "under", "between", "through", "like", "someone",
    "something", "person", "thing", "act", "process", "state", "quality",
}

# High-value learner overrides for words where even Wiktionary's top sense ordering
# benefits from curated modern multi-sense priority.
CURATED_MULTI_SENSES: dict[str, dict] = {
    "tip": {
        "us": "/tɪp/",
        "uk": "/tɪp/",
        "senses": [
            {"pos": "n.", "zh": "小费；赏金", "en": "a small extra sum of money given for good service", "ex": "Always leave a tip for good service at a restaurant.", "ex_zh": "在餐厅遇到好服务时记得留点小费。"},
            {"pos": "n.", "zh": "建议；提示；窍门", "en": "a useful piece of advice or practical hint", "ex": "Thanks for the helpful travel tip.", "ex_zh": "谢谢你提供的实用旅行建议。"},
            {"pos": "n.", "zh": "尖端；末端", "en": "the pointed or extreme end of something", "ex": "The word is on the tip of my tongue.", "ex_zh": "那个词就在我嘴边。"},
            {"pos": "v.", "zh": "给小费；倾斜", "en": "to give a tip to someone, or tilt slightly", "ex": "We tipped the waiter fifteen percent.", "ex_zh": "我们给了服务员百分之十五的小费。"},
        ],
    },
    "gay": {
        "us": "/ɡeɪ/",
        "uk": "/ɡeɪ/",
        "senses": [
            {"pos": "adj.", "zh": "同性恋的；同志的", "en": "sexually or romantically attracted to people of the same sex", "ex": "He is openly gay and supports LGBTQ rights.", "ex_zh": "他公开自己的同性恋身份并支持平权。"},
            {"pos": "adj.", "zh": "欢快的；鲜艳的（旧义）", "en": "happy, lively, or bright (dated/traditional sense)", "ex": "The hall was decorated in gay colors for the festival.", "ex_zh": "大厅为节日装饰上了鲜艳的色彩。"},
        ],
    },
    "saw": {
        "us": "/sɔː/",
        "uk": "/sɔː/",
        "senses": [
            {"pos": "v.", "zh": "看见（see 的过去式）", "en": "simple past tense of 'see' (perceived with the eyes)", "ex": "I saw him at the station a few days ago.", "ex_zh": "几天前我在车站看见了他。"},
            {"pos": "n.", "zh": "锯；锯子（亦作格言）", "en": "a toothed hand or power tool used for cutting wood or metal", "ex": "He used a sharp saw to cut the wooden plank.", "ex_zh": "他用锋利的锯子锯开了木板。"},
            {"pos": "v.", "zh": "锯；锯开（不规则：sawed / sawn）", "en": "to cut wood or another hard material with a saw", "ex": "They sawed the fallen branch into firewood.", "ex_zh": "他们把断枝锯成了柴火。"},
        ],
    },
    "deposit": {
        "us": "/dɪˈpɑːzɪt/",
        "uk": "/dɪˈpɒzɪt/",
        "senses": [
            {"pos": "n.", "zh": "存款；押金；订金", "en": "money paid in advance as part of a payment, or money put into a bank account", "ex": "You need to pay a security deposit when renting an apartment.", "ex_zh": "租房时需要支付一笔押金。"},
            {"pos": "v.", "zh": "存钱；放置；沉淀", "en": "to put money into a bank account, or place something down", "ex": "She deposits part of her salary every month.", "ex_zh": "她每个月会把一部分工资存进银行。"},
            {"pos": "n.", "zh": "沉积物；矿床", "en": "a layer of rock, sand, or mineral left naturally over time", "ex": "Rich mineral deposits were found in the valley.", "ex_zh": "山谷里发现了丰富的矿床。"},
        ],
    },
    "bank": {
        "us": "/bæŋk/",
        "uk": "/bæŋk/",
        "senses": [
            {"pos": "n.", "zh": "银行；金融机构", "en": "a financial institution where people keep, borrow, or transfer money", "ex": "I need to visit the bank before it closes.", "ex_zh": "我得在银行关门前去一趟。"},
            {"pos": "n.", "zh": "河岸；岸边", "en": "the sloping land along the edge of a river or lake", "ex": "We had a picnic on the grassy river bank.", "ex_zh": "我们在青草茵茵的河岸边野餐。"},
            {"pos": "v.", "zh": "存钱；与银行往来", "en": "to keep money in or do business with a bank", "ex": "Most customers bank online nowadays.", "ex_zh": "现在大多数客户都在网上办理银行业务。"},
        ],
    },
    "charge": {
        "us": "/tʃɑːrdʒ/",
        "uk": "/tʃɑːdʒ/",
        "senses": [
            {"pos": "n.", "zh": "费用；收费", "en": "an amount of money asked for goods or a service", "ex": "There is no extra charge for delivery.", "ex_zh": "送货不另收费用。"},
            {"pos": "v.", "zh": "收费；充电；指控", "en": "to ask a price, supply electrical power, or formally accuse someone", "ex": "I forgot to charge my phone last night.", "ex_zh": "我昨晚忘了给手机充电。"},
            {"pos": "n.", "zh": "指控；负责（in charge）", "en": "a formal accusation of a crime, or responsibility for someone/something", "ex": "He is in charge of the design team.", "ex_zh": "他负责管理设计团队。"},
        ],
    },
    "match": {
        "us": "/mætʃ/",
        "uk": "/mætʃ/",
        "senses": [
            {"pos": "n.", "zh": "比赛；竞赛", "en": "a sports contest or game between two players or teams", "ex": "I always get nervous right before a match.", "ex_zh": "比赛开始前我总是很紧张。"},
            {"pos": "v.", "zh": "匹配；相配；匹敌", "en": "to go well together or be equal/identical to something", "ex": "Your scarf matches your coat nicely.", "ex_zh": "你的围巾和大衣很搭。"},
            {"pos": "n.", "zh": "火柴；对手", "en": "a small wooden stick that produces flame when struck", "ex": "She struck a match to light the candle.", "ex_zh": "她划了一根火柴点亮蜡烛。"},
        ],
    },
    "interest": {
        "us": "/ˈɪntrəst/",
        "uk": "/ˈɪntrəst/",
        "senses": [
            {"pos": "n.", "zh": "兴趣；关注", "en": "a feeling of wanting to learn about or do something", "ex": "She showed great interest in photography.", "ex_zh": "她对摄影表现出了极大的兴趣。"},
            {"pos": "n.", "zh": "利息；利益", "en": "money paid regularly for borrowing or saving money; a stake/benefit", "ex": "Banks charge higher interest on risky loans.", "ex_zh": "银行对高风险贷款收取更高的利息。"},
            {"pos": "v.", "zh": "使感兴趣", "en": "to attract someone's curiosity or attention", "ex": "Modern architecture really interests him.", "ex_zh": "现代建筑真的很吸引他。"},
        ],
    },
    "date": {
        "us": "/deɪt/",
        "uk": "/deɪt/",
        "senses": [
            {"pos": "n.", "zh": "日期；日子", "en": "a specific day of a month or year", "ex": "What is the date of the next meeting?", "ex_zh": "下次会议是什么日期？"},
            {"pos": "n.", "zh": "约会；约会对象", "en": "a romantic or social meeting planned with someone", "ex": "She dressed up nicely for her dinner date.", "ex_zh": "她为晚餐约会精心打扮了一番。"},
            {"pos": "v.", "zh": "约会；注明日期；追溯到", "en": "to go out romantically with someone, or belong to a past time", "ex": "They started dating two years ago.", "ex_zh": "他们两年前开始约会。"},
        ],
    },
    "spring": {
        "us": "/sprɪŋ/",
        "uk": "/sprɪŋ/",
        "senses": [
            {"pos": "n.", "zh": "春天；春季", "en": "the season between winter and summer when plants begin to grow", "ex": "Cherry blossoms bloom in early spring.", "ex_zh": "樱花在初春绽放。"},
            {"pos": "n.", "zh": "弹簧；泉水", "en": "a coiled metal wire that bounces back; a natural source of underground water", "ex": "The village gets fresh water from a mountain spring.", "ex_zh": "村里从山泉获取淡水。"},
            {"pos": "v.", "zh": "跳；弹起；涌现（不规则：sprang / sprung）", "en": "to leap or move suddenly upward or forward", "ex": "The cat sprang swiftly onto the wall.", "ex_zh": "猫敏捷地跳上了墙。"},
        ],
    },
    "waste": {
        "us": "/weɪst/",
        "uk": "/weɪst/",
        "senses": [
            {"pos": "v.", "zh": "浪费；挥霍", "en": "to use or spend money, time, or resources carelessly or without good result", "ex": "Don't waste your time worrying about things you cannot change.", "ex_zh": "别把时间浪费在无法改变的事情上。"},
            {"pos": "n.", "zh": "浪费；废物；垃圾", "en": "unwanted or unusable material; or an ineffective use of time or money", "ex": "That meeting was a complete waste of time.", "ex_zh": "那次会议完全是在浪费时间。"},
            {"pos": "adj.", "zh": "废弃的；无用的", "en": "no longer needed or useful; discarded", "ex": "Recycle waste paper instead of throwing it away.", "ex_zh": "回收废纸，不要随便扔掉。"},
        ],
    },
    "stool": {
        "us": "/stuːl/",
        "uk": "/stuːl/",
        "senses": [
            {"pos": "n.", "zh": "凳子；高脚凳", "en": "a seat for one person without a back or armrests", "ex": "He pulled up a wooden stool next to the counter.", "ex_zh": "他在吧台旁拉过一张木凳坐下。"},
            {"pos": "n.", "zh": "粪便（医学义）", "en": "solid bodily waste; feces (medical context)", "ex": "The doctor asked for a stool sample for testing.", "ex_zh": "医生要求留取一份粪便样本进行化验。"},
        ],
    },
    "ad": {
        "us": "/æd/",
        "uk": "/æd/",
        "senses": [
            {"pos": "n.", "zh": "广告（advertisement 的简称）", "en": "a short notice or promotion advertising a product, service, or job", "ex": "I saw an ad for a great apartment near the park.", "ex_zh": "我看到一则公园附近好房源的广告。"},
        ],
    },
    "in": {
        "us": "/ɪn/",
        "uk": "/ɪn/",
        "senses": [
            {"pos": "prep.", "zh": "在……里面；在……期间；穿着", "en": "inside a place, container, or period of time", "ex": "The keys are in my coat pocket.", "ex_zh": "钥匙在我的外套口袋里。"},
            {"pos": "adv.", "zh": "进入；在里面；在家", "en": "to or toward the inside of a place", "ex": "Come in and have a seat.", "ex_zh": "进来坐吧。"},
        ],
    },
    "coin": {
        "us": "/kɔɪn/",
        "uk": "/kɔɪn/",
        "senses": [
            {"pos": "n.", "zh": "硬币；钱币", "en": "a small flat round piece of metal used as money", "ex": "He dropped a coin into the vending machine.", "ex_zh": "他往自动售货机里投了一枚硬币。"},
            {"pos": "v.", "zh": "创造（新词）；铸造", "en": "to invent a new word or phrase, or make metal coins", "ex": "She coined the phrase that everyone uses now.", "ex_zh": "这个大家现在都在用的词是她发明的。"},
        ],
    },
    "cat": {
        "us": "/kæt/",
        "uk": "/kæt/",
        "senses": [
            {"pos": "n.", "zh": "猫；猫科动物", "en": "a small domesticated carnivorous mammal with soft fur, kept as a pet", "ex": "Our cat loves sleeping in the warm sunlight.", "ex_zh": "我们家的猫喜欢在温暖的阳光下睡觉。"},
        ],
    },
    "india": {
        "us": "/ˈɪndiə/",
        "uk": "/ˈɪndiə/",
        "senses": [
            {"pos": "n.", "zh": "印度（南亚国家）", "en": "a large country in South Asia", "ex": "Mumbai is the largest city in India.", "ex_zh": "孟买是印度最大的城市。"},
        ],
    },
    "november": {
        "us": "/noʊˈvɛmbər/",
        "uk": "/nəʊˈvɛmbə/",
        "senses": [
            {"pos": "n.", "zh": "十一月", "en": "the eleventh month of the year, after October and before December", "ex": "The weather turns cold in late November.", "ex_zh": "十一月下旬天气变冷了。"},
        ],
    },
    "kilo": {
        "us": "/ˈkiːloʊ/",
        "uk": "/ˈkiːləʊ/",
        "senses": [
            {"pos": "n.", "zh": "千克；公斤（kilogram 的简称）", "en": "a kilogram (1,000 grams), a metric unit of mass", "ex": "Please give me two kilos of apples.", "ex_zh": "请给我两公斤苹果。"},
        ],
    },
    "book": {
        "us": "/bʊk/",
        "uk": "/bʊk/",
        "senses": [
            {"pos": "n.", "zh": "书；书籍", "en": "a written or printed work consisting of pages bound together", "ex": "She opened the book to page 37 and began to read aloud.", "ex_zh": "她把书翻到第 37 页并开始朗读。"},
            {"pos": "v.", "zh": "预订；预约", "en": "to reserve a ticket, room, table, or seat in advance", "ex": "I want to book a hotel room for tomorrow night.", "ex_zh": "我想预订明晚的酒店房间。"},
        ],
    },
    "set": {
        "us": "/sɛt/",
        "uk": "/sɛt/",
        "senses": [
            {"pos": "v.", "zh": "放置；设置；设定", "en": "to put something in a place, or adjust a device or target to a value", "ex": "Please set your alarm for seven o'clock.", "ex_zh": "请把你的闹钟定在七点。"},
            {"pos": "n.", "zh": "一套；一组；设备", "en": "a group of things that belong together or are used together", "ex": "I bought a new set of kitchen knives.", "ex_zh": "我买了一套新的厨房刀具。"},
            {"pos": "adj.", "zh": "固定的；准备好的", "en": "fixed, established, or ready to do something", "ex": "Are you all set for the trip tomorrow?", "ex_zh": "你明天的旅行都准备好了吗？"},
        ],
    },
    "fair": {
        "us": "/fɛr/",
        "uk": "/fɛə/",
        "senses": [
            {"pos": "adj.", "zh": "公平的；合理的", "en": "treating people equally and following the rules without bias", "ex": "Everyone deserves a fair chance to succeed.", "ex_zh": "每个人都应该获得公平的成功机会。"},
            {"pos": "adj.", "zh": "（皮肤、头发）白皙的；（天气）晴朗的", "en": "light in color; or pleasant and clear (of weather)", "ex": "She had fair hair and blue eyes.", "ex_zh": "她有一头浅色头发和一双蓝眼睛。"},
            {"pos": "n.", "zh": "集市；展览会", "en": "a public event with games, stalls, or exhibits", "ex": "We spent the afternoon at the local book fair.", "ex_zh": "我们在当地书展度过了一下午。"},
        ],
    },
    "run": {
        "us": "/rʌn/",
        "uk": "/rʌn/",
        "senses": [
            {"pos": "v.", "zh": "跑；奔跑；经营；运行", "en": "to move quickly on foot; to manage a business; or to operate (a machine/program)", "ex": "She runs five kilometers every morning before work.", "ex_zh": "她每天上班前跑五公里。"},
            {"pos": "n.", "zh": "跑步；一段旅程；连续", "en": "an act of running, or a continuous period of something", "ex": "I just got back from my morning run.", "ex_zh": "我刚晨跑回来。"},
        ],
    },
    "gas": {
        "us": "/ɡæs/",
        "uk": "/ɡæs/",
        "senses": [
            {"pos": "n.", "zh": "气体", "en": "a substance like air that is neither solid nor liquid and spreads to fill its container", "ex": "A lot of gas had escaped from the cylinder.", "ex_zh": "大量气体从钢瓶里泄漏了出来。"},
            {"pos": "n.", "zh": "燃气；煤气；瓦斯", "en": "a flammable gas burned as fuel for cooking, heating, or generating electricity", "ex": "Gas-fired power stations have largely replaced coal-burning ones.", "ex_zh": "燃气发电站已在很大程度上取代了燃煤电站。"},
            {"pos": "n.", "zh": "汽油（美式，gasoline 的简称）", "en": "liquid fuel used in cars and motor vehicles (US English; UK: petrol)", "ex": "We need to stop and get some gas before getting on the highway.", "ex_zh": "上高速前我们得停下来加点油。"},
        ],
    },
}


def load_ipa_dict(path: Path) -> dict[str, str]:
    """Load clean phonemic IPA map from open-dict-data/ipa-dict TSV (`word\t/ipa1/, /ipa2/`)."""
    out: dict[str, str] = {}
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        if "\t" not in line:
            continue
        word, raw_ipas = line.split("\t", 1)
        wl = word.strip().lower()
        if not wl:
            continue
        first = raw_ipas.split(",", 1)[0].strip()
        if first.startswith("/") and first.endswith("/"):
            # Normalize eSpeak/CMU symbols to clean textbook learner IPA
            first = (
                first.replace("\u0361", "")
                .replace("\u035c", "")
                .replace("\u0303", "")
                .replace("ɹ", "r")
                .replace("ɫ", "l")
                .replace("ɬ", "l")
                .replace("ɐ", "ə")
                .replace("ʲ", "")
            )
            # Distinguish stressed /ɜːr/ (work, first, occur) vs unstressed /ər/ (water, better, actor)
            def _fix_rhotic(s: str) -> str:
                parts = re.split(r"([ˈˌ])", s)
                out_p = []
                in_stress = False
                for pt in parts:
                    if pt in ("ˈ", "ˌ"):
                        in_stress = True
                        out_p.append(pt)
                        continue
                    if "ɝ" in pt:
                        if in_stress:
                            # Only the FIRST vowel after ˈ is stressed; any later ɝ is unstressed
                            chars = []
                            seen_v = False
                            for ch in pt:
                                if ch == "ɝ":
                                    chars.append("ər" if seen_v else "ɜːr")
                                    seen_v = True
                                else:
                                    chars.append(ch)
                                    if ch in "aeiouæɑɒɔəɛɜɪʊʌ":
                                        seen_v = True
                            out_p.append("".join(chars))
                        else:
                            out_p.append(pt.replace("ɝ", "ər"))
                    else:
                        out_p.append(pt)
                    if pt:
                        in_stress = False
                return "".join(out_p)
            if "ɝ" in first:
                first = _fix_rhotic(first)
            out[wl] = first
    return out


def content_tokens(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-z]{3,}", (text or "").lower()) if t not in STOP_WORDS}


def build_irr_reverse_map() -> dict[str, list[str]]:
    """Map inflected past/pp forms (e.g. 'saw', 'rose', 'found', 'left', 'ground') -> ['亦为 see 的过去式']."""
    irr = json.loads((ROOT / "vocab/irregular_verbs.json").read_text(encoding="utf-8"))
    rev: dict[str, list[str]] = {}
    for r in irr:
        base = r["word"].lower()
        past_forms = [x.strip().lower() for x in (r.get("irr_past") or "").split("/") if x.strip() and x.strip() not in ("—", "-", base)]
        pp_forms = [x.strip().lower() for x in (r.get("irr_pp") or "").split("/") if x.strip() and x.strip() not in ("—", "-", base)]
        for fl in past_forms:
            if fl in pp_forms:
                msg = f"亦为 {base} 的过去式/过去分词"
            else:
                msg = f"亦为 {base} 的过去式"
            if msg not in rev.setdefault(fl, []):
                rev[fl].append(msg)
        for fl in pp_forms:
            if fl not in past_forms:
                msg = f"亦为 {base} 的过去分词"
                if msg not in rev.setdefault(fl, []):
                    rev[fl].append(msg)
    return rev


def build_entry_from_kaikki(
    wl: str,
    deck_pos: list[str],
    existing: dict,
    k_ent: dict,
    irr_rev: dict[str, list[str]],
    ipa_us_map: dict[str, str],
    ipa_uk_map: dict[str, str],
) -> dict:
    ex_senses = existing.get("senses") or []
    old_by_pos: dict[str, dict] = {}
    for s in ex_senses:
        sp = (s.get("pos") or "").strip().lower()
        if sp and sp not in old_by_pos:
            old_by_pos[sp] = s

    by_pos: dict[str, list[dict]] = k_ent.get("by_pos") or {}
    target_pos = [p for p in deck_pos if p in ("n.", "v.", "adj.", "adv.", "prep.", "pron.", "conj.", "other")]
    if not target_pos:
        target_pos = list(by_pos.keys())[:2] or ["other"]

    new_senses: list[dict] = []
    max_total = 4
    for idx_p, p in enumerate(target_pos):
        if len(new_senses) >= max_total:
            break

        # Closed-class function words handled by EXTRA_FUNC_SENSES
        if wl in EXTRA_FUNC_SENSES and p in ("prep.", "pron.", "conj."):
            extra_match = next((s for s in EXTRA_FUNC_SENSES[wl] if s["pos"].lower() == p), None)
            if extra_match:
                new_senses.append(dict(extra_match))
                continue

        k_list = by_pos.get(p) or []
        old_sn = old_by_pos.get(p)
        old_zh = (old_sn.get("zh") if old_sn else "") or ""
        old_en = (old_sn.get("en") if old_sn else "") or ""
        old_ex = (old_sn.get("ex") if old_sn else "") or ""
        old_ex_zh = (old_sn.get("ex_zh") if old_sn else "") or ""

        # Allow 2 senses for primary POS when word has <=2 POS tags
        take_n = 2 if (idx_p == 0 and len(target_pos) <= 2) else 1
        added_for_pos = 0
        for ks in k_list:
            if added_for_pos >= take_n or len(new_senses) >= max_total:
                break
            en_txt = (ks.get("en") or "").strip().rstrip(",;:")
            if not en_txt or len(en_txt) < 6 or CJK_RE.search(en_txt):
                continue
            if BAD_EN_RE.search(en_txt) or en_txt.endswith(("(", ":")):
                continue

            zh_txt = (ks.get("zh") or "").strip()
            if not zh_txt:
                zh_txt = old_zh
            if not zh_txt and ex_senses and idx_p == 0 and added_for_pos == 0:
                zh_txt = ex_senses[0].get("zh", "")
            if not zh_txt:
                continue

            # Avoid duplicate (pos, zh) pills: if same (pos, zh) already added, prefer the one with an example
            dup_idx = next(
                (i for i, existing_sn in enumerate(new_senses) if (existing_sn.get("pos") or "").lower() == p and (existing_sn.get("zh") or "").strip() == zh_txt),
                -1,
            )
            k_ex = (ks.get("ex") or "").strip()
            if dup_idx >= 0:
                if k_ex and not new_senses[dup_idx].get("ex"):
                    new_senses[dup_idx] = {"pos": p, "zh": zh_txt, "en": en_txt, "ex": k_ex}
                continue

            sn: dict = {"pos": p, "zh": zh_txt, "en": en_txt}
            if k_ex:
                sn["ex"] = k_ex
            elif added_for_pos == 0 and old_ex and wl not in irr_rev:
                # Only reuse old example if it actually matches this Kaikki sense!
                if content_tokens(en_txt) & content_tokens(old_en):
                    sn["ex"] = old_ex
                    if old_ex_zh:
                        sn["ex_zh"] = old_ex_zh
            new_senses.append(sn)
            added_for_pos += 1

        # If Kaikki had no usable clean sense for this POS, keep the clean baseline HEAD sense
        if added_for_pos == 0 and old_sn and old_sn.get("en"):
            new_senses.append(dict(old_sn))

    if not new_senses:
        new_senses = [dict(s) for s in ex_senses]

    # Attach reverse irregular verb inflection note (e.g. rose -> 亦为 rise 的过去式)
    if wl in irr_rev and new_senses:
        rev_note = "；".join(irr_rev[wl][:2])
        zh0 = new_senses[0].get("zh") or ""
        if rev_note not in zh0 and "的过去" not in zh0:
            new_senses[0]["zh"] = f"{zh0}（{rev_note}）"

    # Prefer clean textbook phonemic IPA from open-dict-data/ipa-dict over Wiktionary narrow/dialect entries
    old_us = (existing.get("us") or "").strip()
    old_uk = (existing.get("uk") or "").strip()
    k_us = (k_ent.get("us") or "").strip()
    k_uk = (k_ent.get("uk") or "").strip()
    if NARROW_IPA_RE.search(k_us):
        k_us = ""
    if NARROW_IPA_RE.search(k_uk):
        k_uk = ""

    if wl in IPA_OVERRIDES:
        us_ipa, uk_ipa = IPA_OVERRIDES[wl]
    elif wl in WEAK_IPA_GUARD and old_us and old_uk:
        us_ipa, uk_ipa = old_us, old_uk
    else:
        us_ipa = ipa_us_map.get(wl) or k_us or old_us
        uk_ipa = ipa_uk_map.get(wl) or k_uk or old_uk

    out: dict = {"senses": new_senses}
    if us_ipa:
        out["us"] = us_ipa
    if uk_ipa:
        out["uk"] = uk_ipa
    return out


def main() -> None:
    if not KAIKKI_SUBSET.exists():
        print(f"ERROR: {KAIKKI_SUBSET} not found. Run pipeline/fetch_kaikki_subset.py first.")
        sys.exit(1)

    kaikki: dict = json.loads(KAIKKI_SUBSET.read_text(encoding="utf-8"))
    ipa_us_map = load_ipa_dict(IPA_US_PATH)
    ipa_uk_map = load_ipa_dict(IPA_UK_PATH)
    irr_rev = build_irr_reverse_map()
    print(
        f"Loaded Kaikki subset: {len(kaikki):,} words | "
        f"ipa-dict US={len(ipa_us_map):,} UK={len(ipa_uk_map):,} | "
        f"reverse irregular forms: {len(irr_rev)}"
    )

    for dn in STD_DECKS:
        deck_recs = json.loads((ROOT / f"vocab/{dn}.json").read_text(encoding="utf-8"))
        deck_pos_map = {r["word"].lower(): (r.get("pos") or []) for r in deck_recs}
        dict_path = ROOT / f"vocab/dict_{dn}.json"
        dct: dict = json.loads(dict_path.read_text(encoding="utf-8"))

        upgraded = 0
        dual_ipa = 0
        preserved_curated = 0

        for wl, existing in list(dct.items()):
            # 1. Curated multi-sense learner overrides
            if wl in CURATED_MULTI_SENSES:
                cur = CURATED_MULTI_SENSES[wl]
                dct[wl] = {"us": cur["us"], "uk": cur["uk"], "senses": [dict(s) for s in cur["senses"]]}
                preserved_curated += 1
                continue

            # 2. Preserve curated heteronyms (with their double-underscore audio slugs)
            if wl in HETERONYMS:
                preserved_curated += 1
                continue

            # 3. Preserve curated core short words & closed-class function words (with dual IPA)
            if wl in ALL_FIXES or wl in CORE_DICT_FIXES or wl in LEARNER_FIRST_SENSES:
                if wl in irr_rev and existing.get("senses"):
                    rev_note = "；".join(irr_rev[wl][:2])
                    zh0 = existing["senses"][0].get("zh") or ""
                    if "的过去" not in zh0:
                        existing["senses"][0]["zh"] = f"{zh0}（{rev_note}）"
                preserved_curated += 1
                continue

            # 4. Upgrade from Kaikki v2 subset + clean ipa-dict
            k_ent = kaikki.get(wl)
            if k_ent and (k_ent.get("by_pos") or k_ent.get("us") or k_ent.get("uk")):
                dct[wl] = build_entry_from_kaikki(wl, deck_pos_map.get(wl) or [], existing, k_ent, irr_rev, ipa_us_map, ipa_uk_map)
                upgraded += 1
                if dct[wl].get("us") and dct[wl].get("uk") and dct[wl]["us"] != dct[wl]["uk"]:
                    dual_ipa += 1
            else:
                if wl not in WEAK_IPA_GUARD:
                    if ipa_us_map.get(wl):
                        existing["us"] = ipa_us_map[wl]
                    if ipa_uk_map.get(wl):
                        existing["uk"] = ipa_uk_map[wl]
                if wl in irr_rev and existing.get("senses"):
                    rev_note = "；".join(irr_rev[wl][:2])
                    zh0 = existing["senses"][0].get("zh") or ""
                    if "的过去" not in zh0:
                        existing["senses"][0]["zh"] = f"{zh0}（{rev_note}）"

        dict_path.write_text(json.dumps(dct, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        kb = dict_path.stat().st_size / 1024
        print(f"dict_{dn:16s}.json: upgraded={upgraded:4d} dual_ipa={dual_ipa:4d} curated={preserved_curated:3d} ({kb:.0f} KB)")


if __name__ == "__main__":
    main()