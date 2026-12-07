"""只读手机学习视图及增量作答；桌面学习库始终负责证据与 FSRS 调度。"""

from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime
from hashlib import sha256
from uuid import uuid4

from wordflow.constants import ABILITIES
from wordflow.sync import MAX_SNAPSHOT, Snapshot, SyncChanged, SyncError, capture_snapshot

ANDROID_MEDIA_TYPE = "application/vnd.wordflow.android-progress+json"


def android_library_id(store) -> str:
    """此 ID 留在服务器本机，不随桌面快照替换，避免同一地址换库后误投作答。"""
    with store.tx():
        value = store.get_setting("android_sync_library_id")
        if not value:
            value = uuid4().hex
            store.set_setting("android_sync_library_id", value)
    return value


def _json_object(value: str) -> dict:
    try:
        parsed = json.loads(value)
    except (ValueError, TypeError):
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _plans(tables: dict, words: dict) -> tuple[list, list, dict]:
    materials = {row["document_id"]: row for row in tables["study_materials"]}
    plans = {}
    for doc in tables["documents"]:
        if not doc["study_plan"]:
            continue
        material = materials.get(doc["id"], {})
        kind = material.get("entry_kind")
        granularity = _json_object(material.get("segmentation_json", "{}")).get("granularity")
        plans[doc["id"]] = {
            "id": str(doc["id"]), "title": doc["title"], "created_at": doc["imported_at"],
            "entry_kind": kind if kind in ("video_talk", "audio_dialogue", "screenshot_vocab") else "text_plan",
            "description": doc["tags"], "active_clip_version": material.get("active_clip_version", ""),
            "mp3_granularity": {"short": "short", "group": "pair"}.get(granularity, "sentence"),
            "has_original_audio": False, "audio_synced": False, "segments": [],
        }
    versions = defaultdict(int)
    for seg in tables["material_segments"]:
        doc_id = seg["document_id"]
        versions[doc_id] = max(versions[doc_id], seg["content_version"])
    segments = {}
    for seg in sorted(tables["material_segments"], key=lambda row: row["seq"]):
        doc_id = seg["document_id"]
        if doc_id not in plans or seg["content_version"] != versions[doc_id]:
            continue
        segments[seg["id"]] = seg
        plan = plans[doc_id]
        if seg["audio_source"] == "original" and seg["clip_id"]:
            plan["has_original_audio"] = True
        plan["segments"].append({
            "id": str(seg["id"]), "index": len(plan["segments"]), "text_en": seg["text"],
            "text_zh": seg["translation"], "has_clip": False,
            "duration_sec": max(0, (seg["end_sec"] or 0) - (seg["start_sec"] or 0)),
        })
    for doc in tables["documents"]:
        plan = plans.get(doc["id"])
        if plan and not plan["segments"] and doc["content"]:
            plan["segments"].append({"id": f"document-{doc['id']}", "index": 0, "text_en": doc["content"],
                                     "text_zh": "", "duration_sec": 0, "has_clip": False})
    occurrences = []
    by_sense = defaultdict(list)
    for row in tables["usage_occurrences"]:
        seg = segments.get(row["segment_id"])
        if not seg:
            continue
        # SQLite/Python 按 Unicode 码点，WebView 的 String.slice 按 UTF-16 码元。
        text = seg["text"]
        start, end = row["char_start"], row["char_end"]
        if not text.isascii():
            start = len(text[:start].encode("utf-16-le")) // 2
            end = len(text[:end].encode("utf-16-le")) // 2
        occurrence = {
            "id": str(row["id"]), "plan_id": str(row["document_id"]), "segment_id": str(row["segment_id"]),
            "lemma": words[row["word_id"]]["lemma"], "surface": row["surface"], "sense_id": row["sense_id"],
            "char_start": start, "char_end": end, "status": "confirmed" if row["sense_id"] and
            row["match_status"] != "needs_confirmation" else "needs_confirmation",
        }
        occurrences.append(occurrence)
        if occurrence["status"] == "confirmed":
            by_sense[row["sense_id"]].append((occurrence["plan_id"], seg))
    return list(plans.values()), occurrences, by_sense


