"""v7 词义级全局进度、三能力验证、幂等写入、定点撤销与两种词本视图。"""

from __future__ import annotations

import json
from datetime import datetime
from uuid import uuid4

from wordflow.constants import (
    ABILITIES,
    ABILITY_LISTEN,
    ABILITY_READ,
    ABILITY_SPEAK,
    ASSIST_IMITATED,
    ASSIST_NONE,
    ASSIST_PROMPTED,
    ASSIST_REVEALED_TEXT,
    AUDIO_SOURCE_NONE,
    AUDIO_SOURCE_ORIGINAL,
    AUDIO_SOURCE_TTS,
    MATCH_AUTO,
    MATCH_CONFIRMED,
    MATCH_NEEDS_CONFIRMATION,
    MATCH_NEW_SENSE,
    OUTCOME_ASSISTED,
    OUTCOME_FAIL,
    OUTCOME_PASS,
    OUTCOME_UNOBSERVED,
    RATING_AGAIN,
    RATING_EASY,
    RATING_GOOD,
    RATING_HARD,
)
from wordflow.srs import MemoryState, apply_rating, state_from_dict, state_to_dict
from wordflow.timeutil import from_iso, now_local, today_str, to_iso

_VALID_OUTCOMES = {OUTCOME_PASS, OUTCOME_FAIL, OUTCOME_ASSISTED, OUTCOME_UNOBSERVED}
_VALID_ASSISTS = {ASSIST_NONE, ASSIST_REVEALED_TEXT, ASSIST_PROMPTED, ASSIST_IMITATED}
_VALID_AUDIO = {AUDIO_SOURCE_NONE, AUDIO_SOURCE_ORIGINAL, AUDIO_SOURCE_TTS}


def _row_to_ability_memory(row: dict | None) -> MemoryState:
    if not row:
        return MemoryState()
    return MemoryState(
        status="reviewing" if row["verified"] else ("learning" if row["last_review_at"] else "untested"),
        mastery=int(row["mastery"] or 0),
        ease=float(row["ease"] or 2.5),
        interval_days=float(row["interval_days"] or 0.0),
        repetitions=int(row["repetitions"] or 0),
        lapses=int(row["lapses"] or 0),
        correct_count=int(row["correct_count"] or 0),
        wrong_count=int(row["wrong_count"] or 0),
        streak=int(row["streak"] or 0),
        next_review_at=from_iso(row["next_review_at"]),
        last_review_at=from_iso(row["last_review_at"]),
        stability=float(row["stability"] or 0.0),
        difficulty=float(row["difficulty"] or 0.0),
        fsrs_state=row["fsrs_state"] or "new",
        fsrs_step=int(row["fsrs_step"] or 0),
        leech=int(row["leech"] or 0),
    )


def _ability_snapshot(row: dict | None) -> dict:
    if not row:
        return {"exists": False}
    return {
        "exists": True,
        "verified": int(row["verified"] or 0),
        "last_outcome": row["last_outcome"] or "",
        "last_audio_source": row["last_audio_source"] or AUDIO_SOURCE_NONE,
        "last_event_id": row["last_event_id"],
        "last_verified_at": row["last_verified_at"],
        "needs_review": int(row["needs_review"] or 0),
        "memory": state_to_dict(_row_to_ability_memory(row)),
    }


def _norm_key(text: str) -> str:
    return " ".join((text or "").strip().lower().split())


