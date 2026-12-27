#!/usr/bin/env python3
"""
Morphological Affix Tagger for English Vocab Filter.
Replaces naive string prefix/suffix regex matching with:
  1. English lexicon stem validation (wordfreq Zipf >= 2.2 + spelling alternation recovery)
  2. Part-of-speech (POS) gates for derivational suffixes
  3. Classical Latin/Greek bound-root recognition for bound prefixes & suffixes
  4. Explicit false-friend guards (e.g. uncle/under/unit for un-, water/paper for -er, family/reply for -ly)
"""

from __future__ import annotations

import re
from functools import lru_cache
from wordfreq import zipf_frequency

# Common Latin / Greek bound roots used with bound prefixes (re-, con-/com-, de-, ex-, in-/im-, pre-, pro-, sub-, trans-, dis-, inter-)
BOUND_ROOTS = (
    "act", "apt", "art", "aud", "cap", "capt", "cede", "ceed", "cept", "ceive", "cern",
    "cid", "cide", "cis", "cise", "cit", "cite", "claim", "clam", "clin", "cline", "clud",
    "clude", "clus", "cogn", "cord", "corp", "cre", "creat", "cred", "cresc", "cru", "cub",
    "cumb", "cur", "curr", "curs", "dem", "dict", "dit", "doc", "doct", "dom", "don", "dorm",
    "duc", "duce", "duct", "dur", "empt", "equ", "err", "fac", "fact", "fect", "fend", "fer",
    "fess", "fic", "fid", "fig", "fin", "firm", "fix", "flect", "flex", "flict", "flu", "flux",
    "form", "fort", "fract", "frag", "fug", "fund", "fus", "fuse", "gen", "ger", "gest",
    "gnos", "grad", "gram", "graph", "grat", "grav", "gress", "hab", "hibit", "her", "hes",
    "jac", "ject", "join", "junct", "jur", "just", "lab", "laps", "lat", "lax", "lect",
    "leg", "lev", "liber", "lic", "lig", "lin", "lingu", "loc", "log", "loqu", "luc", "lud",
    "lum", "lus", "mag", "maj", "man", "mand", "mar", "med", "mem", "men", "ment", "merg",
    "mers", "metr", "migr", "min", "mir", "mis", "miss", "mit", "mod", "mon", "mor", "morph",
    "mort", "mot", "mov", "mut", "nat", "nav", "nect", "neg", "nex", "noc", "nom", "norm",
    "not", "nounc", "nov", "nunc", "nutr", "opt", "ord", "ori", "orn", "pac", "par", "part",
    "pass", "pat", "path", "pel", "pend", "pens", "pet", "phon", "phot", "pict", "plac",
    "plain", "plaud", "ple", "plen", "plet", "plic", "plor", "ply", "pon", "pop", "port",
    "pos", "pose", "pot", "prehend", "prehens", "press", "prim", "priv", "prob", "prov",
    "pugn", "puls", "punct", "pur", "put", "quer", "quest", "quir", "quis", "rad", "rap",
    "rat", "rect", "reg", "rid", "ris", "rog", "rot", "rupt", "sacr", "sal", "san", "sat",
    "scend", "sci", "scrib", "scribe", "script", "sec", "sect", "secut", "sed", "sem", "sen",
    "sens", "sent", "sequ", "ser", "sert", "serv", "serve", "sess", "sid", "side", "sign",
    "simil", "simul", "sist", "soci", "sol", "solv", "solve", "solut", "somn", "son", "soph",
    "sort", "spec", "spect", "sper", "spher", "spir", "spire", "spond", "spons", "sta",
    "stant", "stat", "stitut", "strain", "strict", "string", "stru", "struct", "suad", "suas",
    "sum", "sume", "sumpt", "surg", "surrect", "tact", "tain", "tang", "tect", "teg", "temp",
    "ten", "tend", "tens", "tent", "term", "terr", "test", "text", "the", "tim", "tin", "tol",
    "ton", "tort", "tract", "trad", "trib", "tribut", "trud", "trus", "turb", "ultim", "umbr",
    "und", "urb", "us", "ut", "vac", "vad", "vade", "vag", "val", "van", "var", "veh", "ven",
    "vene", "vent", "ver", "verb", "vers", "vert", "vest", "vi", "via", "vic", "vict", "vid",
    "vinc", "vis", "vise", "vit", "viv", "voc", "vok", "voke", "vol", "volv", "volve", "vor",
    "vot", "vouch",
)

BOUND_ROOT_RE = re.compile(r"^(" + "|".join(sorted(BOUND_ROOTS, key=len, reverse=True)) + r")(?:[a-z]{0,5})$")

