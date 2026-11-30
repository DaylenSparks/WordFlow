"""v7 词义级全局进度、三能力验证、三类入口、版本化 MP3 切句与陪练契约综合验收测试。"""

from __future__ import annotations

import json
import sqlite3
import wave
from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication

from tests.support import write_dictionary
from wordflow import talk_clips
from wordflow.coach_contract import apply_lesson_result, build_lesson, parse_lesson_result
from wordflow.constants import (
    ABILITY_LISTEN,
    ABILITY_READ,
    ABILITY_SPEAK,
    ASSIST_NONE,
    ASSIST_PROMPTED,
    ASSIST_REVEALED_TEXT,
    AUDIO_SOURCE_ORIGINAL,
    AUDIO_SOURCE_TTS,
    MATCH_NEEDS_CONFIRMATION,
    MP3_GRANULARITY_SENTENCE,
    MP3_GRANULARITY_SHORT,
    OUTCOME_ASSISTED,
    OUTCOME_PASS,
)
from wordflow.context import AppContext
from wordflow.db import SCHEMA_V1, SCHEMA_VERSION
from wordflow.dictionary import Dictionary
from wordflow.extract import ExtractOptions
from wordflow.image_material import classify_ocr_lines
from wordflow.importer import Importer
from wordflow.materials import active_clip_dir, active_clip_info, sentence_rows
from wordflow.store import Store
from wordflow.study import StudyService
from wordflow.ui.main_window import MainWindow


def _write_polysemy_dictionary(path: Path) -> None:
    write_dictionary(path)
    conn = sqlite3.connect(str(path))
    try:
        conn.execute(
            "INSERT OR REPLACE INTO stardict(word, phonetic, definition, translation, pos, collins, oxford, frq, exchange) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            ("bank", "bæŋk", "financial institution or river side", "n. 银行; 河岸\nv. 存钱", "n", 5, 1, 800, ""),
        )
        conn.execute(
            "INSERT OR REPLACE INTO stardict(word, phonetic, definition, translation, pos, collins, oxford, frq, exchange) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            ("loan", "ləʊn", "money borrowed", "n. 贷款", "n", 4, 1, 2000, ""),
        )
        conn.execute(
            "INSERT OR REPLACE INTO stardict(word, phonetic, definition, translation, pos, collins, oxford, frq, exchange) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            ("river", "'rɪvə", "large natural stream of water", "n. 河流", "n", 5, 1, 900, ""),
        )
        conn.execute(
            "INSERT OR REPLACE INTO stardict(word, phonetic, definition, translation, pos, collins, oxford, frq, exchange) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            ("cash", "kæʃ", "money in coins or notes", "n. 现金", "n", 4, 1, 1200, ""),
        )
        conn.commit()
    finally:
        conn.close()


