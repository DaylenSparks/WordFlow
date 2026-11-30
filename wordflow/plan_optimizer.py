"""计划词典 AI 一键优化：批量补全缺失音标与常见多义词释义。"""

from __future__ import annotations

import json
import re
from typing import Callable

from wordflow.ai import AI_CONNECT_ERROR_MESSAGE, AIClient, AIError

_CJK_RE = re.compile(r"[\u4e00-\u9fff]")
_CODE_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL | re.IGNORECASE)
_VALID_POS = {
    "n",
    "v",
    "vt",
    "vi",
    "adj",
    "adv",
    "prep",
    "conj",
    "pron",
    "art",
    "num",
    "int",
    "interj",
    "aux",
    "det",
    "modal",
    "phr",
}


def _clean_phonetic(raw: object) -> str:
    text = str(raw or "").strip()
    if not text:
        return ""
    text = text.strip("/[] \t\r\n")
    if not text or len(text) > 48 or _CJK_RE.search(text):
        return ""
    return text


def _clean_pos(raw: object) -> str:
    pos = str(raw or "").strip().lower().rstrip(".")
    if pos in _VALID_POS:
        return pos
    if pos in ("noun",):
        return "n"
    if pos in ("verb",):
        return "v"
    if pos in ("adjective",):
        return "adj"
    if pos in ("adverb",):
        return "adv"
    if pos in ("preposition",):
        return "prep"
    if pos in ("conjunction",):
        return "conj"
    if pos in ("pronoun",):
        return "pron"
    if pos in ("article",):
        return "art"
    if pos in ("determiner",):
        return "det"
    if pos in ("interjection",):
        return "int"
    return pos[:8] if pos.isalpha() else ""


def optimize_words_prompt(batch: list[dict]) -> tuple[str, str]:
    """构造批量词典优化提示词，要求输出严格 JSON 数组。"""
    system = (
        "你是专业英语词典编辑。请根据用户给出的英文单词列表，返回严格合法的 JSON 数组（不要输出任何解释或多余文字）。\n"
        "每个元素格式为：\n"
        '{"lemma": "单词原文小写", "phonetic": "标准国际音标IPA（不含首尾斜杠）", '
        '"senses": [{"pos": "词性如n/v/adj/adv/prep/conj", "gloss_zh": "简明准确的中文释义", '
        '"gloss_en": "brief English definition"}]}\n'
        "要求：\n"
        "1. 为缺失音标的单词补全准确的美式或通用国际音标 IPA（不带斜杠）。\n"
        "2. 对常见多义词（如 bank 银行/河岸、spring 春天/泉水/弹簧、book 书/预订、right 正确的/右边/权利 等），"
        "请把高频日常义项分别列在 senses 中（每词 1 到 4 条，最常用义项排第一，不要编造冷僻罕见义项）。\n"
        "3. 只处理输入列表里的单词，不要新增列表外的单词。"
    )
    items = []
    for row in batch:
        items.append(
            {
                "lemma": row["lemma"],
                "phonetic": row.get("phonetic") or "",
                "existing_senses": [
                    f"{(s.get('pos') or '').strip()}. {(s.get('gloss_zh') or '').strip()}".strip(". ")
                    for s in row.get("existing_senses") or []
                    if (s.get("gloss_zh") or "").strip()
                ],
            }
        )
    user = "请优化以下单词词典条目并返回 JSON 数组：\n" + json.dumps(items, ensure_ascii=False)
    return system, user


def parse_optimization_response(raw: str) -> list[dict]:
    """容错解析模型返回的 JSON 词典优化结果。"""
    text = (raw or "").strip()
    if not text:
        return []
    fenced = _CODE_FENCE_RE.search(text)
    if fenced:
        text = fenced.group(1).strip()

    parsed = None
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        start = text.find("[")
        end = text.rfind("]")
        if start != -1 and end > start:
            try:
                parsed = json.loads(text[start : end + 1])
            except json.JSONDecodeError:
                parsed = None
        if parsed is None:
            start = text.find("{")
            end = text.rfind("}")
            if start != -1 and end > start:
                try:
                    parsed = json.loads(text[start : end + 1])
                except json.JSONDecodeError:
                    parsed = None

    if isinstance(parsed, dict):
        for key in ("words", "items", "entries", "data", "results"):
            if isinstance(parsed.get(key), list):
                parsed = parsed[key]
                break
        else:
            parsed = [parsed] if parsed.get("lemma") else []

    if not isinstance(parsed, list):
        return []

    results: list[dict] = []
    for item in parsed:
        if not isinstance(item, dict):
            continue
        lemma = str(item.get("lemma") or item.get("word") or "").strip().lower()
        if not lemma:
            continue
        phonetic = _clean_phonetic(item.get("phonetic") or item.get("ipa"))
        raw_senses = item.get("senses")
        senses: list[dict] = []
        if isinstance(raw_senses, list):
            for s in raw_senses[:5]:
                if not isinstance(s, dict):
                    continue
                gloss_zh = str(s.get("gloss_zh") or s.get("zh") or s.get("gloss") or "").strip()
                if not gloss_zh:
                    continue
                senses.append(
                    {
                        "pos": _clean_pos(s.get("pos")),
                        "gloss_zh": gloss_zh,
                        "gloss_en": str(s.get("gloss_en") or s.get("en") or "").strip(),
                    }
                )
        results.append({"lemma": lemma, "phonetic": phonetic, "senses": senses})
    return results


