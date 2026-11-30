"""SQLite 连接与迁移。"""

from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path
from uuid import uuid4

from wordflow.constants import (
    ENTRY_AUDIO_DIALOGUE,
    ENTRY_SCREENSHOT_VOCAB,
    ENTRY_VIDEO_TALK,
)
from wordflow.settings import DEFAULTS
from wordflow.timeutil import now_local, to_iso

SCHEMA_VERSION = 7

_AUDIO_EXTS = {".mp3", ".wav", ".m4a", ".aac", ".flac"}

SCHEMA_V1 = """
CREATE TABLE IF NOT EXISTS words (
    id INTEGER PRIMARY KEY,
    lemma TEXT NOT NULL COLLATE NOCASE UNIQUE,
    display TEXT NOT NULL,
    phonetic TEXT,
    phonetic_source TEXT NOT NULL DEFAULT 'missing',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS senses (
    id INTEGER PRIMARY KEY,
    word_id INTEGER NOT NULL REFERENCES words(id) ON DELETE CASCADE,
    pos TEXT NOT NULL DEFAULT '',
    gloss_zh TEXT NOT NULL,
    gloss_en TEXT,
    source TEXT NOT NULL,
    is_primary INTEGER NOT NULL DEFAULT 0,
    sort_order INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY,
    kind TEXT NOT NULL,
    title TEXT NOT NULL,
    path TEXT,
    path_key TEXT UNIQUE,
    tags TEXT NOT NULL DEFAULT '',
    content TEXT,
    file_size INTEGER,
    mtime_ns INTEGER,
    fingerprint TEXT,
    status TEXT NOT NULL DEFAULT 'active',
    error_message TEXT,
    word_count INTEGER NOT NULL DEFAULT 0,
    unique_count INTEGER NOT NULL DEFAULT 0,
    imported_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS word_occurrences (
    id INTEGER PRIMARY KEY,
    word_id INTEGER NOT NULL REFERENCES words(id) ON DELETE CASCADE,
    document_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    surface TEXT NOT NULL,
    frequency INTEGER NOT NULL DEFAULT 1,
    UNIQUE(word_id, document_id, surface)
);

CREATE TABLE IF NOT EXISTS examples (
    id INTEGER PRIMARY KEY,
    word_id INTEGER NOT NULL REFERENCES words(id) ON DELETE CASCADE,
    document_id INTEGER REFERENCES documents(id) ON DELETE CASCADE,
    sentence TEXT NOT NULL,
    translation TEXT,
    source TEXT NOT NULL DEFAULT 'document'
);

CREATE TABLE IF NOT EXISTS decks (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    description TEXT,
    is_default INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS deck_words (
    deck_id INTEGER NOT NULL REFERENCES decks(id) ON DELETE CASCADE,
    word_id INTEGER NOT NULL REFERENCES words(id) ON DELETE CASCADE,
    added_at TEXT NOT NULL,
    PRIMARY KEY (deck_id, word_id)
);

CREATE TABLE IF NOT EXISTS learning_states (
    word_id INTEGER PRIMARY KEY REFERENCES words(id) ON DELETE CASCADE,
    status TEXT NOT NULL,
    mastery INTEGER NOT NULL DEFAULT 0,
    ease REAL NOT NULL DEFAULT 2.5,
    interval_days REAL NOT NULL DEFAULT 0,
    repetitions INTEGER NOT NULL DEFAULT 0,
    lapses INTEGER NOT NULL DEFAULT 0,
    correct_count INTEGER NOT NULL DEFAULT 0,
    wrong_count INTEGER NOT NULL DEFAULT 0,
    skip_count INTEGER NOT NULL DEFAULT 0,
    streak INTEGER NOT NULL DEFAULT 0,
    next_review_at TEXT,
    last_review_at TEXT,
    last_learned_at TEXT,
    manual_override INTEGER NOT NULL DEFAULT 0,
    notes TEXT,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS study_sessions (
    id INTEGER PRIMARY KEY,
    kind TEXT NOT NULL,
    mode TEXT NOT NULL DEFAULT '',
    document_id INTEGER,
    deck_id INTEGER,
    status TEXT NOT NULL,
    cursor_index INTEGER NOT NULL DEFAULT 0,
    started_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    finished_at TEXT
);

CREATE TABLE IF NOT EXISTS session_items (
    id INTEGER PRIMARY KEY,
    session_id INTEGER NOT NULL REFERENCES study_sessions(id) ON DELETE CASCADE,
    word_id INTEGER NOT NULL REFERENCES words(id) ON DELETE CASCADE,
    sense_id INTEGER,
    position INTEGER NOT NULL,
    prompt_pos TEXT,
    correct_gloss TEXT NOT NULL DEFAULT '',
    options_json TEXT NOT NULL DEFAULT '[]',
    example TEXT,
    answer TEXT,
    result TEXT,
    rating TEXT,
    answered_at TEXT
);

CREATE TABLE IF NOT EXISTS review_logs (
    id INTEGER PRIMARY KEY,
    word_id INTEGER NOT NULL REFERENCES words(id) ON DELETE CASCADE,
    session_id INTEGER,
    mode TEXT NOT NULL,
    rating TEXT NOT NULL,
    correct INTEGER,
    chosen_gloss TEXT,
    correct_gloss TEXT,
    ease_before REAL,
    ease_after REAL,
    interval_before REAL,
    interval_after REAL,
    next_review_at TEXT,
    day TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS daily_stats (
    day TEXT PRIMARY KEY,
    studied INTEGER NOT NULL DEFAULT 0,
    new_learned INTEGER NOT NULL DEFAULT 0,
    reviewed INTEGER NOT NULL DEFAULT 0,
    correct INTEGER NOT NULL DEFAULT 0,
    wrong INTEGER NOT NULL DEFAULT 0,
    mastered_total INTEGER NOT NULL DEFAULT 0,
    learning_total INTEGER NOT NULL DEFAULT 0,
    untested_total INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_senses_word ON senses(word_id);
CREATE INDEX IF NOT EXISTS idx_documents_kind ON documents(kind, status);
CREATE INDEX IF NOT EXISTS idx_documents_fp ON documents(fingerprint);
CREATE INDEX IF NOT EXISTS idx_occ_doc ON word_occurrences(document_id);
CREATE INDEX IF NOT EXISTS idx_occ_word ON word_occurrences(word_id);
CREATE INDEX IF NOT EXISTS idx_examples_word ON examples(word_id);
CREATE INDEX IF NOT EXISTS idx_learning_status ON learning_states(status);
CREATE INDEX IF NOT EXISTS idx_learning_due ON learning_states(next_review_at);
CREATE INDEX IF NOT EXISTS idx_items_session ON session_items(session_id, position);
CREATE INDEX IF NOT EXISTS idx_review_word ON review_logs(word_id, created_at);
CREATE INDEX IF NOT EXISTS idx_review_day ON review_logs(day);
"""

