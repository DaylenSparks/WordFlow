"""内置默认学习计划：常用英语850词（C. K. Ogden Basic English）。"""

from __future__ import annotations

import hashlib

from wordflow.dictionary import DictEntry, DictSense
from wordflow.timeutil import now_local, to_iso

BUILTIN_BASIC850_TITLE = "常用英语850词"
_LEGACY_BASIC850_TITLES = ("蒸馏英语 850 词", "蒸馏英语850词")
BUILTIN_BASIC850_FINGERPRINT = hashlib.sha256(b"wordflow:builtin:ogden-basic-english-850:v1").hexdigest()
LEXICON_VERSION_KEY = "builtin_basic850_lexicon_ver"
LEXICON_VERSION = 2

BASIC850_GROUPS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    (
        "Operations（操作与功能词 · 100 词）",
        "核心动词、介词、代词、连词与常用副词，用来组合日常表达。",
        (
            "come", "get", "give", "go", "keep", "let", "make", "put", "seem", "take",
            "be", "do", "have", "say", "see", "send", "may", "will", "about", "across",
            "after", "against", "among", "at", "before", "between", "by", "down", "from", "in",
            "off", "on", "over", "through", "to", "under", "up", "with", "as", "for",
            "of", "till", "than", "a", "the", "all", "any", "every", "little", "much",
            "no", "other", "some", "such", "that", "this", "I", "he", "you", "who",
            "and", "because", "but", "or", "if", "though", "while", "how", "when", "where",
            "why", "again", "ever", "far", "forward", "here", "near", "now", "out", "still",
            "then", "there", "together", "well", "almost", "enough", "even", "not", "only", "quite",
            "so", "very", "tomorrow", "yesterday", "north", "south", "east", "west", "please", "yes",
        ),
    ),
    (
        "General Things（常用事物与概念名词 · 400 词）",
        "日常交流、工作、社会、自然与抽象思维高频名词。",
        (
            "account", "act", "addition", "adjustment", "advertisement", "agreement", "air", "amount", "amusement", "animal",
            "answer", "apparatus", "approval", "argument", "art", "attack", "attempt", "attention", "attraction", "authority",
            "back", "balance", "base", "behaviour", "belief", "birth", "bit", "bite", "blood", "blow",
            "body", "brass", "bread", "breath", "brother", "building", "burn", "burst", "business", "butter",
            "canvas", "care", "cause", "chalk", "chance", "change", "cloth", "coal", "colour", "comfort",
            "committee", "company", "comparison", "competition", "condition", "connection", "control", "cook", "copper", "copy",
            "cork", "cotton", "cough", "country", "cover", "crack", "credit", "crime", "crush", "cry",
            "current", "curve", "damage", "danger", "daughter", "day", "death", "debt", "decision", "degree",
            "design", "desire", "destruction", "detail", "development", "digestion", "direction", "discovery", "discussion", "disease",
            "disgust", "distance", "distribution", "division", "doubt", "drink", "driving", "dust", "earth", "edge",
            "education", "effect", "end", "error", "event", "example", "exchange", "existence", "expansion", "experience",
            "expert", "fact", "fall", "family", "father", "fear", "feeling", "fiction", "field", "fight",
            "fire", "flame", "flight", "flower", "fold", "food", "force", "form", "friend", "front",
            "fruit", "glass", "gold", "government", "grain", "grass", "grip", "group", "growth", "guide",
            "harbour", "harmony", "hate", "hearing", "heat", "help", "history", "hole", "hope", "hour",
            "humour", "ice", "idea", "impulse", "increase", "industry", "ink", "insect", "instrument", "insurance",
            "interest", "invention", "iron", "jelly", "join", "journey", "judge", "jump", "kick", "kiss",
            "knowledge", "land", "language", "laugh", "law", "lead", "learning", "leather", "letter", "level",
            "lift", "light", "limit", "linen", "liquid", "list", "look", "loss", "love", "machine",
            "man", "manager", "mark", "market", "mass", "meal", "measure", "meat", "meeting", "memory",
            "metal", "middle", "milk", "mind", "mine", "minute", "mist", "money", "month", "morning",
            "mother", "motion", "mountain", "move", "music", "name", "nation", "need", "news", "night",
            "noise", "note", "number", "observation", "offer", "oil", "operation", "opinion", "order", "organization",
            "ornament", "owner", "page", "pain", "paint", "paper", "part", "paste", "payment", "peace",
            "person", "place", "plant", "play", "pleasure", "point", "poison", "polish", "porter", "position",
            "powder", "power", "price", "print", "process", "produce", "profit", "property", "prose", "protest",
            "pull", "punishment", "purpose", "push", "quality", "question", "rain", "range", "rate", "ray",
            "reaction", "reading", "reason", "record", "regret", "relation", "religion", "representative", "request", "respect",
            "rest", "reward", "rhythm", "rice", "river", "road", "roll", "room", "rub", "rule",
            "run", "salt", "sand", "scale", "science", "sea", "seat", "secretary", "selection", "self",
            "sense", "servant", "sex", "shade", "shake", "shame", "shock", "side", "sign", "silk",
            "silver", "sister", "size", "sky", "sleep", "slip", "slope", "smash", "smell", "smile",
            "smoke", "sneeze", "snow", "soap", "society", "son", "song", "sort", "sound", "soup",
            "space", "stage", "start", "statement", "steam", "steel", "step", "stitch", "stone", "stop",
            "story", "stretch", "structure", "substance", "sugar", "suggestion", "summer", "support", "surprise", "swim",
            "system", "talk", "taste", "tax", "teaching", "tendency", "test", "theory", "thing", "thought",
            "thunder", "time", "tin", "top", "touch", "trade", "transport", "trick", "trouble", "turn",
            "twist", "unit", "use", "value", "verse", "vessel", "view", "voice", "walk", "war",
            "wash", "waste", "water", "wave", "wax", "way", "weather", "week", "weight", "wind",
            "wine", "winter", "woman", "wood", "wool", "word", "work", "wound", "writing", "year",
        ),
    ),
    (
        "Picturable Things（具象实物名词 · 200 词）",
        "看得见、画得出的身体部位、动植物、日常物品与场所。",
        (
            "angle", "ant", "apple", "arch", "arm", "army", "baby", "bag", "ball", "band",
            "basin", "basket", "bath", "bed", "bee", "bell", "berry", "bird", "blade", "board",
            "boat", "bone", "book", "boot", "bottle", "box", "boy", "brain", "brake", "branch",
            "brick", "bridge", "brush", "bucket", "bulb", "button", "cake", "camera", "card", "cart",
            "carriage", "cat", "chain", "cheese", "chest", "chin", "church", "circle", "clock", "cloud",
            "coat", "collar", "comb", "cord", "cow", "cup", "curtain", "cushion", "dog", "door",
            "drain", "drawer", "dress", "drop", "ear", "egg", "engine", "eye", "face", "farm",
            "feather", "finger", "fish", "flag", "floor", "fly", "foot", "fork", "fowl", "frame",
            "garden", "girl", "glove", "goat", "gun", "hair", "hammer", "hand", "hat", "head",
            "heart", "hook", "horn", "horse", "hospital", "house", "island", "jewel", "kettle", "key",
            "knee", "knife", "knot", "leaf", "leg", "library", "line", "lip", "lock", "map",
            "match", "monkey", "moon", "mouth", "muscle", "nail", "neck", "needle", "nerve", "net",
            "nose", "nut", "office", "orange", "oven", "parcel", "pen", "pencil", "picture", "pig",
            "pin", "pipe", "plane", "plate", "plough", "pocket", "pot", "potato", "prison", "pump",
            "rail", "rat", "receipt", "ring", "rod", "roof", "root", "sail", "school", "scissors",
            "screw", "seed", "sheep", "shelf", "ship", "shirt", "shoe", "skin", "skirt", "snake",
            "sock", "spade", "sponge", "spoon", "spring", "square", "stamp", "star", "station", "stem",
            "stick", "stocking", "stomach", "store", "street", "sun", "table", "tail", "thread", "throat",
            "thumb", "ticket", "toe", "tongue", "tooth", "town", "train", "tray", "tree", "trousers",
            "umbrella", "wall", "watch", "wheel", "whip", "whistle", "window", "wing", "wire", "worm",
        ),
    ),
    (
        "Qualities — General（常见性质形容词 · 100 词）",
        "描述状态、感官、颜色、程度与社会属性的核心形容词。",
        (
            "able", "acid", "angry", "automatic", "beautiful", "black", "boiling", "bright", "broken", "brown",
            "cheap", "chemical", "chief", "clean", "clear", "common", "complex", "conscious", "cut", "deep",
            "dependent", "early", "elastic", "electric", "equal", "fat", "fertile", "first", "fixed", "flat",
            "free", "frequent", "full", "general", "good", "great", "grey", "hanging", "happy", "hard",
            "healthy", "high", "hollow", "important", "kind", "like", "living", "long", "male", "married",
            "material", "medical", "military", "natural", "necessary", "new", "normal", "open", "parallel", "past",
            "physical", "political", "poor", "possible", "present", "private", "probable", "quick", "quiet", "ready",
            "red", "regular", "responsible", "right", "round", "same", "second", "separate", "serious", "sharp",
            "smooth", "sticky", "stiff", "straight", "strong", "sudden", "sweet", "tall", "thick", "tight",
            "tired", "true", "violent", "waiting", "warm", "wet", "wide", "wise", "yellow", "young",
        ),
    ),
    (
        "Qualities — Opposites（反义性质形容词 · 50 词）",
        "与常用形容词成对使用的 50 个高频反义词。",
        (
            "awake", "bad", "bent", "bitter", "blue", "certain", "cold", "complete", "cruel", "dark",
            "dead", "dear", "delicate", "different", "dirty", "dry", "false", "feeble", "female", "foolish",
            "future", "green", "ill", "last", "late", "left", "loose", "loud", "low", "mixed",
            "narrow", "old", "opposite", "public", "rough", "sad", "safe", "secret", "short", "shut",
            "simple", "slow", "small", "soft", "solid", "special", "strange", "thin", "white", "wrong",
        ),
    ),
)

