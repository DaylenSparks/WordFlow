"""传输无关的语音陪练契约：课前练习包生成（build_lesson）与课后结果幂等回写（apply_lesson_result）。

普通 ChatGPT 语音聊天通过复制/粘贴立即可用；未来无论接入 Page 还是插件，共用同一业务契约与写入口。
"""

from __future__ import annotations

import hashlib
import json
import re
from uuid import uuid4

from wordflow.constants import (
    ABILITY_SPEAK,
    ASSIST_IMITATED,
    ASSIST_NONE,
    ASSIST_PROMPTED,
    AUDIO_SOURCE_NONE,
    OUTCOME_ASSISTED,
    OUTCOME_FAIL,
    OUTCOME_PASS,
    OUTCOME_UNOBSERVED,
)
from wordflow.timeutil import now_local, to_iso

SCHEMA_VERSION = 1
_JSON_FENCE = re.compile(r"```(?:json)?\s*([\s\S]*?)```", re.IGNORECASE)

_COACH_INSTRUCTIONS = (
    "【口语陪练规则】\n"
    "1. 用下方「已验证熟词」跟我进行自然日常英语对话，熟词不够时只补充最基础英语。\n"
    "2. 每轮带入 1–2 个「本轮目标词义」。做口头示范时，请逐字说出屏幕上的英文（example_en），中文翻译写在下一行即可。\n"
    "3. 示范后请换一个新语境，只给我交流任务、不要先给出目标词，看我能否主动、独立用出来。\n"
    "4. 结束后请输出下方格式的 JSON 总结块，逐项记录我的英文原话、你是否给过提示，以及我属于：\n"
    "   - independent（换语境后独立主动说出）\n"
    "   - prompted（给过目标词/词首/提示后说出）\n"
    "   - imitated（只是跟读复述）\n"
    "   - unobserved（本轮未提供使用机会）\n"
)


def build_lesson(
    store,
    plan_id: int | None = None,
    *,
    target_limit: int = 2,
    listen_limit: int = 40,
    speak_limit: int = 30,
    target_sense_ids: list[str] | None = None,
    prefer_known_targets: bool = False,
) -> dict:
    """生成课前陪练包，并持久化快照以便课后核验与幂等回写。"""
    pools = store.coach_vocab_pools(
        plan_id,
        target_limit=target_limit,
        listen_limit=listen_limit,
        speak_limit=speak_limit,
        target_sense_ids=target_sense_ids,
        prefer_known_targets=prefer_known_targets,
    )
    doc = store.get_document(plan_id) if plan_id is not None else None
    plan_title = doc["title"] if doc else "全局复习计划"

    targets_payload: list[dict] = []
    for item in pools["targets"]:
        sample = item.get("sample") or {}
        example_en = (sample.get("sentence") or item.get("representative_example") or "").strip()
        translation_zh = (sample.get("translation") or "").strip()
        targets_payload.append(
            {
                "sense_id": item["sense_id"],
                "lemma": item["lemma"],
                "pos": item["pos"],
                "usage_en": item["usage_en"],
                "gloss_zh": item["gloss_zh"],
                "example_en": example_en,
                "translation_zh": translation_zh,
                "audio_available_locally": sample.get("audio_source") in {"original", "tts"},
                "abilities": {
                    k: {"verified": v["verified"], "needs_review": v["needs_review"]}
                    for k, v in (item.get("abilities") or {}).items()
                },
            }
        )
        if "familiarity" in item:
            targets_payload[-1]["familiarity"] = item["familiarity"]

    listen_known = [
        {
            "sense_id": row["sense_id"],
            "lemma": row["lemma"],
            "pos": row["pos"],
            "gloss_zh": row["gloss_zh"],
            "audio_source": row["last_audio_source"],
        }
        for row in pools["listen_known"]
    ]
    speak_known = [
        {
            "sense_id": row["sense_id"],
            "lemma": row["lemma"],
            "pos": row["pos"],
            "gloss_zh": row["gloss_zh"],
        }
        for row in pools["speak_known"]
    ]

    created_at = to_iso(now_local())
    snapshot = {
        "schema_version": SCHEMA_VERSION,
        "created_at": created_at,
        "plan_id": plan_id,
        "plan_title": plan_title,
        "known_listen_pool": listen_known,
        "known_speak_pool": speak_known,
        "targets": targets_payload,
    }
    with store.tx():
        cursor = store.conn.execute(
            """
            INSERT INTO study_sessions(
                kind, mode, document_id, deck_id, status, cursor_index,
                started_at, updated_at, lesson_payload_json
            ) VALUES ('coach_lesson', 'speak', ?, NULL, 'active', 0, ?, ?, ?)
            """,
            (plan_id, created_at, created_at, json.dumps(snapshot, ensure_ascii=False)),
        )
        session_id = int(cursor.lastrowid)
        lesson_id = f"lesson-{session_id}"
        snapshot["lesson_id"] = lesson_id
        snapshot["session_id"] = session_id
        store.conn.execute(
            "UPDATE study_sessions SET lesson_payload_json = ? WHERE id = ?",
            (json.dumps(snapshot, ensure_ascii=False), session_id),
        )

    snapshot["prompt_text"] = render_lesson_prompt(snapshot)
    return snapshot


