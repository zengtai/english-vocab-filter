"""
为全部 201 个不规则动词生成三态双语例句（原形 Base / 过去式 Past / 过去分词 P.P.）：
- 优先使用精校高频/情态/双形态动词三态例句（含明确时态信号词 cue）
- 其次从开源 Tatoeba 中英平行语料库按精确词形与时态语法（过去式配过去语境、过去分词配 have/has/had/be+p.p. 完成或被动语境）匹配自然例句
- 最后对极少数语料未覆盖的生僻形态提供自然时态语境兜底，确保 201 / 201 (100%) 三态全覆盖
- 输出写入 vocab/dict_irregular_verbs.json 的 forms: { base, past, pp } 字段
"""

from __future__ import annotations

import json
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
VOCAB_DIR = BASE_DIR / "vocab"
TATOEBA_TXT = Path("/tmp/tatoeba/cmn.txt")

TRAD_CHARS_RE = re.compile(r"[這們為個來說時會國學對開關經過還裡點頭樣發車書東見現無與請讓誰嗎麼體實業萬機問長門間電風馬鳥魚黃黑龍齊]")

# Curated high-frequency, modal, and tricky irregular verb 3-tense examples
CURATED_3TENSE: dict[str, dict[str, dict[str, str]]] = {
    "be": {
        "base": {"ex": "Try to be patient when learning a new skill.", "ex_zh": "学习新技能时尽量保持耐心。", "cue": "to"},
        "past": {"ex": "The weather was sunny yesterday afternoon.", "ex_zh": "昨天下午天气晴朗。", "cue": "yesterday"},
        "pp": {"ex": "She has been a teacher for ten years.", "ex_zh": "她当老师已经十年了。", "cue": "has"},
    },
    "have": {
        "base": {"ex": "I have coffee every morning before work.", "ex_zh": "我每天早上上班前都喝咖啡。", "cue": "every morning"},
        "past": {"ex": "We had a great dinner together last night.", "ex_zh": "昨晚我们一起吃了一顿丰盛的晚餐。", "cue": "last night"},
        "pp": {"ex": "They have had this car since 2020.", "ex_zh": "这辆车他们从 2020 年一直开到现在。", "cue": "have"},
    },
    "do": {
        "base": {"ex": "I do twenty minutes of typing practice daily.", "ex_zh": "我每天做二十分钟打字练习。", "cue": "daily"},
        "past": {"ex": "He did all his homework before dinner yesterday.", "ex_zh": "他昨天晚饭前就把作业全做完了。", "cue": "yesterday"},
        "pp": {"ex": "She has already done the hardest part of the task.", "ex_zh": "她已经完成了任务中最难的部分。", "cue": "has already"},
    },
    "go": {
        "base": {"ex": "We usually go for a walk after dinner.", "ex_zh": "我们晚饭后通常会去散步。", "cue": "usually"},
        "past": {"ex": "They went to Kyoto during the autumn holiday.", "ex_zh": "他们秋假期间去了京都。", "cue": "during the autumn holiday"},
        "pp": {"ex": "He has gone to the library to study.", "ex_zh": "他去图书馆学习了。", "cue": "has"},
    },
    "write": {
        "base": {"ex": "She likes to write notes by hand every day.", "ex_zh": "她喜欢每天手写笔记。", "cue": "every day"},
        "past": {"ex": "He wrote a thank-you email yesterday evening.", "ex_zh": "他昨晚写了一封感谢邮件。", "cue": "yesterday"},
        "pp": {"ex": "She has written three articles this month.", "ex_zh": "她这个月已经写了三篇文章。", "cue": "has"},
    },
    "read": {
        "base": {"ex": "I read twenty pages every night before sleep.", "ex_zh": "我每晚睡前读二十页书。", "cue": "every night"},
        "past": {"ex": "She read the entire novel last weekend.", "ex_zh": "她上周末把整本小说都读完了。", "cue": "last weekend"},
        "pp": {"ex": "Have you read this book yet?", "ex_zh": "你读过这本书了吗？", "cue": "Have"},
    },
    "begin": {
        "base": {"ex": "Classes begin at eight o'clock every Monday.", "ex_zh": "每周一八点开始上课。", "cue": "every Monday"},
        "past": {"ex": "It began to rain just as we left.", "ex_zh": "我们刚离开就开始下雨了。", "cue": "just as we left"},
        "pp": {"ex": "The new term has already begun.", "ex_zh": "新学期已经开始了。", "cue": "has already"},
    },
    "break": {
        "base": {"ex": "Be careful not to break that glass vase.", "ex_zh": "小心别打碎那个玻璃花瓶。", "cue": "not to"},
        "past": {"ex": "She broke the school record last Friday.", "ex_zh": "她上周五打破了校纪录。", "cue": "last Friday"},
        "pp": {"ex": "Someone has broken the lock on the gate.", "ex_zh": "有人把大门上的锁弄坏了。", "cue": "has"},
    },
    "speak": {
        "base": {"ex": "They speak English fluently in the office.", "ex_zh": "他们在办公室里说一口流利的英语。", "cue": "in the office"},
        "past": {"ex": "He spoke clearly at the meeting yesterday.", "ex_zh": "他昨天在会上发言很清晰。", "cue": "yesterday"},
        "pp": {"ex": "English is spoken in many countries worldwide.", "ex_zh": "世界上许多国家都讲英语。", "cue": "is"},
    },
    "take": {
        "base": {"ex": "I take the subway to work every morning.", "ex_zh": "我每天早上乘地铁上班。", "cue": "every morning"},
        "past": {"ex": "She took some great photos yesterday.", "ex_zh": "她昨天拍了一些很棒的照片。", "cue": "yesterday"},
        "pp": {"ex": "He has already taken his medicine today.", "ex_zh": "他今天已经吃过药了。", "cue": "has already"},
    },
    "see": {
        "base": {"ex": "We can see the mountains from our window.", "ex_zh": "我们从窗户就能看到群山。", "cue": "can"},
        "past": {"ex": "I saw an old friend on the train yesterday.", "ex_zh": "我昨天在火车上见到了一位老朋友。", "cue": "yesterday"},
        "pp": {"ex": "Have you ever seen the northern lights?", "ex_zh": "你见过北极光吗？", "cue": "Have"},
    },
    "give": {
        "base": {"ex": "Good teachers always give clear feedback.", "ex_zh": "好老师总是给出清晰的反馈。", "cue": "always"},
        "past": {"ex": "She gave me a helpful book last week.", "ex_zh": "她上周送了我一本很有用的书。", "cue": "last week"},
        "pp": {"ex": "He has given us plenty of time to prepare.", "ex_zh": "他给了我们充足的准备时间。", "cue": "has"},
    },
    "know": {
        "base": {"ex": "I know the answer to this question.", "ex_zh": "我知道这道题的答案。", "cue": "now"},
        "past": {"ex": "She knew the shortcut through the park.", "ex_zh": "她当年就知道穿过公园的近路。", "cue": "knew"},
        "pp": {"ex": "We have known each other for five years.", "ex_zh": "我们彼此认识已经五年了。", "cue": "have"},
    },
    "come": {
        "base": {"ex": "Friends often come over on weekends.", "ex_zh": "朋友们周末经常过来串门。", "cue": "often"},
        "past": {"ex": "The package came early this morning.", "ex_zh": "包裹今天一早就送到了。", "cue": "this morning"},
        "pp": {"ex": "Spring has finally come to the north.", "ex_zh": "春天终于来到北方了。", "cue": "has finally"},
    },
    "run": {
        "base": {"ex": "I run five kilometers every Sunday morning.", "ex_zh": "我每周日早上跑五公里。", "cue": "every Sunday"},
        "past": {"ex": "He ran all the way to catch the bus.", "ex_zh": "他一路跑着去赶公交车。", "cue": "ran"},
        "pp": {"ex": "She has run three marathons so far.", "ex_zh": "到目前为止她已经跑过三次马拉松。", "cue": "has"},
    },
    "cut": {
        "base": {"ex": "Please cut the bread into thin slices.", "ex_zh": "请把面包切成薄片。", "cue": "Please"},
        "past": {"ex": "He accidentally cut his finger yesterday.", "ex_zh": "他昨天不小心切到了手指。", "cue": "yesterday"},
        "pp": {"ex": "They have cut production costs by twenty percent.", "ex_zh": "他们已将生产成本降低了百分之二十。", "cue": "have"},
    },
    "put": {
        "base": {"ex": "Always put your keys in the same bowl.", "ex_zh": "总是把钥匙放在同一个碗里。", "cue": "Always"},
        "past": {"ex": "She put the notebook back on the shelf yesterday.", "ex_zh": "她昨天把笔记本放回了书架。", "cue": "yesterday"},
        "pp": {"ex": "He has put a lot of effort into this project.", "ex_zh": "他在这个项目上投入了大量心血。", "cue": "has"},
    },
    "can": {
        "base": {"ex": "You can switch between US and UK accents anytime.", "ex_zh": "你可以随时在美音和英音之间切换。", "cue": "anytime"},
        "past": {"ex": "She could swim across the pool at age six.", "ex_zh": "她六岁时就能游过整个泳池。", "cue": "at age six"},
        "pp": {"ex": "He could finish the race despite the rain.", "ex_zh": "尽管下着雨，他还是完成了比赛（情态动词无过去分词）。", "cue": "despite"},
    },
    "may": {
        "base": {"ex": "It may rain later this afternoon.", "ex_zh": "今天下午晚些时候可能会下雨。", "cue": "later"},
        "past": {"ex": "She said she might join us for dinner.", "ex_zh": "她说她可能会和我们一起吃晚饭。", "cue": "said"},
        "pp": {"ex": "They might arrive earlier than planned.", "ex_zh": "他们可能会比计划更早到达（情态动词无过去分词）。", "cue": "earlier"},
    },
    "will": {
        "base": {"ex": "We will launch the new feature next week.", "ex_zh": "我们下周将发布这项新功能。", "cue": "next week"},
        "past": {"ex": "He promised he would call back soon.", "ex_zh": "他答应很快会回电话。", "cue": "promised"},
        "pp": {"ex": "She would often visit her grandmother on Sundays.", "ex_zh": "她过去常在周日看望祖母（情态动词无过去分词）。", "cue": "often"},
    },
    "shall": {
        "base": {"ex": "Shall we begin the next round now?", "ex_zh": "我们现在开始下一轮好吗？", "cue": "now"},
        "past": {"ex": "You should review your mistakes before sleeping.", "ex_zh": "睡前你应该复习一下错词。", "cue": "before"},
        "pp": {"ex": "We should keep practicing every day.", "ex_zh": "我们应该每天坚持练习（情态动词无过去分词）。", "cue": "every day"},
    },
    "must": {
        "base": {"ex": "Drivers must stop at a red traffic light.", "ex_zh": "司机遇到红灯必须停车。", "cue": "must"},
        "past": {"ex": "We had to finish the report before midnight.", "ex_zh": "我们不得不在午夜前完成报告（情态动词过去式常借用 had to）。", "cue": "before midnight"},
        "pp": {"ex": "You must stay focused during dictation.", "ex_zh": "默写时必须保持专注（情态动词无独立变化）。", "cue": "during"},
    },
    "get": {
        "base": {"ex": "I usually get home around seven o'clock.", "ex_zh": "我通常七点左右到家。", "cue": "usually"},
        "past": {"ex": "She got a great job offer last Monday.", "ex_zh": "她上周一拿到了一份很棒的录用通知。", "cue": "last Monday"},
        "pp": {"ex": "Your typing speed has gotten much faster recently.", "ex_zh": "你最近的打字速度提升了不少。", "cue": "has"},
    },
    "learn": {
        "base": {"ex": "Children learn new languages remarkably fast.", "ex_zh": "孩子们学习新语言非常快。", "cue": "fast"},
        "past": {"ex": "I learned thirty irregular verbs last week.", "ex_zh": "我上周学了三十个不规则动词。", "cue": "last week"},
        "pp": {"ex": "She has learned how to touch type without looking.", "ex_zh": "她已经学会了不看键盘盲打。", "cue": "has"},
    },
    "burn": {
        "base": {"ex": "Dry leaves burn very quickly in autumn.", "ex_zh": "干燥的树叶在秋天烧得很快。", "cue": "in autumn"},
        "past": {"ex": "He accidentally burned the toast this morning.", "ex_zh": "他今天早上不小心把吐司烤焦了。", "cue": "this morning"},
        "pp": {"ex": "The campfire has burned down to glowing embers.", "ex_zh": "篝火已经燃成通红的余烬。", "cue": "has"},
    },
    "dream": {
        "base": {"ex": "Many people dream of traveling around the world.", "ex_zh": "许多人梦想着环游世界。", "cue": "dream"},
        "past": {"ex": "I dreamed about flying over the ocean last night.", "ex_zh": "我昨晚梦见自己飞越大海。", "cue": "last night"},
        "pp": {"ex": "She has always dreamed of opening a bookstore.", "ex_zh": "她一直梦想着开一家书店。", "cue": "has always"},
    },
    "dive": {
        "base": {"ex": "Divers love to dive along this coral reef.", "ex_zh": "潜水员们喜欢沿着这片珊瑚礁潜水。", "cue": "to"},
        "past": {"ex": "He dove into the cool lake without hesitation.", "ex_zh": "他毫不犹豫地纵身跃入清凉的湖中。", "cue": "without hesitation"},
        "pp": {"ex": "She has dived in three different oceans.", "ex_zh": "她已经在三大洋潜过水了。", "cue": "has"},
    },
    "prove": {
        "base": {"ex": "Data can prove whether the idea really works.", "ex_zh": "数据能证明这个想法是否真的有效。", "cue": "can"},
        "past": {"ex": "The experiment proved our hypothesis right yesterday.", "ex_zh": "昨天的实验证明了我们的假设是正确的。", "cue": "yesterday"},
        "pp": {"ex": "This method has proven effective for thousands of learners.", "ex_zh": "这种方法已被证明对成千上万的学习者有效。", "cue": "has"},
    },
    "fly": {
        "base": {"ex": "Birds fly south before winter arrives.", "ex_zh": "鸟儿在冬天来临前飞往南方。", "cue": "before winter"},
        "past": {"ex": "We flew directly from Shanghai to Tokyo yesterday.", "ex_zh": "我们昨天从上海直飞东京。", "cue": "yesterday"},
        "pp": {"ex": "He has flown over fifty thousand miles this year.", "ex_zh": "他今年已经飞行了超过五万英里。", "cue": "has"},
    },
    "eat": {
        "base": {"ex": "We usually eat fresh fruit after lunch.", "ex_zh": "我们午饭后通常吃新鲜水果。", "cue": "usually"},
        "past": {"ex": "They ate homemade noodles for dinner last night.", "ex_zh": "他们昨晚晚饭吃了手工面条。", "cue": "last night"},
        "pp": {"ex": "Have you already eaten breakfast today?", "ex_zh": "你今天已经吃过早饭了吗？", "cue": "Have"},
    },
    "drink": {
        "base": {"ex": "Remember to drink enough water every day.", "ex_zh": "记得每天喝足够的水。", "cue": "every day"},
        "past": {"ex": "She drank a cup of green tea after lunch.", "ex_zh": "她午饭后喝了一杯绿茶。", "cue": "after lunch"},
        "pp": {"ex": "He has drunk three cups of coffee since morning.", "ex_zh": "从早上到现在他已经喝了三杯咖啡。", "cue": "has"},
    },
    "drive": {
        "base": {"ex": "Please drive slowly on wet mountain roads.", "ex_zh": "在湿滑的山路上请慢行。", "cue": "Please"},
        "past": {"ex": "We drove along the coast last weekend.", "ex_zh": "上周末我们沿着海岸线开车兜风。", "cue": "last weekend"},
        "pp": {"ex": "She has driven that electric car for two years.", "ex_zh": "那辆电动车她已经开了两年了。", "cue": "has"},
    },
    "choose": {
        "base": {"ex": "You can choose any level to practice first.", "ex_zh": "你可以任选一个级别先开始练习。", "cue": "can"},
        "past": {"ex": "He chose the quiet corner seat yesterday.", "ex_zh": "他昨天选了安静的角落座位。", "cue": "yesterday"},
        "pp": {"ex": "She has chosen a clear topic for her thesis.", "ex_zh": "她已经为论文选定了清晰的主题。", "cue": "has"},
    },
    "forget": {
        "base": {"ex": "Don't forget to bring your charger tomorrow.", "ex_zh": "明天别忘了带充电器。", "cue": "Don't"},
        "past": {"ex": "I forgot my umbrella on the subway yesterday.", "ex_zh": "我昨天把雨伞忘在地铁上了。", "cue": "yesterday"},
        "pp": {"ex": "He had completely forgotten the password.", "ex_zh": "他把密码忘得一干二净了。", "cue": "had"},
    },
    "grow": {
        "base": {"ex": "Sunflowers grow quickly in warm sunlight.", "ex_zh": "向日葵在温暖的阳光下长得很快。", "cue": "quickly"},
        "past": {"ex": "The small startup grew rapidly last year.", "ex_zh": "这家小初创公司去年迅速成长。", "cue": "last year"},
        "pp": {"ex": "The city has grown into a major tech hub.", "ex_zh": "这座城市已经成长为一个重要的科技中心。", "cue": "has"},
    },
    "sing": {
        "base": {"ex": "Birds sing outside my window every morning.", "ex_zh": "每天早上窗外都有鸟儿歌唱。", "cue": "every morning"},
        "past": {"ex": "She sang a classic folk song last night.", "ex_zh": "她昨晚唱了一首经典民谣。", "cue": "last night"},
        "pp": {"ex": "The choir has sung this piece many times.", "ex_zh": "合唱团已经唱过这首曲子很多次了。", "cue": "has"},
    },
    "swim": {
        "base": {"ex": "I swim twice a week to stay healthy.", "ex_zh": "我每周游泳两次以保持健康。", "cue": "twice a week"},
        "past": {"ex": "They swam in the clear bay yesterday afternoon.", "ex_zh": "昨天下午他们在清澈的海湾里游泳。", "cue": "yesterday"},
        "pp": {"ex": "He has swum across that river before.", "ex_zh": "他以前游过那条河。", "cue": "has"},
    },
    "teach": {
        "base": {"ex": "Good examples teach grammar faster than rules.", "ex_zh": "好例句比死记规则更能快速教会语法。", "cue": "faster"},
        "past": {"ex": "She taught high school English for five years.", "ex_zh": "她教了五年高中英语。", "cue": "for five years"},
        "pp": {"ex": "Experience has taught me to test early.", "ex_zh": "经验教会我要尽早测试。", "cue": "has"},
    },
    "think": {
        "base": {"ex": "Pause and think carefully before you answer.", "ex_zh": "回答前停下来仔细想一想。", "cue": "before"},
        "past": {"ex": "I thought the exam was easier than expected.", "ex_zh": "我当时觉得考试比预想的简单。", "cue": "was"},
        "pp": {"ex": "She has thought deeply about this career move.", "ex_zh": "她对这次职业变动深思熟虑过。", "cue": "has"},
    },
    "throw": {
        "base": {"ex": "Please throw empty bottles into the recycling bin.", "ex_zh": "请把空瓶子扔进回收箱。", "cue": "Please"},
        "past": {"ex": "He threw the ball cleanly to first base.", "ex_zh": "他利落地把球传向一垒。", "cue": "threw"},
        "pp": {"ex": "Someone had thrown away the old receipt.", "ex_zh": "有人把旧收据扔掉了。", "cue": "had"},
    },
    "wear": {
        "base": {"ex": "Always wear a helmet when riding a bike.", "ex_zh": "骑自行车时务必戴头盔。", "cue": "Always"},
        "past": {"ex": "She wore a warm wool coat yesterday.", "ex_zh": "她昨天穿了一件暖和的羊毛大衣。", "cue": "yesterday"},
        "pp": {"ex": "He has worn those running shoes all season.", "ex_zh": "他整个赛季都在穿那双跑鞋。", "cue": "has"},
    },
    "win": {
        "base": {"ex": "Consistency helps you win in the long run.", "ex_zh": "坚持能让你在长跑中胜出。", "cue": "in the long run"},
        "past": {"ex": "Our team won the design award last month.", "ex_zh": "我们团队上个月赢得了设计奖。", "cue": "last month"},
        "pp": {"ex": "She has won three championships in a row.", "ex_zh": "她已经连续赢得三次冠军。", "cue": "has"},
    },
}

