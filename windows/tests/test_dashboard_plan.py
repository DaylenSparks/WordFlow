import re

import pytest
from PySide6.QtWidgets import QApplication

from tests.support import write_dictionary
from wordflow.basic850_lexicon import BASIC850_LEXICON
from wordflow.builtin_plans import (
    BASIC850_WORDS, BUILTIN_BASIC850_TITLE, LEXICON_VERSION, LEXICON_VERSION_KEY,
    ensure_default_basic850_plan,
)
from wordflow.context import AppContext
from wordflow.dictionary import DictEntry, DictSense
from wordflow.gloss import conflicts, forbidden_norms, short_gloss
from wordflow.importer import Importer
from wordflow.jobs import start_session
from wordflow.store import Store
from wordflow.ui.main_window import MainWindow


def test_builtin_lexicon_matches_every_headword_and_example():
    assert len(BASIC850_WORDS) == len(BASIC850_LEXICON) == 850
    assert set(BASIC850_LEXICON) == {word.lower() for word in BASIC850_WORDS}
    assert len({entry["example"] for entry in BASIC850_LEXICON.values()}) == 850
    for lemma, entry in BASIC850_LEXICON.items():
        assert re.fullmatch(r"[a-zæŋɑ-ʒˈˌːθð, ]+", entry["phonetic"]), lemma
        assert 1 <= len(entry["senses"]) <= 3
        for pos, zh, en in entry["senses"]:
            assert pos in {"n", "v", "adj", "adv", "prep", "conj", "pron", "art",
                           "int", "num", "det", "part"}, lemma
            assert len(zh) >= 6 and re.search(r"[一-龥]", zh), lemma
            assert "待补充" not in zh and zh != f"{lemma} 的含义", lemma
            assert en.isascii() and len(en.split()) >= 3 and en.lower() != lemma, lemma
        example = entry["example"]
        assert example.isascii() and example.endswith((".", "?", "!")), lemma
        assert re.search(rf"\b{lemma}\b", example, re.I), lemma
        assert not re.fullmatch(rf"This is an? {lemma}\.", example, re.I), lemma


def test_basic850_without_dictionary_has_complete_plan_and_no_progress(tmp_path):
    store = Store(tmp_path / "offline.db")
    try:
        doc_id = ensure_default_basic850_plan(store, dictionary=None)
        words = store.document_words(doc_id)
        book = store.plan_sense_book(doc_id)
        assert len(words) == len(book["to_learn"]) == 850
        assert book["counts"]["verified_senses"] == 0
        for row in words:
            entry = BASIC850_LEXICON[row["lemma"]]
            assert row["phonetic"] == entry["phonetic"]
            assert (row["pos"], row["gloss"], row["usage_en"]) == entry["senses"][0]
            assert row["example"] == entry["example"]
            assert [(s["pos"], s["gloss_zh"], s["gloss_en"])
                    for s in store.senses_of(row["id"])] == entry["senses"]
        for row in book["to_learn"]:
            entry = BASIC850_LEXICON[row["lemma"]]
            assert row["phonetic"] == entry["phonetic"]
            assert (row["pos"], row["gloss_zh"], row["usage_en"]) == entry["senses"][0]
            assert row["sample_sentence"] == entry["example"]
        assert store.conn.execute("SELECT count(*) FROM ability_events").fetchone()[0] == 0
    finally:
        store.close()


def test_basic850_placement_uses_builtin_glosses_without_dictionary(tmp_path):
    db_path = tmp_path / "offline.db"
    store = Store(db_path)
    try:
        doc_id = ensure_default_basic850_plan(store)
        opened = start_session(db_path, None, "placement", {
            "limit": 850, "document_id": doc_id, "deck_id": None, "include_pending": True,
        })
        assert opened["queued"] == 850 and opened["skipped"] == 0
        items = store.session_items(opened["session_id"])
        assert len(items) == 850
        built_in_glosses = {short_gloss(zh) for entry in BASIC850_LEXICON.values() for _, zh, _ in entry["senses"]}
        for item in items:
            options = item["options"]
            correct = item["correct_gloss"]
            entry = BASIC850_LEXICON[item["lemma"]]
            pos, gloss, _ = entry["senses"][0]
            assert (item["example"], item["prompt_pos"], correct) == (entry["example"], pos, short_gloss(gloss))
            assert len(set(options)) == 4 and options.count(correct) == 1
            assert set(options) <= built_in_glosses
            senses = store.senses_of(item["word_id"])
            assert correct in {short_gloss(sense["gloss_zh"]) for sense in senses}
            blocked = forbidden_norms([sense["gloss_zh"] for sense in senses])
            for option in options:
                if option != correct:
                    assert not conflicts(option, blocked)
                    blocked.update(forbidden_norms([option]))
    finally:
        store.close()