SCHEMA_V7 = """
CREATE TABLE IF NOT EXISTS learning_senses (
    id TEXT PRIMARY KEY,
    word_id INTEGER NOT NULL REFERENCES words(id) ON DELETE CASCADE,
    pos TEXT NOT NULL DEFAULT '',
    usage_en TEXT NOT NULL DEFAULT '',
    gloss_zh TEXT NOT NULL DEFAULT '',
    representative_example TEXT NOT NULL DEFAULT '',
    source TEXT NOT NULL DEFAULT 'dictionary',
    archived INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS material_segments (
    id INTEGER PRIMARY KEY,
    document_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    content_version INTEGER NOT NULL DEFAULT 1,
    seq INTEGER NOT NULL,
    text TEXT NOT NULL,
    translation TEXT NOT NULL DEFAULT '',
    segment_kind TEXT NOT NULL DEFAULT 'sentence',
    start_sec REAL,
    end_sec REAL,
    audio_source TEXT NOT NULL DEFAULT 'none',
    clip_id TEXT,
    UNIQUE(document_id, content_version, seq)
);

CREATE TABLE IF NOT EXISTS usage_occurrences (
    id INTEGER PRIMARY KEY,
    document_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    segment_id INTEGER NOT NULL REFERENCES material_segments(id) ON DELETE CASCADE,
    word_id INTEGER NOT NULL REFERENCES words(id) ON DELETE CASCADE,
    sense_id TEXT REFERENCES learning_senses(id) ON DELETE SET NULL,
    surface TEXT NOT NULL,
    char_start INTEGER NOT NULL,
    char_end INTEGER NOT NULL,
    match_status TEXT NOT NULL DEFAULT 'needs_confirmation',
    match_source TEXT NOT NULL DEFAULT 'offline',
    match_evidence TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE(segment_id, char_start, char_end)
);

CREATE TABLE IF NOT EXISTS ability_events (
    id TEXT PRIMARY KEY,
    idempotency_key TEXT NOT NULL UNIQUE,
    sense_id TEXT NOT NULL REFERENCES learning_senses(id) ON DELETE CASCADE,
    ability TEXT NOT NULL CHECK(ability IN ('read', 'listen', 'speak')),
    outcome TEXT NOT NULL CHECK(outcome IN ('pass', 'fail', 'assisted', 'unobserved')),
    assist_type TEXT NOT NULL DEFAULT 'none',
    audio_source TEXT NOT NULL DEFAULT 'none',
    source TEXT NOT NULL DEFAULT 'desktop',
    session_id INTEGER,
    session_item_id INTEGER,
    occurrence_id INTEGER REFERENCES usage_occurrences(id) ON DELETE SET NULL,
    evidence_json TEXT NOT NULL DEFAULT '{}',
    before_state_json TEXT,
    happened_at TEXT NOT NULL,
    created_at TEXT NOT NULL,
    day TEXT NOT NULL,
    invalidated INTEGER NOT NULL DEFAULT 0,
    undone INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS ability_states (
    sense_id TEXT NOT NULL REFERENCES learning_senses(id) ON DELETE CASCADE,
    ability TEXT NOT NULL CHECK(ability IN ('read', 'listen', 'speak')),
    verified INTEGER NOT NULL DEFAULT 0,
    last_outcome TEXT NOT NULL DEFAULT '',
    last_audio_source TEXT NOT NULL DEFAULT 'none',
    last_event_id TEXT,
    last_verified_at TEXT,
    needs_review INTEGER NOT NULL DEFAULT 0,
    mastery INTEGER NOT NULL DEFAULT 0,
    ease REAL NOT NULL DEFAULT 2.5,
    interval_days REAL NOT NULL DEFAULT 0,
    repetitions INTEGER NOT NULL DEFAULT 0,
    lapses INTEGER NOT NULL DEFAULT 0,
    correct_count INTEGER NOT NULL DEFAULT 0,
    wrong_count INTEGER NOT NULL DEFAULT 0,
    streak INTEGER NOT NULL DEFAULT 0,
    stability REAL NOT NULL DEFAULT 0,
    difficulty REAL NOT NULL DEFAULT 0,
    fsrs_state TEXT NOT NULL DEFAULT 'new',
    fsrs_step INTEGER NOT NULL DEFAULT 0,
    leech INTEGER NOT NULL DEFAULT 0,
    next_review_at TEXT,
    last_review_at TEXT,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (sense_id, ability)
);

CREATE INDEX IF NOT EXISTS idx_learning_senses_word ON learning_senses(word_id, archived);
CREATE INDEX IF NOT EXISTS idx_material_segments_doc ON material_segments(document_id, content_version, seq);
CREATE INDEX IF NOT EXISTS idx_usage_occ_doc ON usage_occurrences(document_id, match_status);
CREATE INDEX IF NOT EXISTS idx_usage_occ_sense ON usage_occurrences(sense_id);
CREATE INDEX IF NOT EXISTS idx_usage_occ_word ON usage_occurrences(word_id);
CREATE INDEX IF NOT EXISTS idx_ability_events_sense ON ability_events(sense_id, ability, happened_at);
CREATE INDEX IF NOT EXISTS idx_ability_events_occ ON ability_events(occurrence_id);
CREATE INDEX IF NOT EXISTS idx_ability_events_day ON ability_events(day);
CREATE INDEX IF NOT EXISTS idx_ability_states_due ON ability_states(ability, next_review_at);
CREATE INDEX IF NOT EXISTS idx_ability_states_verified ON ability_states(verified, ability);
"""