def render_lesson_prompt(lesson: dict) -> str:
    """将结构化课前包渲染为可直接粘贴到普通 ChatGPT 语音聊天的可读指令。"""
    lines = [
        f"WordFlow 口语陪练课 · {lesson['plan_title']}（课次 {lesson['lesson_id']}）",
        "",
        _COACH_INSTRUCTIONS.strip(),
        "",
        "【本轮目标词义（每轮带入 1–2 个）】",
    ]
    if lesson["targets"]:
        for idx, t in enumerate(lesson["targets"], 1):
            usage = f" ({t['pos']}) {t['usage_en']}" if t.get("usage_en") else (f" ({t['pos']})" if t.get("pos") else "")
            lines.append(f"{idx}. {t['lemma']}{usage} — 中文辅助：{t['gloss_zh'] or '待补充'} [sense_id: {t['sense_id']}]")
            if t.get("example_en"):
                lines.append(f"   示范英文：{t['example_en']}")
                if t.get("translation_zh"):
                    lines.append(f"   中文参考：{t['translation_zh']}")
    else:
        lines.append("（当前计划暂无待练目标词，可围绕已验证熟词自由对话。）")

    listen_words = ", ".join(row["lemma"] for row in lesson["known_listen_pool"])
    speak_words = ", ".join(row["lemma"] for row in lesson["known_speak_pool"])
    lines.extend(
        [
            "",
            "【教练提问可用熟词（已验证听懂）】",
            listen_words or "（暂无已验证听懂词，请使用最基础日常英语组织问题）",
            "",
            "【期待学习者自然说出的熟词（已验证独立说出）】",
            speak_words or "（暂无已验证独立说出词）",
            "",
            "【课后请按以下 JSON 格式返回结果】",
            "```json",
            json.dumps(
                {
                    "schema_version": SCHEMA_VERSION,
                    "lesson_id": lesson["lesson_id"],
                    "observations": [
                        {
                            "round": 1,
                            "sense_id": lesson["targets"][0]["sense_id"] if lesson["targets"] else "<sense_id>",
                            "result": "independent | prompted | imitated | fail | unobserved",
                            "utterance": "学习者实际说出的英文原句",
                            "prompt_given": "如无提示写空字符串；如有提示简述给过什么提示",
                        }
                    ],
                },
                ensure_ascii=False,
                indent=2,
            ),
            "```",
        ]
    )
    return "\n".join(lines)