def _event(row: dict) -> dict:
    evidence = _json_object(row["evidence_json"])
    android = row["source"] == "android-sync"
    speak = None
    if row["ability"] == "speak":
        if row["assist_type"] in ("prompted", "imitated"):
            speak = row["assist_type"]
        elif row["outcome"] == "pass":
            speak = "independent"
    event = {
        "id": evidence["android_id"] if android else row["id"],
        "idempotency_key": evidence["android_key"] if android else row["idempotency_key"],
        "created_at": evidence["android_created_at"] if android else row["happened_at"],
        "sense_id": row["sense_id"], "occurrence_id": str(row["occurrence_id"]) if row["occurrence_id"] else None,
        "ability": row["ability"], "outcome": row["outcome"], "undone": bool(row["undone"]),
        "audio_source": row["audio_source"] if row["audio_source"] in ("original", "tts") else None,
        "speak_evidence": speak, "learner_utterance": evidence.get("utterance"),
        "prompt_given": evidence.get("prompt_given"), "lesson_id": evidence.get("lesson_id"),
    }
    if row["ability"] == "listen":
        event["revealed_text"] = row["assist_type"] == "revealed_text"
    return event


def android_progress(snapshot: Snapshot, library_id: str) -> bytes:
    tables = json.loads(snapshot.data)["tables"]
    words = {row["id"]: row for row in tables["words"]}
    plans, occurrences, by_sense = _plans(tables, words)
    manual = {row["sense_id"] for row in tables["manual_known_senses"]}
    studying = {row["sense_id"] for row in tables["studying_senses"]}
    states = {(row["sense_id"], row["ability"]): row for row in tables["ability_states"]}
    # 手机数据模型没有作废或未观察到的结果；不可将其计为失败或有效证据。
    events = [_event(row) for row in tables["ability_events"]
              if not row["invalidated"] and row["outcome"] != "unobserved"]
    events.sort(key=lambda row: datetime.fromisoformat(row["created_at"]).timestamp())
    by_speak = defaultdict(int)
    for event in events:
        if event["speak_evidence"] and not event["undone"]:
            by_speak[(event["sense_id"], event["speak_evidence"])] += 1
    senses = []
    for row in tables["learning_senses"]:
        sense_id = row["id"]
        abilities = {}
        study_count = wrong_count = 0
        for ability in ABILITIES:
            state = states.get((sense_id, ability), {})
            last = state.get("last_outcome")
            audio = state.get("last_audio_source")
            abilities[ability] = {
                "verified": bool(state.get("verified")), "needs_review": bool(state.get("needs_review")),
                "due_at": state.get("next_review_at"), "stability": state.get("stability", 0),
                "difficulty": state.get("difficulty", 0), "reps": state.get("repetitions", 0),
                "last_outcome": last if last in ("pass", "assisted", "fail") else None,
                "last_audio_source": audio if audio in ("original", "tts") else None,
                **{f"{kind}_count": by_speak[(sense_id, kind)] if ability == "speak" else 0
                   for kind in ("independent", "prompted", "imitated")},
            }
            study_count += state.get("repetitions", 0)
            wrong_count += state.get("wrong_count", 0)
        known = sense_id in manual or any(state["verified"] for state in abilities.values())
        usages = by_sense[sense_id]
        example = row["representative_example"] or (usages[0][1]["text"] if usages else "")
        senses.append({
            "id": sense_id, "lemma": words[row["word_id"]]["lemma"], "phonetic": words[row["word_id"]]["phonetic"] or "",
            "pos": row["pos"], "usage_en": row["usage_en"], "gloss_zh": row["gloss_zh"],
            "example_en": example, "example_zh": next((seg["translation"] for _, seg in usages if seg["text"] == example), ""),
            "book": "mastered" if known else ("studying" if sense_id in studying else "learning"),
            "manual_known": sense_id in manual, "archived": bool(row["archived"]), "freq": len(usages),
            "wrong_count": wrong_count, "study_count": study_count, "abilities": abilities,
            "plan_ids": sorted({plan_id for plan_id, _ in usages}),
        })
    daily = [{"day": row["day"], "attempts": row["studied"], "correct": row["correct"]} for row in tables["daily_stats"]]
    data = json.dumps({"format": "wordflow-android-progress-1", "library_id": library_id, "plans": plans, "senses": senses,
                       "occurrences": occurrences, "events": events, "daily_stats": daily},
                      ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if len(data) > MAX_SNAPSHOT:
        raise SyncError("手机学习视图超过 64 MB。")
    return data


def _apply_event(store, event: dict, event_ids: dict) -> None:
    if not isinstance(event, dict):
        raise ValueError
    client_id, key, sense_id, created_at = (event[name] for name in ("id", "idempotency_key", "sense_id", "created_at"))
    if any(not isinstance(v, str) or not v.strip() or len(v) > 256 for v in (client_id, key, sense_id, created_at)):
        raise ValueError
    ability, outcome, audio, undone = (event[name] for name in ("ability", "outcome", "audio_source", "undone"))
    if (type(undone) is not bool or ability not in ("read", "listen") or outcome not in ("pass", "assisted", "fail")
            or (audio not in ("original", "tts") if ability == "listen" else audio is not None)):
        raise ValueError
    if any(event.get(name) is not None for name in ("speak_evidence", "learner_utterance", "prompt_given", "lesson_id")):
        raise ValueError
    revealed = event.get("revealed_text", ability == "listen" and outcome == "assisted")
    if type(revealed) is not bool or (revealed and (ability != "listen" or outcome == "pass")):
        raise ValueError
    if ability == "listen" and outcome == "assisted" and not revealed:
        raise ValueError
    timestamp = datetime.fromisoformat(created_at)
    if timestamp.tzinfo is None:
        raise ValueError
    occ = event.get("occurrence_id")
    if occ is not None and (not isinstance(occ, str) or not occ.isascii() or not occ.isdecimal() or str(int(occ)) != occ):
        raise ValueError
    internal_key = "android-sync:" + sha256(key.encode("utf-8")).hexdigest()
    if client_id in event_ids:
        row = store.conn.execute("SELECT * FROM ability_events WHERE id=?", (event_ids[client_id],)).fetchone()
        if row["source"] != "android-sync" or row["invalidated"]:
            raise ValueError
        old = _event(row)
        if (any(old[field] != event.get(field) for field in old if field not in ("undone", "revealed_text"))
                or old.get("revealed_text", False) != revealed):
            raise ValueError
        if old["undone"] == undone:
            return
        if not undone or not store.undo_ability_event(row["id"]):
            raise ValueError
        return
    if undone or not store.conn.execute("SELECT 1 FROM learning_senses WHERE id=? AND archived=0", (sense_id,)).fetchone():
        raise ValueError
    result = store.record_attempt(
        sense_id=sense_id, ability=ability, outcome=outcome, source="android-sync",
        audio_source=audio or "none", assist_type="revealed_text" if revealed else "none",
        occurrence_id=int(occ) if occ is not None else None, idempotency_key=internal_key, happened_at=timestamp,
        evidence={"android_id": client_id, "android_key": key, "android_created_at": created_at},
    )
    if result.get("duplicate"):
        raise ValueError
    event_ids[client_id] = result["event_id"]


def apply_android_attempts(store, data: bytes, expected: str) -> str:
    try:
        batch = json.loads(data)
        if (not isinstance(batch, dict) or set(batch) != {"format", "library_id", "events"}
                or batch["format"] != "wordflow-android-attempts-1" or not isinstance(batch["library_id"], str)
                or not isinstance(batch["events"], list)):
            raise ValueError
        with store.tx():
            if android_library_id(store) != batch["library_id"] or capture_snapshot(store).revision != expected:
                raise SyncChanged("学习数据已变更，请重新同步。")
            event_ids = {}
            undo_order = {}
            for row in store.conn.execute("SELECT id, source, evidence_json FROM ability_events ORDER BY created_at DESC, rowid DESC"):
                public_id = _json_object(row["evidence_json"])["android_id"] if row["source"] == "android-sync" else row["id"]
                event_ids[public_id] = row["id"]
                undo_order[public_id] = len(undo_order)
            if any(not isinstance(event, dict) or not isinstance(event.get("id"), str) for event in batch["events"]):
                raise ValueError
            # 手机传的是各事件最终状态；连续离线撤销必须先回滚最新的已入账事件，再登记新作答。
            last = len(undo_order)
            events = sorted(batch["events"], key=lambda e: undo_order.get(e["id"], last) if e.get("undone") else last)
            for event in events:
                _apply_event(store, event, event_ids)
            return capture_snapshot(store).revision
    except (ValueError, KeyError, TypeError, OverflowError, RecursionError) as exc:
        raise SyncError("手机作答无效、发生冲突或无法撤销。") from exc