def test_basic850_upgrades_in_place_and_preserves_manual_fields(tmp_path, monkeypatch):
    path = tmp_path / "old.db"
    store = Store(path)
    try:
        doc_id = ensure_default_basic850_plan(store)
        word_id = store.get_word_by_lemma("colour")["id"]
        sid = store.learning_senses_of(word_id)[0]["id"]
        manual = store.create_learning_sense(word_id, pos="v", gloss_zh="我的用法",
                                             usage_en="My own note.", representative_example="Add colour.")
        store.replace_senses(word_id, [{"pos": "v", "gloss_zh": "手动释义", "gloss_en": "My gloss."}])
        protected_rows = store.senses_of(word_id)
        store.update_phonetic(word_id, "my IPA", "manual")
        other_id = store.get_word_by_lemma("grey")["id"]
        store.update_phonetic(other_id, "", "missing")
        store.update_learning_sense(sid, pos="", gloss_zh="待补充", usage_en="colour", representative_example="")
        with store.tx():
            store.conn.execute("DELETE FROM senses WHERE word_id = ?", (other_id,))
            store.conn.execute("DELETE FROM examples WHERE document_id = ?", (doc_id,))
            store.conn.execute("DELETE FROM settings WHERE key = ?", (LEXICON_VERSION_KEY,))
        bindings = list(map(tuple, store.conn.execute(
            "SELECT id, segment_id, sense_id FROM usage_occurrences ORDER BY id")))
    finally:
        store.close()

    store = Store(path)
    try:
        class LocalDictionary:
            def lookup(self, lemma):
                if lemma == "grey":
                    return DictEntry("grey", "local IPA", [DictSense("v", "变灰", "Become grey.")])

        with monkeypatch.context() as patch:
            def fail(*_args, **_kwargs):
                raise RuntimeError("interrupted upgrade")

            patch.setattr(store, "update_learning_sense", fail)
            with pytest.raises(RuntimeError, match="interrupted upgrade"):
                ensure_default_basic850_plan(store)
        assert store.get_setting(LEXICON_VERSION_KEY) is None
        assert store.conn.execute("SELECT count(*) FROM examples").fetchone()[0] == 0
        assert ensure_default_basic850_plan(store, LocalDictionary()) == doc_id
        assert store.get_setting(LEXICON_VERSION_KEY) == str(LEXICON_VERSION)
        assert list(map(tuple, store.conn.execute(
            "SELECT id, segment_id, sense_id FROM usage_occurrences ORDER BY id"))) == bindings
        row = store.get_learning_sense(sid)
        entry = BASIC850_LEXICON["colour"]
        assert (row["pos"], row["gloss_zh"], row["usage_en"]) == entry["senses"][0]
        assert row["representative_example"] == entry["example"]
        assert row["source"] == "builtin_basic850"
        assert store.senses_of(word_id) == protected_rows
        assert store.get_word(word_id)["phonetic"] == "my IPA"
        for key in ("id", "pos", "gloss_zh", "usage_en", "representative_example", "updated_at"):
            assert store.get_learning_sense(manual["id"])[key] == manual[key]
        assert store.get_word(other_id)["phonetic"] == BASIC850_LEXICON["grey"]["phonetic"]
        assert store.senses_of(other_id)[-1]["gloss_en"] == "Become grey."
        assert store.examples_of(word_id, doc_id)[0]["sentence"] == entry["example"]
        assert store.conn.execute("SELECT count(*) FROM ability_events").fetchone()[0] == 0
        assert store.plan_sense_book(doc_id)["counts"]["verified_senses"] == 0
        changes = store.conn.total_changes
        monkeypatch.setattr(store, "document_words", fail)
        assert ensure_default_basic850_plan(store) == doc_id
        assert store.conn.total_changes == changes
    finally:
        store.close()


def test_default_basic850_plan_seeds_850_words_with_zero_fake_progress(tmp_path, monkeypatch):
    monkeypatch.setenv("WORDFLOW_DATA", str(tmp_path))
    dictionary = tmp_path / "dict.db"
    write_dictionary(dictionary)
    ctx = AppContext(tmp_path / "study.db", dictionary)
    try:
        assert len(BASIC850_WORDS) == 850
        assert len({w.lower() for w in BASIC850_WORDS}) == 850
        doc_id = ensure_default_basic850_plan(ctx.store, ctx.dictionary, ctx.settings)
        assert doc_id is not None
        plans = ctx.store.list_study_plans()
        assert len(plans) == 1 and plans[0]["title"] == BUILTIN_BASIC850_TITLE
        assert len(ctx.store.document_words(doc_id)) == 850
        book = ctx.store.plan_sense_book(doc_id)
        assert book["counts"]["verified_senses"] == 0
        assert book["counts"]["to_learn_senses"] == 850
        # 幂等：内置计划始终保留，不会被永久移除
        assert ensure_default_basic850_plan(ctx.store, ctx.dictionary, ctx.settings) == doc_id
        assert len(ctx.store.list_study_plans()) == 1
        ctx.store.set_study_plan(doc_id, False)
        restored = ensure_default_basic850_plan(ctx.store, ctx.dictionary, ctx.settings)
        assert restored == doc_id
        assert len(ctx.store.list_study_plans()) == 1
    finally:
        ctx.close()