# Explicit false-friend exclusions per prefix/suffix
PREFIX_EXCLUDE: dict[str, set[str]] = {
    "un-": {
        "uncle", "under", "understand", "undertake", "undergo", "underlie", "underlying",
        "undergraduate", "underground", "underline", "undermine", "underneath", "underwear",
        "union", "unique", "unit", "unite", "united", "unity", "universal", "universe",
        "university", "until", "unto", "unless", "unanimous", "unilateral",
    },
    "re-": {
        "reach", "read", "reader", "reading", "ready", "real", "reality", "realize", "realise",
        "really", "realm", "rear", "reason", "reasonable", "rebel", "rebellion", "recent",
        "recently", "recipe", "reckon", "red", "reed", "reef", "reel", "region", "regional",
        "register", "regret", "regular", "reign", "reindeer", "relay", "relic", "relish",
        "remedy", "remnant", "rent", "rental", "reptile", "republic", "republican", "reputation",
        "rescue", "resemble", "resin", "resort", "rest", "restaurant", "result", "retail",
        "retina", "revel", "revenge", "revenue", "reverend", "rhetoric",
    },
    "in-/im-": {
        "inch", "incident", "index", "india", "indian", "indicate", "indication", "indicator",
        "indigenous", "indigo", "individual", "indoor", "indoors", "industrial", "industry",
        "infant", "infantry", "infect", "infection", "inferior", "infinite", "infinity",
        "inflate", "inflation", "influence", "influential", "influenza", "inform", "information",
        "ingredient", "inhabit", "inhabitant", "inherit", "initial", "initially", "initiate",
        "initiative", "inject", "injection", "injure", "injury", "ink", "inland", "inn", "inner",
        "innocent", "innovate", "innovation", "input", "inquire", "inquiry", "insect", "insert",
        "inside", "insider", "insight", "insist", "inspect", "inspection", "inspector", "inspire",
        "install", "installation", "instance", "instant", "instantly", "instead", "instinct",
        "institute", "institution", "instruct", "instruction", "instructor", "instrument",
        "insulate", "insult", "insurance", "insure", "intact", "intake", "integrate", "integrity",
        "intellect", "intellectual", "intelligence", "intelligent", "intend", "intense",
        "intensity", "intensive", "intent", "intention", "interact", "interaction", "interest",
        "interested", "interesting", "interface", "interfere", "interim", "interior",
        "intermediate", "internal", "international", "internet", "interpret", "interpretation",
        "interrupt", "interval", "intervene", "interview", "intimate", "into", "intrigue",
        "introduce", "introduction", "intrude", "intuition", "invade", "invasion", "invent",
        "invention", "inventor", "inventory", "invest", "investigate", "investment", "investor",
        "invite", "involve", "inward", "image", "imagination", "imaginative", "imagine",
        "imitate", "immediate", "immediately", "immense", "immerse", "immigrant", "immigrate",
        "immune", "impact", "impair", "impart", "impeach", "impede", "impending", "imperative",
        "imperial", "impetus", "implement", "implicate", "implicit", "imply", "import",
        "importance", "important", "impose", "impress", "impression", "impressive", "imprison",
        "improve", "improvement", "impulse",
    },
    "dis-": {
        "disc", "disk", "dish", "disaster", "disastrous", "disciple", "discipline", "disco",
        "discuss", "discussion", "disease", "disguise", "disgust", "dismal", "dismay", "dispatch",
        "dispense", "disperse", "display", "dispute", "distance", "distant", "distill",
        "distinct", "distinction", "distinctive", "distinguish", "distort", "distract", "distress",
        "distribute", "distribution", "district", "disturb", "disturbance",
    },
    "con-/com-": {
        "cone", "coney", "conifer", "conjure", "conquer", "conquest", "conscience", "conscious",
        "console", "continent", "continental", "contour", "contrary", "contrast", "control",
        "controversy", "comb", "combat", "come", "comedy", "comet", "comfort", "comfortable",
        "comic", "comma", "command", "commander", "commence", "comment", "commerce", "commercial",
        "commission", "commit", "committee", "commodity", "common", "commonly", "commonwealth",
        "commute", "compact", "company", "compare", "comparison", "compass", "compassion",
        "compatible", "compel", "compensate", "compete", "competent", "competition", "competitive",
        "competitor", "compile", "complain", "complaint", "complement", "complete", "completely",
        "complex", "complexity", "complicate", "complicated", "compliment", "comply", "component",
        "compose", "composer", "composite", "composition", "compound", "comprehend",
        "comprehension", "comprehensive", "compress", "comprise", "compromise", "compulsory",
        "compute", "computer", "comrade",
    },
    "pre-": {
        "preach", "preacher", "precarious", "precious", "precipitate", "precise", "precisely",
        "precision", "predator", "predecessor", "prefer", "preferable", "preference", "pregnant",
        "premier", "premiere", "premise", "premium", "prepare", "preparation", "preposition",
        "prescribe", "prescription", "presence", "present", "presentation", "presently",
        "preserve", "preside", "president", "presidential", "press", "pressure", "prestige",
        "presumably", "presume", "pretend", "pretty", "prevail", "prevalent", "prevent",
        "prevention", "previous", "previously", "prey",
    },
    "pro-": {
        "probable", "probably", "probation", "probe", "problem", "problematic", "procedure",
        "proceed", "proceeding", "process", "procession", "proclaim", "procure", "prod",
        "produce", "producer", "product", "production", "productive", "productivity", "profane",
        "profess", "profession", "professional", "professor", "proficient", "profile", "profit",
        "profitable", "profound", "program", "programme", "programmer", "progress", "progressive",
        "prohibit", "project", "projection", "projector", "proliferate", "prolific", "prolong",
        "prominent", "promise", "promising", "promote", "promotion", "prompt", "prone", "prong",
        "pronoun", "pronounce", "pronunciation", "proof", "prop", "propaganda", "propagate",
        "propel", "proper", "properly", "property", "prophecy", "prophet", "proportion",
        "proposal", "propose", "proposition", "proprietor", "prose", "prosecute", "prospect",
        "prospective", "prosper", "prosperity", "prosperous", "prostate", "prostitute", "protect",
        "protection", "protective", "protein", "protest", "protocol", "proton", "prototype",
        "proud", "prove", "proverb", "provide", "provided", "province", "provincial", "provision",
        "provoke", "prowl", "proximity", "proxy",
    },
    "ex-": {
        "exact", "exactly", "exaggerate", "exam", "examination", "examine", "example", "exasperate",
        "excavate", "exceed", "excel", "excellence", "excellent", "except", "exception",
        "exceptional", "excerpt", "excess", "excessive", "exchange", "excite", "excited",
        "excitement", "exciting", "exclaim", "exclude", "exclusive", "excursion", "excuse",
        "execute", "execution", "executive", "exempt", "exercise", "exert", "exhaust", "exhibit",
        "exhibition", "exile", "exist", "existence", "existing", "exit", "exotic", "expand",
        "expansion", "expect", "expectation", "expedition", "expel", "expend", "expenditure",
        "expense", "expensive", "experience", "experienced", "experiment", "experimental",
        "expert", "expertise", "expire", "explain", "explanation", "explicit", "explode",
        "exploit", "explore", "exploration", "explosion", "explosive", "export", "expose",
        "exposure", "express", "expression", "expressive", "exquisite", "extend", "extension",
        "extensive", "extent", "exterior", "external", "extinct", "extinction", "extinguish",
        "extra", "extract", "extraordinary", "extravagant", "extreme", "extremely", "extrovert",
    },
    "de-": {
        "dead", "deadline", "deadly", "deaf", "deal", "dealer", "dealing", "dean", "dear",
        "death", "debate", "debris", "debt", "debtor", "debut", "decade", "decay", "decease",
        "deceit", "deceive", "december", "decent", "deception", "decide", "decidedly", "decimal",
        "decision", "decisive", "deck", "declaration", "declare", "decline", "decorate",
        "decoration", "decorative", "decrease", "decree", "dedicate", "deduce", "deduct", "deed",
        "deem", "deep", "deepen", "deeply", "deer", "default", "defeat", "defect", "defend",
        "defendant", "defense", "defence", "defensive", "defer", "defiance", "deficiency",
        "deficient", "deficit", "defile", "define", "definite", "definitely", "definition",
        "deflect", "deform", "defraud", "deft", "defy", "degenerate", "degrade", "degree",
        "deity", "delay", "delegate", "delegation", "delete", "deliberate", "deliberately",
        "delicacy", "delicate", "delicious", "delight", "delightful", "delinquent", "deliver",
        "delivery", "delta", "delude", "deluge", "delusion", "deluxe", "demand", "demanding",
        "demeanor", "dementia", "demise", "demo", "democracy", "democrat", "democratic",
        "demographic", "demolish", "demon", "demonstrate", "demonstration", "demoralize",
        "denial", "denim", "denote", "denounce", "dense", "density", "dent", "dental", "dentist",
        "deny", "depart", "department", "departure", "depend", "dependent", "depict", "deplete",
        "deplore", "deploy", "deport", "depose", "deposit", "depot", "depreciate", "depress",
        "depressed", "depression", "deprive", "depth", "deputy", "derail", "derive", "descend",
        "descendant", "descent", "describe", "description", "desert", "deserve", "design",
        "designate", "designer", "desirable", "desire", "desk", "desolate", "despair",
        "desperate", "desperately", "despise", "despite", "dessert", "destination", "destiny",
        "destroy", "destruction", "destructive", "detach", "detail", "detailed", "detain",
        "detect", "detection", "detective", "detector", "detention", "deter", "detergent",
        "deteriorate", "determine", "determined", "determination", "detest", "detonate", "detour",
        "detract", "detrimental", "devastate", "develop", "developer", "development", "deviate",
        "device", "devil", "devise", "devoid", "devote", "devoted", "devotion", "devour",
        "devout", "dew",
    },
    "over-": {"oven", "over", "overt", "overture", "overall"},
    "sub-": {"suburb", "suburban", "subtle", "subject", "subjective", "sublime", "substance", "substantial", "substitute", "subtract", "subdue", "submit", "submission", "subscribe", "subscription", "subsequent", "subside", "subsidy", "subsist", "subvert"},
    "mis-": {"miss", "missed", "missing", "mission", "missionary", "missile", "mist", "misty", "mister", "mistress", "miser", "miserable", "misery", "miscellaneous"},
    "out-": {"out", "outer", "otter", "oust"},
    "under-": {"under"},
    "super-": {"super", "superb", "superstition", "superstitious"},
    "auto-": {"auto", "autumn"},
    "counter-": {"counter"},
}