def _create_v6_database(db_path: Path) -> None:
    conn = sqlite3.connect(str(db_path))
    conn.executescript(SCHEMA_V1)
    conn.execute("CREATE TABLE schema_migrations (version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL)")
    for v in range(1, 7):
        conn.execute("INSERT INTO schema_migrations(version, applied_at) VALUES (?, '2026-01-01T00:00:00+08:00')", (v,))
    conn.execute("ALTER TABLE learning_states ADD COLUMN stability REAL NOT NULL DEFAULT 0")
    conn.execute("ALTER TABLE learning_states ADD COLUMN difficulty REAL NOT NULL DEFAULT 0")
    conn.execute("ALTER TABLE learning_states ADD COLUMN fsrs_state TEXT NOT NULL DEFAULT 'new'")
    conn.execute("ALTER TABLE learning_states ADD COLUMN fsrs_step INTEGER NOT NULL DEFAULT 0")
    conn.execute("ALTER TABLE learning_states ADD COLUMN leech INTEGER NOT NULL DEFAULT 0")
    conn.execute("ALTER TABLE review_logs ADD COLUMN state_before_json TEXT")
    conn.execute("ALTER TABLE review_logs ADD COLUMN undone INTEGER NOT NULL DEFAULT 0")
    conn.execute("ALTER TABLE documents ADD COLUMN study_plan INTEGER NOT NULL DEFAULT 0")
    conn.execute(
        """
        CREATE TABLE coach_records (
            id INTEGER PRIMARY KEY, page_id TEXT NOT NULL, block_id TEXT NOT NULL,
            day TEXT NOT NULL, content TEXT NOT NULL, UNIQUE(page_id, block_id)
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE study_materials (
            document_id INTEGER PRIMARY KEY REFERENCES documents(id) ON DELETE CASCADE,
            fingerprint TEXT NOT NULL UNIQUE, source_path TEXT,
            material_kind TEXT NOT NULL, pack_path TEXT NOT NULL
        )
        """
    )
    conn.execute(
        "INSERT INTO words(id, lemma, display, phonetic, phonetic_source, created_at, updated_at) "
        "VALUES (1, 'bank', 'bank', 'bæŋk', 'dictionary', '2026-01-01T00:00:00+08:00', '2026-01-01T00:00:00+08:00')"
    )
    conn.execute(
        "INSERT INTO learning_states(word_id, status, mastery, updated_at) "
        "VALUES (1, 'mastered', 95, '2026-01-02T00:00:00+08:00')"
    )
    conn.execute(
        "INSERT INTO documents(id, kind, title, content, status, word_count, unique_count, imported_at, updated_at, study_plan) "
        "VALUES (1, 'article', 'Legacy Plan', 'The bank approved my loan.', 'active', 5, 2, '2026-01-01T00:00:00+08:00', '2026-01-01T00:00:00+08:00', 1)"
    )
    conn.execute(
        "INSERT INTO review_logs(word_id, mode, rating, correct, day, created_at) "
        "VALUES (1, 'review', 'good', 1, '2026-01-02', '2026-01-02T00:00:00+08:00')"
    )
    conn.execute("PRAGMA user_version = 6")
    conn.commit()
    conn.close()


def test_v6_migration_creates_backup_and_fabricates_zero_ability_evidence(tmp_path):
    db_path = tmp_path / "wordflow.db"
    _create_v6_database(db_path)

    store = Store(db_path)
    try:
        # 自动生成 v6 快照备份
        backups = list(tmp_path.glob("wordflow.v6-pre-v7-*.bak.db"))
        assert len(backups) == 1
        # 旧历史完整保留
        assert store.get_word_by_lemma("bank") is not None
        assert store.load_state(1).status == "mastered"
        assert len(store.list_study_plans()) == 1
        assert store._one("SELECT COUNT(*) AS n FROM review_logs")["n"] == 1
        # 绝不把旧 mastered 伪造成新能力验证通过
        assert store._one("SELECT COUNT(*) AS n FROM ability_events")["n"] == 0
        rows, total = store.list_verified_senses()
        assert total == 0 and rows == []
    finally:
        store.close()

    # 拒绝打开高于当前版本的数据库
    future = tmp_path / "future.db"
    conn = sqlite3.connect(str(future))
    conn.execute("CREATE TABLE schema_migrations (version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL)")
    conn.execute("INSERT INTO schema_migrations(version, applied_at) VALUES (?, '2027-01-01')", (SCHEMA_VERSION + 1,))
    conn.commit()
    conn.close()
    with pytest.raises(RuntimeError, match="高于此版本"):
        Store(future)