class SenseStoreMixin:
    """挂入 Store 的 v7 词义级数据操作。"""

    # ------------------------------------------------------------------
    # 稳定学习义项（编辑中文释义 / 用法说明不删不换 ID）
    # ------------------------------------------------------------------

    def create_learning_sense(
        self,
        word_id: int,
        *,
        pos: str = "",
        usage_en: str = "",
        gloss_zh: str = "",
        representative_example: str = "",
        source: str = "manual",
        sense_id: str | None = None,
    ) -> dict:
        sid = (sense_id or "").strip() or uuid4().hex
        now = to_iso(now_local())
        with self._guard():
            self.conn.execute(
                """
                INSERT INTO learning_senses(
                    id, word_id, pos, usage_en, gloss_zh, representative_example,
                    source, archived, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (
                    sid,
                    int(word_id),
                    (pos or "").strip(),
                    (usage_en or "").strip(),
                    (gloss_zh or "").strip(),
                    (representative_example or "").strip(),
                    (source or "manual").strip(),
                    now,
                    now,
                ),
            )
        row = self.get_learning_sense(sid)
        assert row is not None
        return row

    def get_learning_sense(self, sense_id: str) -> dict | None:
        return self._one(
            """
            SELECT ls.*, w.lemma, w.display, w.phonetic
            FROM learning_senses ls
            JOIN words w ON w.id = ls.word_id
            WHERE ls.id = ?
            """,
            (sense_id,),
        )

    def learning_senses_of(self, word_id: int, *, include_archived: bool = False) -> list[dict]:
        clause = "" if include_archived else "AND archived = 0"
        return self._all(
            f"""
            SELECT * FROM learning_senses
            WHERE word_id = ? {clause}
            ORDER BY created_at ASC, id ASC
            """,
            (int(word_id),),
        )

    def find_learning_sense(
        self,
        word_id: int,
        *,
        pos: str = "",
        usage_en: str = "",
        gloss_zh: str = "",
    ) -> dict | None:
        pos_k = _norm_key(pos)
        usage_k = _norm_key(usage_en)
        gloss_k = _norm_key(gloss_zh)
        for row in self.learning_senses_of(word_id):
            if pos_k and _norm_key(row["pos"]) and _norm_key(row["pos"]) != pos_k:
                continue
            if usage_k and _norm_key(row["usage_en"]) == usage_k:
                return row
            if not usage_k and gloss_k and _norm_key(row["gloss_zh"]) == gloss_k:
                return row
        return None

    def ensure_learning_sense(
        self,
        word_id: int,
        *,
        pos: str = "",
        usage_en: str = "",
        gloss_zh: str = "",
        representative_example: str = "",
        source: str = "dictionary",
    ) -> dict:
        with self._guard():
            existing = self.find_learning_sense(word_id, pos=pos, usage_en=usage_en, gloss_zh=gloss_zh)
            if existing:
                if representative_example and not existing["representative_example"]:
                    self.update_learning_sense(existing["id"], representative_example=representative_example)
                    existing = self.get_learning_sense(existing["id"]) or existing
                return existing
            return self.create_learning_sense(
                word_id,
                pos=pos,
                usage_en=usage_en,
                gloss_zh=gloss_zh,
                representative_example=representative_example,
                source=source,
            )

    def update_learning_sense(
        self,
        sense_id: str,
        *,
        pos: str | None = None,
        usage_en: str | None = None,
        gloss_zh: str | None = None,
        representative_example: str | None = None,
        archived: bool | None = None,
    ) -> dict:
        current = self._one("SELECT * FROM learning_senses WHERE id = ?", (sense_id,))
        if not current:
            raise ValueError(f"学习词义不存在：{sense_id}")
        with self._guard():
            self.conn.execute(
                """
                UPDATE learning_senses
                SET pos = ?, usage_en = ?, gloss_zh = ?, representative_example = ?,
                    archived = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    current["pos"] if pos is None else pos.strip(),
                    current["usage_en"] if usage_en is None else usage_en.strip(),
                    current["gloss_zh"] if gloss_zh is None else gloss_zh.strip(),
                    current["representative_example"]
                    if representative_example is None
                    else representative_example.strip(),
                    current["archived"] if archived is None else (1 if archived else 0),
                    to_iso(now_local()),
                    sense_id,
                ),
            )
        updated = self.get_learning_sense(sense_id)
        assert updated is not None
        return updated

    # ------------------------------------------------------------------
    # 材料原句与逐次出现位置
    # ------------------------------------------------------------------

    def update_material_config(
        self,
        document_id: int,
        *,
        entry_kind: str | None = None,
        segmentation: dict | None = None,
        active_clip_version: str | None = None,
        content_version: int | None = None,
    ) -> None:
        row = self.get_material(document_id)
        if not row:
            return
        with self._guard():
            self.conn.execute(
                """
                UPDATE study_materials
                SET entry_kind = ?, segmentation_json = ?, active_clip_version = ?, content_version = ?
                WHERE document_id = ?
                """,
                (
                    row["entry_kind"] if entry_kind is None else entry_kind,
                    row["segmentation_json"]
                    if segmentation is None
                    else json.dumps(segmentation, ensure_ascii=False),
                    row["active_clip_version"] if active_clip_version is None else active_clip_version,
                    int(row["content_version"] or 1) if content_version is None else int(content_version),
                    int(document_id),
                ),
            )

    def latest_content_version(self, document_id: int) -> int:
        row = self._one(
            "SELECT MAX(content_version) AS v FROM material_segments WHERE document_id = ?",
            (int(document_id),),
        )
        return int(row["v"] or 0) if row else 0

    def replace_document_segments(
        self,
        document_id: int,
        segments: list[dict],
        occurrences: list[dict],
        *,
        content_version: int | None = None,
    ) -> int:
        """写入文档某版本的原句段和逐次出现位置（不影响全局学习证据）。"""
        now = to_iso(now_local())
        with self._guard():
            version = int(content_version) if content_version is not None else max(1, self.latest_content_version(document_id))
            self.conn.execute(
                "DELETE FROM material_segments WHERE document_id = ? AND content_version = ?",
                (int(document_id), version),
            )
            seq_to_id: dict[int, int] = {}
            for index, seg in enumerate(segments):
                seq = int(seg.get("seq", index))
                cursor = self.conn.execute(
                    """
                    INSERT INTO material_segments(
                        document_id, content_version, seq, text, translation,
                        segment_kind, start_sec, end_sec, audio_source, clip_id
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        int(document_id),
                        version,
                        seq,
                        seg["text"],
                        seg.get("translation") or "",
                        seg.get("segment_kind") or "sentence",
                        seg.get("start_sec"),
                        seg.get("end_sec"),
                        seg.get("audio_source") or AUDIO_SOURCE_NONE,
                        seg.get("clip_id"),
                    ),
                )
                seq_to_id[seq] = int(cursor.lastrowid)

            for occ in occurrences:
                seq = int(occ["segment_seq"])
                segment_id = seq_to_id.get(seq)
                if segment_id is None:
                    continue
                sense_id = occ.get("sense_id")
                word_id = int(occ["word_id"])
                if sense_id is not None:
                    self._assert_sense_belongs_to_word(sense_id, word_id)
                self.conn.execute(
                    """
                    INSERT OR REPLACE INTO usage_occurrences(
                        document_id, segment_id, word_id, sense_id, surface,
                        char_start, char_end, match_status, match_source, match_evidence,
                        created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        int(document_id),
                        segment_id,
                        word_id,
                        sense_id,
                        occ["surface"],
                        int(occ["char_start"]),
                        int(occ["char_end"]),
                        occ.get("match_status") or MATCH_NEEDS_CONFIRMATION,
                        occ.get("match_source") or "offline",
                        occ.get("match_evidence") or "",
                        now,
                        now,
                    ),
                )
            material = self.get_material(document_id)
            if material:
                self.conn.execute(
                    "UPDATE study_materials SET content_version = ? WHERE document_id = ?",
                    (version, int(document_id)),
                )
            return version

    def _assert_sense_belongs_to_word(self, sense_id: str, word_id: int) -> None:
        row = self._one("SELECT word_id FROM learning_senses WHERE id = ?", (sense_id,))
        if not row:
            raise ValueError(f"学习词义不存在：{sense_id}")
        if int(row["word_id"]) != int(word_id):
            raise ValueError("所选学习词义与该出现位置的词头不匹配。")

    def document_segments(self, document_id: int, *, content_version: int | None = None) -> list[dict]:
        version = content_version if content_version is not None else self.latest_content_version(document_id)
        if version <= 0:
            return []
        return self._all(
            """
            SELECT * FROM material_segments
            WHERE document_id = ? AND content_version = ?
            ORDER BY seq ASC
            """,
            (int(document_id), int(version)),
        )

    def document_occurrences(
        self,
        document_id: int,
        *,
        content_version: int | None = None,
        match_status: str | None = None,
    ) -> list[dict]:
        version = content_version if content_version is not None else self.latest_content_version(document_id)
        if version <= 0:
            return []
        where = ["o.document_id = ?", "seg.content_version = ?"]
        params: list = [int(document_id), int(version)]
        if match_status:
            where.append("o.match_status = ?")
            params.append(match_status)
        return self._all(
            f"""
            SELECT o.*, w.lemma, w.display, w.phonetic,
                   seg.seq AS segment_seq, seg.text AS sentence, seg.translation,
                   seg.segment_kind, seg.start_sec, seg.end_sec, seg.audio_source, seg.clip_id,
                   ls.pos AS sense_pos, ls.usage_en AS sense_usage_en, ls.gloss_zh AS sense_gloss_zh
            FROM usage_occurrences o
            JOIN material_segments seg ON seg.id = o.segment_id
            JOIN words w ON w.id = o.word_id
            LEFT JOIN learning_senses ls ON ls.id = o.sense_id
            WHERE {' AND '.join(where)}
            ORDER BY seg.seq ASC, o.char_start ASC
            """,
            tuple(params),
        )

    def get_occurrence(self, occurrence_id: int) -> dict | None:
        return self._one(
            """
            SELECT o.*, w.lemma, w.display, w.phonetic,
                   seg.seq AS segment_seq, seg.text AS sentence, seg.translation,
                   seg.segment_kind, seg.start_sec, seg.end_sec, seg.audio_source, seg.clip_id,
                   d.title AS document_title,
                   ls.pos AS sense_pos, ls.usage_en AS sense_usage_en, ls.gloss_zh AS sense_gloss_zh
            FROM usage_occurrences o
            JOIN material_segments seg ON seg.id = o.segment_id
            JOIN words w ON w.id = o.word_id
            JOIN documents d ON d.id = o.document_id
            LEFT JOIN learning_senses ls ON ls.id = o.sense_id
            WHERE o.id = ?
            """,
            (int(occurrence_id),),
        )

    def find_confirmed_sense_for_context(
        self,
        word_id: int,
        sentence: str,
        char_start: int | None = None,
        char_end: int | None = None,
    ) -> str | None:
        norm = _norm_key(sentence)
        if not norm:
            return None
        rows = self._all(
            """
            SELECT o.sense_id, o.char_start, o.char_end, seg.text
            FROM usage_occurrences o
            JOIN material_segments seg ON seg.id = o.segment_id
            WHERE o.word_id = ? AND o.sense_id IS NOT NULL
              AND o.match_status IN (?, ?)
            ORDER BY o.updated_at DESC
            LIMIT 80
            """,
            (int(word_id), MATCH_CONFIRMED, MATCH_AUTO),
        )
        same_sentence = [row for row in rows if _norm_key(row["text"]) == norm]
        if not same_sentence:
            return None
        if char_start is not None and char_end is not None:
            for row in same_sentence:
                if int(row["char_start"]) == int(char_start) and int(row["char_end"]) == int(char_end):
                    return row["sense_id"]
            # 同句中有多处不同位置且无精确位置命中时，绝不跨位置误并
            distinct_spans = {(int(r["char_start"]), int(r["char_end"])) for r in same_sentence}
            distinct_senses = {r["sense_id"] for r in same_sentence}
            if len(distinct_spans) > 1 or len(distinct_senses) > 1:
                return None
        return same_sentence[0]["sense_id"]

    def confirm_occurrence_sense(
        self,
        occurrence_id: int,
        sense_id: str,
        *,
        match_status: str = MATCH_CONFIRMED,
        match_source: str = "manual",
        match_evidence: str = "",
    ) -> dict:
        occ = self.get_occurrence(occurrence_id)
        if not occ:
            raise ValueError(f"用法位置不存在：{occurrence_id}")
        self._assert_sense_belongs_to_word(sense_id, int(occ["word_id"]))
        with self._guard():
            self.conn.execute(
                """
                UPDATE usage_occurrences
                SET sense_id = ?, match_status = ?, match_source = ?, match_evidence = ?, updated_at = ?
                WHERE id = ?
                """,
                (sense_id, match_status, match_source, match_evidence, to_iso(now_local()), int(occurrence_id)),
            )
            sense = self.get_learning_sense(sense_id)
            if sense and not sense["representative_example"] and occ["segment_kind"] == "sentence":
                self.update_learning_sense(sense_id, representative_example=occ["sentence"])
        updated = self.get_occurrence(occurrence_id)
        assert updated is not None
        return updated

    def reassign_occurrence_sense(
        self,
        occurrence_id: int,
        new_sense_id: str,
        *,
        invalidate_old_events: bool = True,
    ) -> dict:
        """纠正某次出现的词义归属；若旧归属产生过能力证据，则将其标记无效并重算旧能力状态。"""
        occ = self.get_occurrence(occurrence_id)
        if not occ:
            raise ValueError(f"用法位置不存在：{occurrence_id}")
        self._assert_sense_belongs_to_word(new_sense_id, int(occ["word_id"]))
        old_sense_id = occ["sense_id"]
        invalidated_ids: list[str] = []
        with self._guard():
            self.conn.execute(
                """
                UPDATE usage_occurrences
                SET sense_id = ?, match_status = ?, match_source = 'manual', updated_at = ?
                WHERE id = ?
                """,
                (new_sense_id, MATCH_CONFIRMED, to_iso(now_local()), int(occurrence_id)),
            )
            if invalidate_old_events and old_sense_id and old_sense_id != new_sense_id:
                events = self._all(
                    """
                    SELECT id FROM ability_events
                    WHERE occurrence_id = ? AND sense_id = ? AND invalidated = 0 AND undone = 0
                    """,
                    (int(occurrence_id), old_sense_id),
                )
                for ev in events:
                    self.invalidate_ability_event(ev["id"])
                    invalidated_ids.append(ev["id"])
        return {
            "occurrence": self.get_occurrence(occurrence_id),
            "old_sense_id": old_sense_id,
            "new_sense_id": new_sense_id,
            "invalidated_events": invalidated_ids,
        }

    # ------------------------------------------------------------------
    # 唯一能力验证写入入口：幂等 + 事务 + FSRS + 定点撤销
    # ------------------------------------------------------------------

    def get_ability_state(self, sense_id: str, ability: str) -> dict | None:
        return self._one(
            "SELECT * FROM ability_states WHERE sense_id = ? AND ability = ?",
            (sense_id, ability),
        )

    def sense_ability_map(self, sense_id: str) -> dict[str, dict]:
        rows = self._all("SELECT * FROM ability_states WHERE sense_id = ?", (sense_id,))
        by_ability = {row["ability"]: row for row in rows}
        counts = self._sense_event_summary(sense_id)
        result: dict[str, dict] = {}
        for ability in ABILITIES:
            row = by_ability.get(ability)
            extra = counts[ability]
            result[ability] = {
                "ability": ability,
                "verified": bool(row and row["verified"]),
                "needs_review": bool(row and row["needs_review"]),
                "last_outcome": row["last_outcome"] if row else "",
                "last_audio_source": row["last_audio_source"] if row else AUDIO_SOURCE_NONE,
                "last_verified_at": row["last_verified_at"] if row else None,
                "next_review_at": row["next_review_at"] if row else None,
                "mastery": int(row["mastery"] or 0) if row else 0,
                "wrong_count": int(row["wrong_count"] or 0) if row else 0,
                "correct_count": int(row["correct_count"] or 0) if row else 0,
                **extra,
            }
        return result

    def _sense_event_summary(self, sense_id: str) -> dict[str, dict]:
        rows = self._all(
            """
            SELECT ability, outcome, assist_type, audio_source, COUNT(*) AS n
            FROM ability_events
            WHERE sense_id = ? AND undone = 0 AND invalidated = 0
            GROUP BY ability, outcome, assist_type, audio_source
            """,
            (sense_id,),
        )
        summary = {
            ABILITY_READ: {"pass_count": 0, "assisted_count": 0},
            ABILITY_LISTEN: {
                "pass_count": 0,
                "original_pass_count": 0,
                "tts_pass_count": 0,
                "revealed_count": 0,
            },
            ABILITY_SPEAK: {
                "independent_count": 0,
                "prompted_count": 0,
                "imitated_count": 0,
                "unobserved_count": 0,
            },
        }
        for row in rows:
            ability = row["ability"]
            outcome = row["outcome"]
            assist = row["assist_type"]
            audio = row["audio_source"]
            n = int(row["n"] or 0)
            if ability == ABILITY_READ:
                if outcome == OUTCOME_PASS and assist == ASSIST_NONE:
                    summary[ABILITY_READ]["pass_count"] += n
                elif outcome == OUTCOME_ASSISTED:
                    summary[ABILITY_READ]["assisted_count"] += n
            elif ability == ABILITY_LISTEN:
                if outcome == OUTCOME_PASS and assist == ASSIST_NONE:
                    summary[ABILITY_LISTEN]["pass_count"] += n
                    if audio == AUDIO_SOURCE_ORIGINAL:
                        summary[ABILITY_LISTEN]["original_pass_count"] += n
                    elif audio == AUDIO_SOURCE_TTS:
                        summary[ABILITY_LISTEN]["tts_pass_count"] += n
                elif assist == ASSIST_REVEALED_TEXT:
                    summary[ABILITY_LISTEN]["revealed_count"] += n
            elif ability == ABILITY_SPEAK:
                if outcome == OUTCOME_PASS and assist == ASSIST_NONE:
                    summary[ABILITY_SPEAK]["independent_count"] += n
                elif assist == ASSIST_PROMPTED:
                    summary[ABILITY_SPEAK]["prompted_count"] += n
                elif assist == ASSIST_IMITATED:
                    summary[ABILITY_SPEAK]["imitated_count"] += n
                elif outcome == OUTCOME_UNOBSERVED:
                    summary[ABILITY_SPEAK]["unobserved_count"] += n
        return summary

    def record_attempt(
        self,
        *,
        sense_id: str,
        ability: str,
        outcome: str,
        assist_type: str = ASSIST_NONE,
        audio_source: str = AUDIO_SOURCE_NONE,
        source: str = "desktop",
        idempotency_key: str | None = None,
        rating: str | None = None,
        session_id: int | None = None,
        session_item_id: int | None = None,
        occurrence_id: int | None = None,
        evidence: dict | None = None,
        happened_at: datetime | str | None = None,
        desired_retention: float = 0.9,
        leech_threshold: int = 8,
    ) -> dict:
        """统一能力验证写入入口：单事务内完成去重、状态读写、FSRS 更新与证据落库。"""
        if ability not in ABILITIES:
            raise ValueError(f"不支持的能力类型：{ability}")
        if outcome not in _VALID_OUTCOMES:
            raise ValueError(f"不支持的验证结果：{outcome}")
        if assist_type not in _VALID_ASSISTS:
            raise ValueError(f"不支持的辅助类型：{assist_type}")
        if audio_source not in _VALID_AUDIO:
            raise ValueError(f"不支持的音源类型：{audio_source}")

        # 严格规则：任何带辅助的作答都不能记为无提示 pass
        if assist_type != ASSIST_NONE and outcome == OUTCOME_PASS:
            outcome = OUTCOME_ASSISTED
        if ability == ABILITY_LISTEN and outcome == OUTCOME_PASS and audio_source == AUDIO_SOURCE_NONE:
            raise ValueError("听力验证通过必须标明音源（original 或 tts）。")

        evidence_text = json.dumps(evidence or {}, ensure_ascii=False, sort_keys=True)
        event_key = (idempotency_key or "").strip() or f"{source}:{uuid4().hex}"
        now_dt = now_local()
        if isinstance(happened_at, str):
            event_dt = from_iso(happened_at) or now_dt
        elif isinstance(happened_at, datetime):
            event_dt = happened_at
        else:
            event_dt = now_dt
        happened_iso = to_iso(event_dt)
        created_iso = to_iso(now_dt)
        day_str = event_dt.date().isoformat()

        with self._guard():
            sense = self._one("SELECT * FROM learning_senses WHERE id = ?", (sense_id,))
            if not sense:
                raise ValueError(f"学习词义不存在：{sense_id}")

            # 校验 occurrence_id 仍归属于目标 sense_id（防止过期题项把成绩写给旧义项）
            if occurrence_id is not None:
                occ_row = self._one("SELECT sense_id FROM usage_occurrences WHERE id = ?", (int(occurrence_id),))
                if not occ_row or occ_row["sense_id"] != sense_id:
                    raise ValueError("该原句用法的词义归属已变更，请重新出题后再验证。")

            existing = self._one(
                "SELECT * FROM ability_events WHERE idempotency_key = ? AND undone = 0",
                (event_key,),
            )
            if existing:
                same = (
                    existing["sense_id"] == sense_id
                    and existing["ability"] == ability
                    and existing["outcome"] == outcome
                    and existing["assist_type"] == assist_type
                    and existing["audio_source"] == audio_source
                    and existing["evidence_json"] == evidence_text
                )
                return {
                    "duplicate": True,
                    "conflict": not same,
                    "event_id": existing["id"],
                    "sense_id": existing["sense_id"],
                    "ability": existing["ability"],
                    "outcome": existing["outcome"],
                    "state": self.get_ability_state(existing["sense_id"], existing["ability"]),
                }

            current_row = self.get_ability_state(sense_id, ability)
            before_snap = _ability_snapshot(current_row)
            before_mem = _row_to_ability_memory(current_row)
            event_id = uuid4().hex

            self.conn.execute(
                """
                INSERT INTO ability_events(
                    id, idempotency_key, sense_id, ability, outcome, assist_type,
                    audio_source, source, session_id, session_item_id, occurrence_id,
                    evidence_json, before_state_json, happened_at, created_at, day,
                    invalidated, undone
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0)
                """,
                (
                    event_id,
                    event_key,
                    sense_id,
                    ability,
                    outcome,
                    assist_type,
                    audio_source,
                    source,
                    session_id,
                    session_item_id,
                    occurrence_id,
                    evidence_text,
                    json.dumps(before_snap, ensure_ascii=False),
                    happened_iso,
                    created_iso,
                    day_str,
                ),
            )

            # 迟到事件保护：若事件发生时间早于当前状态最近一次复习，只保留事件与核验事实，不覆写更新的 FSRS 调度
            is_stale = bool(before_mem.last_review_at and event_dt < before_mem.last_review_at)
            unassisted_pass = outcome == OUTCOME_PASS and assist_type == ASSIST_NONE

            if outcome == OUTCOME_UNOBSERVED:
                # 未观察到使用机会，仅留痕，不改 FSRS 与验证状态
                next_mem = before_mem
                verified = int(current_row["verified"] or 0) if current_row else 0
                needs_review = int(current_row["needs_review"] or 0) if current_row else 0
                last_verified_at = current_row["last_verified_at"] if current_row else None
                last_audio = current_row["last_audio_source"] if current_row else AUDIO_SOURCE_NONE
                last_outcome = current_row["last_outcome"] if current_row else ""
                last_event_id = current_row["last_event_id"] if current_row else None
            elif is_stale:
                next_mem = before_mem
                verified = 1 if unassisted_pass else (int(current_row["verified"] or 0) if current_row else 0)
                needs_review = int(current_row["needs_review"] or 0) if current_row else 0
                last_verified_at = (
                    (current_row["last_verified_at"] if current_row and current_row["last_verified_at"] else happened_iso)
                    if unassisted_pass
                    else (current_row["last_verified_at"] if current_row else None)
                )
                last_audio = current_row["last_audio_source"] if current_row else audio_source
                if ability == ABILITY_LISTEN and unassisted_pass and audio_source == AUDIO_SOURCE_ORIGINAL:
                    last_audio = AUDIO_SOURCE_ORIGINAL
                last_outcome = current_row["last_outcome"] if current_row else outcome
                last_event_id = current_row["last_event_id"] if current_row else event_id
            else:
                if unassisted_pass:
                    fsrs_rating = rating if rating in {RATING_HARD, RATING_GOOD, RATING_EASY} else RATING_GOOD
                    next_mem = apply_rating(
                        before_mem,
                        fsrs_rating,
                        event_dt,
                        desired_retention=desired_retention,
                        leech_threshold=leech_threshold,
                    )
                    verified = 1
                    needs_review = 0
                    last_verified_at = happened_iso
                    last_audio = audio_source if audio_source != AUDIO_SOURCE_NONE else (
                        current_row["last_audio_source"] if current_row else AUDIO_SOURCE_NONE
                    )
                elif outcome == OUTCOME_FAIL:
                    next_mem = apply_rating(
                        before_mem,
                        RATING_AGAIN,
                        event_dt,
                        desired_retention=desired_retention,
                        leech_threshold=leech_threshold,
                    )
                    verified = int(current_row["verified"] or 0) if current_row else 0
                    needs_review = 1
                    last_verified_at = current_row["last_verified_at"] if current_row else None
                    last_audio = current_row["last_audio_source"] if current_row else audio_source
                else:
                    # OUTCOME_ASSISTED (揭示原句 / 提示后说出 / 复述)：记为练习，不授予无提示验证通过
                    next_mem = apply_rating(
                        before_mem,
                        RATING_HARD,
                        event_dt,
                        desired_retention=desired_retention,
                        leech_threshold=leech_threshold,
                    )
                    verified = int(current_row["verified"] or 0) if current_row else 0
                    needs_review = 1
                    last_verified_at = current_row["last_verified_at"] if current_row else None
                    last_audio = current_row["last_audio_source"] if current_row else audio_source
                last_outcome = outcome
                last_event_id = event_id

            self._upsert_ability_state(
                sense_id=sense_id,
                ability=ability,
                verified=verified,
                last_outcome=last_outcome,
                last_audio_source=last_audio,
                last_event_id=last_event_id,
                last_verified_at=last_verified_at,
                needs_review=needs_review,
                mem=next_mem,
                updated_at=created_iso,
            )

            if session_item_id is not None:
                self.conn.execute(
                    """
                    UPDATE session_items
                    SET answer = ?, result = ?, rating = ?, answered_at = ?
                    WHERE id = ?
                    """,
                    (
                        (evidence or {}).get("chosen") or (evidence or {}).get("utterance") or "",
                        outcome,
                        rating or outcome,
                        created_iso,
                        int(session_item_id),
                    ),
                )
            if session_id is not None:
                self.conn.execute(
                    "UPDATE study_sessions SET updated_at = ? WHERE id = ?",
                    (created_iso, int(session_id)),
                )
                remaining = self.conn.execute(
                    "SELECT COUNT(*) FROM session_items WHERE session_id = ? AND result IS NULL",
                    (int(session_id),),
                ).fetchone()[0]
                if int(remaining) == 0 and session_item_id is not None:
                    self.conn.execute(
                        "UPDATE study_sessions SET status = 'completed', finished_at = ?, updated_at = ? WHERE id = ?",
                        (created_iso, created_iso, int(session_id)),
                    )

            if outcome != OUTCOME_UNOBSERVED:
                self._bump_daily(
                    day=day_str,
                    studied=1,
                    reviewed=1 if current_row else 0,
                    new_learned=0 if current_row else 1,
                    correct=1 if unassisted_pass else 0,
                    wrong=1 if outcome == OUTCOME_FAIL else 0,
                )

            return {
                "duplicate": False,
                "conflict": False,
                "event_id": event_id,
                "sense_id": sense_id,
                "ability": ability,
                "outcome": outcome,
                "assist_type": assist_type,
                "audio_source": audio_source,
                "verified": bool(verified),
                "state": self.get_ability_state(sense_id, ability),
            }

    def _upsert_ability_state(
        self,
        *,
        sense_id: str,
        ability: str,
        verified: int,
        last_outcome: str,
        last_audio_source: str,
        last_event_id: str | None,
        last_verified_at: str | None,
        needs_review: int,
        mem: MemoryState,
        updated_at: str,
    ) -> None:
        self.conn.execute(
            """
            INSERT INTO ability_states(
                sense_id, ability, verified, last_outcome, last_audio_source,
                last_event_id, last_verified_at, needs_review,
                mastery, ease, interval_days, repetitions, lapses,
                correct_count, wrong_count, streak,
                stability, difficulty, fsrs_state, fsrs_step, leech,
                next_review_at, last_review_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(sense_id, ability) DO UPDATE SET
                verified = excluded.verified,
                last_outcome = excluded.last_outcome,
                last_audio_source = excluded.last_audio_source,
                last_event_id = excluded.last_event_id,
                last_verified_at = excluded.last_verified_at,
                needs_review = excluded.needs_review,
                mastery = excluded.mastery,
                ease = excluded.ease,
                interval_days = excluded.interval_days,
                repetitions = excluded.repetitions,
                lapses = excluded.lapses,
                correct_count = excluded.correct_count,
                wrong_count = excluded.wrong_count,
                streak = excluded.streak,
                stability = excluded.stability,
                difficulty = excluded.difficulty,
                fsrs_state = excluded.fsrs_state,
                fsrs_step = excluded.fsrs_step,
                leech = excluded.leech,
                next_review_at = excluded.next_review_at,
                last_review_at = excluded.last_review_at,
                updated_at = excluded.updated_at
            """,
            (
                sense_id,
                ability,
                int(verified),
                last_outcome,
                last_audio_source,
                last_event_id,
                last_verified_at,
                int(needs_review),
                int(mem.mastery),
                float(mem.ease),
                float(mem.interval_days),
                int(mem.repetitions),
                int(mem.lapses),
                int(mem.correct_count),
                int(mem.wrong_count),
                int(mem.streak),
                float(mem.stability),
                float(mem.difficulty),
                mem.fsrs_state or "new",
                int(mem.fsrs_step),
                int(mem.leech),
                to_iso(mem.next_review_at),
                to_iso(mem.last_review_at),
                updated_at,
            ),
        )

    def undo_ability_event(self, event_id: str) -> dict | None:
        """只允许直接回滚该 (sense_id, ability) 的最后一条有效事件；不影响同词义的其他能力。"""
        with self._guard():
            row = self._one(
                "SELECT * FROM ability_events WHERE id = ? AND undone = 0 AND invalidated = 0",
                (event_id,),
            )
            if not row or not row["before_state_json"]:
                return None
            newer = self._one(
                """
                SELECT id FROM ability_events
                WHERE sense_id = ? AND ability = ? AND undone = 0 AND invalidated = 0
                  AND (created_at > ? OR (created_at = ? AND rowid > (SELECT rowid FROM ability_events WHERE id = ?)))
                LIMIT 1
                """,
                (row["sense_id"], row["ability"], row["created_at"], row["created_at"], event_id),
            )
            if newer:
                return None
            snap = json.loads(row["before_state_json"])
            # 释放原 idempotency_key，使同一题项撤销后可以重新作答
            self.conn.execute(
                "UPDATE ability_events SET undone = 1, idempotency_key = ? WHERE id = ?",
                (f"{row['idempotency_key']}:undone:{event_id}", event_id),
            )
            if not snap.get("exists"):
                self.conn.execute(
                    "DELETE FROM ability_states WHERE sense_id = ? AND ability = ?",
                    (row["sense_id"], row["ability"]),
                )
            else:
                mem = state_from_dict(snap["memory"])
                self._upsert_ability_state(
                    sense_id=row["sense_id"],
                    ability=row["ability"],
                    verified=int(snap.get("verified") or 0),
                    last_outcome=snap.get("last_outcome") or "",
                    last_audio_source=snap.get("last_audio_source") or AUDIO_SOURCE_NONE,
                    last_event_id=snap.get("last_event_id"),
                    last_verified_at=snap.get("last_verified_at"),
                    needs_review=int(snap.get("needs_review") or 0),
                    mem=mem,
                    updated_at=to_iso(now_local()),
                )
                # 防止撤销后复活已作废事件的 verified 资格：始终按当前有效通过事件重算 verified 与音源
                self._recompute_ability_verification(row["sense_id"], row["ability"], force_needs_review=False)
            if row["outcome"] != OUTCOME_UNOBSERVED:
                was_pass = row["outcome"] == OUTCOME_PASS and row["assist_type"] == ASSIST_NONE
                self._bump_daily(
                    day=row["day"],
                    studied=-1,
                    reviewed=-1 if snap.get("exists") else 0,
                    new_learned=0 if snap.get("exists") else -1,
                    correct=-1 if was_pass else 0,
                    wrong=-1 if row["outcome"] == OUTCOME_FAIL else 0,
                )
            if row["session_item_id"]:
                self.conn.execute(
                    """
                    UPDATE session_items
                    SET answer = NULL, result = NULL, rating = NULL, answered_at = NULL
                    WHERE id = ?
                    """,
                    (int(row["session_item_id"]),),
                )
                if row["session_id"]:
                    self.conn.execute(
                        """
                        UPDATE study_sessions
                        SET status = 'active', finished_at = NULL, updated_at = ?
                        WHERE id = ? AND status = 'completed'
                        """,
                        (to_iso(now_local()), int(row["session_id"])),
                    )
            return {"event_id": event_id, "sense_id": row["sense_id"], "ability": row["ability"]}

    def undo_last_ability_event(self, *, session_id: int | None = None, sense_id: str | None = None, ability: str | None = None) -> dict | None:
        where = ["undone = 0", "invalidated = 0"]
        params: list = []
        if session_id is not None:
            where.append("session_id = ?")
            params.append(int(session_id))
        if sense_id is not None:
            where.append("sense_id = ?")
            params.append(sense_id)
        if ability is not None:
            where.append("ability = ?")
            params.append(ability)
        row = self._one(
            f"SELECT id FROM ability_events WHERE {' AND '.join(where)} ORDER BY rowid DESC LIMIT 1",
            tuple(params),
        )
        if not row:
            return None
        return self.undo_ability_event(row["id"])

    def invalidate_ability_event(self, event_id: str) -> dict | None:
        """作废较早事件（例如纠错词义归属时），按剩余有效证据重算该 (sense_id, ability) 的验证资格。"""
        with self._guard():
            row = self._one(
                "SELECT * FROM ability_events WHERE id = ? AND invalidated = 0 AND undone = 0",
                (event_id,),
            )
            if not row:
                return None
            self.conn.execute("UPDATE ability_events SET invalidated = 1 WHERE id = ?", (event_id,))
            self._recompute_ability_verification(row["sense_id"], row["ability"])
            return {"event_id": event_id, "sense_id": row["sense_id"], "ability": row["ability"]}

    def _recompute_ability_verification(
        self, sense_id: str, ability: str, *, force_needs_review: bool = True
    ) -> None:
        valid_pass = self._one(
            """
            SELECT id, audio_source, happened_at FROM ability_events
            WHERE sense_id = ? AND ability = ?
              AND undone = 0 AND invalidated = 0
              AND outcome = ? AND assist_type = ?
            ORDER BY CASE WHEN audio_source = 'original' THEN 0 ELSE 1 END, happened_at DESC
            LIMIT 1
            """,
            (sense_id, ability, OUTCOME_PASS, ASSIST_NONE),
        )
        state = self.get_ability_state(sense_id, ability)
        if not state:
            return
        needs = 1 if force_needs_review else int(state["needs_review"] or 0)
        if valid_pass:
            self.conn.execute(
                """
                UPDATE ability_states
                SET verified = 1, last_verified_at = ?, last_audio_source = ?, needs_review = ?, updated_at = ?
                WHERE sense_id = ? AND ability = ?
                """,
                (valid_pass["happened_at"], valid_pass["audio_source"], needs, to_iso(now_local()), sense_id, ability),
            )
        else:
            self.conn.execute(
                """
                UPDATE ability_states
                SET verified = 0, last_verified_at = NULL, last_audio_source = 'none', needs_review = ?, updated_at = ?
                WHERE sense_id = ? AND ability = ?
                """,
                (needs, to_iso(now_local()), sense_id, ability),
            )

    # ------------------------------------------------------------------
    # 两种词本视图：总熟词本（始终全局） & 计划词本（实时引用全局进度）
    # ------------------------------------------------------------------

    def _has_manual_known_senses(self) -> bool:
        return self._one("SELECT 1 FROM sqlite_master WHERE type='table' AND name='manual_known_senses'") is not None

    def _has_studying_senses(self) -> bool:
        return self._one("SELECT 1 FROM sqlite_master WHERE type='table' AND name='studying_senses'") is not None

    def _has_new_word_book(self) -> bool:
        return self._one("SELECT 1 FROM sqlite_master WHERE type='table' AND name='new_word_book'") is not None

    def _ensure_studying_senses_table(self) -> None:
        self.conn.execute(
            """CREATE TABLE IF NOT EXISTS studying_senses (
                sense_id TEXT PRIMARY KEY NOT NULL REFERENCES learning_senses(id) ON DELETE CASCADE,
                practice_count INTEGER NOT NULL DEFAULT 1,
                notes TEXT NOT NULL DEFAULT '',
                added_at TEXT NOT NULL,
                last_practiced_at TEXT NOT NULL
            )"""
        )

    def _ensure_new_word_book_table(self) -> None:
        self.conn.execute(
            """CREATE TABLE IF NOT EXISTS new_word_book (
                word_id INTEGER PRIMARY KEY NOT NULL REFERENCES words(id) ON DELETE CASCADE,
                source_document_id INTEGER REFERENCES documents(id) ON DELETE SET NULL,
                added_at TEXT NOT NULL
            )"""
        )

    def mark_senses_known(self, sense_ids: list[str]) -> list[bool]:
        """登记用户自认的词义，不生成能力证据。返回各词义是否新登记；同时从在学本与生词本移除。"""
        with self._guard():
            # 已有 v7 库可以继续只读，首次登记时才增建此表。
            self.conn.execute(
                """CREATE TABLE IF NOT EXISTS manual_known_senses (
                    sense_id TEXT PRIMARY KEY NOT NULL REFERENCES learning_senses(id) ON DELETE CASCADE,
                    added_at TEXT NOT NULL
                )"""
            )
            now = to_iso(now_local())
            results: list[bool] = []
            has_studying = self._has_studying_senses()
            has_new_book = self._has_new_word_book()
            for sense_id in sense_ids:
                inserted = (
                    self.conn.execute(
                        "INSERT INTO manual_known_senses(sense_id, added_at) VALUES (?, ?) ON CONFLICT(sense_id) DO NOTHING",
                        (sense_id, now),
                    ).rowcount
                    == 1
                )
                results.append(inserted)
                if has_studying:
                    self.conn.execute("DELETE FROM studying_senses WHERE sense_id = ?", (sense_id,))
                if has_new_book:
                    self.conn.execute(
                        "DELETE FROM new_word_book WHERE word_id = (SELECT word_id FROM learning_senses WHERE id = ?)",
                        (sense_id,),
                    )
            return results

    def mark_senses_studying(
        self,
        sense_ids: list[str],
        *,
        notes: str = "",
        increment: bool = True,
    ) -> list[dict]:
        """将词义放入「在学本」（介于生词本与熟词本之间），记录对话/练习次数；绝不生成虚假能力证据。"""
        clean_notes = (notes or "").strip()[:500]
        with self._guard():
            self._ensure_studying_senses_table()
            now = to_iso(now_local())
            has_manual = self._has_manual_known_senses()
            has_new_book = self._has_new_word_book()
            receipts: list[dict] = []
            for sense_id in sense_ids:
                existing = self._one("SELECT * FROM studying_senses WHERE sense_id = ?", (sense_id,))
                if existing:
                    new_count = int(existing["practice_count"] or 1) + (1 if increment else 0)
                    new_notes = clean_notes or (existing["notes"] or "")
                    self.conn.execute(
                        """
                        UPDATE studying_senses
                        SET practice_count = ?, notes = ?, last_practiced_at = ?
                        WHERE sense_id = ?
                        """,
                        (new_count, new_notes, now, sense_id),
                    )
                    receipts.append({"sense_id": sense_id, "added": False, "practice_count": new_count})
                else:
                    self.conn.execute(
                        """
                        INSERT INTO studying_senses(sense_id, practice_count, notes, added_at, last_practiced_at)
                        VALUES (?, 1, ?, ?, ?)
                        """,
                        (sense_id, clean_notes, now, now),
                    )
                    receipts.append({"sense_id": sense_id, "added": True, "practice_count": 1})
                if has_manual:
                    self.conn.execute("DELETE FROM manual_known_senses WHERE sense_id = ?", (sense_id,))
                if has_new_book:
                    self.conn.execute(
                        "DELETE FROM new_word_book WHERE word_id = (SELECT word_id FROM learning_senses WHERE id = ?)",
                        (sense_id,),
                    )
            return receipts

    def remove_studying_senses(self, sense_ids: list[str]) -> int:
        if not sense_ids or not self._has_studying_senses():
            return 0
        with self._guard():
            marks = ",".join("?" for _ in sense_ids)
            return self.conn.execute(f"DELETE FROM studying_senses WHERE sense_id IN ({marks})", tuple(sense_ids)).rowcount

    def list_studying_senses(
        self,
        *,
        query: str = "",
        document_id: int | None = None,
        sort: str = "updated",
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[list[dict], int]:
        """查询「在学本」中的词义（对话/练习接触过、尚未晋升总熟词本）。只读安全，不建表。"""
        if not self._has_studying_senses():
            return [], 0
        where = ["ls.archived = 0"]
        params: list = []
        if self._has_manual_known_senses():
            where.append("NOT EXISTS (SELECT 1 FROM manual_known_senses mk WHERE mk.sense_id = ls.id)")
        if document_id is not None:
            version = self.latest_content_version(int(document_id))
            where.append(
                """(
                    ls.id IN (
                        SELECT DISTINCT o.sense_id FROM usage_occurrences o
                        JOIN material_segments seg ON seg.id = o.segment_id
                        WHERE o.document_id = ? AND seg.content_version = ? AND o.sense_id IS NOT NULL
                    )
                    OR ls.word_id IN (SELECT word_id FROM word_occurrences WHERE document_id = ?)
                )"""
            )
            params.extend([int(document_id), int(version), int(document_id)])
        if query.strip():
            like = f"%{query.strip()}%"
            where.append("(w.lemma LIKE ? OR w.display LIKE ? OR ls.usage_en LIKE ? OR ls.gloss_zh LIKE ?)")
            params.extend([like, like, like, like])
        clause = " AND ".join(where)
        order_map = {
            "alpha": "w.lemma COLLATE NOCASE ASC, ls.created_at ASC",
            "updated": "st.last_practiced_at DESC, w.lemma COLLATE NOCASE ASC, ls.id ASC",
            "count": "st.practice_count DESC, st.last_practiced_at DESC, w.lemma COLLATE NOCASE ASC",
        }
        order = order_map.get(sort, order_map["updated"])
        total = int(
            self.conn.execute(
                f"""
                SELECT COUNT(*)
                FROM studying_senses st
                JOIN learning_senses ls ON ls.id = st.sense_id
                JOIN words w ON w.id = ls.word_id
                WHERE {clause}
                """,
                tuple(params),
            ).fetchone()[0]
        )
        rows = self._all(
            f"""
            SELECT ls.id AS sense_id, ls.word_id, ls.pos, ls.usage_en, ls.gloss_zh,
                   ls.representative_example, ls.source,
                   st.practice_count, st.notes AS studying_notes, st.added_at, st.last_practiced_at,
                   w.lemma, w.display, w.phonetic,
                   (SELECT COUNT(DISTINCT o.document_id) FROM usage_occurrences o WHERE o.sense_id = ls.id) AS plan_count
            FROM studying_senses st
            JOIN learning_senses ls ON ls.id = st.sense_id
            JOIN words w ON w.id = ls.word_id
            WHERE {clause}
            ORDER BY {order}
            LIMIT ? OFFSET ?
            """,
            (*params, int(limit), int(offset)),
        )
        for row in rows:
            row["abilities"] = self.sense_ability_map(row["sense_id"])
        return rows, total

    def list_new_word_senses(
        self,
        *,
        query: str = "",
        document_id: int | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[list[dict], int]:
        """查询「生词本」条目：学习计划中的全部词义/单词，自动排除总熟词本（已验证/自认/已掌握）与在学本。只读安全。"""
        where = ["ls.archived = 0"]
        params: list = []
        if document_id is not None:
            version = self.latest_content_version(int(document_id))
            where.append(
                """ls.id IN (
                    SELECT DISTINCT o.sense_id FROM usage_occurrences o
                    JOIN material_segments seg ON seg.id = o.segment_id
                    WHERE o.document_id = ? AND seg.content_version = ? AND o.sense_id IS NOT NULL
                )"""
            )
            params.extend([int(document_id), int(version)])
        else:
            where.append(
                """ls.id IN (
                    SELECT DISTINCT o.sense_id FROM usage_occurrences o
                    JOIN documents d ON d.id = o.document_id
                    JOIN material_segments seg ON seg.id = o.segment_id
                    WHERE d.study_plan = 1 AND o.sense_id IS NOT NULL
                      AND seg.content_version = (
                          SELECT MAX(s2.content_version) FROM material_segments s2 WHERE s2.document_id = d.id
                      )
                )"""
            )
        # 排除总熟词本与在学本
        where.append("NOT EXISTS (SELECT 1 FROM ability_states a WHERE a.sense_id = ls.id AND a.verified = 1)")
        where.append(
            "NOT EXISTS (SELECT 1 FROM learning_states st WHERE st.word_id = ls.word_id AND st.status = 'mastered')"
        )
        if self._has_manual_known_senses():
            where.append("NOT EXISTS (SELECT 1 FROM manual_known_senses mk WHERE mk.sense_id = ls.id)")
        if self._has_studying_senses():
            where.append("NOT EXISTS (SELECT 1 FROM studying_senses ss WHERE ss.sense_id = ls.id)")
        where.append(
            "NOT EXISTS (SELECT 1 FROM learning_states st WHERE st.word_id = ls.word_id AND st.status IN ('learning', 'reviewing'))"
        )
        if query.strip():
            like = f"%{query.strip()}%"
            where.append("(w.lemma LIKE ? OR w.display LIKE ? OR ls.usage_en LIKE ? OR ls.gloss_zh LIKE ?)")
            params.extend([like, like, like, like])
        clause = " AND ".join(where)
        bound_rows = self._all(
            f"""
            SELECT ls.id AS sense_id, ls.word_id, ls.pos, ls.usage_en, ls.gloss_zh,
                   ls.representative_example, ls.source,
                   w.lemma, w.display, w.phonetic
            FROM learning_senses ls
            JOIN words w ON w.id = ls.word_id
            WHERE {clause}
            ORDER BY w.lemma COLLATE NOCASE ASC, ls.created_at ASC, ls.id ASC
            """,
            tuple(params),
        )
        covered_word_ids = {int(r["word_id"]) for r in bound_rows}

        # 补充计划中尚未自动绑定 sense_id 的生词（如多义待确认词），保证与桌面端生词本一致
        word_where = [
            "NOT EXISTS (SELECT 1 FROM learning_states ks WHERE ks.word_id = w.id AND ks.status = 'mastered')",
            """NOT EXISTS (
                SELECT 1 FROM learning_senses ls
                JOIN ability_states a ON a.sense_id = ls.id
                WHERE ls.word_id = w.id AND ls.archived = 0 AND a.verified = 1
            )""",
            "NOT EXISTS (SELECT 1 FROM learning_states st WHERE st.word_id = w.id AND st.status IN ('learning', 'reviewing'))",
        ]
        if self._has_manual_known_senses():
            word_where.append(
                """NOT EXISTS (
                    SELECT 1 FROM learning_senses ls
                    JOIN manual_known_senses mk ON mk.sense_id = ls.id
                    WHERE ls.word_id = w.id AND ls.archived = 0
                )"""
            )
        if self._has_studying_senses():
            word_where.append(
                """NOT EXISTS (
                    SELECT 1 FROM learning_senses ls
                    JOIN studying_senses ss ON ss.sense_id = ls.id
                    WHERE ls.word_id = w.id AND ls.archived = 0
                )"""
            )
        word_params: list = []
        if document_id is not None:
            word_where.append("w.id IN (SELECT word_id FROM word_occurrences WHERE document_id = ?)")
            word_params.append(int(document_id))
        else:
            word_where.append(
                """w.id IN (
                    SELECT o.word_id FROM word_occurrences o
                    JOIN documents d ON d.id = o.document_id
                    WHERE d.study_plan = 1
                )"""
            )
        if query.strip():
            like = f"%{query.strip()}%"
            word_where.append(
                """(
                    w.lemma LIKE ? OR w.display LIKE ?
                    OR EXISTS (SELECT 1 FROM senses se WHERE se.word_id = w.id AND se.gloss_zh LIKE ?)
                )"""
            )
            word_params.extend([like, like, like])
        fallback_rows = self._all(
            f"""
            SELECT '' AS sense_id, w.id AS word_id,
                   COALESCE((SELECT pos FROM senses se WHERE se.word_id = w.id ORDER BY se.is_primary DESC, se.sort_order, se.id LIMIT 1), '') AS pos,
                   COALESCE((SELECT gloss_en FROM senses se WHERE se.word_id = w.id ORDER BY se.is_primary DESC, se.sort_order, se.id LIMIT 1), '') AS usage_en,
                   COALESCE((SELECT gloss_zh FROM senses se WHERE se.word_id = w.id ORDER BY se.is_primary DESC, se.sort_order, se.id LIMIT 1), '') AS gloss_zh,
                   '' AS representative_example, 'dictionary' AS source,
                   w.lemma, w.display, w.phonetic
            FROM words w
            WHERE {' AND '.join(word_where)}
            ORDER BY w.lemma COLLATE NOCASE ASC
            """,
            tuple(word_params),
        )
        merged = list(bound_rows)
        for row in fallback_rows:
            if int(row["word_id"]) not in covered_word_ids:
                merged.append(row)
        merged.sort(key=lambda r: (str(r["lemma"]).lower(), str(r["sense_id"])))
        total = len(merged)
        return merged[int(offset) : int(offset) + int(limit)], total

    def list_verified_senses(
        self,
        *,
        query: str = "",
        ability_filter: str = "all",
        sort: str = "updated",
        limit: int = 100,
        offset: int = 0,
        include_manual: bool = False,
        include_headwords: bool = False,
    ) -> tuple[list[dict], int]:
        """查询全局已验证词义，可选纳入自认词义和按词头标记的熟词。"""
        membership = "EXISTS (SELECT 1 FROM ability_states a WHERE a.sense_id = ls.id AND a.verified = 1)"
        join = ""
        manual_added_at = "NULL"
        if include_manual and self._has_manual_known_senses():
            join = "LEFT JOIN manual_known_senses mk ON mk.sense_id = ls.id"
            manual_added_at = "mk.added_at"
            if ability_filter == "all":
                membership = f"({membership} OR mk.sense_id IS NOT NULL)"
        where = ["ls.archived = 0", membership]
        params: list = []
        if ability_filter == ABILITY_READ:
            where.append("EXISTS (SELECT 1 FROM ability_states a WHERE a.sense_id = ls.id AND a.ability = 'read' AND a.verified = 1)")
        elif ability_filter == ABILITY_LISTEN:
            where.append("EXISTS (SELECT 1 FROM ability_states a WHERE a.sense_id = ls.id AND a.ability = 'listen' AND a.verified = 1)")
        elif ability_filter == "listen_original":
            where.append(
                """EXISTS (
                    SELECT 1 FROM ability_events e
                    WHERE e.sense_id = ls.id AND e.ability = 'listen'
                      AND e.outcome = 'pass' AND e.assist_type = 'none'
                      AND e.audio_source = 'original' AND e.undone = 0 AND e.invalidated = 0
                )"""
            )
        elif ability_filter == "listen_tts":
            where.append(
                """EXISTS (
                    SELECT 1 FROM ability_events e
                    WHERE e.sense_id = ls.id AND e.ability = 'listen'
                      AND e.outcome = 'pass' AND e.assist_type = 'none'
                      AND e.audio_source = 'tts' AND e.undone = 0 AND e.invalidated = 0
                )"""
            )
        elif ability_filter == ABILITY_SPEAK:
            where.append("EXISTS (SELECT 1 FROM ability_states a WHERE a.sense_id = ls.id AND a.ability = 'speak' AND a.verified = 1)")
        elif ability_filter == "needs_review":
            where.append("EXISTS (SELECT 1 FROM ability_states a WHERE a.sense_id = ls.id AND a.needs_review = 1)")

        if query.strip():
            like = f"%{query.strip()}%"
            where.append("(w.lemma LIKE ? OR w.display LIKE ? OR ls.usage_en LIKE ? OR ls.gloss_zh LIKE ?)")
            params.extend([like, like, like, like])

        order_map = {
            "alpha": "lemma COLLATE NOCASE ASC, created_at ASC",
            "updated": "max(coalesce(last_activity, ''), coalesce(manual_added_at, '')) DESC, lemma COLLATE NOCASE ASC",
            "due": "next_due IS NULL, next_due ASC, lemma COLLATE NOCASE ASC",
        }
        order = order_map.get(sort, order_map["updated"])
        select_rows = f"""
            SELECT ls.id AS sense_id, ls.word_id, ls.pos, ls.usage_en, ls.gloss_zh,
                   ls.representative_example, ls.source, {manual_added_at} AS manual_added_at,
                   w.lemma, w.display, w.phonetic, ls.created_at,
                   (SELECT COUNT(DISTINCT o.document_id) FROM usage_occurrences o WHERE o.sense_id = ls.id) AS plan_count,
                   (SELECT MAX(a.updated_at) FROM ability_states a WHERE a.sense_id = ls.id) AS last_activity,
                   (SELECT MIN(a.next_review_at) FROM ability_states a
                    WHERE a.sense_id = ls.id AND a.next_review_at IS NOT NULL) AS next_due
            FROM learning_senses ls JOIN words w ON w.id = ls.word_id {join}
            WHERE {' AND '.join(where)}
        """
        if include_headwords and ability_filter == "all":
            headwords = ["st.status = 'mastered'"]
            if include_manual and join:
                headwords.append("""NOT EXISTS (
                    SELECT 1 FROM manual_known_senses mk JOIN learning_senses ls ON ls.id = mk.sense_id
                    WHERE ls.word_id = w.id AND ls.archived = 0
                )""")
            if query.strip():
                headwords.append("""(w.lemma LIKE ? OR w.display LIKE ? OR EXISTS (
                    SELECT 1 FROM senses se WHERE se.word_id = w.id AND se.gloss_zh LIKE ?
                ))""")
                params.extend([like, like, like])
            select_rows += f"""
                UNION ALL
                SELECT NULL, w.id, '', '',
                       (SELECT se.gloss_zh FROM senses se WHERE se.word_id = w.id
                        ORDER BY se.is_primary DESC, se.sort_order, se.id LIMIT 1),
                       '', 'headword', NULL, w.lemma, w.display, w.phonetic, st.updated_at,
                       (SELECT COUNT(*) FROM documents d WHERE d.study_plan = 1 AND EXISTS (
                            SELECT 1 FROM word_occurrences o WHERE o.document_id = d.id AND o.word_id = w.id
                       )), st.updated_at, st.next_review_at
                FROM learning_states st JOIN words w ON w.id = st.word_id
                WHERE {' AND '.join(headwords)}
            """
        total = self.conn.execute(f"SELECT COUNT(*) FROM ({select_rows})", params).fetchone()[0]
        rows = self._all(
            f"SELECT * FROM ({select_rows}) ORDER BY {order}, word_id, sense_id LIMIT ? OFFSET ?",
            (*params, int(limit), int(offset)),
        )
        for row in rows:
            row.pop("created_at")
            abilities = self.sense_ability_map(row["sense_id"]) if row["sense_id"] else {}
            row["abilities"] = abilities
            row["needs_review"] = any(a["needs_review"] for a in abilities.values())
        return rows, total

    def verified_sense_count(self) -> int:
        row = self._one(
            """
            SELECT COUNT(*) AS n
            FROM learning_senses ls
            WHERE ls.archived = 0
              AND EXISTS (SELECT 1 FROM ability_states a WHERE a.sense_id = ls.id AND a.verified = 1)
            """
        )
        return int(row["n"] or 0) if row else 0

    def plan_sense_book(self, document_id: int) -> dict:
        """计划词本视图：按本计划用到的词义引用全局能力进度，分为熟词义 / 待学词义 / 待确认词义。"""
        occs = self.document_occurrences(document_id)
        bound_groups: dict[str, dict] = {}
        needs_confirmation: list[dict] = []

        for occ in occs:
            sense_id = occ["sense_id"]
            if not sense_id or occ["match_status"] == MATCH_NEEDS_CONFIRMATION:
                needs_confirmation.append(occ)
                continue
            group = bound_groups.get(sense_id)
            if group is None:
                abilities = self.sense_ability_map(sense_id)
                is_verified = any(a["verified"] for a in abilities.values())
                group = {
                    "sense_id": sense_id,
                    "word_id": occ["word_id"],
                    "lemma": occ["lemma"],
                    "display": occ["display"],
                    "phonetic": occ["phonetic"],
                    "pos": occ["sense_pos"] or "",
                    "usage_en": occ["sense_usage_en"] or "",
                    "gloss_zh": occ["sense_gloss_zh"] or "",
                    "match_status": occ["match_status"],
                    "frequency": 0,
                    "occurrences": [],
                    "abilities": abilities,
                    "verified": is_verified,
                    "needs_review": any(a["needs_review"] for a in abilities.values()),
                    "sample_sentence": occ["sentence"],
                    "sample_translation": occ["translation"],
                    "sample_audio_source": occ["audio_source"],
                    "sample_clip_id": occ["clip_id"],
                }
                bound_groups[sense_id] = group
            group["frequency"] += 1
            group["occurrences"].append(occ)
            if group["sample_audio_source"] != AUDIO_SOURCE_ORIGINAL and occ["audio_source"] == AUDIO_SOURCE_ORIGINAL:
                group["sample_sentence"] = occ["sentence"]
                group["sample_translation"] = occ["translation"]
                group["sample_audio_source"] = occ["audio_source"]
                group["sample_clip_id"] = occ["clip_id"]

        verified = [g for g in bound_groups.values() if g["verified"]]
        to_learn = [g for g in bound_groups.values() if not g["verified"]]
        verified.sort(key=lambda r: (-r["frequency"], r["lemma"]))
        to_learn.sort(key=lambda r: (-r["frequency"], r["lemma"]))
        return {
            "document_id": int(document_id),
            "verified": verified,
            "to_learn": to_learn,
            "needs_confirmation": needs_confirmation,
            "counts": {
                "total_senses": len(bound_groups),
                "verified_senses": len(verified),
                "to_learn_senses": len(to_learn),
                "needs_confirmation": len(needs_confirmation),
                "total_occurrences": len(occs),
            },
        }

    def sense_detail(self, sense_id: str) -> dict | None:
        sense = self.get_learning_sense(sense_id)
        if not sense:
            return None
        occurrences = self._all(
            """
            SELECT o.*, d.title AS document_title, seg.text AS sentence, seg.translation,
                   seg.segment_kind, seg.audio_source, seg.clip_id
            FROM usage_occurrences o
            JOIN material_segments seg ON seg.id = o.segment_id
            JOIN documents d ON d.id = o.document_id
            WHERE o.sense_id = ?
            ORDER BY o.updated_at DESC
            """,
            (sense_id,),
        )
        events = self._all(
            """
            SELECT * FROM ability_events
            WHERE sense_id = ? AND undone = 0
            ORDER BY happened_at DESC, rowid DESC
            LIMIT 50
            """,
            (sense_id,),
        )
        return {
            "sense": sense,
            "abilities": self.sense_ability_map(sense_id),
            "occurrences": occurrences,
            "events": events,
        }

    def sense_occurrences_with_audio(self, sense_id: str, preferred_document_id: int | None = None) -> list[dict]:
        rows = self._all(
            """
            SELECT o.id AS occurrence_id, o.document_id, o.surface, o.char_start, o.char_end,
                   seg.id AS segment_id, seg.seq, seg.text AS sentence, seg.translation,
                   seg.segment_kind, seg.audio_source, seg.clip_id,
                   d.title AS document_title, m.pack_path, m.active_clip_version
            FROM usage_occurrences o
            JOIN material_segments seg ON seg.id = o.segment_id
            JOIN documents d ON d.id = o.document_id
            LEFT JOIN study_materials m ON m.document_id = o.document_id
            WHERE o.sense_id = ?
            ORDER BY
                CASE WHEN o.document_id = ? THEN 0 ELSE 1 END,
                CASE seg.audio_source WHEN 'original' THEN 0 WHEN 'tts' THEN 1 ELSE 2 END,
                o.id ASC
            """,
            (sense_id, preferred_document_id if preferred_document_id is not None else -1),
        )
        return rows

    # ------------------------------------------------------------------
    # 三能力练习选题 & 陪练词池
    # ------------------------------------------------------------------

    def pick_ability_targets(
        self,
        *,
        ability: str,
        limit: int = 20,
        document_id: int | None = None,
        due_only: bool = False,
        sense_ids: list[str] | None = None,
        prefer_known: bool = False,
    ) -> list[dict]:
        if ability not in ABILITIES:
            raise ValueError(ability)
        now_iso = to_iso(now_local())
        where = ["ls.archived = 0"]
        params: list = []
        if sense_ids:
            marks = ",".join("?" for _ in sense_ids)
            where.append(f"ls.id IN ({marks})")
            params.extend(sense_ids)
        if document_id is not None:
            version = self.latest_content_version(document_id)
            where.append(
                """ls.id IN (
                    SELECT DISTINCT o.sense_id FROM usage_occurrences o
                    JOIN material_segments seg ON seg.id = o.segment_id
                    WHERE o.document_id = ? AND seg.content_version = ? AND o.sense_id IS NOT NULL
                )"""
            )
            params.extend([int(document_id), int(version)])
        if due_only:
            where.append("(a.needs_review = 1 OR (a.next_review_at IS NOT NULL AND a.next_review_at <= ?))")
            params.append(now_iso)
        elif not sense_ids:
            where.append("(a.sense_id IS NULL OR a.verified = 0 OR a.needs_review = 1 OR (a.next_review_at IS NOT NULL AND a.next_review_at <= ?))")
            params.append(now_iso)

        familiar_column = ""
        familiar_order = ""
        if prefer_known:
            manual_sense = "0"
            no_manual_senses_for_word = "1"
            if self._has_manual_known_senses():
                manual_sense = "EXISTS (SELECT 1 FROM manual_known_senses mk WHERE mk.sense_id = ls.id)"
                no_manual_senses_for_word = """NOT EXISTS (
                    SELECT 1 FROM manual_known_senses mk JOIN learning_senses known ON known.id = mk.sense_id
                    WHERE known.word_id = ls.word_id AND known.archived = 0
                )"""
            familiar_column = f""", CASE
                WHEN {manual_sense} OR EXISTS (
                    SELECT 1 FROM ability_states known WHERE known.sense_id = ls.id AND known.verified = 1
                ) THEN 'sense'
                WHEN {no_manual_senses_for_word} AND EXISTS (
                    SELECT 1 FROM learning_states st WHERE st.word_id = ls.word_id AND st.status = 'mastered'
                ) THEN 'headword'
                ELSE 'unmarked'
            END AS familiarity"""
            if not sense_ids:
                familiar_order = """CASE WHEN a.needs_review = 1 THEN 0 ELSE 1 END,
                    CASE familiarity WHEN 'sense' THEN 0 WHEN 'headword' THEN 1 ELSE 2 END,"""

        rows = self._all(
            f"""
            SELECT ls.id AS sense_id, ls.word_id, ls.pos, ls.usage_en, ls.gloss_zh,
                   ls.representative_example, w.lemma, w.display, w.phonetic,
                   COALESCE(a.verified, 0) AS verified,
                   COALESCE(a.needs_review, 0) AS needs_review,
                   a.next_review_at{familiar_column}
            FROM learning_senses ls
            JOIN words w ON w.id = ls.word_id
            LEFT JOIN ability_states a ON a.sense_id = ls.id AND a.ability = ?
            WHERE {' AND '.join(where)}
            ORDER BY
                {familiar_order}
                CASE WHEN a.needs_review = 1 THEN 0 WHEN a.sense_id IS NULL OR a.verified = 0 THEN 1 ELSE 2 END,
                CASE WHEN a.next_review_at IS NULL THEN 1 ELSE 0 END,
                a.next_review_at ASC,
                w.lemma COLLATE NOCASE ASC
            LIMIT ?
            """,
            (ability, *params, int(limit)),
        )
        return rows

    def coach_vocab_pools(
        self,
        plan_id: int | None = None,
        *,
        target_limit: int = 2,
        listen_limit: int = 40,
        speak_limit: int = 30,
        target_sense_ids: list[str] | None = None,
        prefer_known_targets: bool = False,
    ) -> dict:
        """为语音陪练返回解耦的三组词池：教练听辨背景词、学习者可独立说出背景词、本轮目标词义。"""
        listen_rows = self._all(
            """
            SELECT ls.id AS sense_id, w.lemma, ls.pos, ls.usage_en, ls.gloss_zh,
                   a.last_audio_source, a.needs_review
            FROM learning_senses ls
            JOIN words w ON w.id = ls.word_id
            JOIN ability_states a ON a.sense_id = ls.id AND a.ability = 'listen'
            WHERE ls.archived = 0 AND a.verified = 1 AND a.needs_review = 0
            ORDER BY CASE a.last_audio_source WHEN 'original' THEN 0 ELSE 1 END, a.last_verified_at DESC
            LIMIT ?
            """,
            (int(listen_limit),),
        )
        speak_rows = self._all(
            """
            SELECT ls.id AS sense_id, w.lemma, ls.pos, ls.usage_en, ls.gloss_zh,
                   a.last_verified_at
            FROM learning_senses ls
            JOIN words w ON w.id = ls.word_id
            JOIN ability_states a ON a.sense_id = ls.id AND a.ability = 'speak'
            WHERE ls.archived = 0 AND a.verified = 1 AND a.needs_review = 0
            ORDER BY a.last_verified_at DESC
            LIMIT ?
            """,
            (int(speak_limit),),
        )
        targets = self.pick_ability_targets(
            ability=ABILITY_SPEAK,
            limit=max(1, int(target_limit)),
            document_id=plan_id,
            sense_ids=target_sense_ids,
            prefer_known=prefer_known_targets,
        )
        for target in targets:
            target["abilities"] = self.sense_ability_map(target["sense_id"])
            occs = self.sense_occurrences_with_audio(target["sense_id"], preferred_document_id=plan_id)
            target["sample"] = occs[0] if occs else None
        return {
            "listen_known": listen_rows,
            "speak_known": speak_rows,
            "targets": targets,
        }

    def ability_due_summary(self, document_id: int | None = None) -> dict:
        """返回分能力的待验证/到期统计，避免与词头总数混为一谈。"""
        now_iso = to_iso(now_local())
        if document_id is not None:
            version = self.latest_content_version(document_id)
            sense_scope = """
                AND ls.id IN (
                    SELECT DISTINCT o.sense_id FROM usage_occurrences o
                    JOIN material_segments seg ON seg.id = o.segment_id
                    WHERE o.document_id = ? AND seg.content_version = ? AND o.sense_id IS NOT NULL
                )
            """
            scope_params: tuple = (int(document_id), int(version))
        else:
            sense_scope = ""
            scope_params = ()

        due_by_ability: dict[str, int] = {}
        verified_by_ability: dict[str, int] = {}
        for ability in ABILITIES:
            row = self._one(
                f"""
                SELECT
                    SUM(CASE WHEN a.verified = 1 THEN 1 ELSE 0 END) AS verified,
                    SUM(CASE WHEN a.needs_review = 1 OR (a.next_review_at IS NOT NULL AND a.next_review_at <= ?) THEN 1 ELSE 0 END) AS due
                FROM learning_senses ls
                LEFT JOIN ability_states a ON a.sense_id = ls.id AND a.ability = ?
                WHERE ls.archived = 0 {sense_scope}
                """,
                (now_iso, ability, *scope_params),
            )
            verified_by_ability[ability] = int((row or {}).get("verified") or 0)
            due_by_ability[ability] = int((row or {}).get("due") or 0)
        return {
            "verified_by_ability": verified_by_ability,
            "due_by_ability": due_by_ability,
            "due_total": sum(due_by_ability.values()),
            "verified_senses_global": self.verified_sense_count(),
        }