# Wait: for Latin-origin bound prefixes like in-/im-, dis-, con-/com-, pre-, pro-, ex-, de-, sub-,
# the words above that genuinely HAVE that prefix etymologically (like exclude, export, expand,
# compose, compress, connect, descend, decrease, predict, prevent, progress, submit, subtract,
# transport, transfer, interact, international) SHOULD be kept!
# So let's keep PREFIX_EXCLUDE strictly for TRUE false friends (words that do NOT have the prefix at all)!
TRUE_PREFIX_FALSE_FRIENDS: dict[str, set[str]] = {
    "un-": {
        "uncle", "under", "understand", "undertake", "undergo", "underlie", "underlying",
        "undergraduate", "underground", "underline", "undermine", "underneath", "underwear",
        "union", "unique", "unit", "unite", "united", "unity", "universal", "universe",
        "university", "until", "unto", "unless", "unanimous", "unilateral",
    },
    "re-": {
        "reach", "read", "reader", "reading", "ready", "real", "reality", "realize", "realise",
        "really", "realm", "rear", "reason", "reasonable", "recent", "recently", "recipe",
        "reckon", "red", "reed", "reef", "reel", "region", "regional", "register", "regular",
        "reign", "reindeer", "relic", "relish", "rent", "rental", "reptile", "republic",
        "republican", "resin", "rest", "restaurant", "retina", "revel", "rhetoric",
    },
    "in-/im-": {
        "inch", "index", "india", "indian", "indigo", "industry", "industrial", "infant",
        "infantry", "ink", "inn", "inner", "insect", "instead", "instinct", "island",
        "image", "imagination", "imaginative", "imagine", "imitate", "immune",
    },
    "dis-": {"disc", "disk", "dish", "disco", "dismal", "disney"},
    "con-/com-": {"cone", "comb", "come", "comedy", "comet", "comic", "comma", "conifer", "coney"},
    "pre-": {"preach", "preacher", "precious", "predator", "pretty", "prey", "press", "pressure"},
    "pro-": {"probe", "prod", "prong", "proof", "prop", "proper", "properly", "property", "prose", "protein", "proton", "proud", "prove", "prowl", "proxy"},
    "ex-": {"exam", "examination", "examine", "example", "extra", "exotic"},
    "de-": {
        "dead", "deadline", "deadly", "deaf", "deal", "dealer", "dealing", "dean", "dear",
        "death", "debris", "debt", "debtor", "debut", "decade", "december", "decent", "decimal",
        "deck", "deed", "deem", "deep", "deepen", "deeply", "deer", "deft", "deity", "deli",
        "delicate", "delicious", "delta", "deluxe", "demo", "democracy", "democrat", "democratic",
        "demographic", "demon", "denim", "dense", "density", "dent", "dental", "dentist",
        "desk", "dessert", "devil", "dew",
    },
    "inter-": {"interest", "interested", "interesting", "interim", "interior", "internal"},
    "over-": {"oven", "over", "overt", "overture"},
    "sub-": {"suburb", "suburban", "subtle"},
    "trans-": set(),
    "mis-": {"miss", "missed", "missing", "mission", "missionary", "missile", "mist", "misty", "mister", "mistress", "miser", "miserable", "misery", "miscellaneous"},
    "auto-": {"autumn"},
    "bio-/multi-": set(),
    "super-": {"super"},
    "counter-": {"counter"},
    "micro-/macro-": set(),
    "under-": {"under"},
    "out-": {"out", "outer", "oust"},
}