def optimize_plan_words(
    store,
    document_id: int,
    client: AIClient,
    *,
    batch_size: int = 20,
    test_connection: bool = True,
    progress: Callable[[int, int, str], None] | None = None,
    cancelled: Callable[[], bool] | None = None,
) -> dict:
    """对指定学习计划下的全部单词执行 AI 词典优化（补音标 + 补常见多义词）。"""
    is_cancelled = cancelled or (lambda: False)
    if test_connection:
        if progress:
            progress(0, 1, "正在测试大模型连接…")
        try:
            client.complete("你是连接测试助手。", "只回复 OK。", timeout=15)
        except Exception as exc:
            raise AIError(AI_CONNECT_ERROR_MESSAGE) from exc

    doc_rows = store.document_words(int(document_id))
    candidates: list[dict] = []
    for row in doc_rows:
        word_id = int(row["id"])
        word = store.get_word(word_id)
        if not word:
            continue
        existing_senses = store.senses_of(word_id)
        has_manual_phonetic = word["phonetic_source"] == "manual"
        has_manual_senses = any(s["source"] == "manual" for s in existing_senses)
        if has_manual_phonetic and has_manual_senses:
            continue
        candidates.append(
            {
                "word_id": word_id,
                "lemma": word["lemma"],
                "phonetic": word.get("phonetic") or "",
                "existing_senses": existing_senses,
            }
        )

    total = len(candidates)
    processed = 0
    phonetics_added = 0
    senses_added = 0
    senses_enriched = 0
    words_updated = 0
    completed_batches = 0
    was_cancelled = False

    if total == 0:
        return {
            "total_words": 0,
            "processed_words": 0,
            "phonetics_added": 0,
            "senses_added": 0,
            "senses_enriched": 0,
            "words_updated": 0,
            "cancelled": False,
        }

    step = max(1, int(batch_size))
    for start in range(0, total, step):
        if is_cancelled():
            was_cancelled = True
            break
        batch = candidates[start : start + step]
        if progress:
            progress(
                processed,
                total,
                f"正在用 AI 优化词典（{processed} / {total} 词，已补音标 {phonetics_added} 个，新增义项 {senses_added} 条）…",
            )
        system, user = optimize_words_prompt(batch)
        try:
            raw_reply = client.complete(system, user)
        except AIError as exc:
            if completed_batches == 0:
                raise AIError(AI_CONNECT_ERROR_MESSAGE) from exc
            raise AIError(f"{AI_CONNECT_ERROR_MESSAGE}（已保存前 {processed} 个词的优化结果）") from exc
        except Exception as exc:
            if completed_batches == 0:
                raise AIError(AI_CONNECT_ERROR_MESSAGE) from exc
            raise AIError(f"{AI_CONNECT_ERROR_MESSAGE}（已保存前 {processed} 个词的优化结果）") from exc

        parsed_items = parse_optimization_response(raw_reply)
        by_lemma = {item["lemma"]: item for item in batch}
        with store.tx():
            for parsed in parsed_items:
                target = by_lemma.get(parsed["lemma"])
                if not target:
                    continue
                outcome = store.apply_ai_word_optimization(
                    target["word_id"],
                    phonetic=parsed["phonetic"],
                    senses=parsed["senses"],
                )
                if outcome["phonetic_updated"]:
                    phonetics_added += 1
                senses_added += outcome["senses_added"]
                senses_enriched += outcome["senses_enriched"]
                if outcome["phonetic_updated"] or outcome["senses_added"] or outcome["senses_enriched"]:
                    words_updated += 1
        completed_batches += 1
        processed += len(batch)
        if progress:
            progress(
                processed,
                total,
                f"正在用 AI 优化词典（{processed} / {total} 词，已补音标 {phonetics_added} 个，新增义项 {senses_added} 条）…",
            )

    return {
        "total_words": total,
        "processed_words": processed,
        "phonetics_added": phonetics_added,
        "senses_added": senses_added,
        "senses_enriched": senses_enriched,
        "words_updated": words_updated,
        "cancelled": was_cancelled,
    }