def parse_lesson_result(raw_text: str) -> dict:
    """解析聊天返回的结构化课后结果（支持裸 JSON 或 Markdown ```json``` 块）。"""
    text = (raw_text or "").strip()
    if not text:
        return {"lesson_id": "", "observations": [], "notes": "", "warnings": ["输入内容为空。"]}

    candidate = None
    fence = _JSON_FENCE.search(text)
    if fence:
        candidate = fence.group(1).strip()
    elif text.startswith("{") or text.startswith("["):
        candidate = text

    if not candidate:
        return {
            "lesson_id": "",
            "observations": [],
            "notes": text,
            "warnings": ["未检测到结构化 JSON 课后结果，仅保留为笔记，不会写入能力进度。"],
        }

    try:
        data = json.loads(candidate)
    except json.JSONDecodeError as exc:
        return {
            "lesson_id": "",
            "observations": [],
            "notes": text,
            "warnings": [f"课后 JSON 格式解析失败：{exc}"],
        }

    if isinstance(data, list):
        data = {"lesson_id": "", "observations": data}
    if not isinstance(data, dict) or not isinstance(data.get("observations"), list):
        return {
            "lesson_id": "",
            "observations": [],
            "notes": text,
            "warnings": ["课后结果缺少 observations 列表。"],
        }

    lesson_id = str(data.get("lesson_id") or "").strip()
    observations: list[dict] = []
    warnings: list[str] = []
    for idx, row in enumerate(data["observations"], 1):
        if not isinstance(row, dict):
            warnings.append(f"第 {idx} 条观察不是对象，已跳过。")
            continue
        sense_id = str(row.get("sense_id") or "").strip()
        raw_result = str(row.get("result") or row.get("status") or "").strip().lower()
        utterance = str(row.get("utterance") or "").strip()
        prompt_present = ("prompt_given" in row) or ("hint" in row)
        raw_prompt = row.get("prompt_given") if "prompt_given" in row else row.get("hint")
        prompt_given = str(raw_prompt or "").strip() if prompt_present else ""
        round_no = row.get("round", idx)
        observations.append(
            {
                "round": round_no,
                "sense_id": sense_id,
                "result": raw_result,
                "utterance": utterance,
                "prompt_given": prompt_given,
                "prompt_given_present": prompt_present,
                "happened_at": row.get("happened_at"),
            }
        )
    return {
        "lesson_id": lesson_id,
        "observations": observations,
        "notes": str(data.get("notes") or "").strip(),
        "warnings": warnings,
    }


def _classify_observation(obs: dict) -> tuple[str | None, str | None, str | None]:
    """将口语观察映射为 (outcome, assist_type, error_reason)。"""
    res = obs.get("result", "")
    utterance = obs.get("utterance", "").strip()
    prompt_given = obs.get("prompt_given", "").strip()
    prompt_present = bool(obs.get("prompt_given_present", False))

    if res in {"independent", "unprompted", "pass"}:
        if prompt_given:
            return OUTCOME_ASSISTED, ASSIST_PROMPTED, None
        if not prompt_present:
            return None, None, "缺少 prompt_given（提示说明）字段，无法确认无提示独立说出，已转入核对。"
        if not utterance:
            return None, None, "标记为独立说出但缺少学习者原话，已转入核对。"
        return OUTCOME_PASS, ASSIST_NONE, None
    if res in {"prompted", "assisted", "hinted"}:
        return OUTCOME_ASSISTED, ASSIST_PROMPTED, None
    if res in {"imitated", "repeated"}:
        return OUTCOME_ASSISTED, ASSIST_IMITATED, None
    if res in {"fail", "missed", "wrong"}:
        return OUTCOME_FAIL, ASSIST_NONE, None
    if res in {"unobserved", "skipped", "none"}:
        return OUTCOME_UNOBSERVED, ASSIST_NONE, None
    return None, None, f"无法识别的结果类型：{res or '（空）'}"