SUFFIX_FALSE_FRIENDS: dict[str, set[str]] = {
    "-tion/-sion": {"nation", "station", "mention", "pension", "tension", "mission", "passion", "session", "fashion", "cushion", "version", "vision", "lesion", "mansion", "portion", "caution", "lotion", "motion", "notion", "option", "potion"},
    "-ment": {"moment", "cement", "element", "document", "comment", "garment", "ferment", "segment", "pigment", "torment", "ornament", "monument", "instrument", "apartment", "department", "parliament", "sentiment", "compliment", "supplement", "implement", "experiment"},
    "-ity/-ty": {"city", "pity", "duty", "party", "empty", "dirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety", "twenty", "thirty", "plenty", "county", "beauty", "pretty", "guilty", "mighty", "salty", "tasty", "nasty", "hasty", "frosty", "dusty", "rusty", "trusty", "treaty", "booty", "kitty", "witty", "petty", "fatty", "chatty", "entity", "cavity", "gravity", "charity", "clarity", "quality", "quantity", "faculty", "penalty", "royalty", "loyalty", "novelty", "cruelty", "faculty"},
    "-ness": {"witness", "harness", "business", "princess", "actress", "waitress", "hostess", "goddess", "mistress", "mattress", "fortress", "distress", "address", "express", "impress", "depress", "oppress", "suppress", "compress", "progress", "congress", "process", "excess", "access", "success", "recess", "possess", "assess", "obsess", "confess", "profess"},
    "-ance/-ence": {"dance", "chance", "glance", "lance", "stance", "trance", "prance", "france", "finance", "romance", "advance", "enhance", "balance", "valance", "fence", "hence", "pence", "thence", "whence", "sense", "tense", "dense", "silence", "science", "sentence", "sequence", "audience", "evidence", "province", "convince", "commence", "essence", "presence", "absence", "license", "licence", "offence", "defence", "expense", "immense", "intense", "suspense", "pretence"},
    "-able/-ible": {"table", "cable", "fable", "gable", "label", "sable", "stable", "bible", "noble", "double", "trouble", "bubble", "rubble", "stubble", "pebble", "nibble", "scribble", "dribble", "marble", "humble", "jumble", "mumble", "rumble", "tumble", "fumble", "stumble", "crumble", "grumble", "nimble", "thimble", "symbol", "enable", "disable", "vegetable", "syllable", "constable", "timetable", "turntable", "crucible"},
    "-ive": {"five", "dive", "hive", "live", "alive", "drive", "strive", "thrive", "arrive", "derive", "deprive", "survive", "revive", "contrive", "forgive", "give", "olive", "naive", "archive", "beehive"},
    "-al": {"animal", "metal", "petal", "pedal", "medal", "canal", "banal", "cereal", "coral", "crystal", "dental", "dial", "dual", "equal", "fatal", "festival", "final", "fiscal", "floral", "formal", "funeral", "general", "hospital", "ideal", "initial", "journal", "legal", "lethal", "liberal", "literal", "local", "loyal", "manual", "marital", "marshal", "material", "maternal", "medal", "medical", "mental", "mineral", "minimal", "moral", "mortal", "mural", "mutual", "nasal", "natal", "naval", "neutral", "normal", "novel", "oral", "oval", "pal", "panel", "papal", "parallel", "parcel", "pedal", "penal", "petal", "plural", "portal", "postal", "principal", "radical", "real", "regal", "renal", "rival", "royal", "rural", "sandal", "scandal", "seal", "several", "signal", "social", "spatial", "special", "spiral", "steal", "total", "trial", "tribal", "trivial", "usual", "vandal", "veal", "verbal", "vial", "viral", "visual", "vital", "vocal", "zeal"},
    "-ous": {"house", "mouse", "louse", "blouse", "spouse", "grouse", "douse", "rouse", "arouse", "carouse", "chaos", "status", "campus", "focus", "bonus", "genus", "minus", "plus", "thus", "bus", "pus", "virus", "sinus", "citrus", "cactus", "lotus", "mucus", "radius", "chorus", "circus", "walrus", "octopus", "platypus", "syllabus", "stimulus", "apparatus", "consensus", "census", "versus", "jealous", "zealous", "famous", "nervous", "obvious", "previous", "serious", "various", "curious", "furious", "glorious", "precious", "gracious", "spacious", "conscious", "cautious", "anxious", "ambitious", "delicious", "suspicious", "infectious", "nutritious", "religious", "prestigious", "generous", "numerous", "prosperous", "tremendous", "enormous", "ridiculous", "miraculous", "meticulous", "continuous", "ambiguous", "strenuous", "simultaneous", "spontaneous", "anonymous", "synonymous", "monotonous", "autonomous", "homogeneous"},
    "-ful/-less": {"bless", "chess", "dress", "guess", "less", "mess", "press", "stress", "unless", "obsess", "possess", "assess", "confess", "profess", "process", "express", "impress", "depress", "oppress", "suppress", "compress", "progress", "congress", "access", "excess", "recess", "success", "address", "distress", "mattress", "fortress", "mistress", "princess", "actress", "waitress", "hostess", "goddess", "harness", "witness", "business", "awful", "bashful", "bellyful", "brimful", "cupful", "handful", "mouthful", "roomful", "spoonful"},
    "-ly": {"only", "early", "family", "reply", "supply", "apply", "comply", "imply", "multiply", "rely", "fly", "sly", "ally", "belly", "bully", "chilly", "curly", "daily", "dolly", "folly", "gully", "holly", "jelly", "jolly", "lily", "lolly", "melancholy", "monopoly", "oily", "rally", "sally", "silly", "tally", "ugly", "valley", "volley", "wily", "italy", "july", "butterfly", "firefly", "dragonfly", "assembly", "anomaly"},
    "-ize/-ise/-ate": {
        "size", "prize", "seize", "freeze", "breeze", "sneeze", "squeeze", "wheeze", "maize",
        "rise", "wise", "noise", "poise", "raise", "praise", "cruise", "bruise", "guise", "disguise",
        "advise", "devise", "revise", "supervise", "televise", "improvise", "compromise", "promise",
        "premise", "demise", "surmise", "comprise", "enterprise", "exercise", "franchise", "merchandise",
        "paradise", "surprise", "sunrise", "clockwise", "likewise", "otherwise", "tortoise", "turquoise",
        "ate", "date", "fate", "gate", "hate", "late", "mate", "rate", "state", "plate", "skate",
        "slate", "crate", "grate", "irate", "pirate", "primate", "climate", "private", "senate",
        "palate", "estate", "debate", "relate", "create", "donate", "locate", "rotate", "dictate",
        "vibrate", "migrate", "hydrate", "frustrate", "illustrate", "demonstrate", "concentrate",
        "celebrate", "decorate", "elaborate", "evaporate", "exaggerate", "generate", "integrate",
        "moderate", "operate", "separate", "tolerate", "chocolate", "certificate", "candidate",
        "magistrate", "graduate", "accurate", "adequate", "delicate", "desperate", "fortunate",
        "immediate", "intimate", "legitimate", "passionate", "ultimate", "appropriate", "approximate",
    },
    "-ing": {"king", "ring", "sing", "wing", "zing", "bing", "ding", "ping", "thing", "bring", "cling", "fling", "sling", "sting", "swing", "wring", "spring", "string", "nothing", "something", "anything", "everything", "morning", "evening", "ceiling", "sibling", "darling", "sterling", "shilling", "pudding", "wedding", "lightning", "viking", "skiing"},
    "-ed": {"bed", "fed", "led", "red", "wed", "bred", "fled", "shed", "sled", "sped", "bleed", "breed", "creed", "deed", "feed", "freed", "greed", "heed", "need", "reed", "seed", "speed", "steed", "weed", "indeed", "exceed", "proceed", "succeed", "hundred", "kindred", "sacred", "hatred", "wicked", "naked", "ragged", "rugged", "crooked", "beloved", "wretched", "aged", "learned", "blessed", "cursed"},
    "-er/-or": {
        "water", "paper", "winter", "summer", "sister", "mother", "father", "brother", "daughter",
        "finger", "dinner", "corner", "number", "member", "center", "centre", "letter", "matter",
        "butter", "silver", "river", "fever", "never", "ever", "over", "under", "after", "other",
        "another", "either", "neither", "whether", "weather", "feather", "leather", "together",
        "flower", "power", "tower", "shower", "lower", "order", "border", "murder", "powder",
        "shoulder", "boulder", "ladder", "bladder", "fodder", "butter", "gutter", "shutter",
        "clutter", "flutter", "mutter", "stutter", "bitter", "glitter", "litter", "twitter",
        "pepper", "copper", "supper", "upper", "proper", "paper", "taper", "viper", "diaper",
        "tiger", "anger", "danger", "hunger", "ginger", "linger", "eager", "meager", "sugar",
        "cigar", "dollar", "collar", "pillar", "cellar", "color", "colour", "floor", "door",
        "poor", "moor", "mirror", "horror", "terror", "error", "mayor", "major", "minor",
        "prior", "senior", "junior", "inferior", "superior", "interior", "exterior", "anterior",
        "posterior", "ulterior", "flavor", "flavour", "favor", "favour", "labor", "labour",
        "humor", "humour", "rumor", "rumour", "tumor", "tumour", "honor", "honour", "vapor",
        "vapour", "vigor", "vigour", "rigor", "rigour", "odor", "odour", "armor", "armour",
        "harbor", "harbour", "neighbor", "neighbour", "behavior", "behaviour", "savior", "saviour",
        "anchor", "meteor", "liquor", "manor", "razor", "sector", "vector", "factor", "tractor",
        "doctor", "pastor", "mentor", "tailor", "sailor", "parlor", "bachelor", "emperor",
        "senator", "ambassador", "corridor", "metaphor", "dinosaur", "alligator", "elevator",
        "refrigerator", "calculator", "radiator", "equator", "calendar", "grammar", "similar",
        "popular", "regular", "particular", "familiar", "peculiar", "nuclear", "circular",
        "cellular", "muscular", "molecular", "scholar", "polar", "solar", "lunar", "vulgar",
        "chapter", "character", "monster", "master", "mister", "minister", "register", "semester",
        "orchestra", "theater", "theatre", "meter", "metre", "liter", "litre", "filter", "shelter",
        "cluster", "blister", "whisper", "prosper", "temper", "hamper", "pamper", "tamper",
        "timber", "lumber", "slumber", "chamber", "amber", "ember", "cucumber", "september",
        "october", "november", "december", "plaster", "disaster", "oyster", "lobster", "rooster",
        "toaster", "poster", "coaster", "booster", "answer", "cancer", "ulcer", "soccer", "saucer",
        "grocer", "officer", "soldier", "glacier", "frontier", "premier", "barrier", "carrier",
        "terrier", "courtier", "cashier", "engineer", "pioneer", "volunteer", "career", "veneer",
        "steer", "queer", "sheer", "cheer", "sneer", "peer", "deer", "beer", "jeer", "leer",
        "veer", "seer", "fever", "lever", "clever", "sever", "clover", "plover", "hover", "cover",
        "discover", "recover", "uncover", "deliver", "shiver", "quiver", "sliver", "beaver",
        "weaver", "cleaver", "silver", "culvert", "convert", "invert", "divert", "revert",
        "subvert", "pervert", "avert", "advert", "introvert", "extrovert", "desert", "dessert",
        "insert", "assert", "exert", "alert", "overt", "covert", "inert", "expert", "concert",
        "comfort", "effort", "export", "import", "report", "support", "transport", "passport",
        "airport", "resort", "assort", "consort", "distort", "extort", "retort", "escort",
        "short", "sport", "snort", "court", "quart", "smart", "start", "chart", "heart", "apart",
        "depart", "impart", "thwart", "wart", "cart", "dart", "mart", "part", "tart", "art",
        "better", "butter", "utter", "outer", "inner", "upper", "former", "latter", "other",
        "further", "farther", "either", "neither", "rather", "gather", "bother", "smother",
        "whether", "tether", "wither", "hither", "thither", "slither", "blither",
    },
    "-ist/-ism": {"list", "fist", "mist", "gist", "cyst", "exist", "assist", "insist", "consist", "persist", "resist", "desist", "subsist", "twist", "wrist", "grist", "tryst", "moist", "hoist", "foist", "joist", "waist", "heist", "geist", "prism", "chasm", "spasm", "schism", "baptism"},
    "-ship/-hood": {"worship", "warship", "spaceship", "battleship", "airship", "flagship", "steamship", "gunship", "hood", "wood", "good", "food", "mood", "blood", "flood", "stood", "brood", "snood"},
    "-ology": set(),
    "-ward(s)": {"award", "reward", "steward", "coward", "hazard", "lizard", "wizard", "blizzard", "buzzard", "gizzard", "mustard", "custard", "bastard", "leopard", "shepherd", "orchard", "standard", "billboard", "blackboard", "cardboard", "cupboard", "dashboard", "keyboard", "skateboard", "snowboard", "surfboard", "whiteboard", "clipboard", "motherboard", "sideboard", "starboard", "overboard", "aboveboard", "onboard", "outboard", "inboard"},
}