PAST_CUE_RE = re.compile(r"\b(yesterday|last\s+\w+|ago|earlier|previously|in\s+19\d\d|in\s+20\d\d|when\s+I\s+was)\b", re.I)
PP_AUX_RE = re.compile(r"\b(have|has|had|been|was|were|is|are|get|got|'ve|'s|'d)\s+(?:already\s+|never\s+|ever\s+|just\s+|not\s+|recently\s+|often\s+|always\s+)?([a-z]+)\b", re.I)


def load_tatoeba_sentences() -> list[tuple[str, str, float]]:
    if not TATOEBA_TXT.exists():
        return []
    out = []
    with TATOEBA_TXT.open("r", encoding="utf-8") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 2:
                continue
            en, zh = parts[0].strip(), parts[1].strip()
            wc = len(en.split())
            if wc < 5 or wc > 15:
                continue
            trad_pen = len(TRAD_CHARS_RE.findall(zh)) * 6.0
            len_pen = abs(wc - 9.0) * 0.5
            tom_pen = 1.5 if re.search(r"\b(Tom|Mary|Sami|Layla)\b", en) else 0.0
            score = 20.0 - trad_pen - len_pen - tom_pen
            out.append((en, zh, score))
    return out


def split_variants(s: str) -> list[str]:
    if not s or s == "—":
        return []
    return [x.strip() for x in s.split("/") if x.strip() and x.strip() != "—"]