BASIC850_WORDS: tuple[str, ...] = tuple(w for _title, _desc, group in BASIC850_GROUPS for w in group)


def _enrich_word(store, dictionary, doc_id, word_id, lemma):
    # 已升级的数据库启动时无需加载整部内置词典。
    from wordflow.basic850_lexicon import BASIC850_LEXICON

    item = BASIC850_LEXICON[lemma]
    senses = [DictSense(*sense) for sense in item["senses"]]
    local = dictionary.lookup(lemma) if dictionary else None
    known = {(s.pos, s.gloss_zh) for s in senses}
    if local:
        for sense in local.senses:
            if sense.gloss_zh and (sense.pos, sense.gloss_zh) not in known:
                senses.append(sense)
                known.add((sense.pos, sense.gloss_zh))
    store.refresh_dictionary_entry(word_id, DictEntry(lemma, item["phonetic"], senses))
    store.add_example(word_id, doc_id, item["example"])

    primary = senses[0]
    fields = dict(pos=primary.pos, gloss_zh=primary.gloss_zh, usage_en=primary.gloss_en,
                  representative_example=item["example"])
    owned = [s for s in store.learning_senses_of(word_id, include_archived=True)
             if s["source"] == "builtin_basic850"]
    if not owned:
        return store.create_learning_sense(word_id, source="builtin_basic850", **fields)["id"]

    for sense in owned:
        # 编辑现有学习义项不会改写 source。旧生成器只写词头、占位中文和空例句。
        updates = {}
        if sense["gloss_zh"] in ("", "待补充"):
            updates["gloss_zh"] = fields["gloss_zh"]
        if sense["usage_en"] in ("", lemma):
            updates["usage_en"] = fields["usage_en"]
        if not sense["representative_example"]:
            updates["representative_example"] = fields["representative_example"]
        if not sense["pos"] or (sense["gloss_zh"] == "待补充" and sense["usage_en"] == lemma):
            updates["pos"] = fields["pos"]
        if updates:
            store.update_learning_sense(sense["id"], **updates)
    return owned[0]["id"]