# Note: for -tion/-sion, -ous, -ize/-ise/-ate, many Latinate adjectives/nouns/verbs (like famous,
# curious, station, nation, create, locate) ARE commonly taught under those suffix groups in ESL!
# So we only exclude non-suffix homographs (like house/mouse/bus for -ous, plate/gate/date for -ate).
TRUE_SUFFIX_FALSE_FRIENDS: dict[str, set[str]] = {
    "-tion/-sion": {"cushion", "fashion", "mansion"},
    "-ment": {"moment", "cement", "element", "comment", "garment", "ferment", "segment", "pigment", "torment", "ornament", "monument", "document", "parliament", "sentiment", "compliment", "supplement", "implement"},
    "-ity/-ty": {"city", "pity", "duty", "party", "empty", "dirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety", "twenty", "thirty", "plenty", "county", "beauty", "pretty", "guilty", "mighty", "salty", "tasty", "nasty", "hasty", "frosty", "dusty", "rusty", "trusty", "treaty", "booty", "kitty", "witty", "petty", "fatty", "chatty"},
    "-ness": {"witness", "harness", "business", "princess", "actress", "waitress", "hostess", "goddess", "mistress", "mattress", "fortress", "distress", "address", "express", "impress", "depress", "oppress", "suppress", "compress", "progress", "congress", "process", "excess", "access", "success", "recess", "possess", "assess", "obsess", "confess", "profess"},
    "-ance/-ence": {"dance", "chance", "glance", "lance", "stance", "trance", "prance", "france", "finance", "romance", "advance", "enhance", "balance", "fence", "hence", "pence", "thence", "whence", "sense", "tense", "dense", "sentence", "province", "convince", "commence", "license", "licence", "expense", "immense", "intense", "suspense"},
    "-able/-ible": {"table", "cable", "fable", "gable", "sable", "stable", "bible", "noble", "double", "trouble", "bubble", "rubble", "stubble", "pebble", "nibble", "scribble", "dribble", "marble", "humble", "jumble", "mumble", "rumble", "tumble", "fumble", "stumble", "crumble", "grumble", "nimble", "thimble", "enable", "disable", "vegetable", "syllable", "constable", "timetable", "turntable", "crucible"},
    "-ive": {"five", "dive", "hive", "live", "alive", "drive", "strive", "thrive", "arrive", "derive", "deprive", "survive", "revive", "contrive", "forgive", "give", "olive", "naive", "archive", "beehive"},
    "-al": {"animal", "metal", "petal", "pedal", "medal", "canal", "cereal", "coral", "crystal", "dial", "hospital", "journal", "marshal", "mineral", "mural", "pal", "panel", "parcel", "rival", "sandal", "scandal", "seal", "signal", "spiral", "steal", "vandal", "veal", "vial", "zeal"},
    "-ous": {"house", "mouse", "louse", "blouse", "spouse", "grouse", "douse", "rouse", "arouse", "chaos", "status", "campus", "focus", "bonus", "genus", "minus", "plus", "thus", "bus", "virus", "sinus", "citrus", "cactus", "lotus", "mucus", "radius", "chorus", "circus", "walrus", "octopus", "syllabus", "stimulus", "apparatus", "consensus", "census", "versus"},
    "-ful/-less": {"bless", "chess", "dress", "guess", "less", "mess", "press", "stress", "unless", "obsess", "possess", "assess", "confess", "profess", "process", "express", "impress", "depress", "oppress", "suppress", "compress", "progress", "congress", "access", "excess", "recess", "success", "address", "distress", "mattress", "fortress", "mistress", "princess", "actress", "waitress", "hostess", "goddess", "harness", "witness", "business"},
    "-ly": {"only", "early", "family", "reply", "supply", "apply", "comply", "imply", "multiply", "rely", "fly", "sly", "ally", "belly", "bully", "chilly", "curly", "dolly", "folly", "gully", "holly", "jelly", "jolly", "lily", "lolly", "melancholy", "monopoly", "rally", "sally", "silly", "tally", "ugly", "valley", "volley", "wily", "italy", "july", "butterfly", "firefly", "dragonfly", "assembly", "anomaly"},
    "-ize/-ise/-ate": {
        "size", "prize", "seize", "freeze", "breeze", "sneeze", "squeeze", "wheeze", "maize",
        "rise", "wise", "noise", "poise", "raise", "praise", "cruise", "bruise", "guise", "disguise",
        "promise", "premise", "demise", "enterprise", "franchise", "merchandise", "paradise",
        "surprise", "sunrise", "clockwise", "likewise", "otherwise", "tortoise", "turquoise",
        "ate", "date", "fate", "gate", "hate", "late", "mate", "rate", "state", "plate", "skate",
        "slate", "crate", "grate", "irate", "pirate", "primate", "climate", "private", "senate",
        "palate", "estate", "debate", "chocolate", "certificate", "candidate", "magistrate",
        "accurate", "adequate", "delicate", "desperate", "fortunate", "immediate", "intimate",
        "legitimate", "passionate", "ultimate", "appropriate", "approximate",
    },
    "-ing": {"king", "ring", "sing", "wing", "zing", "thing", "bring", "cling", "fling", "sling", "sting", "swing", "wring", "spring", "string", "nothing", "something", "anything", "everything", "morning", "evening", "ceiling", "sibling", "darling", "sterling", "shilling", "pudding", "lightning", "viking"},
    "-ed": {"bed", "fed", "led", "red", "wed", "bred", "fled", "shed", "sled", "sped", "bleed", "breed", "creed", "deed", "feed", "freed", "greed", "heed", "need", "reed", "seed", "speed", "steed", "weed", "indeed", "exceed", "proceed", "succeed", "hundred", "kindred", "sacred", "hatred", "wicked", "naked", "ragged", "rugged", "crooked", "wretched"},
    "-er/-or": SUFFIX_FALSE_FRIENDS["-er/-or"],
    "-ist/-ism": SUFFIX_FALSE_FRIENDS["-ist/-ism"],
    "-ship/-hood": {"worship", "warship", "spaceship", "battleship", "airship", "flagship", "steamship", "gunship", "hood", "wood", "good", "food", "mood", "blood", "flood", "stood", "brood"},
    "-ology": set(),
    "-ward(s)": SUFFIX_FALSE_FRIENDS["-ward(s)"],
}