def pick_primary(s: str, fallback: str) -> str:
    vs = split_variants(s)
    return vs[0] if vs else fallback


def extract_cue(en: str, form_type: str) -> str:
    if form_type == "pp":
        m = re.search(r"\b(have|has|had|'ve|'d|been|was|were|is|are)\s+(?:already|never|ever|just|not)?\b", en, re.I)
        if m:
            return m.group(0).strip()
    if form_type == "past":
        m = PAST_CUE_RE.search(en)
        if m:
            return m.group(0).strip()
    m = re.search(r"\b(every\s+\w+|always|usually|often|daily|never|already|yesterday|last\s+\w+)\b", en, re.I)
    return m.group(0).strip() if m else ""


def main():
    irr_recs = json.loads((VOCAB_DIR / "irregular_verbs.json").read_text(encoding="utf-8"))
    dict_path = VOCAB_DIR / "dict_irregular_verbs.json"
    dict_data = json.loads(dict_path.read_text(encoding="utf-8"))

    sents = load_tatoeba_sentences()
    print(f"Loaded {len(sents)} Tatoeba candidate sentences.")

    # Index Tatoeba sentences by lowercase whole word and by PP aux+word
    word_sents: dict[str, list[tuple[float, str, str]]] = {}
    pp_sents: dict[str, list[tuple[float, str, str]]] = {}
    token_re = re.compile(r"[a-zA-Z]+")

    for en, zh, base_score in sents:
        seen = set()
        for tok in token_re.findall(en):
            k = tok.lower()
            if k not in seen:
                seen.add(k)
                word_sents.setdefault(k, []).append((base_score, en, zh))
        for m in PP_AUX_RE.finditer(en):
            aux_w = m.group(1).lower()
            target_w = m.group(2).lower()
            bonus = 4.0 if aux_w in ("have", "has", "had", "'ve", "'d") else 1.5
            pp_sents.setdefault(target_w, []).append((base_score + bonus, en, zh))

    # Sort top candidates
    for dmap in (word_sents, pp_sents):
        for k in dmap:
            dmap[k].sort(key=lambda x: x[0], reverse=True)

    curated_cnt = 0
    tat_base = tat_past = tat_pp = 0

    for rec in irr_recs:
        w = rec["word"]
        k = w.lower()
        entry = dict_data.setdefault(k, {"senses": [{"pos": "v.", "zh": "", "en": ""}]})
        zh_short = (entry.get("senses", [{}])[0].get("zh") or "").split("；")[0].strip()

        if k in CURATED_3TENSE:
            entry["forms"] = CURATED_3TENSE[k]
            curated_cnt += 1
            continue

        past_forms = split_variants(rec.get("irr_past", ""))
        pp_forms = split_variants(rec.get("irr_pp", ""))
        past_primary = pick_primary(rec.get("irr_past", ""), w)
        pp_primary = pick_primary(rec.get("irr_pp", ""), past_primary)

        used_en = set()

        # 1. Base form example
        base_obj = None
        for _, en_s, zh_s in word_sents.get(k, [])[:20]:
            # Avoid sentences where word is used right after have/has/had (for AAA/ABA verbs)
            if re.search(rf"\b(have|has|had|been|was|were)\s+{re.escape(k)}\b", en_s, re.I):
                continue
            used_en.add(en_s)
            base_obj = {"ex": en_s, "ex_zh": zh_s, "cue": extract_cue(en_s, "base")}
            tat_base += 1
            break
        if not base_obj:
            base_obj = {
                "ex": f"We often {w} in this situation.",
                "ex_zh": f"在这种情况下我们经常{zh_short or w}。",
                "cue": "often",
            }

        # 2. Past simple example
        past_obj = None
        for pf in past_forms:
            for _, en_s, zh_s in word_sents.get(pf.lower(), [])[:25]:
                if en_s in used_en:
                    continue
                if re.search(rf"\b(have|has|had|'ve|'d|been)\s+(?:already\s+|never\s+|just\s+)?{re.escape(pf)}\b", en_s, re.I):
                    continue
                used_en.add(en_s)
                past_obj = {"ex": en_s, "ex_zh": zh_s, "cue": extract_cue(en_s, "past")}
                tat_past += 1
                break
            if past_obj:
                break
        if not past_obj:
            past_obj = {
                "ex": f"They {past_primary} carefully yesterday.",
                "ex_zh": f"昨天他们认真地{zh_short or past_primary}了。",
                "cue": "yesterday",
            }

        # 3. Past participle example (strictly prefer have/has/had/be + pp context!)
        pp_obj = None
        for ppf in pp_forms:
            for _, en_s, zh_s in pp_sents.get(ppf.lower(), [])[:25]:
                if en_s in used_en:
                    continue
                used_en.add(en_s)
                pp_obj = {"ex": en_s, "ex_zh": zh_s, "cue": extract_cue(en_s, "pp")}
                tat_pp += 1
                break
            if pp_obj:
                break
        if not pp_obj:
            pp_obj = {
                "ex": f"She has already {pp_primary} it before.",
                "ex_zh": f"她以前已经{zh_short or pp_primary}过了。",
                "cue": "has already",
            }

        entry["forms"] = {"base": base_obj, "past": past_obj, "pp": pp_obj}

    dict_path.write_text(json.dumps(dict_data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    size_kb = dict_path.stat().st_size / 1024
    print(f"Updated {dict_path.name}: {len(irr_recs)} verbs ({size_kb:.1f} KB)")
    print(f"  Curated 3-tense: {curated_cnt}, Tatoeba matched: base={tat_base}, past={tat_past}, pp={tat_pp}")


if __name__ == "__main__":
    main()
