#!/usr/bin/env python3
"""
Learner-first sense enhancer for all 5 standard vocab/dict_*.json files:
1. Ensures multi-POS words with prep. / pron. / conj. in their deck POS list
   actually have a dedicated, accurate prep. / pron. / conj. sense (with ZH, EN,
   and a natural example sentence), enabling exact POS-linked Practice selection.
2. Replaces obscure/scientific/archaic WordNet default glosses (e.g. deposit,
   ending, away, off, forth, dog, banana, rose, etc.) with warm learner-grade senses.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STD_DECKS = ["compulsory2022", "cet46", "oxford5000_uk", "oxford5000_us", "cefr_j"]

# Additional closed-class senses to ensure every multi-POS prep./pron./conj. word
# has a matching sense when the user filters by that POS.
# Format: word_lower -> list of sense dicts to upsert (matched by pos)
EXTRA_FUNC_SENSES: dict[str, list[dict]] = {
    # --- Prepositions ---
    "about": [{"pos": "prep.", "zh": "关于；涉及；大约", "en": "concerning or relating to; on the subject of", "ex": "We talked about the weekend trip.", "ex_zh": "我们聊了聊周末旅行的事。"}],
    "above": [{"pos": "prep.", "zh": "在……上方；高于；超过", "en": "at a higher level or position than", "ex": "The plane flew above the clouds.", "ex_zh": "飞机在云层上方飞行。"}],
    "across": [{"pos": "prep.", "zh": "穿过；横过；在……对面", "en": "from one side to the other side of", "ex": "She walked across the busy street.", "ex_zh": "她穿过了繁忙的街道。"}],
    "after": [
        {"pos": "prep.", "zh": "在……之后；追逐", "en": "later than; following in time or place", "ex": "Let's grab coffee after the meeting.", "ex_zh": "会议结束后我们去喝杯咖啡吧。"},
        {"pos": "conj.", "zh": "在……以后", "en": "at a time later than the event mentioned", "ex": "He felt better after he took a rest.", "ex_zh": "休息之后他感觉好多了。"},
    ],
    "along": [{"pos": "prep.", "zh": "沿着；顺着", "en": "moving in a constant direction next to or on", "ex": "They strolled along the river bank.", "ex_zh": "他们沿着河岸散步。"}],
    "around": [{"pos": "prep.", "zh": "围绕；在……周围；大约", "en": "surrounding or on all sides of; approximately", "ex": "They sat around the table.", "ex_zh": "他们围坐在桌子旁。"}],
    "as": [{"pos": "prep.", "zh": "作为；当作；以……身份", "en": "in the role, function, or form of", "ex": "She works as a product designer.", "ex_zh": "她担任产品设计师。"}],
    "before": [
        {"pos": "prep.", "zh": "在……之前；在……面前", "en": "earlier than; in front of", "ex": "Please finish the report before Friday.", "ex_zh": "请在周五前完成报告。"},
        {"pos": "conj.", "zh": "在……以前", "en": "earlier than the time when something happens", "ex": "Call me before you leave the office.", "ex_zh": "离开办公室前给我打个电话。"},
    ],
    "behind": [{"pos": "prep.", "zh": "在……后面；落后于", "en": "at or to the back of; slower than", "ex": "The cat hid behind the sofa.", "ex_zh": "猫躲在了沙发后面。"}],
    "below": [{"pos": "prep.", "zh": "在……下面；低于", "en": "at a lower level, position, or number than", "ex": "Temperatures dropped below freezing last night.", "ex_zh": "昨晚气温降到了冰点以下。"}],
    "down": [{"pos": "prep.", "zh": "沿着……向下；顺着", "en": "from a higher to a lower point along", "ex": "He ran down the stairs quickly.", "ex_zh": "他飞快地跑下楼梯。"}],
    "in": [{"pos": "prep.", "zh": "在……里面；在……期间；穿着", "en": "inside a place, container, or period of time", "ex": "The keys are in my coat pocket.", "ex_zh": "钥匙在我的外套口袋里。"}],
    "inside": [{"pos": "prep.", "zh": "在……里面；在……之内", "en": "within the inner part or boundaries of", "ex": "Wait inside the lobby until it stops raining.", "ex_zh": "在大厅里等雨停吧。"}],
    "like": [{"pos": "prep.", "zh": "像；如同；例如", "en": "similar to; in the same way as; such as", "ex": "She swims like a professional athlete.", "ex_zh": "她游起泳来像职业运动员一样。"}],
    "near": [{"pos": "prep.", "zh": "靠近；在……附近", "en": "at or to a short distance from", "ex": "There is a nice bakery near the station.", "ex_zh": "车站附近有一家很棒的面包店。"}],
    "off": [{"pos": "prep.", "zh": "离开；从……落下；脱离", "en": "away from or down from a surface or place", "ex": "The cup fell off the edge of the table.", "ex_zh": "杯子从桌边掉了下去。"}],
    "opposite": [{"pos": "prep.", "zh": "在……对面", "en": "directly facing or across from", "ex": "The library is opposite the park.", "ex_zh": "图书馆在公园对面。"}],
    "outside": [{"pos": "prep.", "zh": "在……外面；超出……范围", "en": "not inside; beyond the outer limit of", "ex": "He parked his bike outside the cafe.", "ex_zh": "他把自行车停在了咖啡馆外面。"}],
    "over": [{"pos": "prep.", "zh": "在……上方；越过；超过", "en": "directly above; across; more than", "ex": "The bridge stretches over the wide river.", "ex_zh": "大桥横跨宽阔的河流。"}],
    "past": [{"pos": "prep.", "zh": "经过；超过；晚于（几点）", "en": "further than; beyond a point in time or space", "ex": "We walked past the old cinema.", "ex_zh": "我们走过了那家老电影院。"}],
    "plus": [{"pos": "prep.", "zh": "加；加上；外加", "en": "with the addition of; added to", "ex": "The ticket is twenty dollars plus tax.", "ex_zh": "票价二十美元，另加税费。"}],
    "round": [{"pos": "prep.", "zh": "围绕；在……四周（英式常用）", "en": "around or surrounding (common in British English)", "ex": "We drove round the quiet lake.", "ex_zh": "我们开车绕着安静的湖转了一圈。"}],
    "since": [
        {"pos": "prep.", "zh": "自从……以来", "en": "from a specific time in the past until now", "ex": "She has lived here since 2020.", "ex_zh": "她自 2020 年起就住在这里。"},
        {"pos": "conj.", "zh": "自从；既然；因为", "en": "from the time when; because", "ex": "Since it is raining, let's take a taxi.", "ex_zh": "既然在下雨，我们打车吧。"},
    ],
    "than": [{"pos": "prep.", "zh": "比（用于比较）", "en": "used to introduce the second part of a comparison", "ex": "Today feels warmer than yesterday.", "ex_zh": "今天感觉比昨天暖和。"}],
    "through": [{"pos": "prep.", "zh": "穿过；通过；贯穿整个……", "en": "moving in one side and out the other; by means of", "ex": "Sunlight streamed through the tall windows.", "ex_zh": "阳光透过高大的窗户洒了进来。"}],
    "up": [{"pos": "prep.", "zh": "沿……向上；向……上端", "en": "to or toward a higher place along", "ex": "They hiked up the steep mountain trail.", "ex_zh": "他们沿着陡峭的山路往上爬。"}],

    # --- Pronouns ---
    "all": [{"pos": "pron.", "zh": "全部；所有；一切", "en": "the whole amount, number, or extent of something", "ex": "All of the tickets were sold out.", "ex_zh": "所有的票都卖光了。"}],
    "either": [
        {"pos": "pron.", "zh": "两者中的任一个", "en": "one or the other of two people or things", "ex": "You can choose either of these seats.", "ex_zh": "这两个座位你随便选哪个都行。"},
        {"pos": "conj.", "zh": "或者……（either...or）", "en": "used before the first of two alternatives (with 'or')", "ex": "We can either walk or take the bus.", "ex_zh": "我们可以走路去，也可以坐公交。"},
    ],
    "mine": [{"pos": "pron.", "zh": "我的（名词性物主代词）", "en": "the thing or things belonging to me", "ex": "Is this blue umbrella yours or mine?", "ex_zh": "这把蓝伞是你的还是我的？"}],
    "neither": [
        {"pos": "pron.", "zh": "两者都不", "en": "not the one nor the other of two", "ex": "Neither of the answers was completely correct.", "ex_zh": "两个答案都不完全正确。"},
        {"pos": "conj.", "zh": "既不……也不（neither...nor）", "en": "not either (paired with 'nor')", "ex": "He drinks neither coffee nor strong tea.", "ex_zh": "他既不喝咖啡，也不喝浓茶。"},
    ],
    "that": [
        {"pos": "pron.", "zh": "那；那个（指示/关系代词）", "en": "referring to a specific distant or mentioned thing", "ex": "That is the exact book I was looking for.", "ex_zh": "那就是我正在找的那本书。"},
        {"pos": "conj.", "zh": "引导宾语/表语/同位语从句", "en": "used to introduce a clause reporting a statement or thought", "ex": "I know that she will succeed.", "ex_zh": "我知道她一定会成功。"},
    ],

    # --- Conjunctions ---
    "for": [{"pos": "conj.", "zh": "因为；由于（书面）", "en": "because (literary or formal conjunction)", "ex": "He rested, for he had traveled all night.", "ex_zh": "他休息了，因为他赶了一整夜的路。"}],
    "once": [{"pos": "conj.", "zh": "一旦；一……就", "en": "as soon as; when", "ex": "Once you start practicing, it gets easier.", "ex_zh": "一旦开始练习，就会变得容易起来。"}],
    "so": [{"pos": "conj.", "zh": "所以；因此；以便", "en": "therefore; with the result that", "ex": "It was getting late, so we headed home.", "ex_zh": "天色已晚，所以我们回家了。"}],
    "though": [{"pos": "conj.", "zh": "虽然；尽管", "en": "in spite of the fact that; although", "ex": "We enjoyed the walk, though it was chilly.", "ex_zh": "虽然天气微凉，我们散步还是很开心。"}],
    "till": [{"pos": "conj.", "zh": "直到……为止", "en": "up to the time that (informal 'until')", "ex": "Wait here till I come back.", "ex_zh": "在这里等我回来。"}],
    "until": [{"pos": "conj.", "zh": "直到……时", "en": "up to the point in time when", "ex": "Keep stirring until the sugar dissolves.", "ex_zh": "不断搅拌，直到糖溶解。"}],
    "when": [{"pos": "conj.", "zh": "当……时候；在……之时", "en": "at or during the time that", "ex": "Call me when you reach the airport.", "ex_zh": "你到机场时给我打个电话。"}],
    "where": [{"pos": "conj.", "zh": "在……的地方；……之处", "en": "in or at the place that", "ex": "Put the box where everyone can see it.", "ex_zh": "把箱子放在大家都能看见的地方。"}],
    "while": [{"pos": "conj.", "zh": "当……时；然而；尽管", "en": "during the time that; whereas; although", "ex": "She read a book while waiting for the train.", "ex_zh": "等火车时她在看书。"}],
    "yet": [{"pos": "conj.", "zh": "然而；但是", "en": "but at the same time; nevertheless", "ex": "The plan sounds simple, yet it works well.", "ex_zh": "这个计划听起来简单，但效果很好。"}],
}

# Learner-first replacement for primary (senses[0]) glosses that were overly
# scientific, geological, taxonomic, or archaic in WordNet 3.0.
LEARNER_FIRST_SENSES: dict[str, dict] = {
    "deposit": {
        "pos": "n.",
        "zh": "存款；押金；订金（地质义：沉积物）",
        "en": "money paid in advance as part of a payment, or money put into a bank account",
        "us": "/dɪˈpɑːzɪt/",
        "uk": "/dɪˈpɒzɪt/",
    },
    "ending": {
        "pos": "n.",
        "zh": "结尾；结局；结束",
        "en": "the final part of a story, movie, event, or period of time",
    },
    "away": {
        "pos": "adv.",
        "zh": "离开；远离；不在",
        "en": "to or at a distance from a particular place or person",
    },
    "off": {
        "pos": "adv.",
        "zh": "离开；关闭；脱落；休息",
        "en": "away from a place or position; no longer operating or switched on",
    },
    "forth": {
        "pos": "adv.",
        "zh": "向前；向外；从……起",
        "en": "forward in time, place, or order; out from a starting point",
    },
    "dog": {
        "pos": "n.",
        "zh": "狗；犬",
        "en": "a common domestic four-legged animal kept as a pet or for work",
    },
    "banana": {
        "pos": "n.",
        "zh": "香蕉",
        "en": "a long curved yellow fruit with soft sweet flesh inside",
    },
    "rose": {
        "pos": "n.",
        "zh": "玫瑰；蔷薇",
        "en": "a popular fragrant flower, often red, pink, or white, growing on a thorny stem",
        "us": "/roʊz/",
        "uk": "/rəʊz/",
    },
    "tree": {
        "pos": "n.",
        "zh": "树；树木",
        "en": "a tall plant with a hard wooden trunk, branches, and leaves",
    },
    "bush": {
        "pos": "n.",
        "zh": "灌木；矮树丛",
        "en": "a thick woody plant smaller than a tree with many low branches",
    },
    "cave": {
        "pos": "n.",
        "zh": "山洞；洞穴",
        "en": "a large natural hollow space inside a mountain, hill, or cliff",
    },
    "slope": {
        "pos": "n.",
        "zh": "斜坡；坡度",
        "en": "a surface or hillside rising or falling at an angle",
        "us": "/sloʊp/",
        "uk": "/sləʊp/",
    },
    "bat": {
        "pos": "n.",
        "zh": "球棒；蝙蝠",
        "en": "a wooden or metal stick for hitting a ball; also a flying mammal active at night",
    },
    "bee": {
        "pos": "n.",
        "zh": "蜜蜂",
        "en": "a flying insect with black and yellow stripes that collects nectar and makes honey",
    },
    "illness": {
        "pos": "n.",
        "zh": "疾病；生病",
        "en": "a condition of poor health or disease affecting the body or mind",
    },
    "hunger": {
        "pos": "n.",
        "zh": "饥饿；渴望",
        "en": "the uncomfortable feeling caused by needing food; a strong desire",
    },
    "cookie": {
        "pos": "n.",
        "zh": "曲奇；饼干（美式）",
        "en": "a small flat sweet baked treat (called 'biscuit' in British English)",
    },
    "since": {
        "pos": "adv.",
        "zh": "自那以后；后来",
        "en": "from that past time until now; subsequently",
    },
}


def main() -> None:
    for dn in STD_DECKS:
        recs = json.loads((ROOT / f"vocab/{dn}.json").read_text(encoding="utf-8"))
        deck_pos_map = {r["word"].lower(): set(r.get("pos") or []) for r in recs}
        dict_path = ROOT / f"vocab/dict_{dn}.json"
        dct: dict = json.loads(dict_path.read_text(encoding="utf-8"))

        added_func = 0
        polished_s0 = 0

        for wl, entry in dct.items():
            senses = entry.get("senses") or []
            if not senses:
                continue

            # 1. Replace obscure/scientific/archaic primary sense
            if wl in LEARNER_FIRST_SENSES:
                fix = LEARNER_FIRST_SENSES[wl]
                s0 = dict(senses[0])
                for k, v in fix.items():
                    s0[k] = v
                if fix.get("us"):
                    entry["us"] = fix["us"]
                if fix.get("uk"):
                    entry["uk"] = fix["uk"]
                # Replace matching POS sense or senses[0]
                match_i = next((i for i, s in enumerate(senses) if (s.get("pos") or "").lower() == fix["pos"]), 0)
                senses[match_i] = s0
                entry["senses"] = senses
                polished_s0 += 1

            # 2. Ensure multi-POS prep./pron./conj. senses exist if the deck lists that POS
            if wl in EXTRA_FUNC_SENSES:
                dpos = deck_pos_map.get(wl) or set()
                existing_pos = {(s.get("pos") or "").strip().lower() for s in entry.get("senses", [])}
                for new_sn in EXTRA_FUNC_SENSES[wl]:
                    sp = new_sn["pos"].lower()
                    if sp in dpos and sp not in existing_pos:
                        entry["senses"].append(dict(new_sn))
                        existing_pos.add(sp)
                        added_func += 1

        dict_path.write_text(json.dumps(dct, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print(f"dict_{dn}.json: added_func_senses={added_func:2d}, polished_learner_s0={polished_s0:2d}")


if __name__ == "__main__":
    main()
