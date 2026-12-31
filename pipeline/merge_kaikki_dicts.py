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

from pipeline.assign_heteronym_audio import build_heteronym_slug_map
from pipeline.heteronyms import HETERONYMS
from pipeline.patch_dict_core_words import CORE_DICT_FIXES
from pipeline.patch_dict_quality import ALL_FIXES
from pipeline.patch_learner_senses import EXTRA_FUNC_SENSES, LEARNER_FIRST_SENSES

KAIKKI_SUBSET = Path("/tmp/kaikki_subset_full.json")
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
    "around": ("/əˈraʊnd/", "/əˈraʊnd/"),
    "last": ("/læst/", "/lɑːst/"),
    "most": ("/moʊst/", "/məʊst/"),
    "next": ("/nɛkst/", "/nɛkst/"),
    "playground": ("/ˈpleɪˌɡraʊnd/", "/ˈpleɪɡraʊnd/"),
    "thousand": ("/ˈθaʊzənd/", "/ˈθaʊzənd/"),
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
    # ISSUE-05: Learner-friendly A1/A2 & compulsory high-frequency overrides
    "back": {
        "us": "/bæk/",
        "uk": "/bæk/",
        "senses": [
            {"pos": "n.", "zh": "背部；后背；背面", "en": "the rear part of the human body from the neck to the waist, or the side behind something", "ex": "Could you please scratch my back?", "ex_zh": "能帮我挠一下后背吗？"},
            {"pos": "adv.", "zh": "向后；返回；回到原处", "en": "toward the rear, or returning to a previous place or state", "ex": "He gave back the money.", "ex_zh": "他把钱还回去了。"},
            {"pos": "adj.", "zh": "后面的；背面的", "en": "located at or near the rear of something", "ex": "Go in through the back door of the house.", "ex_zh": "从房子的后门进去吧。"},
        ],
    },
    "apple": {
        "us": "/ˈæpəl/",
        "uk": "/ˈæpəl/",
        "senses": [
            {"pos": "n.", "zh": "苹果", "en": "a common round fruit with red, green, or yellow skin and crisp white flesh", "ex": "There has been a good apple harvest this year.", "ex_zh": "今年苹果获得了好收成。"},
        ],
    },
    "coincide": {
        "us": "/ˌkoʊɪnˈsaɪd/",
        "uk": "/ˌkəʊɪnˈsaɪd/",
        "senses": [
            {"pos": "v.", "zh": "同时发生；巧合；一致", "en": "to happen at the same time as something else, or to agree closely with it", "ex": "Her visit happened to coincide with the city's music festival.", "ex_zh": "她的到访正好赶上这座城市的音乐节。"},
            {"pos": "v.", "zh": "（空间或位置）重合", "en": "to occupy exactly the same place or position", "ex": "The two squares coincide nicely.", "ex_zh": "这两个正方形恰好完全重合。"},
        ],
    },
    "airport": {
        "us": "/ˈɛrpɔːrt/",
        "uk": "/ˈeəpɔːt/",
        "senses": [
            {"pos": "n.", "zh": "飞机场；航空港", "en": "a place where airplanes take off and land, with runways and passenger terminal buildings", "ex": "She met Sam and the others at the airport at 7:00 am.", "ex_zh": "她早上七点在机场见到了山姆和其他人。"},
        ],
    },
    "animal": {
        "us": "/ˈænɪməl/",
        "uk": "/ˈænɪməl/",
        "senses": [
            {"pos": "n.", "zh": "动物", "en": "a living creature (such as a dog, bird, or fish) that can move around and needs food to live", "ex": "Humans, like other animals, need air to breathe and food to eat.", "ex_zh": "人类和其他动物一样，需要空气呼吸和食物维持生命。"},
        ],
    },
    "add": {
        "us": "/æd/",
        "uk": "/æd/",
        "senses": [
            {"pos": "v.", "zh": "增加；添加；补充说", "en": "to put something together with something else to increase the amount, or to say something extra", "ex": "Would you like to add anything to what I've said?", "ex_zh": "您对我说的话有什么要补充的吗？"},
        ],
    },
    "ant": {
        "us": "/ænt/",
        "uk": "/ænt/",
        "senses": [
            {"pos": "n.", "zh": "蚂蚁", "en": "a small insect that lives in organized underground colonies", "ex": "A line of tiny ants marched across the picnic blanket.", "ex_zh": "一队小蚂蚁排着队爬过了野餐垫。"},
        ],
    },
    "bear": {
        "us": "/bɛr/",
        "uk": "/beə/",
        "senses": [
            {"pos": "n.", "zh": "熊", "en": "a large heavy wild animal with thick fur and sharp claws", "ex": "We saw a brown bear near the river in the national park.", "ex_zh": "我们在国家公园的河边看到了一只棕熊。"},
            {"pos": "v.", "zh": "忍受；承担；生育", "en": "to accept or endure something difficult, or to carry weight or responsibility", "ex": "I can't bear the loud noise outside any longer.", "ex_zh": "我再也忍受不了外面的噪音了。"},
        ],
    },
    "bird": {
        "us": "/bɜːrd/",
        "uk": "/bɜːd/",
        "senses": [
            {"pos": "n.", "zh": "鸟；禽类", "en": "a warm-blooded animal with feathers, wings, and a beak, most of which can fly", "ex": "A little bird sang outside my window every morning.", "ex_zh": "每天早晨都有一只小鸟在我的窗外歌唱。"},
        ],
    },
    "cow": {
        "us": "/kaʊ/",
        "uk": "/kaʊ/",
        "senses": [
            {"pos": "n.", "zh": "奶牛；母牛", "en": "a large farm animal kept for milk or meat", "ex": "Cows were grazing peacefully in the green field.", "ex_zh": "奶牛在绿色的草地上安静地吃草。"},
        ],
    },
    "eagle": {
        "us": "/ˈiːɡəl/",
        "uk": "/ˈiːɡəl/",
        "senses": [
            {"pos": "n.", "zh": "鹰；老鹰", "en": "a large wild bird of prey with wide wings and sharp eyesight", "ex": "An eagle soared high above the mountain cliffs.", "ex_zh": "一只老鹰在悬崖高空翱翔。"},
        ],
    },
    "elephant": {
        "us": "/ˈɛlɪfənt/",
        "uk": "/ˈɛlɪfənt/",
        "senses": [
            {"pos": "n.", "zh": "大象", "en": "a very large gray land animal with a long trunk, big ears, and ivory tusks", "ex": "The baby elephant stayed close to its mother.", "ex_zh": "小象紧紧跟在妈妈身边。"},
        ],
    },
    "fly": {
        "us": "/flaɪ/",
        "uk": "/flaɪ/",
        "senses": [
            {"pos": "v.", "zh": "飞；飞行；乘飞机", "en": "to move through the air with wings, or travel by airplane", "ex": "Birds fly south before winter arrives.", "ex_zh": "鸟儿在冬天来临前飞往南方。"},
            {"pos": "n.", "zh": "苍蝇", "en": "a small flying insect with two transparent wings", "ex": "Close the screen door so flies don't get in.", "ex_zh": "关上纱门，别让苍蝇飞进来。"},
        ],
    },
    "giraffe": {
        "us": "/dʒəˈræf/",
        "uk": "/dʒəˈrɑːf/",
        "senses": [
            {"pos": "n.", "zh": "长颈鹿", "en": "a very tall African animal with a long neck, long legs, and spotted fur", "ex": "The giraffe stretched its neck to reach the high leaves.", "ex_zh": "长颈鹿伸长脖子去够高处的树叶。"},
        ],
    },
    "human": {
        "us": "/ˈhjuːmən/",
        "uk": "/ˈhjuːmən/",
        "senses": [
            {"pos": "adj.", "zh": "人类的；人性的", "en": "relating to people rather than animals or machines", "ex": "Making mistakes is a natural part of human nature.", "ex_zh": "犯错是人之常情。"},
            {"pos": "n.", "zh": "人；人类", "en": "a man, woman, or child; a person", "ex": "Humans need clean water and sleep to stay healthy.", "ex_zh": "人类需要干净的水和充足睡眠来保持健康。"},
        ],
    },
    "kite": {
        "us": "/kaɪt/",
        "uk": "/kaɪt/",
        "senses": [
            {"pos": "n.", "zh": "风筝", "en": "a light paper or cloth toy flown in the wind at the end of a string", "ex": "The children flew a colorful kite in the park.", "ex_zh": "孩子们在公园里放一只五彩缤纷的风筝。"},
        ],
    },
    "orange": {
        "us": "/ˈɔːrɪndʒ/",
        "uk": "/ˈɒrɪndʒ/",
        "senses": [
            {"pos": "n.", "zh": "橙子；橘子；橙色", "en": "a round juicy citrus fruit with thick bright orange skin, or the color between red and yellow", "ex": "I peeled a sweet orange for breakfast.", "ex_zh": "我早饭剥了一个甜橙子。"},
            {"pos": "adj.", "zh": "橙色的；橘黄色的", "en": "having a bright color mixed from red and yellow", "ex": "She wore a warm orange scarf in autumn.", "ex_zh": "她在秋天戴了一条暖橙色的围巾。"},
        ],
    },
    "penguin": {
        "us": "/ˈpɛŋɡwɪn/",
        "uk": "/ˈpɛŋɡwɪn/",
        "senses": [
            {"pos": "n.", "zh": "企鹅", "en": "a black-and-white seabird that cannot fly and swims well in cold oceans", "ex": "Penguins live in large groups in icy coastal areas.", "ex_zh": "企鹅成群生活在寒冷的海岸地区。"},
        ],
    },
    "pig": {
        "us": "/pɪɡ/",
        "uk": "/pɪɡ/",
        "senses": [
            {"pos": "n.", "zh": "猪", "en": "a pink or dark farm animal with a flat snout, short legs, and a curly tail", "ex": "The farm keeps chickens, sheep, and several pigs.", "ex_zh": "这家农场养了鸡、羊和几头猪。"},
        ],
    },
    "potato": {
        "us": "/pəˈteɪtoʊ/",
        "uk": "/pəˈteɪtəʊ/",
        "senses": [
            {"pos": "n.", "zh": "土豆；马铃薯", "en": "a common round vegetable that grows underground and is boiled, baked, or fried", "ex": "We baked potatoes with butter for dinner.", "ex_zh": "我们晚饭烤了黄油土豆。"},
        ],
    },
    "bill": {
        "us": "/bɪl/",
        "uk": "/bɪl/",
        "senses": [
            {"pos": "n.", "zh": "账单；纸币；法案", "en": "a written statement of money owed for goods or services, a piece of paper money, or a proposed law", "ex": "Could we have the bill, please?", "ex_zh": "请帮我们结一下账单好吗？"},
        ],
    },
    "bat": {
        "us": "/bæt/",
        "uk": "/bæt/",
        "senses": [
            {"pos": "n.", "zh": "球棒；球拍；蝙蝠", "en": "a wooden stick or paddle used to hit a ball in sports, or a small flying animal active at night", "ex": "He swung the baseball bat and hit a home run.", "ex_zh": "他挥动棒球棒击出了一记本垒打。"},
            {"pos": "v.", "zh": "击球；眨眼", "en": "to hit a ball with a bat, or blink your eyelids quickly", "ex": "She batted the ball far into the outfield.", "ex_zh": "她把球远远击向外场。"},
        ],
    },
    "bowl": {
        "us": "/boʊl/",
        "uk": "/bəʊl/",
        "senses": [
            {"pos": "n.", "zh": "碗；盆", "en": "a round deep dish used for holding soup, rice, salad, or cereal", "ex": "She poured hot soup into a ceramic bowl.", "ex_zh": "她把热汤倒进了一个陶瓷碗里。"},
            {"pos": "v.", "zh": "打保龄球；投球", "en": "to roll a heavy ball down a lane toward pins in bowling, or throw a ball in cricket", "ex": "We went bowling with friends on Friday night.", "ex_zh": "我们周五晚上和朋友去打保龄球了。"},
        ],
    },
    "club": {
        "us": "/klʌb/",
        "uk": "/klʌb/",
        "senses": [
            {"pos": "n.", "zh": "俱乐部；社团；棍棒", "en": "an organized group of people who share a hobby, sport, or interest; or a heavy stick", "ex": "She joined the school photography club last semester.", "ex_zh": "她上学期加入了学校的摄影社团。"},
        ],
    },
    "yoghourt": {
        "us": "/ˈjoʊɡərt/",
        "uk": "/ˈjɒɡət/",
        "senses": [
            {"pos": "n.", "zh": "酸奶（同 yogurt / yoghurt）", "en": "a thick, slightly sour food made from milk fermented with bacteria (variant spelling of yogurt)", "ex": "I eat plain yogurt with fresh berries every morning.", "ex_zh": "我每天早上吃原味酸奶配新鲜浆果。"},
        ],
    },
    "better": {
        "us": "/ˈbɛtər/",
        "uk": "/ˈbɛtə/",
        "senses": [
            {"pos": "adj.", "zh": "更好的；较好的（good 的比较级）", "en": "of higher quality, more effective, or more suitable (comparative of good)", "ex": "This new design is much better than the previous version.", "ex_zh": "这个新设计比上一版本好得多。"},
            {"pos": "adv.", "zh": "更好地；更（well 的比较级）", "en": "in a more skillful, effective, or satisfactory way (comparative of well)", "ex": "She had never sung better.", "ex_zh": "她从未唱得这么好过。"},
        ],
    },
    "a.m.": {
        "us": "/ˌeɪˈɛm/",
        "uk": "/ˌeɪˈɛm/",
        "senses": [
            {"pos": "adv.", "zh": "上午；午前", "en": "before noon; in the morning (between midnight and 12:00 noon)", "ex": "Let's meet at 11 a.m.", "ex_zh": "我们上午 11 点见吧。"},
        ],
    },
    "sports": {
        "us": "/spɔːrts/",
        "uk": "/spɔːts/",
        "senses": [
            {"pos": "n.", "zh": "体育运动；运动项目", "en": "physical games and activities requiring skill and competition, played individually or in teams", "ex": "She enjoys outdoor sports like tennis and cycling.", "ex_zh": "她喜欢网球和骑行等户外运动。"},
        ],
    },
    "wizard": {
        "us": "/ˈwɪzərd/",
        "uk": "/ˈwɪzəd/",
        "senses": [
            {"pos": "n.", "zh": "巫师；魔法师；奇才", "en": "a person who performs magic in stories, or someone extraordinarily skilled at a task", "ex": "He is a real wizard with computer shortcuts.", "ex_zh": "他简直是电脑快捷键奇才。"},
            {"pos": "adj.", "zh": "神奇的；有魔力的", "en": "relating to or using magical powers", "ex": "The wizard duel lit up the entire night sky.", "ex_zh": "魔法师的对决照亮了整片夜空。"},
        ],
    },
    "dryer": {
        "us": "/ˈdraɪər/",
        "uk": "/ˈdraɪə/",
        "senses": [
            {"pos": "n.", "zh": "烘干机；吹风机；干燥剂", "en": "a machine or device that removes moisture from clothes, hair, or other things", "ex": "Somebody borrowed my hair dryer this morning.", "ex_zh": "今天早上有人借走了我的吹风机。"},
        ],
    },
    "westerner": {
        "us": "/ˈwɛstərnər/",
        "uk": "/ˈwɛstənə/",
        "senses": [
            {"pos": "n.", "zh": "西方人", "en": "a person who comes from or lives in a Western country, such as Europe, North America, or Australia", "ex": "Many Westerners enjoy learning Chinese calligraphy.", "ex_zh": "许多西方人喜欢学习中国书法。"},
        ],
    },
    "ought": {
        "us": "/ɔːt/",
        "uk": "/ɔːt/",
        "senses": [
            {"pos": "v.", "zh": "应该；应当（情态动词）", "en": "used to say what is the right, proper, or expected thing to do (similar to should)", "ex": "You ought to get more rest before the exam.", "ex_zh": "考试前你应该多休息。"},
        ],
    },
    "start-up": {
        "us": "/ˈstɑːrtʌp/",
        "uk": "/ˈstɑːtʌp/",
        "senses": [
            {"pos": "n.", "zh": "初创公司；新创办的企业", "en": "a newly established business or company, especially in technology", "ex": "She joined a small software start-up after graduating.", "ex_zh": "她毕业后加入了一家小型软件初创公司。"},
        ],
    },
}