def test_builtin_basic850_remove_button_is_disabled_in_ui(tmp_path, monkeypatch):
    monkeypatch.setenv("WORDFLOW_DATA", str(tmp_path))
    app = QApplication.instance() or QApplication([])
    dictionary = tmp_path / "dict.db"
    write_dictionary(dictionary)
    ctx = AppContext(tmp_path / "study.db", dictionary)
    basic_id = ensure_default_basic850_plan(ctx.store, ctx.dictionary, ctx.settings)
    custom_id = Importer(ctx.store, ctx.dictionary, ctx.settings.extract_options()).import_article(
        "用户自建计划", "An apple grows here."
    ).document_id
    ctx.store.set_study_plan(custom_id, True)
    window = MainWindow(ctx)
    try:
        plans = window.pages["plans"]
        window.set_active_plan(basic_id)
        window.go("plans")
        assert plans.plan.currentData() == basic_id
        assert not plans.remove.isEnabled()
        monkeypatch.setattr("wordflow.ui.plans.tell", lambda *args: None)
        plans._remove()
        assert ctx.store.is_study_plan(basic_id)

        window.set_active_plan(custom_id)
        window.go("plans")
        assert plans.plan.currentData() == custom_id
        assert plans.remove.isEnabled()
    finally:
        window.close()
        ctx.close()


def test_default_basic850_plan_coexists_with_existing_study_plans(tmp_path, monkeypatch):
    monkeypatch.setenv("WORDFLOW_DATA", str(tmp_path))
    dictionary = tmp_path / "dict.db"
    write_dictionary(dictionary)
    ctx = AppContext(tmp_path / "study.db", dictionary)
    try:
        importer = Importer(ctx.store, ctx.dictionary, ctx.settings.extract_options())
        custom_id = importer.import_article("已有演讲计划", "An apple grows here.").document_id
        ctx.store.set_study_plan(custom_id, True)
        ctx.settings.set("active_study_plan", custom_id)

        basic_id = ensure_default_basic850_plan(ctx.store, ctx.dictionary, ctx.settings)
        assert basic_id is not None and basic_id != custom_id
        titles = {p["title"] for p in ctx.store.list_study_plans()}
        assert titles == {"已有演讲计划", BUILTIN_BASIC850_TITLE}
        # 不抢占用户原本选中的活动计划
        assert ctx.settings.integer("active_study_plan") == custom_id
    finally:
        ctx.close()


def test_active_plan_survives_restart_and_removed_plan_falls_back(tmp_path, monkeypatch):
    monkeypatch.setenv("WORDFLOW_DATA", str(tmp_path))
    app = QApplication.instance() or QApplication([])
    dictionary = tmp_path / "dict.db"
    write_dictionary(dictionary)
    db = tmp_path / "study.db"
    ctx = AppContext(db, dictionary)
    window = MainWindow(ctx)
    try:
        importer = Importer(ctx.store, ctx.dictionary, ctx.settings.extract_options())
        chosen = importer.import_article("运动改变大脑", "An apple.").document_id
        other = importer.import_article("旅行", "A book.").document_id
        ctx.store.set_study_plan(chosen)
        ctx.store.set_study_plan(other)
        window.set_active_plan(chosen)
        window.go("plans")
        assert window.active_plan_id() == chosen
        assert window.pages["plans"].plan.currentData() == chosen
    finally:
        window.close()
        ctx.close()

    ctx = AppContext(db, dictionary)
    window = MainWindow(ctx)
    try:
        window.resize(800, 480)
        window.show()
        app.processEvents()
        plans_page = window.pages["plans"]
        assert plans_page.plan.currentData() == chosen
        assert window.hosts["plans"].horizontalScrollBar().maximum() == 0
        plans_page.read.click()
        assert window.is_current("reader") and window.pages["reader"].document_id == chosen
        window.set_active_plan(other)
        window.go("plans")
        assert plans_page.plan.currentData() == other
        ctx.store.set_study_plan(other, False)
        window.go("plans")
        assert window.active_plan_id() is None
        assert plans_page.plan.currentData() == chosen
    finally:
        window.close()
        ctx.close()