def preview_lesson_result(store, parsed: dict) -> dict:
    """在不写库的情况下核对课后观察，严格校对课次与开课目标清单。"""
    lesson_id = (parsed.get("lesson_id") or "").strip() or "manual"
    session_id = _session_id_from_lesson(lesson_id)
    session = None
    lesson_invalid_reason = ""
    if session_id is not None:
        session = store._one(
            "SELECT * FROM study_sessions WHERE id = ? AND kind = 'coach_lesson'",
            (session_id,),
        )
        if session is None:
            lesson_invalid_reason = f"课次 {lesson_id} 不存在或不是口语陪练课次，已转入核对。"
    snapshot_targets: set[str] = set()
    if session and session.get("lesson_payload_json"):
        try:
            snap = json.loads(session["lesson_payload_json"])
            snapshot_targets = {t["sense_id"] for t in snap.get("targets") or [] if isinstance(t, dict) and t.get("sense_id")}
        except ValueError:
            snapshot_targets = set()

    ready: list[dict] = []
    needs_review: list[dict] = []
    duplicates: list[dict] = []
    conflicts: list[dict] = []

    for idx, obs in enumerate(parsed.get("observations") or [], 1):
        sense_id = obs.get("sense_id") or ""
        sense = store.get_learning_sense(sense_id) if sense_id else None
        if lesson_invalid_reason:
            needs_review.append({**obs, "lemma": sense["lemma"] if sense else "", "reason": lesson_invalid_reason})
            continue
        if not sense:
            needs_review.append({**obs, "reason": f"词义 ID 不存在或已失效：{sense_id or '（空）'}"})
            continue
        if snapshot_targets and sense_id not in snapshot_targets:
            needs_review.append(
                {**obs, "lemma": sense["lemma"], "reason": "该词义不在本次开课目标清单中，已转入核对。"}
            )
            continue
        outcome, assist_type, err = _classify_observation(obs)
        if err:
            needs_review.append({**obs, "lemma": sense["lemma"], "reason": err})
            continue
        assert outcome is not None and assist_type is not None
        round_key = obs.get("round", idx)
        idem_key = f"lesson:{lesson_id}:round:{round_key}:sense:{sense_id}"
        evidence = {
            "lesson_id": lesson_id,
            "round": round_key,
            "utterance": obs.get("utterance") or "",
            "prompt_given": obs.get("prompt_given") or "",
            "raw_result": obs.get("result") or "",
        }
        evidence_text = json.dumps(evidence, ensure_ascii=False, sort_keys=True)
        existing = store._one(
            "SELECT * FROM ability_events WHERE idempotency_key = ? AND undone = 0",
            (idem_key,),
        )
        entry = {
            **obs,
            "lemma": sense["lemma"],
            "gloss_zh": sense["gloss_zh"],
            "outcome": outcome,
            "assist_type": assist_type,
            "idempotency_key": idem_key,
            "evidence": evidence,
            "session_id": session["id"] if session else None,
            "in_lesson_targets": (not snapshot_targets) or (sense_id in snapshot_targets),
        }
        if existing:
            same = (
                existing["sense_id"] == sense_id
                and existing["ability"] == ABILITY_SPEAK
                and existing["outcome"] == outcome
                and existing["assist_type"] == assist_type
                and existing["evidence_json"] == evidence_text
            )
            if same:
                duplicates.append(entry)
            else:
                conflicts.append({**entry, "reason": "相同课次与回合已有不同内容记录，需人工核对。"})
        else:
            ready.append(entry)

    return {
        "lesson_id": lesson_id,
        "ready": ready,
        "duplicates": duplicates,
        "conflicts": conflicts,
        "needs_review": needs_review,
        "warnings": list(parsed.get("warnings") or []),
    }


def apply_lesson_result(store, parsed: dict, *, source: str = "coach_paste") -> dict:
    """将通过校验的口语课后观察经统一 record_attempt() 幂等写入全局能力进度。"""
    preview = preview_lesson_result(store, parsed)
    applied: list[dict] = []
    duplicates: list[dict] = list(preview["duplicates"])
    conflicts: list[dict] = list(preview["conflicts"])
    needs_review: list[dict] = list(preview["needs_review"])

    with store.tx():
        for entry in preview["ready"]:
            receipt = store.record_attempt(
                sense_id=entry["sense_id"],
                ability=ABILITY_SPEAK,
                outcome=entry["outcome"],
                assist_type=entry["assist_type"],
                audio_source=AUDIO_SOURCE_NONE,
                source=source,
                idempotency_key=entry["idempotency_key"],
                session_id=entry["session_id"],
                evidence=entry["evidence"],
                happened_at=entry.get("happened_at"),
            )
            if receipt["conflict"]:
                conflicts.append({**entry, "reason": "写入时发现同键不同内容冲突。"})
            elif receipt["duplicate"]:
                duplicates.append(entry)
            else:
                applied.append({**entry, "event_id": receipt["event_id"], "verified": receipt["verified"]})
                # 对话中提示/跟读/未独立说出的词自动进入「在学本」继续巩固，不进入熟词本
                if entry["outcome"] in (OUTCOME_ASSISTED, OUTCOME_FAIL):
                    store.mark_senses_studying(
                        [entry["sense_id"]],
                        notes=(entry.get("utterance") or "")[:200],
                        increment=True,
                    )

        session_id = _session_id_from_lesson(preview["lesson_id"])
        if session_id and applied:
            now_iso = to_iso(now_local())
            store.conn.execute(
                """
                UPDATE study_sessions
                SET status = 'completed', finished_at = ?, updated_at = ?
                WHERE id = ? AND kind = 'coach_lesson'
                """,
                (now_iso, now_iso, session_id),
            )

    return {
        "lesson_id": preview["lesson_id"],
        "applied": applied,
        "duplicates": duplicates,
        "conflicts": conflicts,
        "needs_review": needs_review,
        "warnings": preview["warnings"],
    }