@lru_cache(maxsize=65536)
def is_english_word(s: str, min_zipf: float = 2.4) -> bool:
    if not s or len(s) < 2 or not s.isalpha():
        return False
    return zipf_frequency(s, "en") >= min_zipf


def stem_variants(stem: str) -> list[str]:
    """Generate candidate base words from a stripped stem (handling -e drop, y->i, doubled consonant)."""
    out = [stem]
    if not stem:
        return out
    out.append(stem + "e")
    if stem.endswith("i") and len(stem) >= 3:
        out.append(stem[:-1] + "y")
    if len(stem) >= 3 and stem[-1] == stem[-2] and stem[-1] not in "aeiou":
        out.append(stem[:-1])
    if stem.endswith("ic"):
        out.append(stem + "al")
    if stem.endswith("abil") or stem.endswith("ibil"):
        out.append(stem[:-2] + "le")
    if stem.endswith("at") and len(stem) >= 4:
        out.append(stem + "e")
    if stem.endswith("iz") or stem.endswith("is"):
        out.append(stem + "e")
    return out


def has_valid_stem(stem: str, min_len: int = 2, allow_bound_root: bool = False, min_zipf: float = 2.4) -> bool:
    if len(stem) < min_len:
        return False
    for cand in stem_variants(stem):
        if len(cand) >= min_len and is_english_word(cand, min_zipf):
            return True
    if allow_bound_root and BOUND_ROOT_RE.match(stem):
        return True
    return False


