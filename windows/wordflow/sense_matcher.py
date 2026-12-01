"""按实际用法进行词义匹配（离线分级自动绑定 + 可选在线模型辅助 + 无语境/多义待确认）。"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass

from wordflow.constants import (
    MATCH_AUTO,
    MATCH_CONFIRMED,
    MATCH_NEEDS_CONFIRMATION,
    MATCH_NEW_SENSE,
)
from wordflow.context_pos import guess_pos_at, pos_matches

_SEMICOLON_SPLIT = re.compile(r"[;；]+")
_COMMA_SPLIT = re.compile(r"[,，、]+")
_WORD_RE = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?")
_GRAMMAR_CUES = frozenset(
    "a an the is am are was were be been being to of in on at for with by from as into about "
    "i you he she it we they me him her us them my your his its our their this that these those "
    "and but or if when because so not can could will would may might must should do does did have has had".split()
)
_SENTENCE_END = re.compile(r"[.!?][\"'”’)\]]*$")


def looks_like_real_sentence(text: str) -> bool:
    """判断文本是否具备真实英语句子语境（防止横排裸词表如 'apple cash loan river' 被误当原句）。"""
    cleaned = " ".join((text or "").split())
    tokens = _WORD_RE.findall(cleaned)
    if len(tokens) < 4:
        return False
    lowered = [t.lower() for t in tokens]
    has_grammar = any(t in _GRAMMAR_CUES for t in lowered)
    has_punct = bool(_SENTENCE_END.search(cleaned))
    return has_grammar and (has_punct or len(tokens) >= 5)


@dataclass(frozen=True)
class CandidateUsage:
    pos: str
    gloss_zh: str
    usage_en: str = ""
    sense_id: str | None = None
    source: str = "dictionary"


@dataclass(frozen=True)
class MatchDecision:
    sense_id: str | None
    match_status: str
    match_source: str
    match_evidence: str


def split_dictionary_usages(entry) -> list[CandidateUsage]:
    """将 ECDICT 词典条目拆成相对独立的候选用法，避免一行多义被误当单义。"""
    if entry is None or not getattr(entry, "senses", None):
        return []
    candidates: list[CandidateUsage] = []
    seen: set[tuple[str, str]] = set()
    for sense in entry.senses:
        pos = (sense.pos or "").strip()
        raw_gloss = (sense.gloss_zh or "").strip()
        gloss_en = (sense.gloss_en or "").strip()
        if not raw_gloss:
            continue
        # ECDICT 常见用分号分隔明显不同的义项（例如 "银行; 岸, 堤"）
        parts = [p.strip() for p in _SEMICOLON_SPLIT.split(raw_gloss) if p.strip()]
        if not parts:
            parts = [raw_gloss]
        for part in parts:
            key = (pos.lower(), part)
            if key in seen:
                continue
            seen.add(key)
            candidates.append(
                CandidateUsage(
                    pos=pos,
                    gloss_zh=part,
                    usage_en=gloss_en if len(parts) == 1 else "",
                    source="dictionary",
                )
            )
    return candidates


def has_usable_context(sentence: str, *, segment_kind: str = "sentence") -> bool:
    """判断一条文本是否提供了足够判义的真实语境（裸词/横排词表一律视为无语境）。"""
    if segment_kind in {"ocr_word", "practice_example"}:
        return False
    return looks_like_real_sentence(sentence)


def _is_ambiguous_gloss(gloss_zh: str) -> bool:
    """单条中文释义里如果仍包含分号，认为存在多义风险。"""
    return bool(_SEMICOLON_SPLIT.search(gloss_zh or ""))


def match_occurrence(
    store,
    dictionary,
    *,
    word_id: int,
    lemma: str,
    surface: str,
    sentence: str,
    char_start: int,
    char_end: int,
    segment_kind: str = "sentence",
    ai_decision: dict | None = None,
) -> MatchDecision:
    """按会审收敛规则为单次出现匹配学习词义：

    1. 无真实语境（如裸词截图）一律返回待确认，不因库内已有进度而偷偷绑定。
    2. 同词同语境已人工确认过 -> 直接沿用。
    3. 经本地校验合法的在线模型判定 -> 自动绑定已有义项或标新义项待确认。
    4. 离线判义：结合目标位置词性、已有学习义项与词典拆分后的独立用法。
       仅当上下文明确支持唯一候选且无同词性多义冲突时自动绑定；否则待确认。
    """
    if not has_usable_context(sentence, segment_kind=segment_kind):
        return MatchDecision(
            sense_id=None,
            match_status=MATCH_NEEDS_CONFIRMATION,
            match_source="offline",
            match_evidence="缺少完整原句语境，需人工确认词义。",
        )

    # 2. 相同原句且同位置曾确认过 -> 直接沿用（绝不把同句两处异义混为一谈）
    reused_id = store.find_confirmed_sense_for_context(word_id, sentence, char_start, char_end)
    if reused_id:
        return MatchDecision(
            sense_id=reused_id,
            match_status=MATCH_CONFIRMED,
            match_source="offline",
            match_evidence="复用相同原句已确认的词义。",
        )

    existing_senses = store.learning_senses_of(word_id)
    existing_by_id = {row["id"]: row for row in existing_senses}
    entry = dictionary.lookup(lemma) if dictionary else None
    dict_usages = split_dictionary_usages(entry)

    # 3. 校验后的在线模型建议
    if ai_decision:
        action = str(ai_decision.get("action") or "").strip().lower()
        target_id = str(ai_decision.get("sense_id") or "").strip()
        evidence = str(ai_decision.get("evidence") or "").strip()
        if action == "existing" and target_id in existing_by_id and evidence:
            return MatchDecision(
                sense_id=target_id,
                match_status=MATCH_AUTO,
                match_source="ai",
                match_evidence=evidence[:240],
            )
        if action == "new_sense":
            pos = str(ai_decision.get("pos") or "").strip()
            usage_en = str(ai_decision.get("usage_en") or "").strip()
            gloss_zh = str(ai_decision.get("gloss_zh") or "").strip()
            if usage_en or gloss_zh:
                created = store.create_learning_sense(
                    word_id,
                    pos=pos,
                    usage_en=usage_en,
                    gloss_zh=gloss_zh,
                    representative_example=sentence,
                    source="ai",
                )
                return MatchDecision(
                    sense_id=created["id"],
                    match_status=MATCH_NEW_SENSE,
                    match_source="ai",
                    match_evidence=evidence[:240] or "模型判定为同拼写新义项。",
                )

    guessed_pos = guess_pos_at(sentence, char_start, char_end)

    # 4a. 先看已有学习义项 + 词典候选在目标词性下是否唯一无歧义
    matching_existing = (
        [s for s in existing_senses if guessed_pos and pos_matches(s["pos"], guessed_pos)]
        if guessed_pos
        else list(existing_senses)
    )
    matching_dict = (
        [u for u in dict_usages if guessed_pos and pos_matches(u.pos, guessed_pos)]
        if guessed_pos
        else list(dict_usages)
    )

    # 情况 A：词典里该词（或该词性下）只有 1 个明确用法，且没有其他冲突候选
    if len(matching_dict) == 1 and not _is_ambiguous_gloss(matching_dict[0].gloss_zh):
        only = matching_dict[0]
        # 若库里已有该拼写的其他学习义项且数量 > 1，谨防误合并
        if len(matching_existing) > 1:
            return MatchDecision(
                sense_id=None,
                match_status=MATCH_NEEDS_CONFIRMATION,
                match_source="offline",
                match_evidence="库内该词性已有多个义项，请确认本句用法。",
            )
        if len(matching_existing) == 1:
            return MatchDecision(
                sense_id=matching_existing[0]["id"],
                match_status=MATCH_AUTO,
                match_source="offline",
                match_evidence=f"按语境词性（{guessed_pos or only.pos or '单义'}）沿用唯一匹配义项。",
            )
        sense = store.ensure_learning_sense(
            word_id,
            pos=only.pos,
            usage_en=only.usage_en,
            gloss_zh=only.gloss_zh,
            representative_example=sentence,
            source="dictionary",
        )
        return MatchDecision(
            sense_id=sense["id"],
            match_status=MATCH_AUTO,
            match_source="offline",
            match_evidence=f"词典唯一明确用法（{only.pos or '单义'}）。",
        )

    # 情况 B：词典无多义拆分，但本地无词典时库内仅 1 个学习义项且词性吻合
    if not dict_usages and len(matching_existing) == 1 and guessed_pos and pos_matches(matching_existing[0]["pos"], guessed_pos):
        return MatchDecision(
            sense_id=matching_existing[0]["id"],
            match_status=MATCH_AUTO,
            match_source="offline",
            match_evidence=f"按语境词性（{guessed_pos}）匹配唯一已有义项。",
        )

    # 情况 C：同词性多义 / 词典缺项 / 无法唯一消歧 -> 待确认（绝不乱并进度！）
    if len(matching_dict) > 1 or len(matching_existing) > 1:
        reason = f"该词在当前语境下存在多个候选义项（词性提示：{guessed_pos or '未知'}），待人工确认。"
    elif not dict_usages and not existing_senses:
        reason = "本地词典暂无该词义项，待补充或确认。"
    else:
        reason = "语境判义证据不足，待人工确认。"
    return MatchDecision(
        sense_id=None,
        match_status=MATCH_NEEDS_CONFIRMATION,
        match_source="offline",
        match_evidence=reason,
    )


def candidate_senses_for_occurrence(store, dictionary, word_id: int, lemma: str) -> dict:
    """为待确认队列提供排序后的候选：已有学习义项（按旧熟词/已有进度优先） + 词典拆分候选。"""
    existing = store.learning_senses_of(word_id)
    for row in existing:
        row["abilities"] = store.sense_ability_map(row["id"])
    entry = dictionary.lookup(lemma) if dictionary else None
    dict_usages = split_dictionary_usages(entry)
    legacy_state = store._one("SELECT status, mastery, next_review_at FROM learning_states WHERE word_id = ?", (int(word_id),))
    return {
        "existing_senses": existing,
        "dictionary_candidates": [
            {"pos": u.pos, "gloss_zh": u.gloss_zh, "usage_en": u.usage_en}
            for u in dict_usages
        ],
        "legacy_state": legacy_state,
    }


def batch_ai_disambiguate(client, items: list[dict]) -> dict[int, dict]:
    """可选在线批量判义：只在用户明确启用素材在线处理时调用，结果必须经 match_occurrence 本地校验。"""
    if client is None or not items:
        return {}
    system = (
        "你是英语词义消歧助手。根据每个目标词在原句中的实际用法判断义项（以实际用法为准，中文仅辅助理解）。"
        "只返回 JSON 数组，每项包含 index（整数）、action（existing / new_sense / uncertain）、"
        "sense_id（当 action=existing 时填给定候选 id）、pos、usage_en（简短英文用法说明）、"
        "gloss_zh（简短中文辅助释义）、evidence（说明原句里哪些词支持该用法）。"
        "没有足够把握时必须返回 uncertain。"
    )
    payload = [
        {
            "index": item["index"],
            "word": item["surface"],
            "lemma": item["lemma"],
            "sentence": item["sentence"],
            "existing_senses": [
                {"id": s["id"], "pos": s["pos"], "usage_en": s["usage_en"], "gloss_zh": s["gloss_zh"]}
                for s in item.get("existing_senses") or []
            ],
        }
        for item in items[:15]
    ]
    try:
        reply = client.complete(system, json.dumps(payload, ensure_ascii=False), timeout=60).strip()
        if reply.startswith("```"):
            reply = "\n".join(reply.splitlines()[1:]).removesuffix("```").strip()
        parsed = json.loads(reply)
    except Exception:
        return {}
    if not isinstance(parsed, list):
        return {}
    decisions: dict[int, dict] = {}
    for row in parsed:
        if isinstance(row, dict) and isinstance(row.get("index"), int):
            decisions[row["index"]] = row
    return decisions