def _session_id_from_lesson(lesson_id: str) -> int | None:
    match = re.fullmatch(r"lesson-(\d+)", (lesson_id or "").strip())
    return int(match.group(1)) if match else None


class LessonError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def get_remote_lesson(store, lesson_id: str) -> dict:
    valid_id = isinstance(lesson_id, str) and re.fullmatch(r"lesson-[1-9][0-9]{0,18}", lesson_id)
    sid = _session_id_from_lesson(lesson_id) if valid_id else None
    if sid is not None and sid > 2**63 - 1:
        sid = None
    row = store._one(
        "SELECT status, lesson_payload_json FROM study_sessions WHERE id=? AND kind='coach_lesson'", (sid,)
    )
    if not row:
        raise LessonError("invalid_lesson", "找不到该口语陪练课次。")
    try:
        snap = json.loads(row["lesson_payload_json"])
        if not isinstance(snap, dict) or snap.get("lesson_id") != lesson_id or snap.get("session_id") != sid:
            raise ValueError
        if not isinstance(snap.get("plan_title"), str) or "plan_id" not in snap:
            raise ValueError
        if not all(isinstance(snap.get(k), list) for k in ("known_listen_pool", "known_speak_pool", "targets")):
            raise ValueError
        if not all(
            isinstance(t, dict) and isinstance(t.get("sense_id"), str) and t["sense_id"] for t in snap["targets"]
        ):
            raise ValueError
    except (TypeError, ValueError):
        raise LessonError("invalid_snapshot", "课次快照无效，请在桌面端核对。") from None
    return {**snap, "status": row["status"], "commit_receipt": snap.get("commit_receipt")}


def needs_material_preparation(store, plan_id: int) -> bool:
    return bool(store._one(
        """SELECT 1 FROM documents d WHERE id=? AND trim(coalesce(content,'')) <> ''
           AND NOT EXISTS (SELECT 1 FROM material_segments s WHERE s.document_id=d.id)""", (plan_id,)
    ))


def remote_examples(store, sense_id, plan_id, limit):
    """只取当前材料版本的原句，并保留同句同形词的具体位置。"""
    return store._all(
        """SELECT o.id occurrence_id,o.document_id,o.char_start,o.char_end,s.text sentence,s.translation,
                  s.audio_source
           FROM usage_occurrences o JOIN material_segments s ON s.id=o.segment_id
           WHERE o.sense_id=? AND (? IS NULL OR o.document_id=?)
             AND (s.segment_kind!='group' OR s.clip_id IS NOT NULL)
             AND s.content_version=(SELECT max(content_version) FROM material_segments WHERE document_id=o.document_id)
           ORDER BY CASE s.audio_source WHEN 'original' THEN 0 WHEN 'tts' THEN 1 ELSE 2 END,
                    o.document_id,s.seq,o.char_start LIMIT ?""", (sense_id, plan_id, plan_id, limit))


def _target_sentence(text, offset):
    # 相邻句组中，同一个拼写可出现多次；按本义项的位置取句。
    start = 0
    for boundary in re.finditer(r"(?<=[.!?])\s+|\n+", text):
        if offset < boundary.start():
            return text[start:boundary.start()].strip()
        start = boundary.end()
    return text[start:].strip()