def tag_word_affixes(word: str, pos_list: list[str] | None = None) -> list[str]:
    """Return sorted list of true morphological affix labels matching AFFIX_GROUPS in js/core.js."""
    w = (word or "").strip().lower()
    if not w or " " in w or not re.match(r"^[a-z\-]+$", w):
        return []
    # Strip hyphen for compound prefix checks like ex-wife, re-enter, self- -> clean alpha
    clean = w.replace("-", "")
    if len(clean) < 4:
        return []

    pos = set(pos_list or [])
    has_pos = len(pos) > 0
    is_n = (not has_pos) or ("n." in pos)
    is_v = (not has_pos) or ("v." in pos)
    is_adj = (not has_pos) or ("adj." in pos)
    is_adv = (not has_pos) or ("adv." in pos)

    tags: list[str] = []

    def add(lbl: str) -> None:
        if lbl not in tags:
            tags.append(lbl)

    # ===== 1. PREFIXES =====
    # Free-stem prefixes (require genuine independent English stem)
    if clean.startswith("un") and clean not in TRUE_PREFIX_FALSE_FRIENDS["un-"]:
        st = clean[2:]
        if (
            has_valid_stem(st, min_len=2, allow_bound_root=False)
            or (st.endswith("ly") and has_valid_stem(st[:-2], min_len=3, allow_bound_root=False))
            or (st.endswith("ed") and has_valid_stem(st[:-2], min_len=3, allow_bound_root=False))
            or (st.endswith("edly") and has_valid_stem(st[:-4], min_len=3, allow_bound_root=False))
        ):
            add("un-")

    if clean.startswith("over") and clean not in TRUE_PREFIX_FALSE_FRIENDS["over-"]:
        if has_valid_stem(clean[4:], min_len=2, allow_bound_root=False):
            add("over-")

    if clean.startswith("under") and clean not in TRUE_PREFIX_FALSE_FRIENDS["under-"]:
        if has_valid_stem(clean[5:], min_len=2, allow_bound_root=False):
            add("under-")

    if clean.startswith("out") and clean not in TRUE_PREFIX_FALSE_FRIENDS["out-"]:
        if has_valid_stem(clean[3:], min_len=2, allow_bound_root=False):
            add("out-")

    if clean.startswith("mis") and clean not in TRUE_PREFIX_FALSE_FRIENDS["mis-"]:
        if has_valid_stem(clean[3:], min_len=3, allow_bound_root=False):
            add("mis-")

    if clean.startswith("counter") and clean not in TRUE_PREFIX_FALSE_FRIENDS["counter-"]:
        if has_valid_stem(clean[7:], min_len=2, allow_bound_root=True):
            add("counter-")

    if clean.startswith("super") and clean not in TRUE_PREFIX_FALSE_FRIENDS["super-"]:
        if has_valid_stem(clean[5:], min_len=3, allow_bound_root=True):
            add("super-")

    if clean.startswith("auto") and clean not in TRUE_PREFIX_FALSE_FRIENDS["auto-"]:
        if len(clean) >= 6:
            add("auto-")

    if (clean.startswith("bio") and len(clean) >= 6) or (clean.startswith("multi") and len(clean) >= 7):
        add("bio-/multi-")

    if (clean.startswith("micro") and len(clean) >= 7) or (clean.startswith("macro") and len(clean) >= 7):
        add("micro-/macro-")

    # Bound-root + free-stem Latin prefixes
    if clean.startswith("re") and clean not in TRUE_PREFIX_FALSE_FRIENDS["re-"]:
        if has_valid_stem(clean[2:], min_len=3, allow_bound_root=True):
            add("re-")

    if (clean.startswith("in") or clean.startswith("im")) and clean not in TRUE_PREFIX_FALSE_FRIENDS["in-/im-"]:
        if has_valid_stem(clean[2:], min_len=3, allow_bound_root=True):
            add("in-/im-")

    if clean.startswith("dis") and clean not in TRUE_PREFIX_FALSE_FRIENDS["dis-"]:
        if has_valid_stem(clean[3:], min_len=3, allow_bound_root=True):
            add("dis-")

    if (clean.startswith("con") or clean.startswith("com")) and clean not in TRUE_PREFIX_FALSE_FRIENDS["con-/com-"]:
        if has_valid_stem(clean[3:], min_len=3, allow_bound_root=True):
            add("con-/com-")

    if clean.startswith("pre") and clean not in TRUE_PREFIX_FALSE_FRIENDS["pre-"]:
        if has_valid_stem(clean[3:], min_len=3, allow_bound_root=True):
            add("pre-")

    if clean.startswith("pro") and clean not in TRUE_PREFIX_FALSE_FRIENDS["pro-"]:
        if has_valid_stem(clean[3:], min_len=3, allow_bound_root=True):
            add("pro-")

    if clean.startswith("ex") and clean not in TRUE_PREFIX_FALSE_FRIENDS["ex-"]:
        if has_valid_stem(clean[2:], min_len=3, allow_bound_root=True):
            add("ex-")

    if clean.startswith("de") and clean not in TRUE_PREFIX_FALSE_FRIENDS["de-"]:
        if has_valid_stem(clean[2:], min_len=3, allow_bound_root=True):
            add("de-")

    if clean.startswith("inter") and clean not in TRUE_PREFIX_FALSE_FRIENDS["inter-"]:
        if has_valid_stem(clean[5:], min_len=3, allow_bound_root=True):
            add("inter-")

    if clean.startswith("sub") and clean not in TRUE_PREFIX_FALSE_FRIENDS["sub-"]:
        if has_valid_stem(clean[3:], min_len=3, allow_bound_root=True):
            add("sub-")

    if clean.startswith("trans") and len(clean) >= 7:
        if has_valid_stem(clean[5:], min_len=2, allow_bound_root=True):
            add("trans-")

    # ===== 2. SUFFIXES (with POS gates + stem validation) =====
    if is_n and (clean.endswith("tion") or clean.endswith("sion")) and len(clean) >= 6 and clean not in TRUE_SUFFIX_FALSE_FRIENDS["-tion/-sion"]:
        add("-tion/-sion")

    if is_n and clean.endswith("ment") and len(clean) >= 6 and clean not in TRUE_SUFFIX_FALSE_FRIENDS["-ment"]:
        if has_valid_stem(clean[:-4], min_len=3, allow_bound_root=True):
            add("-ment")

    if is_n and (clean.endswith("ity") or clean.endswith("ty")) and len(clean) >= 6 and clean not in TRUE_SUFFIX_FALSE_FRIENDS["-ity/-ty"]:
        stem = clean[:-3] if clean.endswith("ity") else clean[:-2]
        if clean.endswith("ity") or has_valid_stem(stem, min_len=3, allow_bound_root=False):
            add("-ity/-ty")

    if is_n and clean.endswith("ness") and len(clean) >= 6 and clean not in TRUE_SUFFIX_FALSE_FRIENDS["-ness"]:
        if has_valid_stem(clean[:-4], min_len=2, allow_bound_root=False):
            add("-ness")

    if is_n and (clean.endswith("ance") or clean.endswith("ence")) and len(clean) >= 6 and clean not in TRUE_SUFFIX_FALSE_FRIENDS["-ance/-ence"]:
        if has_valid_stem(clean[:-4], min_len=3, allow_bound_root=True):
            add("-ance/-ence")

    if is_adj and (clean.endswith("able") or clean.endswith("ible")) and len(clean) >= 6 and clean not in TRUE_SUFFIX_FALSE_FRIENDS["-able/-ible"]:
        if has_valid_stem(clean[:-4], min_len=2, allow_bound_root=True):
            add("-able/-ible")

    if (is_adj or is_n) and clean.endswith("ive") and len(clean) >= 6 and clean not in TRUE_SUFFIX_FALSE_FRIENDS["-ive"]:
        if is_adj and has_valid_stem(clean[:-3], min_len=3, allow_bound_root=True):
            add("-ive")

    if clean.endswith("al") and len(clean) >= 5 and clean not in TRUE_SUFFIX_FALSE_FRIENDS["-al"]:
        if is_adj and has_valid_stem(clean[:-2], min_len=3, allow_bound_root=True):
            add("-al")
        elif is_n and has_valid_stem(clean[:-2], min_len=4, allow_bound_root=False):
            # Nominal -al derived from verbs (e.g. arrival, proposal, survival, approval, refusal)
            add("-al")

    if is_adj and clean.endswith("ous") and len(clean) >= 6 and clean not in TRUE_SUFFIX_FALSE_FRIENDS["-ous"]:
        add("-ous")

    if is_adj and (clean.endswith("ful") or clean.endswith("less")) and len(clean) >= 6 and clean not in TRUE_SUFFIX_FALSE_FRIENDS["-ful/-less"]:
        stem = clean[:-3] if clean.endswith("ful") else clean[:-4]
        if has_valid_stem(stem, min_len=2, allow_bound_root=False):
            add("-ful/-less")

    if (is_adv or is_adj) and clean.endswith("ly") and len(clean) >= 5 and clean not in TRUE_SUFFIX_FALSE_FRIENDS["-ly"]:
        stem = clean[:-2]
        # Handle -ably/-ibly -> -able/-ible, -ally -> -al/-ic, -ully -> -ul
        ok = has_valid_stem(stem, min_len=3, allow_bound_root=False)
        if not ok and clean.endswith("ally") and has_valid_stem(clean[:-4], min_len=3, allow_bound_root=False):
            ok = True
        if not ok and (clean.endswith("bly") or clean.endswith("ply") or clean.endswith("tly")) and is_english_word(stem + "e"):
            ok = True
        if ok:
            add("-ly")

    if is_v and (clean.endswith("ize") or clean.endswith("ise") or clean.endswith("ate")) and len(clean) >= 6 and clean not in TRUE_SUFFIX_FALSE_FRIENDS["-ize/-ise/-ate"]:
        if clean.endswith("ize") or clean.endswith("ise"):
            add("-ize/-ise/-ate")
        elif has_valid_stem(clean[:-3], min_len=3, allow_bound_root=True):
            add("-ize/-ise/-ate")

    if (is_v or is_adj or is_n) and clean.endswith("ing") and len(clean) >= 6 and clean not in TRUE_SUFFIX_FALSE_FRIENDS["-ing"]:
        if has_valid_stem(clean[:-3], min_len=3, allow_bound_root=False):
            add("-ing")

    if (is_v or is_adj) and clean.endswith("ed") and len(clean) >= 5 and clean not in TRUE_SUFFIX_FALSE_FRIENDS["-ed"]:
        if has_valid_stem(clean[:-2], min_len=3, allow_bound_root=False):
            add("-ed")

    if is_n and (clean.endswith("er") or clean.endswith("or")) and len(clean) >= 5 and clean not in TRUE_SUFFIX_FALSE_FRIENDS["-er/-or"]:
        if has_valid_stem(clean[:-2], min_len=3, allow_bound_root=False):
            add("-er/-or")

    if (is_n or is_adj) and (clean.endswith("ist") or clean.endswith("ism")) and len(clean) >= 6 and clean not in TRUE_SUFFIX_FALSE_FRIENDS["-ist/-ism"]:
        if is_n or clean.endswith("ist"):
            add("-ist/-ism")

    if is_n and (clean.endswith("ship") or clean.endswith("hood")) and len(clean) >= 7 and clean not in TRUE_SUFFIX_FALSE_FRIENDS["-ship/-hood"]:
        if has_valid_stem(clean[:-4], min_len=3, allow_bound_root=False):
            add("-ship/-hood")

    if is_n and clean.endswith("ology") and len(clean) >= 7:
        add("-ology")

    if (is_adv or is_adj) and (clean.endswith("ward") or clean.endswith("wards")) and len(clean) >= 6 and clean not in TRUE_SUFFIX_FALSE_FRIENDS["-ward(s)"]:
        stem = clean[:-5] if clean.endswith("wards") else clean[:-4]
        if has_valid_stem(stem, min_len=2, allow_bound_root=False):
            add("-ward(s)")

    return tags


def assign_affixes(records: list[dict]) -> None:
    """Attach `affixes` list to each record in-place (omitted if empty to keep JSON compact)."""
    for rec in records:
        tags = tag_word_affixes(rec.get("word", ""), rec.get("pos") or [])
        if tags:
            rec["affixes"] = tags
        else:
            rec.pop("affixes", None)