def connect(path: Path, *, existing_only: bool = False) -> sqlite3.Connection:
    if existing_only:
        if not path.is_file():
            raise FileNotFoundError("请先启动 WordFlow 桌面端初始化数据库。")
        connection = sqlite3.connect(path.resolve().as_uri() + "?mode=rw", uri=True, isolation_level=None)
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(str(path), isolation_level=None)
    try:
        connection.execute("PRAGMA busy_timeout = 8000")
        if existing_only and connection.execute("PRAGMA user_version").fetchone()[0] != SCHEMA_VERSION:
            raise ValueError("数据库版本不受支持，请由匹配版本的 WordFlow 桌面端按备份流程升级。")
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA journal_mode = WAL")
        connection.execute("PRAGMA synchronous = NORMAL")
    except BaseException:
        connection.close()
        raise
    return connection


def _db_file_path(connection: sqlite3.Connection) -> Path | None:
    try:
        rows = connection.execute("PRAGMA database_list").fetchall()
    except sqlite3.Error:
        return None
    for row in rows:
        if row[1] == "main" and row[2]:
            return Path(row[2])
    return None


def _backup_before_upgrade(connection: sqlite3.Connection, from_version: int) -> Path | None:
    """在原地升级前用 SQLite backup API 生成 WAL 一致快照，供回退使用。"""
    source = _db_file_path(connection)
    if source is None or not source.is_file():
        return None
    stamp = now_local().strftime("%Y%m%d-%H%M%S")
    dest = source.parent / f"{source.stem}.v{from_version}-pre-v{SCHEMA_VERSION}-{stamp}-{uuid4().hex[:6]}.bak.db"
    with closing(sqlite3.connect(str(dest))) as target:
        connection.backup(target)
        target.execute("PRAGMA journal_mode = DELETE")
    return dest