# Complete definitions replacing legacy WordNet baseline ellipses (eliminates 100% of data-layer truncations)
ELLIPSIS_CLEAN_EN: dict[str, str] = {
    "africa": "the second largest continent on Earth, located south of Europe and west of Asia",
    "america": "the United States of America, or the continents of North and South America",
    "antarctica": "the very cold continent surrounding the South Pole, mostly covered by ice",
    "asia": "the largest and most populous continent on Earth, east of Europe",
    "australia": "a large country and continent in the Southern Hemisphere between the Pacific and Indian Oceans",
    "britain": "Great Britain, or the United Kingdom (England, Scotland, Wales, and Northern Ireland)",
    "europe": "the continent located west of Asia and north of Africa",
    "germany": "a country in central Europe whose capital is Berlin",
    "italy": "a country in southern Europe known for its peninsula shape, history, and cuisine; capital Rome",
    "london": "the capital and largest city of England and the United Kingdom",
    "maths": "mathematics; the study of numbers, shapes, quantities, and patterns (British English)",
    "new york": "the largest city in the United States, or the state of New York",
    "ping-pong": "table tennis; an indoor game played with small paddles and a light hollow ball on a table",
    "prc": "the People's Republic of China",
    "russia": "the largest country in the world by area, spanning eastern Europe and northern Asia",
    "south africa": "a country at the southern tip of Africa",
    "uk": "the United Kingdom of Great Britain and Northern Ireland",
    "usa": "the United States of America",
    "wto": "the World Trade Organization, an international body governing global trade rules",
    "aids": "acquired immunodeficiency syndrome, a serious disease of the immune system caused by HIV",
    "christianity": "the major world religion based on the life and teachings of Jesus Christ",
    "esthetics": "the branch of philosophy dealing with beauty, art, and artistic taste (US spelling of aesthetics)",
    "farther": "at or to a greater physical distance (comparative of far)",
    "farthest": "at or to the greatest physical distance (superlative of far)",
    "liter": "a metric unit of liquid volume equal to 1,000 milliliters (US spelling; UK: litre)",
    "sulphur": "a yellow nonmetallic chemical element (UK spelling; US: sulfur)",
    "underdeveloped": "not yet fully developed, grown, or economically advanced",
    "healthcare": "the organized provision of medical services to prevent, treat, and manage illness",
    "billion": "a very large number equal to one thousand million (1,000,000,000) in modern English",
    "chat show": "a television or radio program where a host interviews well-known guests",
    "cybercafe": "a cafe that provides computers and internet access for customers",
    "diarrhoea": "an illness causing frequent watery bowel movements (UK spelling; US: diarrhea)",
    "e-mail": "electronic mail; messages sent digitally between computers or devices over the internet",
    "microcomputer": "a small personal computer built around a microprocessor",
    "neurosis": "a mental condition involving anxiety, stress, or obsessive behavior without losing touch with reality",
    "typhoid": "a serious bacterial infection spread by contaminated food or water, causing high fever",
}