def start_remote_lesson(store, plan_id=None, *, request_id="", scene="", target_limit=2,
                        listen_limit=60, speak_limit=40, target_sense_ids=None):
    if not (1 <= target_limit <= 4 and 0 <= listen_limit <= 200 and 0 <= speak_limit <= 200):
        raise LessonError("invalid_limits", "每课取 1–4 个目标，每个熟词池最多 200 项。")
    if len(scene) > 240 or len(request_id) > 128 or (target_sense_ids and len(target_sense_ids) > 100):
        raise LessonError("invalid_request", "场景、请求标识或指定目标过长。")
    request_id = request_id.strip() or uuid4().hex
    params = dict(plan_id=plan_id, scene=scene.strip(), target_limit=target_limit, listen_limit=listen_limit,
                  speak_limit=speak_limit, target_sense_ids=sorted(set(target_sense_ids or [])))
    with store.tx():
        existing = store._one(
            """SELECT id FROM study_sessions WHERE kind='coach_lesson' AND
               CASE WHEN json_valid(lesson_payload_json) THEN json_extract(lesson_payload_json,'$.request_id') END=?""",
            (request_id,),
        )
        if existing:
            snap = get_remote_lesson(store, f"lesson-{existing['id']}")
            if snap.get("start_parameters") != params:
                raise LessonError("request_conflict", "该 request_id 已用于不同开课参数。")
            return {**snap, "replayed": True}
        if plan_id is not None and not store.is_study_plan(plan_id):
            raise LessonError("plan_not_found", "学习计划不存在。")
        snap = build_lesson(store, plan_id, target_limit=target_limit, listen_limit=listen_limit,
                            speak_limit=speak_limit, target_sense_ids=params["target_sense_ids"],
                            prefer_known_targets=True)
        del snap["prompt_text"]
        for target in snap["targets"]:
            examples = remote_examples(store, target["sense_id"], plan_id, 1)
            if examples:
                sample = examples[0]
                sentence = _target_sentence(sample["sentence"], sample["char_start"])
                target.update(example_en=sentence,
                              translation_zh=sample["translation"] if sentence == sample["sentence"].strip() else "",
                              audio_available_locally=sample["audio_source"] in {"original", "tts"})
            else:
                sense = store.get_learning_sense(target["sense_id"])
                target.update(example_en=_target_sentence(sense["representative_example"] or "", 0), translation_zh="",
                              audio_available_locally=False)
        snap.update(request_id=request_id, start_parameters=params, scene=params["scene"],
                    needs_material_preparation=plan_id is not None and needs_material_preparation(store, plan_id))
        snap["pool_counts"] = {row["ability"]: row["n"] for row in store._all(
            """SELECT a.ability, count(*) n FROM ability_states a JOIN learning_senses s ON s.id=a.sense_id
               WHERE s.archived=0 AND a.verified=1 AND a.needs_review=0 AND a.ability IN ('listen','speak')
               GROUP BY a.ability"""
        )}
        known_rows, known_count = store.list_verified_senses(include_manual=True, include_headwords=True, limit=20)
        snap["known_book_sample"] = [
            {"lemma": row["lemma"], "pos": row["pos"], "gloss_zh": row["gloss_zh"],
             "record_type": "sense" if row["sense_id"] else "headword"}
            for row in known_rows
        ]
        snap["pool_counts"]["known_book"] = known_count
        store.conn.execute("UPDATE study_sessions SET lesson_payload_json=? WHERE id=?",
                           (json.dumps(snap, ensure_ascii=False), snap["session_id"]))
        return {**snap, "status": "active", "replayed": False}