def test_same_sentence_polysemy_stable_sense_id_and_reassignment(tmp_path):
    dict_path = tmp_path / "dict.db"
    _write_polysemy_dictionary(dict_path)
    store = Store(tmp_path / "wordflow.db")
    dictionary = Dictionary(dict_path)
    try:
        importer = Importer(store, dictionary, ExtractOptions())
        res = importer.import_article(
            "Polysemy",
            "The bank by the river is opposite the bank that approved my loan.",
        )
        occs = [o for o in store.document_occurrences(res.document_id) if o["lemma"] == "bank"]
        assert len(occs) == 2
        assert occs[0]["char_start"] != occs[1]["char_start"]
        assert all(o["match_status"] == MATCH_NEEDS_CONFIRMATION for o in occs)

        word_id = occs[0]["word_id"]
        river_sense = store.create_learning_sense(
            word_id, pos="n", usage_en="land alongside a river", gloss_zh="河岸", source="manual"
        )
        finance_sense = store.create_learning_sense(
            word_id, pos="n", usage_en="financial institution", gloss_zh="银行", source="manual"
        )
        store.confirm_occurrence_sense(occs[0]["id"], river_sense["id"])
        store.confirm_occurrence_sense(occs[1]["id"], finance_sense["id"])

        # 验证第一个义项的看拼写能力
        rec = store.record_attempt(
            sense_id=river_sense["id"],
            ability=ABILITY_READ,
            outcome=OUTCOME_PASS,
            assist_type=ASSIST_NONE,
            occurrence_id=occs[0]["id"],
            idempotency_key="poly-read-1",
        )
        assert rec["verified"] is True

        # 编辑中文释义不改变稳定 sense_id，也不丢失能力状态
        updated = store.update_learning_sense(river_sense["id"], gloss_zh="河堤、河岸")
        assert updated["id"] == river_sense["id"]
        assert store.sense_ability_map(river_sense["id"])[ABILITY_READ]["verified"] is True
        assert store.sense_ability_map(finance_sense["id"])[ABILITY_READ]["verified"] is False

        # 纠正该次出现的归属时，旧义项关联该次出现的证据自动作废并重算
        reassigned = store.reassign_occurrence_sense(occs[0]["id"], finance_sense["id"])
        assert rec["event_id"] in reassigned["invalidated_events"]
        assert store.sense_ability_map(river_sense["id"])[ABILITY_READ]["verified"] is False
    finally:
        store.close()
        dictionary.close()


def test_cross_plan_shared_progress_global_mastered_book_and_bare_screenshot(tmp_path, monkeypatch):
    monkeypatch.setenv("WORDFLOW_DATA", str(tmp_path / "data"))
    app = QApplication.instance() or QApplication([])
    dict_path = tmp_path / "dict.db"
    _write_polysemy_dictionary(dict_path)
    ctx = AppContext(db_path=tmp_path / "wordflow.db", dict_path=dict_path)
    window = MainWindow(ctx)
    try:
        importer = Importer(ctx.store, ctx.dictionary, ExtractOptions())
        plan_a = importer.import_article("Plan A", "The bank approved my loan.").document_id
        plan_b = importer.import_article(
            "Plan B",
            "She deposited cash at the bank. We sat on the river bank.",
        ).document_id
        ctx.store.set_study_plan(plan_a, True)
        ctx.store.set_study_plan(plan_b, True)

        occ_a = next(o for o in ctx.store.document_occurrences(plan_a) if o["lemma"] == "bank")
        finance = ctx.store.create_learning_sense(
            occ_a["word_id"], pos="n", usage_en="financial institution", gloss_zh="银行", source="manual"
        )
        river = ctx.store.create_learning_sense(
            occ_a["word_id"], pos="n", usage_en="land alongside a river", gloss_zh="河岸", source="manual"
        )
        ctx.store.confirm_occurrence_sense(occ_a["id"], finance["id"])
        ctx.store.record_attempt(
            sense_id=finance["id"],
            ability=ABILITY_READ,
            outcome=OUTCOME_PASS,
            idempotency_key="plan-a-bank-read",
        )

        occs_b = [o for o in ctx.store.document_occurrences(plan_b) if o["lemma"] == "bank"]
        assert len(occs_b) == 2
        ctx.store.confirm_occurrence_sense(occs_b[0]["id"], finance["id"])
        ctx.store.confirm_occurrence_sense(occs_b[1]["id"], river["id"])

        # 计划 B 词本实时共享全局进度：银行义在已验证，河岸义在待学
        book_b = ctx.store.plan_sense_book(plan_b)
        assert any(row["sense_id"] == finance["id"] for row in book_b["verified"])
        assert any(row["sense_id"] == river["id"] for row in book_b["to_learn"])

        # 裸词截图即便遇到已有熟词拼写 bank，也必须进入待确认
        ocr_segments = classify_ocr_lines("bank\nloan")
        assert all(seg["segment_kind"] == "ocr_word" for seg in ocr_segments)
        shot = importer.import_material(
            "Shot",
            "bank\nloan",
            "c" * 64,
            None,
            "image",
            "materials/" + "c" * 64,
            entry_kind="screenshot_vocab",
            segments=ocr_segments,
        )
        shot_book = ctx.store.plan_sense_book(shot.document_id)
        assert len(shot_book["needs_confirmation"]) == 2
        assert shot_book["verified"] == []

        # 切换活动计划到没有已验证词的截图计划，总熟词本始终保持全局不缩小
        window.set_active_plan(shot.document_id)
        window.go("mastered")
        app.processEvents()
        mastered_page = window.pages["mastered"]
        assert mastered_page.sense_model.rowCount() == 1
        assert mastered_page.sense_model.rows[0]["sense_id"] == finance["id"]

        # 删除计划 A 后，全局已验证词义与证据依然完整保留
        ctx.store.delete_document(plan_a)
        rows, total = ctx.store.list_verified_senses()
        assert total == 1 and rows[0]["sense_id"] == finance["id"]
    finally:
        window.close()
        ctx.close()