def migrate(connection: sqlite3.Connection) -> None:
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version INTEGER PRIMARY KEY,
            applied_at TEXT NOT NULL
        )
        """
    )
    row = connection.execute("SELECT MAX(version) FROM schema_migrations").fetchone()
    migrated_version = int(row[0] or 0)
    user_version = int(connection.execute("PRAGMA user_version").fetchone()[0] or 0)
    if max(migrated_version, user_version) > SCHEMA_VERSION:
        higher = max(migrated_version, user_version)
        raise RuntimeError(
            f"当前学习数据库版本（v{higher}）高于此版本 WordFlow（支持到 v{SCHEMA_VERSION}），请先升级软件。"
        )
    version = min(migrated_version, user_version) if (migrated_version > 0 and user_version > 0) else migrated_version
    if version == SCHEMA_VERSION:
        return

    if version < 1:
        connection.executescript(SCHEMA_V1)
        _seed(connection)
        connection.execute(
            "INSERT INTO schema_migrations(version, applied_at) VALUES (1, ?)",
            (to_iso(now_local()),),
        )
        version = 1
    if version < 2:
        _migrate_v2(connection)
        connection.execute(
            "INSERT INTO schema_migrations(version, applied_at) VALUES (2, ?)",
            (to_iso(now_local()),),
        )
        version = 2
    if version < 3:
        _migrate_v3(connection)
        connection.execute(
            "INSERT INTO schema_migrations(version, applied_at) VALUES (3, ?)",
            (to_iso(now_local()),),
        )
        version = 3
    if version < 4:
        _migrate_v4(connection)
        connection.execute(
            "INSERT INTO schema_migrations(version, applied_at) VALUES (4, ?)",
            (to_iso(now_local()),),
        )
        version = 4
    if version < 5:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS coach_records (
                id INTEGER PRIMARY KEY,
                page_id TEXT NOT NULL,
                block_id TEXT NOT NULL,
                day TEXT NOT NULL,
                content TEXT NOT NULL,
                UNIQUE(page_id, block_id)
            )
            """
        )
        connection.execute(
            "INSERT OR IGNORE INTO schema_migrations(version, applied_at) VALUES (5, ?)",
            (to_iso(now_local()),),
        )
        version = 5
    if version < 6:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS study_materials (
                document_id INTEGER PRIMARY KEY REFERENCES documents(id) ON DELETE CASCADE,
                fingerprint TEXT NOT NULL UNIQUE,
                source_path TEXT,
                material_kind TEXT NOT NULL,
                pack_path TEXT NOT NULL
            )
            """
        )
        connection.execute(
            "INSERT OR IGNORE INTO schema_migrations(version, applied_at) VALUES (6, ?)",
            (to_iso(now_local()),),
        )
        version = 6
    if version < 7:
        tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        has_existing_data = bool(
            ("words" in tables and connection.execute("SELECT 1 FROM words LIMIT 1").fetchone())
            or ("documents" in tables and connection.execute("SELECT 1 FROM documents LIMIT 1").fetchone())
        )
        if has_existing_data:
            _backup_before_upgrade(connection, version)
        _migrate_v7_atomic(connection, tables)
        version = 7
    connection.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")


def _migrate_v7_atomic(connection: sqlite3.Connection, existing_tables: set[str] | None = None) -> None:
    """在显式事务内原子升级到 v7，并校验外键与零伪造能力证据。"""
    tables = existing_tables if existing_tables is not None else {
        row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
    }
    before_logs = int(connection.execute("SELECT COUNT(*) FROM review_logs").fetchone()[0]) if "review_logs" in tables else 0
    before_sessions = int(connection.execute("SELECT COUNT(*) FROM study_sessions").fetchone()[0]) if "study_sessions" in tables else 0
    before_plans = (
        int(connection.execute("SELECT COUNT(*) FROM documents WHERE study_plan = 1").fetchone()[0])
        if "documents" in tables
        else 0
    )

    connection.execute("BEGIN IMMEDIATE")
    try:
        for statement in SCHEMA_V7.split(";"):
            sql = statement.strip()
            if sql:
                connection.execute(sql)

        if "study_materials" in tables:
            _add_column(connection, "study_materials", "entry_kind", "TEXT NOT NULL DEFAULT ''")
            _add_column(connection, "study_materials", "segmentation_json", "TEXT NOT NULL DEFAULT '{}'")
            _add_column(connection, "study_materials", "active_clip_version", "TEXT NOT NULL DEFAULT ''")
            _add_column(connection, "study_materials", "content_version", "INTEGER NOT NULL DEFAULT 1")

        if "session_items" in tables:
            _add_column(connection, "session_items", "learning_sense_id", "TEXT")
            _add_column(connection, "session_items", "occurrence_id", "INTEGER")
            _add_column(connection, "session_items", "ability", "TEXT NOT NULL DEFAULT ''")
            _add_column(connection, "session_items", "audio_path", "TEXT")
            _add_column(connection, "session_items", "audio_source", "TEXT NOT NULL DEFAULT 'none'")
            _add_column(connection, "session_items", "translation", "TEXT NOT NULL DEFAULT ''")

        if "study_sessions" in tables:
            _add_column(connection, "study_sessions", "lesson_payload_json", "TEXT")

        # 回填已有 study_materials 的入口类型（仅按原文件与材料类型推断，不捏造任何能力进度）
        if "study_materials" in tables:
            rows = connection.execute(
                "SELECT document_id, source_path, material_kind, entry_kind FROM study_materials"
            ).fetchall()
            for row in rows:
                if row["entry_kind"]:
                    continue
                kind = (row["material_kind"] or "").strip().lower()
                suffix = Path(row["source_path"]).suffix.lower() if row["source_path"] else ""
                if kind in {"image", "screenshot", ENTRY_SCREENSHOT_VOCAB}:
                    entry_kind = ENTRY_SCREENSHOT_VOCAB
                elif kind == ENTRY_AUDIO_DIALOGUE or suffix in _AUDIO_EXTS:
                    entry_kind = ENTRY_AUDIO_DIALOGUE
                else:
                    entry_kind = ENTRY_VIDEO_TALK
                connection.execute(
                    "UPDATE study_materials SET entry_kind = ? WHERE document_id = ?",
                    (entry_kind, row["document_id"]),
                )

        # 完整性核验：保留全部旧历史，且升级不会伪造任何新能力通过记录
        fk_errors = connection.execute("PRAGMA foreign_key_check").fetchall()
        if fk_errors:
            raise RuntimeError(f"v7 迁移外键校验失败：{fk_errors[0]}")
        if connection.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise RuntimeError("v7 迁移数据库 quick_check 未通过。")
        after_logs = int(connection.execute("SELECT COUNT(*) FROM review_logs").fetchone()[0]) if "review_logs" in tables else 0
        after_sessions = int(connection.execute("SELECT COUNT(*) FROM study_sessions").fetchone()[0]) if "study_sessions" in tables else 0
        after_plans = (
            int(connection.execute("SELECT COUNT(*) FROM documents WHERE study_plan = 1").fetchone()[0])
            if "documents" in tables
            else 0
        )
        new_events = int(connection.execute("SELECT COUNT(*) FROM ability_events").fetchone()[0])
        if (after_logs, after_sessions, after_plans) != (before_logs, before_sessions, before_plans) or new_events != 0:
            raise RuntimeError("v7 迁移校验失败：历史记录计数异常或产生了非预期能力事件。")

        connection.execute(
            "INSERT OR IGNORE INTO schema_migrations(version, applied_at) VALUES (7, ?)",
            (to_iso(now_local()),),
        )
        connection.execute("COMMIT")
    except BaseException:
        connection.execute("ROLLBACK")
        raise


def _migrate_v2(connection: sqlite3.Connection) -> None:
    _add_column(connection, "learning_states", "stability", "REAL NOT NULL DEFAULT 0")
    _add_column(connection, "learning_states", "difficulty", "REAL NOT NULL DEFAULT 0")
    _add_column(connection, "learning_states", "fsrs_state", "TEXT NOT NULL DEFAULT 'new'")
    _add_column(connection, "learning_states", "fsrs_step", "INTEGER NOT NULL DEFAULT 0")
    connection.execute(
        """
        UPDATE learning_states
        SET stability = CASE WHEN interval_days > 0 THEN interval_days ELSE 0 END,
            difficulty = 5,
            fsrs_state = CASE
                WHEN status IN ('mastered', 'reviewing') THEN 'review'
                WHEN status = 'learning' THEN 'learning'
                ELSE 'new'
            END,
            fsrs_step = 0
        WHERE status IN ('mastered', 'reviewing', 'learning')
          AND stability = 0
          AND fsrs_state = 'new'
        """
    )
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS ai_records (
            id INTEGER PRIMARY KEY,
            kind TEXT NOT NULL,
            word_id INTEGER,
            title TEXT NOT NULL DEFAULT '',
            request_preview TEXT NOT NULL DEFAULT '',
            content TEXT NOT NULL,
            model TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL
        )
        """
    )
    connection.execute("CREATE INDEX IF NOT EXISTS idx_ai_records_created ON ai_records(created_at)")


def _migrate_v4(connection: sqlite3.Connection) -> None:
    _add_column(connection, "documents", "study_plan", "INTEGER NOT NULL DEFAULT 0")


def _migrate_v3(connection: sqlite3.Connection) -> None:
    _add_column(connection, "learning_states", "leech", "INTEGER NOT NULL DEFAULT 0")
    _add_column(connection, "review_logs", "state_before_json", "TEXT")
    _add_column(connection, "review_logs", "undone", "INTEGER NOT NULL DEFAULT 0")


def _add_column(connection: sqlite3.Connection, table: str, column: str, declaration: str) -> None:
    existing = {row[1] for row in connection.execute(f"PRAGMA table_info({table})")}
    if column not in existing:
        connection.execute(f"ALTER TABLE {table} ADD COLUMN {column} {declaration}")


def _seed(connection: sqlite3.Connection) -> None:
    now = to_iso(now_local())
    connection.execute(
        """
        INSERT INTO decks(name, description, is_default, created_at)
        VALUES ('默认词库', '导入和手动添加的单词默认进入这个词库', 1, ?)
        """,
        (now,),
    )
    connection.executemany(
        "INSERT INTO settings(key, value) VALUES (?, ?)",
        list(DEFAULTS.items()),
    )