def _remote_observations(snap, observations):
    if not isinstance(observations, list) or len(observations) > 24:
        raise LessonError("invalid_observations", "每次提交最多 24 条观察。")
    targets = {t["sense_id"] for t in snap["targets"]}
    normalized, errors, seen = [], [], set()
    for index, raw in enumerate(observations, 1):
        row = raw if isinstance(raw, dict) else {}
        turn, sense = row.get("round"), row.get("sense_id")
        result = row.get("result")
        speech, hint = row.get("utterance", ""), row.get("prompt_given", "")
        reason = ""
        if type(turn) is not int or not 1 <= turn <= 10000:
            reason = "round 必须是 1–10000 的整数。"
        elif not isinstance(sense, str) or sense not in targets:
            reason = "词义不在本课目标中。"
        elif (turn, sense) in seen:
            reason = "回合与目标重复。"
        elif result not in ("independent", "prompted", "imitated", "fail", "unobserved"):
            reason = "未知观察类型。"
        elif not isinstance(speech, str) or not isinstance(hint, str) or max(len(speech), len(hint)) > 1200:
            reason = "原话和提示须为不超过 1200 字的字符串。"
        elif result == "independent" and (
            "prompt_given" not in row or (hint and not hint.strip()) or not re.search("[A-Za-z]", speech)
        ):
            reason = "独立说出须有学习者英文原话及明确的提示字段，无提示请传空字符串。"
        if reason:
            errors.append({"index": index, "reason": reason})
            continue
        seen.add((turn, sense))
        normalized.append(dict(round=turn, sense_id=sense, result=result, utterance=speech.strip(),
                               prompt_given=hint.strip(), prompt_given_present="prompt_given" in row))
    normalized.sort(key=lambda row: (row["round"], row["sense_id"]))
    return normalized, errors


def _remote_result(store, lesson_id, observations, *, commit, notes, source):
    snap = get_remote_lesson(store, lesson_id)
    rows, errors = _remote_observations(snap, observations)
    reply = dict(lesson_id=lesson_id, ready=[], applied=[], duplicates=[], conflicts=[], needs_review=errors)
    if errors:
        if snap["status"] == "completed":
            reply["conflicts"].append({"reason": "课次已经结课。"})
        return reply
    notes = notes.strip() if notes is not None else snap.get("notes", "")
    if len(notes) > 2000:
        raise LessonError("invalid_notes", "课后笔记最多 2000 字。")
    digest = hashlib.sha256(json.dumps([rows, notes], ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    if snap["status"] != "active":
        if snap["status"] == "completed" and snap.get("commit_hash") == digest and snap["commit_receipt"]:
            return {**snap["commit_receipt"], "idempotent_replay": True}
        reply["conflicts"].append({"reason": "课次已关闭，不能更改已提交的观察或笔记。"})
        return reply

    parsed = {"lesson_id": lesson_id, "observations": rows}
    preview = preview_lesson_result(store, parsed)
    for key in ("ready", "duplicates", "conflicts", "needs_review"):
        for row in preview[key]:
            entry = {k: row[k] for k in ("round", "sense_id", "outcome", "assist_type", "reason") if k in row}
            if key == "ready" and store.get_learning_sense(row["sense_id"])["archived"]:
                reply["needs_review"].append({**entry, "reason": "词义已归档。"})
            else:
                reply[key].append(entry)
    if not commit or reply["conflicts"] or reply["needs_review"]:
        return reply

    # 外层 BEGIN IMMEDIATE 已锁定本批预检看到的状态；复用桌面端唯一入账路径。
    applied = apply_lesson_result(store, parsed, source=source)
    if applied["conflicts"] or applied["needs_review"]:
        raise LessonError("commit_conflict", "提交时状态已改变，本批已回滚。")
    reply["ready"] = []
    reply["applied"] = [{k: row[k] for k in ("round", "sense_id", "event_id", "outcome", "assist_type")}
                        for row in applied["applied"]]
    reply.update(status="completed", idempotent_replay=False)
    snap.pop("status")
    snap.update(commit_hash=digest, commit_receipt=reply, notes=notes)
    now = to_iso(now_local())
    store.conn.execute(
        """UPDATE study_sessions SET lesson_payload_json=?, status='completed', finished_at=?, updated_at=?
           WHERE id=?""", (json.dumps(snap, ensure_ascii=False), now, now, snap["session_id"])
    )
    return reply


def preview_remote_lesson_result(store, lesson_id, observations):
    return _remote_result(store, lesson_id, observations, commit=False, notes=None, source="")


def commit_remote_lesson_result(store, lesson_id, observations, *, notes="", source="coach_mcp"):
    with store.tx():
        return _remote_result(store, lesson_id, observations, commit=True, notes=notes, source=source)

