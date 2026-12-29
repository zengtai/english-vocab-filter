#!/usr/bin/env python3
"""
Comprehensive learner-grade dictionary quality patcher for all vocab/dict_*.json files.
Fixes:
  1. Polluted closed-class words (prep., pron., conj., articles, interjections) where
     unfiltered WordNet or Webster 1913 produced wrong-POS / absurd definitions
     (e.g. despite -> 'lack of respect...', at -> 'radioactive element', us -> 'USA', who -> 'UN agency').
  2. All remaining missing English definitions (`en`) and missing/garbled Chinese glosses (`zh`)
     across compulsory2022, cet46, oxford5000_uk, oxford5000_us, and cefr_j
     (e.g. qipao garbled bytes, download '卸载；下栽', tcm, eco, cpc, café, cliché, résumé).
  3. POS/sense alignment mismatches (e.g. digest, polish, transport) and senses[0] ordering
     so complete senses (with both zh and en) come first.
  4. Accurate US/UK IPA overrides for patched function words & missing accents.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Format: word_lower -> (pos, zh, en, us_ipa?, uk_ipa?)
CLOSED_CLASS_FIXES: dict[str, tuple[str, str, str, str, str]] = {
    # --- Prepositions ---
    "according to": ("prep.", "根据；按照；据……所说", "as stated or reported by; in agreement with", "/əˈkɔːrdɪŋ tuː/", "/əˈkɔːdɪŋ tuː/"),
    "against": ("prep.", "反对；违背；紧靠；防备", "opposed to; touching or leaning on; in defense from", "/əˈɡenst/", "/əˈɡenst/"),
    "alongside": ("prep.", "在……旁边；与……一起", "next to or at the side of; together with", "/əˌlɔːŋˈsaɪd/", "/əˌlɒŋˈsaɪd/"),
    "amid": ("prep.", "在……之中；在……期间", "in the middle of; surrounded by", "/əˈmɪd/", "/əˈmɪd/"),
    "amidst": ("prep.", "在……之中；处于……当中", "in the middle of or surrounded by (formal)", "/əˈmɪdst/", "/əˈmɪdst/"),
    "among": ("prep.", "在……之中（三者及以上）", "in the middle of or shared by three or more people or things", "/əˈmʌŋ/", "/əˈmʌŋ/"),
    "amongst": ("prep.", "在……之中（英式正式）", "in the middle of or surrounded by (British / formal)", "/əˈmʌŋst/", "/əˈmʌŋst/"),
    "at": ("prep.", "在（某处/某时刻）；向；对", "used to show a specific place, time, rate, or direction", "/æt; ət/", "/æt; ət/"),
    "because of": ("prep.", "因为；由于", "as a result of; owing to", "/bɪˈkɔːz əv/", "/bɪˈkɒz əv/"),
    "beneath": ("prep.", "在……下面；低于", "directly under or at a lower level than", "/bɪˈniːθ/", "/bɪˈniːθ/"),
    "beside": ("prep.", "在……旁边；与……相比", "next to; at the side of", "/bɪˈsaɪd/", "/bɪˈsaɪd/"),
    "between": ("prep.", "在……之间（两者）", "in the space or time separating two people, things, or points", "/bɪˈtwiːn/", "/bɪˈtwiːn/"),
    "beyond": ("prep.", "在……那边；超过；超出", "on the further side of; more than or outside the limit of", "/bɪˈjɑːnd/", "/bɪˈjɒnd/"),
    "by": ("prep.", "被；通过；在……旁；在……之前", "near; not later than; showing the agent or means of an action", "/baɪ/", "/baɪ/"),
    "concerning": ("prep.", "关于；涉及", "about; relating to", "/kənˈsɜːrnɪŋ/", "/kənˈsɜːnɪŋ/"),
    "considering": ("prep.", "考虑到；鉴于", "taking into account; in view of", "/kənˈsɪdərɪŋ/", "/kənˈsɪdərɪŋ/"),
    "despite": ("prep.", "尽管；即使；不管", "in spite of; without being affected by", "/dɪˈspaɪt/", "/dɪˈspaɪt/"),
    "during": ("prep.", "在……期间", "throughout or at some point within a period of time", "/ˈdʊrɪŋ/", "/ˈdjʊərɪŋ/"),
    "except": ("prep.", "除……之外", "not including; other than", "/ɪkˈsept/", "/ɪkˈsept/"),
    "for": ("prep.", "为了；给；对于；持续（一段时间）", "intended to help or belong to; during a length of time; because of", "/fɔːr; fər/", "/fɔː(r); fə(r)/"),
    "from": ("prep.", "从；来自；自……起", "showing the starting point, origin, source, or distance", "/frɑːm; frəm/", "/frɒm; frəm/"),
    "including": ("prep.", "包括；包含", "containing as part of a whole", "/ɪnˈkluːdɪŋ/", "/ɪnˈkluːdɪŋ/"),
    "instead of": ("prep.", "代替；而不是", "in place of someone or something else", "/ɪnˈsted əv/", "/ɪnˈsted əv/"),
    "into": ("prep.", "进入；到……里面；变成", "moving to the inside of; changing to a different state", "/ˈɪntuː/", "/ˈɪntuː/"),
    "minus": ("prep.", "减去；负的；零下的", "less by; with the subtraction of; below zero", "/ˈmaɪnəs/", "/ˈmaɪnəs/"),
    "next to": ("prep.", "紧挨着；在……旁边；几乎", "right beside; immediately adjacent to", "/ˈnekst tuː/", "/ˈnekst tuː/"),
    "of": ("prep.", "……的；属于；由……组成", "showing belonging, connection, quantity, or composition", "/ʌv; əv/", "/ɒv; əv/"),
    "on to": ("prep.", "到……上面；朝……（同 onto）", "moving to a position on a surface (variant of 'onto')", "/ˈɑːn tuː/", "/ˈɒn tuː/"),
    "onto": ("prep.", "到……上；在……表面上", "moving to a position on top of a surface", "/ˈɑːntuː/", "/ˈɒntuː/"),
    "out of": ("prep.", "从……里面出来；缺乏；由于", "moving away from the inside of; no longer having", "/ˈaʊt əv/", "/ˈaʊt əv/"),
    "owing to": ("prep.", "由于；因为", "because of; as a result of", "/ˈoʊɪŋ tuː/", "/ˈəʊɪŋ tuː/"),
    "per": ("prep.", "每；按照", "for each (used with rates, prices, or amounts)", "/pɜːr/", "/pɜː(r)/"),
    "regarding": ("prep.", "关于；至于", "concerning; with respect to", "/rɪˈɡɑːrdɪŋ/", "/rɪˈɡɑːdɪŋ/"),
    "throughout": ("prep.", "遍及；贯穿整个……期间", "in every part of; from beginning to end of", "/θruːˈaʊt/", "/θruːˈaʊt/"),
    "till": ("prep.", "直到（同 until，多用于口语）", "up to the time of (less formal form of 'until')", "/tɪl/", "/tɪl/"),
    "to": ("prep.", "向；到；给；为了", "showing direction, destination, recipient, or the infinitive form", "/tuː; tə/", "/tuː; tə/"),
    "toward": ("prep.", "朝；向；对于（美式常用）", "in the direction of (preferred in US English)", "/tɔːrd/", "/tɔːd/"),
    "towards": ("prep.", "朝；向；对于（英式常用）", "in the direction of (preferred in UK English)", "/tɔːrdz/", "/tɔːdz/"),
    "under": ("prep.", "在……下面；低于；处于……之下", "directly below; less than; controlled or affected by", "/ˈʌndər/", "/ˈʌndə(r)/"),
    "unlike": ("prep.", "不像；与……不同", "different from; not typical of", "/ˌʌnˈlaɪk/", "/ˌʌnˈlaɪk/"),
    "until": ("prep.", "直到；在……之前", "up to the point in time or the event mentioned", "/ənˈtɪl/", "/ənˈtɪl/"),
    "unto": ("prep.", "向；到（古/书面用法）", "to (archaic or literary form)", "/ˈʌntuː/", "/ˈʌntuː/"),
    "upon": ("prep.", "在……之上；一……就（正式）", "on (more formal version of 'on')", "/əˈpɑːn/", "/əˈpɒn/"),
    "versus": ("prep.", "对；与……相对/相比", "as opposed to; in contrast or competition with", "/ˈvɜːrsəs/", "/ˈvɜːsəs/"),
    "via": ("prep.", "经由；通过；借助", "traveling through a place; by means of", "/ˈvaɪə/", "/ˈvaɪə/"),
    "with": ("prep.", "和……一起；用；带着；具有", "accompanied by; using; having or carrying", "/wɪð/", "/wɪð/"),
    "within": ("prep.", "在……之内；不超过", "inside the limits of a place, time, or amount", "/wɪˈðɪn/", "/wɪˈðɪn/"),
    "without": ("prep.", "没有；不；缺乏", "not having, using, or accompanied by", "/wɪˈðaʊt/", "/wɪˈðaʊt/"),

    # --- Conjunctions ---
    "albeit": ("conj.", "虽然；尽管", "even though; although", "/ˌɔːlˈbiːɪt/", "/ˌɔːlˈbiːɪt/"),
    "although": ("conj.", "虽然；尽管", "in spite of the fact that; even though", "/ɔːlˈðoʊ/", "/ɔːlˈðəʊ/"),
    "and": ("conj.", "和；与；而且", "used to connect words, phrases, or clauses together", "/ænd; ənd/", "/ænd; ənd/"),
    "as": ("conj.", "当……时；因为；如同；作为", "while; because; in the same way that; in the role of", "/æz; əz/", "/æz; əz/"),
    "because": ("conj.", "因为；由于", "for the reason that", "/bɪˈkɔːz/", "/bɪˈkɒz/"),
    "but": ("conj.", "但是；然而；除……外", "used to introduce a contrast or exception", "/bʌt; bət/", "/bʌt; bət/"),
    "if": ("conj.", "如果；倘若；是否", "introducing a condition or asking whether something is true", "/ɪf/", "/ɪf/"),
    "lest": ("conj.", "唯恐；以免（正式）", "in order to prevent something bad from happening (formal)", "/lest/", "/lest/"),
    "nor": ("conj.", "也不；也没有", "used to introduce another negative statement after 'neither' or 'not'", "/nɔːr/", "/nɔː(r)/"),
    "or": ("conj.", "或者；还是；否则", "used to link alternatives or choices", "/ɔːr; ər/", "/ɔː(r); ə(r)/"),
    "provided": ("conj.", "倘若；只要（条件连词）", "on the condition that; if only", "/prəˈvaɪdɪd/", "/prəˈvaɪdɪd/"),
    "than": ("conj.", "比（用于比较）", "used to compare two people, things, or amounts", "/ðæn; ðən/", "/ðæn; ðən/"),
    "unless": ("conj.", "除非；如果不", "except if; only if not", "/ənˈles/", "/ənˈles/"),
    "whenever": ("conj.", "每当；无论何时", "at whatever time; every time that", "/wenˈevər/", "/wenˈevə(r)/"),
    "whereas": ("conj.", "然而；鉴于；而", "in contrast or comparison with the fact that", "/ˌwerˈæz/", "/ˌweərˈæz/"),
    "whereby": ("conj.", "凭此；借以；从而", "by which; through which", "/ˌwerˈbaɪ/", "/ˌweəˈbaɪ/"),
    "wherever": ("conj.", "无论哪里；在任何地方", "in or to whatever place", "/werˈevər/", "/weərˈevə(r)/"),
    "whether": ("conj.", "是否；不论", "expressing a doubt or choice between alternatives", "/ˈweðər/", "/ˈweðə(r)/"),
    "whilst": ("conj.", "当……时；然而（英式正式）", "while; although (chiefly British)", "/waɪlst/", "/waɪlst/"),

    # --- Pronouns ---
    "another": ("pron.", "另一个；再一个", "one more; an additional or different one", "/əˈnʌðər/", "/əˈnʌðə(r)/"),
    "any": ("pron.", "任何；一些（用于疑问/否定）", "one or some of a thing, no matter which", "/ˈeni/", "/ˈeni/"),
    "anybody": ("pron.", "任何人（同 anyone）", "any person (synonym of 'anyone')", "/ˈenibɑːdi/", "/ˈenibɒdi/"),
    "anyone": ("pron.", "任何人；随便哪个人", "any person at all", "/ˈeniwʌn/", "/ˈeniwʌn/"),
    "anything": ("pron.", "任何事物；无论什么", "any thing, event, or matter at all", "/ˈeniθɪŋ/", "/ˈeniθɪŋ/"),
    "both": ("pron.", "两者都；双方", "the two people or things together", "/boʊθ/", "/bəʊθ/"),
    "each": ("pron.", "每个；各自", "every individual one of two or more considered separately", "/iːtʃ/", "/iːtʃ/"),
    "each other": ("pron.", "互相；彼此", "used to show a mutual action between two or more people", "/ˌiːtʃ ˈʌðər/", "/ˌiːtʃ ˈʌðə(r)/"),
    "every": ("det.", "每个；每一", "used to refer to all individual members of a group without exception", "/ˈevri/", "/ˈevri/"),
    "everybody": ("pron.", "每个人；人人（同 everyone）", "every person (synonym of 'everyone')", "/ˈevribɑːdi/", "/ˈevribɒdi/"),
    "everyone": ("pron.", "每个人；所有人", "every person; all people", "/ˈevriwʌn/", "/ˈevriwʌn/"),
    "everything": ("pron.", "每件事；一切", "all things; all that matters", "/ˈevriθɪŋ/", "/ˈevriθɪŋ/"),
    "few": ("pron.", "很少；没几个", "not many; only a small number of", "/fjuː/", "/fjuː/"),
    "he": ("pron.", "他（主格）", "used to refer to a male person or animal already mentioned", "/hiː/", "/hiː/"),
    "her": ("pron.", "她（宾格）；她的", "belonging to a female person; object form of 'she'", "/hɜːr; hər/", "/hɜː(r); hə(r)/"),
    "hers": ("pron.", "她的（名词性物主代词）", "the thing or things belonging to her", "/hɜːrz/", "/hɜːz/"),
    "herself": ("pron.", "她自己；她本人", "reflexive form of 'she' or 'her'", "/hɜːrˈself/", "/hɜːˈself/"),
    "him": ("pron.", "他（宾格）", "object form of 'he'", "/hɪm/", "/hɪm/"),
    "himself": ("pron.", "他自己；他本人", "reflexive form of 'he' or 'him'", "/hɪmˈself/", "/hɪmˈself/"),
    "his": ("pron.", "他的", "belonging to or associated with a male person", "/hɪz/", "/hɪz/"),
    "i": ("pron.", "我（主格）", "used by a speaker to refer to himself or herself", "/aɪ/", "/aɪ/"),
    "its": ("pron.", "它的", "belonging to or associated with a thing or animal", "/ɪts/", "/ɪts/"),
    "itself": ("pron.", "它自己；本身", "reflexive form of 'it'", "/ɪtˈself/", "/ɪtˈself/"),
    "many": ("pron.", "许多；很多（可数）", "a large number of people or things", "/ˈmeni/", "/ˈmeni/"),
    "me": ("pron.", "我（宾格）", "object form of 'I'", "/miː/", "/miː/"),
    "my": ("pron.", "我的", "belonging to or associated with the speaker", "/maɪ/", "/maɪ/"),
    "myself": ("pron.", "我自己；我本人", "reflexive form of 'I' or 'me'", "/maɪˈself/", "/maɪˈself/"),
    "no one": ("pron.", "没有人；谁也不", "not any person; nobody", "/ˈnoʊ wʌn/", "/ˈnəʊ wʌn/"),
    "nobody": ("pron.", "没有人；无名小卒", "no person; no one", "/ˈnoʊbɑːdi/", "/ˈnəʊbɒdi/"),
    "none": ("pron.", "没有一个；毫无", "not any; not one", "/nʌn/", "/nʌn/"),
    "nothing": ("pron.", "没有什么；无事", "not anything; no single thing", "/ˈnʌθɪŋ/", "/ˈnʌθɪŋ/"),
    "one": ("pron.", "一；一个；泛指某人", "the number 1; a single person or thing", "/wʌn/", "/wʌn/"),
    "oneself": ("pron.", "自己；自身", "reflexive form of the indefinite pronoun 'one'", "/wʌnˈself/", "/wʌnˈself/"),
    "other": ("pron.", "其他的；另一个", "different from the one already mentioned; additional", "/ˈʌðər/", "/ˈʌðə(r)/"),
    "our": ("pron.", "我们的", "belonging to or associated with us", "/ˈaʊər/", "/ˈaʊə(r)/"),
    "ours": ("pron.", "我们的（名词性物主代词）", "the thing or things belonging to us", "/ˈaʊərz/", "/ˈaʊəz/"),
    "ourselves": ("pron.", "我们自己", "reflexive form of 'we' or 'us'", "/ˌaʊərˈselvz/", "/ˌaʊəˈselvz/"),
    "several": ("pron.", "几个；若干", "more than two but not many", "/ˈsevrəl/", "/ˈsevrəl/"),
    "she": ("pron.", "她（主格）", "used to refer to a female person or animal already mentioned", "/ʃiː/", "/ʃiː/"),
    "some": ("pron.", "一些；若干；某个", "an unspecified amount or number of people or things", "/sʌm; səm/", "/sʌm; səm/"),
    "somebody": ("pron.", "某人；有人（同 someone）", "some person (synonym of 'someone')", "/ˈsʌmbɑːdi/", "/ˈsʌmbɒdi/"),
    "someone": ("pron.", "某人；有人", "an unknown or unspecified person", "/ˈsʌmwʌn/", "/ˈsʌmwʌn/"),
    "something": ("pron.", "某事；某物", "an unspecified or unknown thing", "/ˈsʌmθɪŋ/", "/ˈsʌmθɪŋ/"),
    "such": ("pron.", "这样的；如此的", "of the type previously mentioned; to a great degree", "/sʌtʃ/", "/sʌtʃ/"),
    "their": ("pron.", "他们的；她们的；它们的", "belonging to or associated with people or things mentioned", "/ðer/", "/ðeə(r)/"),
    "theirs": ("pron.", "他们的（名词性物主代词）", "the thing or things belonging to them", "/ðerz/", "/ðeəz/"),
    "them": ("pron.", "他们；她们；它们（宾格）", "object form of 'they'", "/ðem; ðəm/", "/ðem; ðəm/"),
    "themselves": ("pron.", "他们自己", "reflexive form of 'they' or 'them'", "/ðəmˈselvz/", "/ðəmˈselvz/"),
    "these": ("pron.", "这些", "plural of 'this'; referring to nearby people or things", "/ðiːz/", "/ðiːz/"),
    "they": ("pron.", "他们；她们；它们（主格）", "used to refer to two or more people or things already mentioned", "/ðeɪ/", "/ðeɪ/"),
    "this": ("pron.", "这；这个", "referring to a specific nearby person, thing, or idea", "/ðɪs/", "/ðɪs/"),
    "those": ("pron.", "那些", "plural of 'that'; referring to farther people or things", "/ðoʊz/", "/ðəʊz/"),
    "us": ("pron.", "我们（宾格）", "object form of 'we'", "/ʌs; əs/", "/ʌs; əs/"),
    "we": ("pron.", "我们（主格）", "used by a speaker to refer to himself/herself and others", "/wiː/", "/wiː/"),
    "what": ("pron.", "什么；多么", "asking for information about something; the thing that", "/wɑːt/", "/wɒt/"),
    "whatever": ("pron.", "无论什么；任何事物", "anything or everything of any kind", "/wɑːtˈevər/", "/wɒtˈevə(r)/"),
    "which": ("pron.", "哪一个；哪个（关系代词）", "asking to choose among alternatives; introducing extra info", "/wɪtʃ/", "/wɪtʃ/"),
    "whichever": ("pron.", "无论哪一个", "any one of a specific set of alternatives", "/wɪtʃˈevər/", "/wɪtʃˈevə(r)/"),
    "who": ("pron.", "谁（主格/关系代词）", "asking which person; introducing a clause about a person", "/huː/", "/huː/"),
    "whoever": ("pron.", "无论谁；任何人", "any person who; the person who", "/huːˈevər/", "/huːˈevə(r)/"),
    "whom": ("pron.", "谁（宾格，正式）", "object form of 'who' (formal)", "/huːm/", "/huːm/"),
    "whose": ("pron.", "谁的", "belonging to or associated with which person", "/huːz/", "/huːz/"),
    "you": ("pron.", "你；你们", "the person or people being addressed", "/juː; jə/", "/juː; jə/"),
    "your": ("pron.", "你的；你们的", "belonging to or associated with the person addressed", "/jʊr; jər/", "/jɔː(r); jə(r)/"),
    "yours": ("pron.", "你的；你们的（名词性物主代词）", "the thing or things belonging to you", "/jʊrz/", "/jɔːz/"),
    "yourself": ("pron.", "你自己", "reflexive form of singular 'you'", "/jʊrˈself/", "/jɔːˈself/"),
    "yourselves": ("pron.", "你们自己", "reflexive form of plural 'you'", "/jʊrˈselvz/", "/jɔːˈselvz/"),

    # --- Common interjections / adverbs / numerals / misc `other` ---
    "ah": ("interj.", "啊；哦（表示惊讶/理解/舒畅）", "expressing surprise, realization, pleasure, or sympathy", "/ɑː/", "/ɑː/"),
    "bye": ("interj.", "再见（goodbye 的简称）", "short for 'goodbye'", "/baɪ/", "/baɪ/"),
    "gee": ("interj.", "哎呀；哇（口语感叹）", "mild exclamation of surprise or enthusiasm", "/dʒiː/", "/dʒiː/"),
    "goodness": ("interj.", "天哪；哎呀", "exclamation expressing surprise, shock, or relief", "/ˈɡʊdnəs/", "/ˈɡʊdnəs/"),
    "hey": ("interj.", "嘿；嗨（引起注意/打招呼）", "used to attract attention, greet someone, or express surprise", "/heɪ/", "/heɪ/"),
    "hi": ("interj.", "嗨；你好", "an informal greeting", "/haɪ/", "/haɪ/"),
    "no": ("adv.", "不；不是；没有", "used to give a negative answer or express refusal", "/noʊ/", "/nəʊ/"),
    "oh": ("interj.", "哦；啊（表示惊讶/恍然大悟）", "expressing surprise, realization, disappointment, or pain", "/oʊ/", "/əʊ/"),
    "ow": ("interj.", "哎哟（表示突然疼痛）", "expressing sudden pain", "/aʊ/", "/aʊ/"),
    "wow": ("interj.", "哇（表示惊叹或赞赏）", "expressing astonishment, admiration, or excitement", "/waʊ/", "/waʊ/"),
    "yeah": ("adv.", "是；好的（口语）", "informal way of saying 'yes'", "/jeə/", "/jeə/"),
    "yes": ("adv.", "是；是的", "used to give a positive answer or express agreement", "/jes/", "/jes/"),
    "zero": ("num.", "零；0", "the number 0; no quantity or value", "/ˈzɪroʊ/", "/ˈzɪərəʊ/"),
    "why": ("adv.", "为什么；为何", "for what reason or purpose", "/waɪ/", "/waɪ/"),
}

# All remaining words missing `en` (or having garbled/bad `zh`) across all 5 standard decks
EXTRA_WORD_FIXES: dict[str, tuple[str, str, str, str, str]] = {
    "affordability": ("n.", "支付能力；可负担性", "the quality of being reasonably priced and easy to afford", "/əˌfɔːrdəˈbɪləti/", "/əˌfɔːdəˈbɪləti/"),
    "air-conditioner": ("n.", "空调；空气调节器", "a machine that cools or controls the temperature of a room", "/ˈer kənˌdɪʃənər/", "/ˈeə kənˌdɪʃənə(r)/"),
    "antistatic": ("adj.", "抗静电的", "preventing the buildup of static electricity", "/ˌæntiˈstætɪk/", "/ˌæntiˈstætɪk/"),
    "antivirus": ("n.", "杀毒软件；抗病毒", "software designed to detect and remove computer viruses", "/ˌæntiˈvaɪrəs/", "/ˌæntiˈvaɪrəs/"),
    "any more": ("adv.", "（不）再", "any longer (used in negative sentences and questions)", "/ˌeni ˈmɔːr/", "/ˌeni ˈmɔː(r)/"),
    "audio": ("n.", "音频；声音", "recorded or broadcast sound", "/ˈɔːdioʊ/", "/ˈɔːdiəʊ/"),
    "babysit": ("v.", "临时照看（小孩）", "to take care of children while their parents are away", "/ˈbeɪbisɪt/", "/ˈbeɪbisɪt/"),
    "bbq": ("n.", "烧烤（barbecue 缩写）", "short for barbecue; outdoor grilled food or gathering", "/ˌbiːbiːˈkjuː/", "/ˌbiːbiːˈkjuː/"),
    "beijing opera": ("n.", "京剧", "a traditional form of Chinese opera combining music, dance, and drama", "", ""),
    "beijing roast duck": ("n.", "北京烤鸭", "a famous Beijing dish of roasted duck served with thin pancakes", "", ""),
    "best-seller": ("n.", "畅销书；畅销品", "a book or product that sells in very large numbers", "/ˌbestˈselər/", "/ˌbestˈselə(r)/"),
    "bio": ("n.", "个人简介；小传", "short for biography; a brief account of someone's life", "/ˈbaɪoʊ/", "/ˈbaɪəʊ/"),
    "broadband": ("n.", "宽带；高速网络", "a high-capacity internet connection", "/ˈbrɔːdbænd/", "/ˈbrɔːdbænd/"),
    "budget": ("n.", "预算；经费", "a plan for how money will be spent over a period of time", "/ˈbʌdʒɪt/", "/ˈbʌdʒɪt/"),
    "café": ("n.", "咖啡馆；小餐馆", "a small restaurant serving coffee, drinks, and light meals", "/kæˈfeɪ/", "/ˈkæfeɪ/"),
    "carbon footprint": ("n.", "碳足迹；碳排放量", "the total amount of greenhouse gases caused by an activity or person", "/ˈkɑːrbən ˈfʊtprɪnt/", "/ˈkɑːbən ˈfʊtprɪnt/"),
    "carpool": ("n.", "拼车", "an arrangement where people share a car ride together", "/ˈkɑːrpuːl/", "/ˈkɑːpuːl/"),
    "cashpoint": ("n.", "自动取款机（英式 ATM）", "a cash machine or ATM (British English)", "/ˈkæʃpɔɪnt/", "/ˈkæʃpɔɪnt/"),
    "cell-phone": ("n.", "移动电话；手机", "a portable wireless telephone (cell phone)", "/ˈsel foʊn/", "/ˈsel fəʊn/"),
    "centigrade": ("n.", "摄氏（温度）", "relating to the Celsius temperature scale (0°–100°)", "/ˈsentɪɡreɪd/", "/ˈsentɪɡreɪd/"),
    "check-in counter": ("n.", "值机柜台；登记处", "a counter at an airport or hotel where guests register", "", ""),
    "check-in desk": ("n.", "值机柜台；前台", "a desk where passengers or guests check in", "", ""),
    "children's day": ("n.", "儿童节", "a day celebrating children (June 1 in China)", "", ""),
    "cliché": ("n.", "陈词滥调；老套说法", "an overused phrase or idea lacking originality", "/kliːˈʃeɪ/", "/ˈkliːʃeɪ/"),
    "compensatory": ("adj.", "补偿性的；弥补的", "intended to make up for a loss, damage, or shortcoming", "/kəmˈpensətɔːri/", "/ˌkɒmpenˈseɪtəri/"),
    "conferencing": ("n.", "远程会议；视频/电话会议", "holding meetings remotely via video or phone", "/ˈkɑːnfərənsɪŋ/", "/ˈkɒnfərənsɪŋ/"),
    "core": ("n.", "核心；中心部分", "the central or most important part of something", "/kɔːr/", "/kɔː(r)/"),
    "coup d'état": ("n.", "政变", "a sudden, illegal seizure of power from a government", "/ˌkuː deɪˈtɑː/", "/ˌkuː deɪˈtɑː/"),
    "cpc": ("n.", "中国共产党（Communist Party of China）", "Communist Party of China", "/ˌsiːpiːˈsiː/", "/ˌsiːpiːˈsiː/"),
    "cream": ("n.", "奶油；乳霜", "the thick yellowish liquid from milk; a soft skin lotion", "/kriːm/", "/kriːm/"),
    "cryptocurrency": ("n.", "加密货币", "a digital currency secured by cryptography", "/ˌkrɪptoʊˈkɜːrənsi/", "/ˌkrɪptəʊˈkʌrənsi/"),
    "cult": ("n.", "邪教；狂热崇拜；小众热潮", "a group with extreme devotion, or a passionate niche following", "/kʌlt/", "/kʌlt/"),
    "cyberaddict": ("n.", "网瘾者；重度上网者", "a person who spends excessive time online", "", ""),
    "cybercafé": ("n.", "网吧", "a café offering computers with internet access", "/ˈsaɪbər kæfeɪ/", "/ˈsaɪbə kæfeɪ/"),
    "cyberpet": ("n.", "电子宠物", "a virtual pet kept on a computer or handheld device", "", ""),
    "cyberschool": ("n.", "网校；网络学校", "an online school where courses are delivered over the internet", "", ""),
    "dairy": ("n.", "乳制品；奶牛场", "milk and foods made from milk, or a farm producing them", "/ˈderi/", "/ˈdeəri/"),
    "decision-making": ("n.", "决策；做决定", "the process of making important choices", "/dɪˈsɪʒən ˌmeɪkɪŋ/", "/dɪˈsɪʒən ˌmeɪkɪŋ/"),
    "designer": ("n.", "设计师", "a person who plans the look or structure of things", "/dɪˈzaɪnər/", "/dɪˈzaɪnə(r)/"),
    "diplomatic": ("adj.", "外交的；圆滑得体的", "relating to relations between countries; tactful", "/ˌdɪpləˈmætɪk/", "/ˌdɪpləˈmætɪk/"),
    "double ninth festival": ("n.", "重阳节", "a traditional Chinese festival celebrated on the 9th day of the 9th lunar month", "", ""),
    "download": ("v.", "下载（数据/文件）", "to copy data or files from the internet to a device", "/ˈdaʊnloʊd/", "/ˈdaʊnləʊd/"),
    "dragon boat festival": ("n.", "端午节", "a traditional Chinese festival with dragon boat races and zongzi", "", ""),
    "eco": ("adj.", "环保的；生态的", "relating to the environment or ecology (eco-friendly)", "/ˈiːkoʊ/", "/ˈiːkəʊ/"),
    "edit": ("v.", "编辑；剪辑；修改", "to revise, correct, or arrange text, video, or audio", "/ˈedɪt/", "/ˈedɪt/"),
    "environmentally friendly": ("adj.", "环保的；对环境无害的", "not harmful to the natural environment", "", ""),
    "extreme sports": ("n.", "极限运动", "sports involving high speed, height, or danger", "", ""),
    "family": ("n.", "家庭；家人", "a group of people related by blood, marriage, or close care", "/ˈfæməli/", "/ˈfæməli/"),
    "fellow": ("adj.", "同类的；同伴的", "sharing the same situation, group, or interest", "/ˈfeloʊ/", "/ˈfeləʊ/"),
    "film-maker": ("n.", "电影制作人；导演", "a person who directs or produces films", "/ˈfɪlmˌmeɪkər/", "/ˈfɪlmˌmeɪkə(r)/"),
    "first-floor": ("adj.", "一楼的（美）；二楼的（英）", "located on the ground floor (US) or the floor above ground (UK)", "", ""),
    "folk": ("n.", "民间音乐；人们（口语）", "people in general, or traditional music and culture", "/foʊk/", "/fəʊk/"),
    "follow-up": ("n.", "后续跟进；续篇", "a further action or check after an earlier event", "/ˈfɑːloʊ ʌp/", "/ˈfɒləʊ ʌp/"),
    "fun": ("n.", "乐趣；愉快的事", "enjoyment, amusement, or lighthearted pleasure", "/fʌn/", "/fʌn/"),
    "glocal": ("adj.", "全球本土化的", "combining global and local perspectives or products", "/ˈɡloʊkəl/", "/ˈɡləʊkəl/"),
    "grown-up": ("n.", "成年人；大人", "an adult", "/ˈɡroʊn ʌp/", "/ˈɡrəʊn ʌp/"),
    "hairdryer": ("n.", "吹风机", "a handheld electric device for drying hair", "/ˈherˌdraɪər/", "/ˈheəˌdraɪə(r)/"),
    "hanging": ("adj.", "悬挂的；垂下的", "suspended from above; fastened at the top", "/ˈhæŋɪŋ/", "/ˈhæŋɪŋ/"),
    "have to": ("v.", "必须；不得不", "to be required or obliged to do something", "/ˈhæv tə/", "/ˈhæv tə/"),
    "headteacher": ("n.", "校长（英式）", "the principal or head of a school (British English)", "/ˌhedˈtiːtʃər/", "/ˌhedˈtiːtʃə(r)/"),
    "heart-warming": ("adj.", "暖心的；感人的", "causing feelings of happiness, comfort, or kindness", "/ˈhɑːrtˌwɔːrmɪŋ/", "/ˈhɑːtˌwɔːmɪŋ/"),
    "high-profile": ("adj.", "高调的；备受瞩目的", "attracting a lot of public attention or publicity", "/ˌhaɪˈproʊfaɪl/", "/ˌhaɪˈprəʊfaɪl/"),
    "hip hop": ("n.", "嘻哈音乐；街舞文化", "a style of music and culture with rap, beats, and breakdancing", "/ˈhɪp hɑːp/", "/ˈhɪp hɒp/"),
    "hiphop": ("n.", "嘻哈音乐；街舞文化", "a style of music and culture with rap, beats, and breakdancing", "/ˈhɪp hɑːp/", "/ˈhɪp hɒp/"),
    "ice-cream": ("n.", "冰淇淋", "a sweet frozen dessert made from milk or cream", "/ˈaɪs kriːm/", "/ˈaɪs kriːm/"),
    "id card": ("n.", "身份证；证件", "an official card proving a person's identity", "", ""),
    "labour day": ("n.", "劳动节", "a public holiday honoring workers (May 1 in China)", "", ""),
    "lantern festival": ("n.", "元宵节", "a Chinese festival on the 15th day of the 1st lunar month", "", ""),
    "line-up": ("n.", "阵容；排队队列", "a group of people or items arranged in order or scheduled to appear", "/ˈlaɪn ʌp/", "/ˈlaɪn ʌp/"),
    "long-standing": ("adj.", "长期存在的；由来已久的", "having existed or continued for a long time", "/ˌlɔːŋˈstændɪŋ/", "/ˌlɒŋˈstændɪŋ/"),
    "long-time": ("adj.", "长期的；老牌的", "existing or happening over a long period of time", "/ˈlɔːŋ taɪm/", "/ˈlɒŋ taɪm/"),
    "lot": ("pron.", "许多；大量（a lot）", "a large amount or number (usually 'a lot' or 'lots')", "/lɑːt/", "/lɒt/"),
    "may": ("modal v.", "可能；可以（大写 May 表五月）", "used to express possibility or ask/give permission (May = fifth month)", "/meɪ/", "/meɪ/"),
    "message board": ("n.", "留言板；论坛", "an online or physical board where people post messages", "", ""),
    "micrometre": ("n.", "微米（英式拼写）", "one millionth of a meter (British spelling of 'micrometer')", "/ˈmaɪkroʊmiːtər/", "/ˈmaɪkrəʊmiːtə(r)/"),
    "microwavable": ("adj.", "可微波加热的", "safe to heat or cook in a microwave oven", "/ˈmaɪkroʊweɪvəbəl/", "/ˈmaɪkrəʊweɪvəbəl/"),
    "mid-autumn festival": ("n.", "中秋节", "a Chinese harvest festival celebrating the full moon and mooncakes", "", ""),
    "might": ("modal v.", "可能；也许（may 的过去式）", "used to express possibility or make a polite suggestion", "/maɪt/", "/maɪt/"),
    "mommie": ("n.", "妈妈（昵称，同 mommy）", "affectionate child's word for mother (variant of 'mommy')", "/ˈmɑːmi/", "/ˈmɒmi/"),
    "mooncake": ("n.", "月饼", "a round Chinese pastry eaten during the Mid-Autumn Festival", "/ˈmuːnkeɪk/", "/ˈmuːnkeɪk/"),
    "moonscape": ("n.", "月球表面景观；荒凉地貌", "a landscape resembling the rocky surface of the moon", "/ˈmuːnskeɪp/", "/ˈmuːnskeɪp/"),
    "mount huangshan": ("n.", "黄山", "a famous scenic mountain range in Anhui Province, China", "", ""),
    "mount qomolangma": ("n.", "珠穆朗玛峰", "the world's highest mountain (Mount Everest)", "", ""),
    "mount taishan": ("n.", "泰山", "a historic sacred mountain in Shandong Province, China", "", ""),
    "mountaintop": ("n.", "山顶；峰顶", "the highest point or summit of a mountain", "/ˈmaʊntəntɑːp/", "/ˈmaʊntəntɒp/"),
    "nano": ("adj.", "纳米级的；极微小的", "relating to one billionth of a unit or extremely small scale", "/ˈnænoʊ/", "/ˈnænəʊ/"),
    "national day": ("n.", "国庆节", "an annual holiday celebrating a country's founding", "", ""),
    "navy blue": ("adj.", "藏青色的；海军蓝的", "a very dark shade of blue", "/ˌneɪvi ˈbluː/", "/ˌneɪvi ˈbluː/"),
    "net surfer": ("n.", "网上冲浪者；网民", "a person who browses websites on the internet", "", ""),
    "netsurfer": ("n.", "网上冲浪者；网民", "a person who browses websites on the internet", "", ""),
    "next-door": ("adj.", "隔壁的；邻近的", "in the house, room, or building right beside yours", "/ˌnekstˈdɔːr/", "/ˌnekstˈdɔː(r)/"),
    "non-profit": ("adj.", "非营利的", "not established to make a profit", "/ˌnɑːnˈprɑːfɪt/", "/ˌnɒnˈprɒfɪt/"),
    "non-smoking": ("adj.", "无烟的；禁烟的", "where smoking is not allowed; not smoking", "/ˌnɑːnˈsmoʊkɪŋ/", "/ˌnɒnˈsməʊkɪŋ/"),
    "noticeboard": ("n.", "布告栏；公告牌", "a board for posting public notices or announcements", "/ˈnoʊtɪsbɔːrd/", "/ˈnəʊtɪsbɔːd/"),
    "nursing": ("n.", "护理；看护", "the profession or practice of caring for sick or injured people", "/ˈnɜːrsɪŋ/", "/ˈnɜːsɪŋ/"),
    "ought to": ("modal v.", "应该；应当", "used to express duty, moral obligation, or advice", "/ˈɔːt tuː/", "/ˈɔːt tuː/"),
    "overbook": ("v.", "超额预订", "to accept more bookings than there are seats or rooms available", "/ˌoʊvərˈbʊk/", "/ˌəʊvəˈbʊk/"),
    "paper-cut": ("n.", "剪纸", "a traditional decorative art made by cutting paper designs", "", ""),
    "paperless": ("adj.", "无纸化的", "operating with electronic documents instead of paper", "/ˈpeɪpərləs/", "/ˈpeɪpələs/"),
    "paramedic": ("n.", "急救医护人员", "a trained medical professional who gives emergency care", "/ˌpærəˈmedɪk/", "/ˌpærəˈmedɪk/"),
    "peking opera": ("n.", "京剧", "a traditional Chinese opera style combining singing, acting, and acrobatics", "", ""),
    "pen friend": ("n.", "笔友", "a friend you exchange letters or emails with", "", ""),
    "penfriend": ("n.", "笔友", "a friend you exchange letters or emails with", "/ˈpenfrend/", "/ˈpenfrend/"),
    "per cent": ("n.", "百分之……（英式拼写）", "out of every hundred (British spelling of 'percent')", "/pərˈsent/", "/pəˈsent/"),
    "pla": ("n.", "中国人民解放军", "People's Liberation Army (of China)", "/ˌpiːelˈeɪ/", "/ˌpiːelˈeɪ/"),
    "pla day": ("n.", "建军节（8 月 1 日）", "Army Day in China (August 1)", "", ""),
    "podcast": ("n.", "播客", "a digital audio series available to download or stream", "/ˈpɑːdkæst/", "/ˈpɒdkɑːst/"),
    "prehuman": ("adj.", "史前人类的；人类出现前的", "existing before modern humans evolved", "", ""),
    "preindustrial": ("adj.", "前工业化的；工业化前的", "before the development of modern industry", "/ˌpriːɪnˈdʌstriəl/", "/ˌpriːɪnˈdʌstriəl/"),
    "preschool": ("n.", "学前教育；幼儿园", "education or a school for young children before primary school", "/ˈpriːskuːl/", "/ˈpriːskuːl/"),
    "programer": ("n.", "程序员（常见拼写为 programmer）", "a computer programmer (variant spelling of 'programmer')", "/ˈproʊɡræmər/", "/ˈprəʊɡræmə(r)/"),
    "qipao": ("n.", "旗袍", "a close-fitting traditional Chinese dress for women", "", ""),
    "reconciliatory": ("adj.", "和解的；调和的", "intended to restore friendly relations or resolve conflict", "/ˌrekənˈsɪliətɔːri/", "/ˌrekənˈsɪliətəri/"),
    "refresh": ("v.", "刷新；使恢复精神", "to reload a page or make someone feel energized again", "/rɪˈfreʃ/", "/rɪˈfreʃ/"),
    "repaint": ("v.", "重新粉刷；重画", "to paint something again with a fresh coat", "/ˌriːˈpeɪnt/", "/ˌriːˈpeɪnt/"),
    "résumé": ("n.", "个人简历（美式，同 CV）", "a written summary of education and work experience", "/ˈrezəmeɪ/", "/ˈrezjʊmeɪ/"),
    "second-hand": ("adj.", "二手的；用过的", "previously owned or used by someone else", "/ˌsekəndˈhænd/", "/ˌsekəndˈhænd/"),
    "semi-colon": ("n.", "分号（；）", "a punctuation mark (;) linking closely related clauses", "/ˈsemikoʊlən/", "/ˈsemikəʊlən/"),
    "semi-final": ("n.", "半决赛", "a match played to decide who enters the final round", "/ˌsemiˈfaɪnəl/", "/ˌsemiˈfaɪnəl/"),
    "set-up": ("n.", "配置；安排；布局", "the way something is arranged, organized, or configured", "/ˈset ʌp/", "/ˈset ʌp/"),
    "showbiz": ("n.", "演艺界；娱乐圈", "informal term for the entertainment industry", "/ˈʃoʊbɪz/", "/ˈʃəʊbɪz/"),
    "smartphone": ("n.", "智能手机", "a mobile phone with computing features and internet access", "/ˈsmɑːrtfoʊn/", "/ˈsmɑːtfəʊn/"),
    "social networking": ("n.", "社交网络；网上社交", "using online platforms to connect and interact with people", "", ""),
    "sports center": ("n.", "体育中心（美式）", "a building or complex for indoor and outdoor sports", "", ""),
    "sports centre": ("n.", "体育中心（英式）", "a building or complex for indoor and outdoor sports (UK)", "", ""),
    "spring festival": ("n.", "春节", "Chinese New Year; the most important traditional Chinese holiday", "", ""),
    "spring festival couplets": ("n.", "春联", "pairs of poetic lines pasted on doorways for Chinese New Year", "", ""),
    "subplot": ("n.", "次要情节；副线", "a secondary storyline alongside the main plot", "/ˈsʌbplɑːt/", "/ˈsʌbplɒt/"),
    "take-off": ("n.", "起飞；骤然兴起", "the moment an aircraft leaves the ground, or sudden rapid growth", "/ˈteɪk ɔːf/", "/ˈteɪk ɒf/"),
    "tcm": ("n.", "中医（Traditional Chinese Medicine）", "Traditional Chinese Medicine", "/ˌtiːsiːˈem/", "/ˌtiːsiːˈem/"),
    "teachers' day": ("n.", "教师节", "a day honoring teachers (September 10 in China)", "", ""),
    "tee-shirt": ("n.", "T 恤衫（同 T-shirt）", "a short-sleeved casual shirt (variant of 'T-shirt')", "/ˈtiːʃɜːrt/", "/ˈtiːʃɜːt/"),
    "text message": ("n.", "短信", "a short written message sent electronically between phones", "", ""),
    "the atlantic ocean": ("n.", "大西洋", "the ocean separating Europe and Africa from the Americas", "", ""),
    "the changjiang river": ("n.", "长江", "China's longest river (also known as the Yangtze River)", "", ""),
    "the great wall": ("n.", "长城", "the historic series of fortifications across northern China", "", ""),
    "the indian ocean": ("n.", "印度洋", "the ocean bounded by Asia, Africa, and Australia", "", ""),
    "the pacific ocean": ("n.", "太平洋", "the largest and deepest ocean on Earth", "", ""),
    "the palace museum": ("n.", "故宫博物院", "the museum inside the Forbidden City in Beijing", "", ""),
    "the silk road": ("n.", "丝绸之路", "ancient trade routes connecting China with the Mediterranean", "", ""),
    "the united kingdom": ("n.", "英国；联合王国", "a country in northwestern Europe made up of four nations", "", ""),
    "the united states of america": ("n.", "美利坚合众国；美国", "a large country in North America consisting of 50 states", "", ""),
    "the yangtze river": ("n.", "长江", "China's longest river, flowing into the East China Sea", "", ""),
    "the yellow river": ("n.", "黄河", "a major river in northern China, known as the cradle of Chinese civilization", "", ""),
    "tian'anmen square": ("n.", "天安门广场", "a famous large public square in central Beijing", "", ""),
    "tomb-sweeping day": ("n.", "清明节", "a traditional Chinese festival for honoring ancestors", "", ""),
    "tracksuit": ("n.", "运动套装", "a matching loose jacket and pants worn for exercise", "/ˈtræksuːt/", "/ˈtræksuːt/"),
    "traditional chinese medicine": ("n.", "中医；中医药", "traditional medical practices originating in China", "", ""),
    "trans": ("adj.", "跨……的；跨性别的", "prefix/short form meaning 'across' or 'transgender'", "/trænz/", "/trænz/"),
    "used to": ("v.", "过去常常（现在不再如此）", "did regularly in the past but no longer do", "/ˈjuːst tə/", "/ˈjuːst tə/"),
    "vice": ("adj.", "副的（如 vice president）", "serving as deputy or second in command (also n. bad habit)", "/vaɪs/", "/vaɪs/"),
    "video clip": ("n.", "视频片段；短视频", "a short excerpt or recording of video", "", ""),
    "webcast": ("n.", "网络直播；网上广播", "a broadcast transmitted live or recorded over the internet", "/ˈwebkæst/", "/ˈwebkɑːst/"),
    "well-built": ("adj.", "体格健壮的；结构结实的", "strong and solidly constructed or muscular", "/ˌwelˈbɪlt/", "/ˌwelˈbɪlt/"),
    "well-organised": ("adj.", "有条理的；组织良好的（英式）", "arranged and managed efficiently (UK spelling)", "/ˌwelˈɔːrɡənaɪzd/", "/ˌwelˈɔːɡənaɪzd/"),
    "well-organized": ("adj.", "有条理的；组织良好的（美式）", "arranged and managed efficiently (US spelling)", "/ˌwelˈɔːrɡənaɪzd/", "/ˌwelˈɔːɡənaɪzd/"),
    "well-paid": ("adj.", "高薪的；待遇优厚的", "earning or offering a high salary", "/ˌwelˈpeɪd/", "/ˌwelˈpeɪd/"),
    "wi-fi": ("n.", "无线网络（Wi-Fi）", "a wireless technology connecting devices to the internet", "/ˈwaɪ faɪ/", "/ˈwaɪ faɪ/"),
    "women's day": ("n.", "妇女节", "International Women's Day, celebrated on March 8", "", ""),
    "workaholic": ("n.", "工作狂", "a person who works excessively and finds it hard to stop", "/ˌwɜːrkəˈhɔːlɪk/", "/ˌwɜːkəˈhɒlɪk/"),
    "worldview": ("n.", "世界观；人生观", "a person's overall philosophy or way of seeing the world", "/ˈwɜːrldvjuː/", "/ˈwɜːldvjuː/"),
    "wornout": ("adj.", "破旧的；筋疲力尽的（同 worn-out）", "damaged by use or completely exhausted (variant of 'worn-out')", "/ˌwɔːrnˈaʊt/", "/ˌwɔːnˈaʊt/"),
    # --- Additional truncated / dirty WordNet & ECDICT fixes caught by self_check.py ---
    "ascend": ("v.", "上升；攀登；升高", "to move upward or climb to a higher position or level", "/əˈsend/", "/əˈsend/"),
    "consultative": ("adj.", "咨询的；顾问的", "intended to give or ask for advice and recommendations", "/kənˈsʌltətɪv/", "/kənˈsʌltətɪv/"),
    "hybrid": ("n.", "混合体；杂交种；混动车", "something made by combining two different elements or types", "/ˈhaɪbrɪd/", "/ˈhaɪbrɪd/"),
    "keep": ("v.", "保持；保存；保留", "to continue to have, retain, or remain in a certain state", "/kiːp/", "/kiːp/"),
    "like": ("v.", "喜欢；喜爱（介词：像）", "to enjoy or find something pleasant; (prep.) similar to", "/laɪk/", "/laɪk/"),
    "maintain": ("v.", "维持；保持；维护", "to keep something in good condition or continue at the same level", "/meɪnˈteɪn/", "/meɪnˈteɪn/"),
    "pharmacy": ("n.", "药店；药房；药学", "a shop or hospital department where medicines are prepared and sold", "/ˈfɑːrməsi/", "/ˈfɑːməsi/"),
    "proceed": ("v.", "继续进行；前进", "to continue or move forward with an action or plan", "/prəˈsiːd/", "/prəˈsiːd/"),
    "retell": ("v.", "重述；再讲一遍", "to tell a story again, often in a different way", "/ˌriːˈtel/", "/ˌriːˈtel/"),
    "retelling": ("n.", "重述；再演绎的故事", "a new version or telling of an existing story", "/ˌriːˈtelɪŋ/", "/ˌriːˈtelɪŋ/"),
    "shall": ("modal v.", "将要；……好吗（情态动词）", "used to make a suggestion, offer, or express future intent", "/ʃæl; ʃəl/", "/ʃæl; ʃəl/"),
    "span": ("v.", "跨越；持续；横跨", "to extend across a period of time or a physical distance", "/spæn/", "/spæn/"),
}

ALL_FIXES = {**CLOSED_CLASS_FIXES, **EXTRA_WORD_FIXES}

POS_RANK = {"n.": 0, "v.": 1, "modal v.": 1, "adj.": 2, "adv.": 3, "prep.": 4, "pron.": 5, "conj.": 6, "det.": 7, "interj.": 8, "num.": 9, "art.": 10, "other": 99}


# Fix glaring single-word POS typos in deck JSONs surfaced by the dict audit
DECK_POS_FIXES: dict[str, list[str]] = {
    "cell-phone": ["n."],
    "diplomatic": ["adj."],
    "nursing": ["n."],
    "paramedic": ["n."],
    "refresh": ["v."],
}


def main() -> None:
    decks = ["compulsory2022", "cet46", "oxford5000_uk", "oxford5000_us", "cefr_j", "irregular_verbs"]
    for dn in decks:
        deck_path = ROOT / f"vocab/{dn}.json"
        deck_recs = json.loads(deck_path.read_text(encoding="utf-8"))
        deck_changed = False
        if dn != "irregular_verbs":
            for r in deck_recs:
                wl = r["word"].lower()
                if wl in DECK_POS_FIXES and r.get("pos") != DECK_POS_FIXES[wl]:
                    r["pos"] = DECK_POS_FIXES[wl]
                    deck_changed = True
            if deck_changed:
                deck_path.write_text(json.dumps(deck_recs, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        deck_pos_map = {r["word"].lower(): set(r.get("pos") or []) for r in deck_recs}
        dict_path = ROOT / f"vocab/dict_{dn}.json"
        dct: dict = json.loads(dict_path.read_text(encoding="utf-8"))

        patched = 0
        reordered = 0
        for wl, entry in dct.items():
            # 1. Apply curated fixes (skip irregular_verbs for `core` overrides if already curated)
            if dn != "irregular_verbs" and wl in ALL_FIXES:
                pos, zh, en, us_ipa, uk_ipa = ALL_FIXES[wl]
                senses = entry.get("senses") or []
                s0 = dict(senses[0]) if senses else {}
                s0["pos"] = pos
                s0["zh"] = zh
                s0["en"] = en
                if us_ipa:
                    entry["us"] = us_ipa
                    s0["us"] = us_ipa
                if uk_ipa:
                    entry["uk"] = uk_ipa
                    s0["uk"] = uk_ipa
                entry["senses"] = [s0]
                patched += 1
                continue

            # 2. Align senses[0] with deck POS & prioritize complete senses (both zh & en)
            senses = entry.get("senses") or []
            if len(senses) > 1 and dn != "irregular_verbs":
                dpos = deck_pos_map.get(wl) or set()
                def score_sense(sn: dict) -> tuple:
                    sp = (sn.get("pos") or "").strip().lower()
                    in_deck = 1 if (not dpos or sp in dpos) else 0
                    has_both = 1 if ((sn.get("zh") or "").strip() and (sn.get("en") or "").strip()) else 0
                    has_en = 1 if (sn.get("en") or "").strip() else 0
                    rank = POS_RANK.get(sp, 50)
                    return (-in_deck, -has_both, -has_en, rank)
                new_senses = sorted(senses, key=score_sense)
                if new_senses != senses:
                    entry["senses"] = new_senses
                    reordered += 1

        dict_path.write_text(json.dumps(dct, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print(f"dict_{dn}.json: patched={patched:3d}, reordered={reordered:3d}")


if __name__ == "__main__":
    main()