def _create_plan(store, dictionary):
    now = to_iso(now_local())
    sections: list[str] = []
    segment_rows: list[dict] = []
    occ_specs: list[tuple[int, str, str, int, int]] = []
    for seq, (heading, desc, words) in enumerate(BASIC850_GROUPS):
        line = " ".join(words)
        sections.append(f"{heading}\n{desc}\n{line}")
        segment_rows.append(
            {
                "seq": seq,
                "text": line,
                "translation": f"{heading}：{desc}",
                "segment_kind": "group",
                "audio_source": "none",
                "clip_id": None,
            }
        )
        cursor = 0
        for token in words:
            start = line.index(token, cursor)
            end = start + len(token)
            occ_specs.append((seq, token.lower(), token, start, end))
            cursor = end + 1

    content = "\n\n".join(sections)
    with store.tx():
        doc_id = store.upsert_document(
            {
                "kind": "builtin_plan",
                "title": BUILTIN_BASIC850_TITLE,
                "path": None,
                "path_key": None,
                "tags": "默认计划,常用英语850词,Basic English",
                "content": content,
                "file_size": None,
                "mtime_ns": None,
                "fingerprint": BUILTIN_BASIC850_FINGERPRINT,
                "status": "active",
                "error_message": None,
                "word_count": len(BASIC850_WORDS),
                "unique_count": len(BASIC850_WORDS),
                "imported_at": now,
                "updated_at": now,
            }
        )
        occ_payloads: list[dict] = []
        for seq, lemma, surface, start, end in occ_specs:
            word_id = store.ensure_word(lemma, surface, None)
            store.add_occurrence(word_id, doc_id, surface, 1)
            sense_id = _enrich_word(store, dictionary, doc_id, word_id, lemma)
            occ_payloads.append(
                {
                    "segment_seq": seq,
                    "word_id": word_id,
                    "sense_id": sense_id,
                    "surface": surface,
                    "char_start": start,
                    "char_end": end,
                    "match_status": "auto_matched",
                    "match_confidence": 0.9,
                    "match_evidence": "常用英语850词内置默认计划",
                }
            )
        store.replace_document_segments(doc_id, segment_rows, occ_payloads, content_version=1)
        store.set_study_plan(doc_id, True)
    return doc_id