def test_mp3_resegmentation_preserves_old_version_on_cancel_and_switches_atomically(tmp_path):
    folder = tmp_path / "materials" / "dialogue"
    (folder / "output").mkdir(parents=True)
    wav = folder / "talk.wav"
    with wave.open(str(wav), "wb") as handle:
        handle.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        handle.writeframes(b"\0\0" * 16000 * 12)

    segments = [
        talk_clips.Segment("Sure. We can meet at noon.", 0.0, 5.0),
        talk_clips.Segment("Sounds great. See you then.", 5.5, 10.5),
    ]
    words = [
        talk_clips.TimedWord("Sure.", 0.0, 0.8),
        talk_clips.TimedWord("We", 1.2, 1.5),
        talk_clips.TimedWord("can", 1.5, 1.8),
        talk_clips.TimedWord("meet", 1.8, 2.2),
        talk_clips.TimedWord("at", 2.2, 2.4),
        talk_clips.TimedWord("noon.", 2.4, 3.0),
        talk_clips.TimedWord("Sounds", 5.5, 6.0),
        talk_clips.TimedWord("great.", 6.0, 6.8),
        talk_clips.TimedWord("See", 7.8, 8.2),
        talk_clips.TimedWord("you", 8.2, 8.5),
        talk_clips.TimedWord("then.", 8.5, 9.2),
    ]
    (folder / "output" / "word_timeline.json").write_text(
        json.dumps(
            {"segments": [s.__dict__ for s in segments], "words": [w.__dict__ for w in words]},
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    first = talk_clips.resegment_material_talk(folder, talk_clips.SegmentationConfig.preset(MP3_GRANULARITY_SENTENCE))
    first_info = active_clip_info(folder)
    assert first_info is not None and first_info["version"] == first.clip_version
    first_rows = sentence_rows(folder, first.clip_version)
    assert len(first_rows) == first.clips
    assert all((active_clip_dir(folder, first.clip_version) / f"{r['id']}.mp3").is_file() for r in first_rows)

    # 中途取消重切时，原活动版本指针和片段保持 100% 完整
    cancel_state = {"calls": 0}

    def cancel_after_one():
        cancel_state["calls"] += 1
        return cancel_state["calls"] >= 4

    with pytest.raises(talk_clips.TalkError, match="已取消"):
        talk_clips.resegment_material_talk(
            folder,
            talk_clips.SegmentationConfig.preset(MP3_GRANULARITY_SHORT),
            cancelled=cancel_after_one,
        )
    assert active_clip_info(folder)["version"] == first.clip_version
    assert sentence_rows(folder) == first_rows

    # 正常完成短句切分后原子切换，短句独立保留
    short_res = talk_clips.resegment_material_talk(folder, talk_clips.SegmentationConfig.preset(MP3_GRANULARITY_SHORT))
    assert short_res.clip_version != first.clip_version
    assert active_clip_info(folder)["version"] == short_res.clip_version
    assert short_res.clips == 4


def test_listening_tts_vs_revealed_and_per_ability_undo(tmp_path):
    dict_path = tmp_path / "dict.db"
    _write_polysemy_dictionary(dict_path)
    store = Store(tmp_path / "wordflow.db")
    dictionary = Dictionary(dict_path)
    try:
        importer = Importer(store, dictionary, ExtractOptions())
        doc_id = importer.import_article("Loan", "The loan helped me buy a river house.").document_id
        book = store.plan_sense_book(doc_id)
        loan_sense = next(r["sense_id"] for r in book["to_learn"] if r["lemma"] == "loan")
        river_sense = next(r["sense_id"] for r in book["to_learn"] if r["lemma"] == "river")

        study = StudyService(store, dictionary)
        started = study.start_ability_verification(
            ability=ABILITY_LISTEN, limit=5, document_id=doc_id, sense_ids=[loan_sense, river_sense]
        )
        items = store.session_items(started["session_id"])
        assert len(items) == 2

        by_sense = {it["learning_sense_id"]: it for it in items}
        # 盲听 TTS 通过 -> 标明 tts 合成音证据（绝不伪造成原声）
        r1 = study.answer_ability(
            started["session_id"],
            by_sense[loan_sense],
            outcome=OUTCOME_PASS,
            assist_type=ASSIST_NONE,
            audio_source=AUDIO_SOURCE_TTS,
        )
        assert r1["verified"] is True
        loan_listen = store.sense_ability_map(loan_sense)[ABILITY_LISTEN]
        assert loan_listen["verified"] is True
        assert loan_listen["last_audio_source"] == AUDIO_SOURCE_TTS
        assert loan_listen["tts_pass_count"] == 1
        assert loan_listen["original_pass_count"] == 0

        # 揭句后答对 -> 降级为 assisted，不计入盲听验证通过
        r2 = study.answer_ability(
            started["session_id"],
            by_sense[river_sense],
            outcome=OUTCOME_PASS,
            assist_type=ASSIST_REVEALED_TEXT,
            audio_source=AUDIO_SOURCE_ORIGINAL,
        )
        assert r2["outcome"] == OUTCOME_ASSISTED
        assert store.sense_ability_map(river_sense)[ABILITY_LISTEN]["verified"] is False

        # 定点撤销保护：另一能力的后续记录不阻断本能力撤销，同能力后续记录阻断旧事件回滚
        e_read1 = store.record_attempt(
            sense_id=loan_sense, ability=ABILITY_READ, outcome=OUTCOME_PASS, idempotency_key="u-read-1"
        )
        e_speak1 = store.record_attempt(
            sense_id=loan_sense, ability=ABILITY_SPEAK, outcome=OUTCOME_PASS, idempotency_key="u-speak-1"
        )
        # speak 不会阻断 read 撤销
        assert store.undo_ability_event(e_read1["event_id"]) is not None
        assert store.sense_ability_map(loan_sense)[ABILITY_READ]["verified"] is False
        assert store.sense_ability_map(loan_sense)[ABILITY_SPEAK]["verified"] is True

        # 同能力有后续事件时禁止直接回滚早先事件
        e_speak2 = store.record_attempt(
            sense_id=loan_sense, ability=ABILITY_SPEAK, outcome=OUTCOME_PASS, idempotency_key="u-speak-2"
        )
        assert store.undo_ability_event(e_speak1["event_id"]) is None
        assert store.undo_ability_event(e_speak2["event_id"]) is not None
    finally:
        store.close()
        dictionary.close()


def test_coach_contract_decoupled_pools_prompted_vs_independent_and_idempotency(tmp_path):
    dict_path = tmp_path / "dict.db"
    _write_polysemy_dictionary(dict_path)
    store = Store(tmp_path / "wordflow.db")
    dictionary = Dictionary(dict_path)
    try:
        importer = Importer(store, dictionary, ExtractOptions())
        doc_id = importer.import_article("Talk", "We took a cash loan near the river.").document_id
        book = store.plan_sense_book(doc_id)
        by_lemma = {r["lemma"]: r["sense_id"] for r in book["to_learn"]}
        cash_id = by_lemma["cash"]
        loan_id = by_lemma["loan"]
        river_id = by_lemma["river"]

        # cash 仅通过看拼写 -> 进入总熟词本，但不得混入语音陪练听懂/独立说出熟词池
        store.record_attempt(sense_id=cash_id, ability=ABILITY_READ, outcome=OUTCOME_PASS, idempotency_key="c-read")
        # river 通过原声盲听 -> 进入教练提问熟词池
        store.record_attempt(
            sense_id=river_id,
            ability=ABILITY_LISTEN,
            outcome=OUTCOME_PASS,
            audio_source=AUDIO_SOURCE_ORIGINAL,
            idempotency_key="r-listen",
        )

        lesson = build_lesson(store, doc_id, target_limit=2, target_sense_ids=[cash_id, loan_id])
        assert lesson["lesson_id"].startswith("lesson-")
        assert [r["sense_id"] for r in lesson["known_listen_pool"]] == [river_id]
        assert cash_id not in [r["sense_id"] for r in lesson["known_listen_pool"]]
        assert "逐字说出屏幕上的英文" in lesson["prompt_text"]

        # 粘贴课后总结：cash 为独立说出，loan 为提示后说出
        raw_reply = f"""
        太棒了，今天练习结束！
        ```json
        {{
          "schema_version": 1,
          "lesson_id": "{lesson['lesson_id']}",
          "observations": [
            {{
              "round": 1,
              "sense_id": "{cash_id}",
              "result": "independent",
              "utterance": "I prefer paying in cash at small shops.",
              "prompt_given": ""
            }},
            {{
              "round": 2,
              "sense_id": "{loan_id}",
              "result": "prompted",
              "utterance": "They applied for a loan.",
              "prompt_given": "给出了关键词 loan"
            }}
          ]
        }}
        ```
        """
        parsed = parse_lesson_result(raw_reply)
        first_receipt = apply_lesson_result(store, parsed, source="coach_paste")
        assert len(first_receipt["applied"]) == 2
        assert store.sense_ability_map(cash_id)[ABILITY_SPEAK]["verified"] is True
        assert store.sense_ability_map(cash_id)[ABILITY_SPEAK]["independent_count"] == 1
        assert store.sense_ability_map(loan_id)[ABILITY_SPEAK]["verified"] is False
        assert store.sense_ability_map(loan_id)[ABILITY_SPEAK]["prompted_count"] == 1

        # 同一课后结果重复导入 -> 幂等跳过，绝不重复计数
        dup_receipt = apply_lesson_result(store, parsed, source="coach_paste")
        assert len(dup_receipt["applied"]) == 0
        assert len(dup_receipt["duplicates"]) == 2
        assert store.sense_ability_map(cash_id)[ABILITY_SPEAK]["independent_count"] == 1
        assert store.sense_ability_map(loan_id)[ABILITY_SPEAK]["prompted_count"] == 1

        # 同键改写不同内容 -> 进入冲突核对，不覆盖原记录
        tampered = parse_lesson_result(
            json.dumps(
                {
                    "lesson_id": lesson["lesson_id"],
                    "observations": [
                        {
                            "round": 2,
                            "sense_id": loan_id,
                            "result": "independent",
                            "utterance": "I got a loan.",
                            "prompt_given": "",
                        }
                    ],
                }
            )
        )
        conflict_receipt = apply_lesson_result(store, tampered, source="coach_paste")
        assert len(conflict_receipt["conflicts"]) == 1
        assert store.sense_ability_map(loan_id)[ABILITY_SPEAK]["verified"] is False

        # 缺失 prompt_given 字段不得授予独立说出；非开课目标义项不得直接入账
        missing_prompt = parse_lesson_result(
            json.dumps(
                {
                    "lesson_id": lesson["lesson_id"],
                    "observations": [
                        {
                            "round": 3,
                            "sense_id": loan_id,
                            "result": "independent",
                            "utterance": "I applied for a loan.",
                        },
                        {
                            "round": 4,
                            "sense_id": river_id,
                            "result": "independent",
                            "utterance": "We walked by the river.",
                            "prompt_given": "",
                        },
                    ],
                }
            )
        )
        strict_receipt = apply_lesson_result(store, missing_prompt, source="coach_paste")
        assert len(strict_receipt["applied"]) == 0
        assert len(strict_receipt["needs_review"]) == 2
        assert store.sense_ability_map(loan_id)[ABILITY_SPEAK]["verified"] is False
        assert store.sense_ability_map(river_id)[ABILITY_SPEAK]["verified"] is False

        # 伪造普通练习会话 ID 不得关闭普通练习会话
        word = store.get_word_by_lemma("loan")
        normal_sid = store.create_session("review", "quiz", doc_id, None, [{"word_id": word["id"]}])
        fake_lesson = parse_lesson_result(
            json.dumps(
                {
                    "lesson_id": f"lesson-{normal_sid}",
                    "observations": [
                        {
                            "round": 1,
                            "sense_id": loan_id,
                            "result": "independent",
                            "utterance": "I paid the loan.",
                            "prompt_given": "",
                        }
                    ],
                }
            )
        )
        fake_receipt = apply_lesson_result(store, fake_lesson, source="coach_paste")
        assert len(fake_receipt["applied"]) == 0
        assert len(fake_receipt["needs_review"]) == 1
        assert store.get_session(normal_sid)["status"] == "active"
    finally:
        store.close()
        dictionary.close()


def test_codex_review_regressions_undo_reanswer_invalidation_horizontal_ocr_and_sense_archive(tmp_path, monkeypatch):
    monkeypatch.setenv("WORDFLOW_DATA", str(tmp_path / "data"))
    app = QApplication.instance() or QApplication([])
    dict_path = tmp_path / "dict.db"
    _write_polysemy_dictionary(dict_path)

    # 1. 横排 4 裸词截图必须标为 ocr_word -> 待确认
    horiz = classify_ocr_lines("apple cash loan river")
    assert len(horiz) == 1 and horiz[0]["segment_kind"] == "ocr_word"

    # 2. v6 升级后的旧计划可通过 ensure_document_occurrences 进入词义级学习且零伪造事件
    v6_db = tmp_path / "v6.db"
    _create_v6_database(v6_db)
    v6_store = Store(v6_db)
    v6_dict = Dictionary(dict_path)
    try:
        count = Importer(v6_store, v6_dict, ExtractOptions()).ensure_document_occurrences(1)
        assert count >= 1
        assert v6_store.plan_sense_book(1)["counts"]["total_occurrences"] >= 1
        assert v6_store._one("SELECT COUNT(*) AS n FROM ability_events")["n"] == 0
    finally:
        v6_store.close()
        v6_dict.close()

    ctx = AppContext(db_path=tmp_path / "reg.db", dict_path=dict_path)
    window = MainWindow(ctx)
    try:
        importer = Importer(ctx.store, ctx.dictionary, ExtractOptions())
        sentence = "The bank by the river is opposite the bank that approved my loan."
        doc1 = importer.import_article("Poly 1", sentence).document_id
        occs1 = [o for o in ctx.store.document_occurrences(doc1) if o["lemma"] == "bank"]
        river_s = ctx.store.create_learning_sense(occs1[0]["word_id"], pos="n", usage_en="river side", gloss_zh="河岸")
        fin_s = ctx.store.create_learning_sense(occs1[0]["word_id"], pos="n", usage_en="bank org", gloss_zh="银行")
        ctx.store.confirm_occurrence_sense(occs1[0]["id"], river_s["id"])
        ctx.store.confirm_occurrence_sense(occs1[1]["id"], fin_s["id"])

        # 3. 同句再次导入时按精确位置分别复用，绝不合并两处异义
        doc2 = importer.import_article("Poly 2", sentence + " Extra context.").document_id
        occs2 = [o for o in ctx.store.document_occurrences(doc2) if o["lemma"] == "bank"]
        assert len(occs2) == 2
        assert occs2[0]["sense_id"] == river_s["id"]
        assert occs2[1]["sense_id"] == fin_s["id"]

        # 4. 在总熟词本仅归档一个义项，同拼写另一义项及其事件完全保留
        ctx.store.record_attempt(sense_id=river_s["id"], ability=ABILITY_READ, outcome=OUTCOME_PASS, idempotency_key="r-pass")
        ctx.store.record_attempt(sense_id=fin_s["id"], ability=ABILITY_READ, outcome=OUTCOME_PASS, idempotency_key="f-pass")
        window.go("mastered")
        app.processEvents()
        mastered_page = window.pages["mastered"]
        assert mastered_page.sense_model.rowCount() == 2
        from wordflow.ui import word_list as wl_mod
        monkeypatch.setattr(wl_mod, "confirm", lambda *args: True)
        river_row = next(i for i, r in enumerate(mastered_page.sense_model.rows) if r["sense_id"] == river_s["id"])
        mastered_page.view.selectRow(river_row)
        mastered_page._delete()
        assert ctx.store.get_learning_sense(fin_s["id"])["archived"] == 0
        assert ctx.store.sense_ability_map(fin_s["id"])[ABILITY_READ]["verified"] is True
        rows, total = ctx.store.list_verified_senses()
        assert total == 1 and rows[0]["sense_id"] == fin_s["id"]

        # 5. 纠错作废 A 后撤销 B，不得复活已作废的 verified=1
        ev_a = ctx.store.record_attempt(
            sense_id=fin_s["id"], ability=ABILITY_LISTEN, outcome=OUTCOME_PASS,
            audio_source=AUDIO_SOURCE_ORIGINAL, occurrence_id=occs1[1]["id"], idempotency_key="inv-a"
        )
        ev_b = ctx.store.record_attempt(
            sense_id=fin_s["id"], ability=ABILITY_LISTEN, outcome="fail", idempotency_key="inv-b"
        )
        ctx.store.invalidate_ability_event(ev_a["event_id"])
        assert ctx.store.sense_ability_map(fin_s["id"])[ABILITY_LISTEN]["verified"] is False
        assert ctx.store.undo_ability_event(ev_b["event_id"]) is not None
        assert ctx.store.sense_ability_map(fin_s["id"])[ABILITY_LISTEN]["verified"] is False

        # 6. 能力题撤销后可重新作答，且结算报告准确统计 pass/fail 与正确率；过期 occurrence_id 禁止记分
        study = StudyService(ctx.store, ctx.dictionary)
        started = study.start_ability_verification(ability=ABILITY_READ, limit=2, document_id=doc1, sense_ids=[fin_s["id"]])
        item = ctx.store.session_items(started["session_id"])[0]
        study.answer_ability(started["session_id"], item, outcome="fail")
        assert study.undo_last(started["session_id"]) is not None
        re_ans = study.answer_ability(started["session_id"], item, outcome=OUTCOME_PASS)
        assert re_ans["duplicate"] is False and re_ans["verified"] is True
        rep = study.report(started["session_id"])
        assert rep["correct"] == 1 and rep["accuracy"] == 100.0

        # 改绑 occurrence_id 后，再拿旧 sense_id 记分必须报错
        ctx.store.reassign_occurrence_sense(occs1[1]["id"], river_s["id"])
        with pytest.raises(ValueError, match="词义归属已变更"):
            ctx.store.record_attempt(
                sense_id=fin_s["id"], ability=ABILITY_READ, outcome=OUTCOME_PASS,
                occurrence_id=occs1[1]["id"], idempotency_key="stale-occ"
            )
    finally:
        window.close()
        ctx.close()