CLEAN_SEMICOLON_EN: dict[str, str] = {
    "easy-going": "relaxed, calm, and tolerant; not easily upset or worried",
    "kilogramme": "a metric unit of mass equal to 1,000 grams (UK spelling of kilogram)",
    "nowhere": "not in or to any place; at no location",
    "neighbouring": "located near or next to a particular place (UK spelling of neighboring)",
    "exaggerate": "to make something seem larger, better, worse, or more important than it really is",
    "phenix": "a mythical bird said to rise reborn from its own ashes (variant spelling of phoenix)",
}


def load_ipa_dict(path: Path) -> dict[str, str]:
    """Load clean phonemic IPA map from open-dict-data/ipa-dict TSV (`word\t/ipa1/, /ipa2/`).
    Prefers canonical full pronunciations (e.g. preserving final /d/ or /t/ matching spelling)
    over casual reduced first candidates like `/ɝˈaʊn/` for `around` or `/ˈnɛks/` for `next`."""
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
        cands = [c.strip() for c in raw_ipas.split(",") if c.strip().startswith("/") and c.strip().endswith("/")]
        if not cands:
            continue
        chosen = cands[0]
        if wl.endswith("d") and not chosen.endswith("d/"):
            alt = next((c for c in cands if c.endswith("d/")), None)
            if alt:
                chosen = alt
        elif wl.endswith("t") and not chosen.endswith("t/"):
            alt = next((c for c in cands if c.endswith("t/")), None)
            if alt:
                chosen = alt
        # Normalize eSpeak/CMU symbols to clean textbook learner IPA
        first = (
            chosen.replace("\u0361", "")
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
    het_senses_map, _ = build_heteronym_slug_map()
    irr_rev = build_irr_reverse_map()
    print(
        f"Loaded Kaikki subset: {len(kaikki):,} words | "
        f"ipa-dict US={len(ipa_us_map):,} UK={len(ipa_uk_map):,} | "
        f"heteronyms={len(het_senses_map)} | reverse irregular forms: {len(irr_rev)}"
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

            # 2. Rebuild curated heteronyms directly from HETERONYMS + audio slugs (header synced to senses[0])
            if wl in het_senses_map:
                hs = [dict(s) for s in het_senses_map[wl]]
                dct[wl] = {
                    "uk": hs[0].get("uk", ""),
                    "us": hs[0].get("us", ""),
                    "heteronym": True,
                    "senses": hs,
                }
                preserved_curated += 1
                continue

            # 3. Preserve curated core short words & closed-class function words (with dual IPA)
            if wl in ALL_FIXES or wl in CORE_DICT_FIXES or wl in LEARNER_FIRST_SENSES:
                # Deduplicate identical (pos, zh) if present in legacy curated entries (e.g. a.m.)
                ss = existing.get("senses") or []
                if len(ss) > 1:
                    dedup, idx_m = [], {}
                    for sn in ss:
                        key = ((sn.get("pos") or "").strip().lower(), (sn.get("zh") or "").strip())
                        if key[1] and key in idx_m:
                            pi = idx_m[key]
                            if sn.get("ex") and not dedup[pi].get("ex"):
                                dedup[pi] = sn
                        else:
                            if key[1]:
                                idx_m[key] = len(dedup)
                            dedup.append(sn)
                    existing["senses"] = dedup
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

        # Final post-pass for words not in Kaikki subset (ensures zero legacy ellipsis/fullwidth-semicolon leftovers)
        for wl, e in dct.items():
            if wl in ELLIPSIS_CLEAN_EN and e.get("senses"):
                for sn in e["senses"]:
                    if (sn.get("en") or "").strip().endswith(("…", "...")):
                        sn["en"] = ELLIPSIS_CLEAN_EN[wl]
            if wl in CLEAN_SEMICOLON_EN and e.get("senses"):
                for sn in e["senses"]:
                    if "；" in (sn.get("en") or ""):
                        sn["en"] = CLEAN_SEMICOLON_EN[wl]

        dict_path.write_text(json.dumps(dct, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        kb = dict_path.stat().st_size / 1024
        print(f"dict_{dn:16s}.json: upgraded={upgraded:4d} dual_ipa={dual_ipa:4d} curated={preserved_curated:3d} ({kb:.0f} KB)")


if __name__ == "__main__":
    main()