def _lexicon_is_current(store):
    version = store.get_setting(LEXICON_VERSION_KEY) or ""
    return version.isdecimal() and int(version) >= LEXICON_VERSION


def ensure_default_basic850_plan(store, dictionary=None, settings=None, *, force: bool = False) -> int | None:
    """内置默认「常用英语850词」计划始终保留；旧计划的出现位置、绑定、UUID 和作答历史原地保留。"""
    existing = store.get_document_by_fingerprint(BUILTIN_BASIC850_FINGERPRINT)
    if existing and _lexicon_is_current(store):
        doc_id = existing["id"]
    else:
        with store.tx():
            # 获得写锁后重查，避免两个启动进程同时创建或回填。
            existing = store.get_document_by_fingerprint(BUILTIN_BASIC850_FINGERPRINT)
            if existing:
                doc_id = existing["id"]
            if not existing or not _lexicon_is_current(store):
                if existing:
                    core_words = {w.lower() for w in BASIC850_WORDS}
                    for row in store.document_words(doc_id):
                        if row["lemma"] in core_words:
                            _enrich_word(store, dictionary, doc_id, row["id"], row["lemma"])
                else:
                    doc_id = _create_plan(store, dictionary)
                if settings is None:
                    store.set_setting(LEXICON_VERSION_KEY, str(LEXICON_VERSION))
                else:
                    settings.set(LEXICON_VERSION_KEY, LEXICON_VERSION)
    if existing and existing.get("title") in _LEGACY_BASIC850_TITLES:
        store.update_document_meta(doc_id, BUILTIN_BASIC850_TITLE, existing.get("tags") or "")
    if existing and not existing["study_plan"]:
        store.set_study_plan(doc_id, True)
    if settings is not None:
        if settings.flag("builtin_basic850_dismissed"):
            settings.set("builtin_basic850_dismissed", 0)
        if not settings.integer("active_study_plan"):
            settings.set("active_study_plan", doc_id)
    return doc_id
