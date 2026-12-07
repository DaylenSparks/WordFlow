"""摸底、学习和复习会话。"""

from __future__ import annotations

from collections import Counter
from datetime import datetime
from pathlib import Path

from wordflow.collocation import blank_sentence
from wordflow.constants import (
    ABILITIES,
    ABILITY_LISTEN,
    ABILITY_READ,
    ASSIST_NONE,
    ASSIST_REVEALED_TEXT,
    AUDIO_SOURCE_NONE,
    AUDIO_SOURCE_ORIGINAL,
    AUDIO_SOURCE_TTS,
    OUTCOME_ASSISTED,
    OUTCOME_FAIL,
    OUTCOME_PASS,
    PLACEMENT_ALREADY_MASTERED,
    RATING_AGAIN,
    RATING_EASY,
    RATING_GOOD,
    RATING_HARD,
    RATING_MASTERED,
)
from wordflow.gloss import short_gloss
from wordflow.materials import active_clip_dir, material_folder
from wordflow.quiz import Question, QuizBuilder
from wordflow.srs import apply_placement, apply_rating
from wordflow.timeutil import now_local

_PLACEMENT_RATING = {
    "correct": RATING_GOOD,
    "wrong": RATING_AGAIN,
    "unknown": RATING_AGAIN,
    "studying": RATING_AGAIN,
    "skip": "skip",
    "mastered": RATING_MASTERED,
}


class StudyService:
    def __init__(self, store, dictionary):
        self.store = store
        self.dictionary = dictionary
        self.quiz = QuizBuilder(dictionary)

    def start_placement(self, *, limit: int, document_id: int | None, deck_id: int | None, include_pending: bool) -> dict:
        ids = self.store.pick_word_ids(
            purpose="untested",
            limit=max(limit * 4, limit),
            document_id=document_id,
            deck_id=deck_id,
            include_pending=include_pending,
        )
        return self._open("placement", "quiz", ids, limit, document_id, deck_id, require_question=True)

    def start_learn(
        self,
        *,
        mode: str,
        limit: int,
        document_id: int | None,
        deck_id: int | None,
        word_ids: list[int] | None = None,
    ) -> dict:
        ids = self.store.pick_word_ids(
            purpose="new",
            limit=max(limit * 3, limit),
            document_id=document_id,
            deck_id=deck_id,
            word_ids=word_ids,
        )
        return self._open("learn", mode, ids, limit, document_id, deck_id, require_question=mode != "card")

    def start_ability_verification(
        self,
        *,
        ability: str,
        limit: int = 20,
        document_id: int | None = None,
        due_only: bool = False,
        sense_ids: list[str] | None = None,
        data_dir: Path | None = None,
    ) -> dict:
        """按词义启动专项能力验证（看拼写能懂 / 只听声音能懂）。"""
        if ability not in {ABILITY_READ, ABILITY_LISTEN}:
            raise ValueError(f"桌面练习暂不支持能力：{ability}")
        targets = self.store.pick_ability_targets(
            ability=ability,
            limit=max(limit * 3, limit),
            document_id=document_id,
            due_only=due_only,
            sense_ids=sense_ids,
        )
        items: list[dict] = []
        skipped = 0
        for row in targets:
            if len(items) >= limit:
                break
            built = self._make_ability_item(row, ability, document_id, data_dir)
            if built is None:
                skipped += 1
                continue
            items.append(built)
        if not items:
            if not targets:
                msg = "当前范围没有待验证的词义（未确认词义需先在计划词本中确认）。"
            elif ability == ABILITY_LISTEN:
                msg = "这些词义缺少可用的原声或例句音频，无法进行盲听验证。"
            else:
                msg = "这些词义缺少可靠释义，无法生成验证题。"
            return {"session_id": None, "queued": 0, "skipped": skipped, "message": msg}
        session_id = self.store.create_session(f"verify_{ability}", ability, document_id, None, items)
        message = f"有 {skipped} 个词义因缺少可用音频或释义已跳过。" if skipped else ""
        return {"session_id": session_id, "queued": len(items), "skipped": skipped, "message": message}

    def _make_ability_item(
        self,
        target: dict,
        ability: str,
        document_id: int | None,
        data_dir: Path | None,
    ) -> dict | None:
        sense_id = target["sense_id"]
        word_id = int(target["word_id"])
        occs = self.store.sense_occurrences_with_audio(sense_id, preferred_document_id=document_id)
        chosen_occ = occs[0] if occs else None
        sentence = (
            (chosen_occ["sentence"] if chosen_occ else "")
            or target.get("representative_example")
            or ""
        ).strip()
        translation = (chosen_occ.get("translation") if chosen_occ else "") or ""

        audio_path = None
        audio_source = AUDIO_SOURCE_NONE
        if ability == ABILITY_LISTEN:
            if chosen_occ and chosen_occ.get("pack_path") and data_dir is not None:
                try:
                    folder = material_folder(Path(data_dir), chosen_occ["pack_path"])
                    version = chosen_occ.get("active_clip_version") or ""
                    cdir = active_clip_dir(folder, version)
                    from wordflow.materials import sentence_rows as _clip_rows

                    clip_rows = _clip_rows(folder, version)
                    clip_id = chosen_occ.get("clip_id")
                    surface_low = (chosen_occ.get("surface") or target.get("lemma") or "").lower()
                    # 校验对应片段确实包含目标词（防止重切拆句后播到不含目标词的片段）
                    matched_row = next((r for r in clip_rows if str(r.get("id") or "") == str(clip_id or "")), None)
                    if matched_row and surface_low and surface_low not in (matched_row.get("text") or "").lower():
                        matched_row = None
                    if matched_row is None and surface_low:
                        matched_row = next(
                            (r for r in clip_rows if surface_low in (r.get("text") or "").lower()),
                            None,
                        )
                    if matched_row:
                        candidate = cdir / f"{matched_row['id']}.mp3"
                        if candidate.is_file() and candidate.stat().st_size > 0:
                            audio_path = str(candidate)
                            sentence = (matched_row.get("text") or sentence).strip()
                            translation = (matched_row.get("translation") or translation).strip()
                            audio_source = (
                                AUDIO_SOURCE_ORIGINAL
                                if matched_row.get("audio_source", chosen_occ.get("audio_source")) == AUDIO_SOURCE_ORIGINAL
                                else AUDIO_SOURCE_TTS
                            )
                except ValueError:
                    pass
            if audio_source == AUDIO_SOURCE_NONE:
                if not sentence:
                    return None
                audio_source = AUDIO_SOURCE_TTS

        gloss = short_gloss(target.get("gloss_zh")) or (target.get("gloss_zh") or "").strip() or (target.get("usage_en") or "").strip()
        if not gloss:
            return None
        synthetic_sense = {"id": None, "pos": target.get("pos") or "", "gloss_zh": gloss, "is_primary": 1}
        question = self.quiz.build(
            word_id=word_id,
            senses=[synthetic_sense],
            example=sentence or None,
            forms=self._answer_forms(word_id),
        )
        # 严格要求凑齐 4 个互不冲突选项，避免无选项时 1 键自评直接授予验证通过
        if question is None or len(question.options) < 4:
            return None
        return {
            "word_id": word_id,
            "sense_id": None,
            "learning_sense_id": sense_id,
            "occurrence_id": chosen_occ["occurrence_id"] if chosen_occ else None,
            "ability": ability,
            "audio_path": audio_path,
            "audio_source": audio_source,
            "translation": translation,
            "pos": target.get("pos") or "",
            "correct": question.correct,
            "options": question.options,
            "example": sentence or None,
        }

    def answer_ability(
        self,
        session_id: int,
        item: dict,
        *,
        outcome: str,
        assist_type: str = ASSIST_NONE,
        audio_source: str | None = None,
        chosen: str = "",
        rating: str | None = None,
        desired_retention: float = 0.9,
        leech_threshold: int = 8,
    ) -> dict:
        """写入单道能力验证题，经过统一 record_attempt() 保证幂等与按能力隔离。"""
        sense_id = item.get("learning_sense_id")
        ability = item.get("ability")
        if not sense_id or ability not in ABILITIES:
            raise ValueError("题目缺少有效的学习词义或能力类型。")
        resolved_audio = audio_source or item.get("audio_source") or AUDIO_SOURCE_NONE
        if ability == ABILITY_LISTEN and assist_type == ASSIST_REVEALED_TEXT and outcome == OUTCOME_PASS:
            outcome = OUTCOME_ASSISTED
        receipt = self.store.record_attempt(
            sense_id=sense_id,
            ability=ability,
            outcome=outcome,
            assist_type=assist_type,
            audio_source=resolved_audio,
            source="desktop",
            idempotency_key=f"session:{session_id}:item:{item['id']}",
            rating=rating,
            session_id=session_id,
            session_item_id=item["id"],
            occurrence_id=item.get("occurrence_id"),
            evidence={
                "chosen": chosen,
                "correct_gloss": item.get("correct_gloss") or "",
                "sentence": item.get("example") or "",
            },
            desired_retention=desired_retention,
            leech_threshold=leech_threshold,
        )
        return receipt

    def start_review(
        self,
        *,
        mode: str,
        limit: int,
        deck_id: int | None,
        mistakes_only: bool = False,
        word_ids: list[int] | None = None,
        document_id: int | None = None,
    ) -> dict:
        if word_ids:
            ids = list(word_ids)
        else:
            purpose = "mistakes" if mistakes_only else "due"
            ids = self.store.pick_word_ids(
                purpose=purpose,
                limit=max(limit * 3, limit),
                deck_id=deck_id,
                document_id=document_id,
            )
        return self._open("review", mode, ids, limit, document_id, deck_id, require_question=mode != "card")

    def answer(
        self,
        session_id: int,
        item: dict,
        *,
        result: str | None,
        rating: str | None,
        chosen: str | None,
        desired_retention: float = 0.9,
        leech_threshold: int = 8,
    ) -> dict:
        session = self.store.get_session(session_id)
        if not session:
            raise ValueError("学习会话不存在")
        before = self.store.load_state(item["word_id"])
        now = now_local()
        kind = session["kind"]
        if kind == "placement":
            if result not in _PLACEMENT_RATING:
                raise ValueError("无效的摸底结果")
            after = apply_placement(before, result, now)
            rating = _PLACEMENT_RATING[result]
            correct_flag = 1 if result == "correct" else 0 if result in {"wrong", "unknown"} else None
        else:
            if result == "wrong":
                rating = RATING_AGAIN
            if rating not in {RATING_AGAIN, RATING_HARD, RATING_GOOD, RATING_EASY, RATING_MASTERED}:
                raise ValueError("无效的熟悉度")
            after = apply_rating(
                before,
                rating,
                now,
                touch_learned=(kind == "learn"),
                desired_retention=desired_retention,
                leech_threshold=leech_threshold,
            )
            correct_flag = 0 if rating == RATING_AGAIN else 1
            if result is None:
                result = "wrong" if rating == RATING_AGAIN else "correct"
        log_id = self.store.save_answer(
            session_id=session_id,
            item_id=item["id"],
            word_id=item["word_id"],
            result=result,
            rating=rating,
            chosen=chosen,
            correct_gloss=item.get("correct_gloss") or "",
            state_before=before,
            state_after=after,
            mode=kind,
            correct_flag=correct_flag,
        )
        return {"log_id": log_id, "state_before": before, "state_after": after, "rating": rating, "result": result}

    def amend(
        self,
        log_id: int,
        word_id: int,
        state_before,
        rating: str,
        *,
        kind: str,
        when: datetime,
        desired_retention: float = 0.9,
        leech_threshold: int = 8,
    ) -> None:
        after = apply_rating(
            state_before,
            rating,
            when,
            touch_learned=(kind == "learn"),
            desired_retention=desired_retention,
            leech_threshold=leech_threshold,
        )
        flag = 0 if rating == RATING_AGAIN else 1
        self.store.amend_answer(log_id, word_id, after, rating, flag)

    def refile_placement(self, log_id: int, item: dict, result: str, state_before, when: datetime) -> dict:
        if result not in {"unknown", "studying", "mastered"}:
            raise ValueError("无效的摸底结果")
        after = apply_placement(state_before, result, when)
        rating = _PLACEMENT_RATING[result]
        correct_flag = 0 if result == "unknown" else None
        self.store.replace_placement_answer(
            log_id=log_id,
            item_id=item["id"],
            word_id=item["word_id"],
            result=result,
            rating=rating,
            state_after=after,
            correct_flag=correct_flag,
        )
        return {"log_id": log_id, "state_before": state_before, "state_after": after, "rating": rating, "result": result}

    def undo_last(self, session_id: int | None = None) -> dict | None:
        if session_id is not None:
            session = self.store.get_session(session_id)
            if session and str(session.get("kind") or "").startswith("verify_"):
                undone = self.store.undo_last_ability_event(session_id=session_id)
                if undone:
                    sense = self.store.get_learning_sense(undone["sense_id"])
                    return {
                        "word_id": int(sense["word_id"]) if sense else 0,
                        "lemma": sense["lemma"] if sense else "",
                        "event_id": undone["event_id"],
                        "sense_id": undone["sense_id"],
                        "ability": undone["ability"],
                    }
                return None
        return self.store.undo_last_review(session_id)

    def abandon(self, session_id: int) -> None:
        self.store.abandon_session(session_id)

    def report(self, session_id: int) -> dict:
        session = self.store.get_session(session_id)
        items = self.store.session_items(session_id)
        counts = Counter(item["result"] for item in items if item["result"] and item["result"] != PLACEMENT_ALREADY_MASTERED)
        correct_n = counts["correct"] + counts[OUTCOME_PASS]
        wrong_n = counts["wrong"] + counts[OUTCOME_FAIL]
        assisted_n = counts[OUTCOME_ASSISTED]
        graded = correct_n + wrong_n + counts["unknown"] + assisted_n
        review_items = [item for item in items if item["result"] in {"wrong", "unknown", OUTCOME_FAIL, OUTCOME_ASSISTED}]
        return {
            "session": session,
            "total": sum(counts.values()),
            "correct": correct_n,
            "wrong": wrong_n,
            "assisted": assisted_n,
            "unknown": counts["unknown"],
            "studying": counts["studying"],
            "skip": counts["skip"],
            "mastered": counts["mastered"],
            "accuracy": round((correct_n / graded * 100) if graded else 0, 1),
            "learning_ids": [item["word_id"] for item in review_items],
            "review_preview": [
                {
                    "lemma": item["lemma"],
                    "gloss": item.get("correct_gloss") or "",
                    "result": item["result"],
                }
                for item in review_items[:8]
            ],
        }

    def _open(self, kind, mode, ids, limit, document_id, deck_id, require_question: bool) -> dict:
        question_mode = "quiz" if kind == "placement" else mode
        document = self.store.get_document(document_id) if ids and document_id and question_mode in {"quiz", "listen"} else None
        builtin_options = bool(document and document["kind"] == "builtin_plan")
        items = []
        skipped = 0
        for word_id in ids:
            if len(items) >= limit:
                break
            question = self._make(word_id, question_mode, document_id, builtin_options=builtin_options)
            if question is None:
                skipped += 1
                if require_question:
                    continue
            if question is None:
                continue
            items.append(
                {
                    "word_id": question.word_id,
                    "sense_id": question.sense_id,
                    "pos": question.pos,
                    "correct": question.correct,
                    "options": question.options,
                    "example": question.example,
                }
            )
        if not items:
            if not ids and kind == "learn" and document_id:
                message = "这份文档的学习计划里，没有还没学过的单词。"
            elif not ids:
                message = "当前没有符合条件的单词。"
            elif mode == "cloze":
                message = "这些单词在你的文章里没有可用例句，没有编造句子。"
            elif question_mode in {"quiz", "listen"}:
                message = "这些单词无法凑齐四个互不冲突的中文释义选项。请检查词义或补充本地词典。"
            elif require_question:
                message = "这些单词缺少可靠的中文释义，无法生成不会产生歧义的题目。请先在生词本里补充释义。"
            else:
                message = "当前没有可学习的单词。"
            return {"session_id": None, "queued": 0, "skipped": skipped, "message": message}
        session_id = self.store.create_session(kind, mode, document_id, deck_id, items)
        message = ""
        if skipped:
            if mode == "cloze":
                message = f"有 {skipped} 个单词在你的文章里没有可用例句，没有编造句子。"
            elif mode == "listen":
                message = f"有 {skipped} 个单词缺少可靠释义，没有出听音题。"
            else:
                message = f"有 {skipped} 个单词因缺少可靠释义被跳过，没有编造选项。"
        return {"session_id": session_id, "queued": len(items), "skipped": skipped, "message": message}

    def _answer_forms(self, word_id: int) -> list[str]:
        forms: list[str] = []
        word = self.store.get_word(word_id)
        if word:
            forms.append(word["lemma"])
            display = str(word.get("display") or "").strip()
            if display:
                forms.append(display)
        forms.extend(str(row["surface"]) for row in self.store.sources_of(word_id))
        return forms

    def _make(self, word_id: int, mode: str, document_id: int | None, *, builtin_options: bool = False) -> Question | None:
        senses = self.store.senses_of(word_id)
        examples = self.store.examples_of(word_id, document_id)
        example = examples[0]["sentence"] if examples else None
        if mode == "cloze":
            word = self.store._one("SELECT lemma FROM words WHERE id = ?", (word_id,))
            lemma = word["lemma"] if word else ""
            surfaces = [row["surface"] for row in self.store.sources_of(word_id)]
            blank = blank_sentence(example or "", [lemma, *surfaces])
            if not blank or not lemma:
                return None
            return Question(word_id=word_id, sense_id=None, pos="", correct=lemma, options=[], example=blank)
        if mode in {"quiz", "placement", "listen"}:
            forms = self._answer_forms(word_id)
            preferred_sense_id = None
            fallback_glosses = ()
            if builtin_options or (example and forms):
                from wordflow.basic850_lexicon import BASIC850_LEXICON

                entry = BASIC850_LEXICON.get(forms[0].lower()) if forms else None
                if entry and example == entry["example"]:
                    pos, gloss, _ = entry["senses"][0]
                    preferred_sense_id = next(
                        (sense["id"] for sense in senses if (sense["pos"], sense["gloss_zh"]) == (pos, gloss)),
                        None,
                    )
                    if preferred_sense_id is None:
                        # 词头释义已被编辑时，旧的配套例句可能不再对应当前答案。
                        example = None
            if builtin_options:
                target_forms = {form.lower() for form in forms}
                fallback_glosses = (
                    (pos, gloss) for lemma, entry in BASIC850_LEXICON.items() if lemma not in target_forms
                    for pos, gloss, _ in entry["senses"]
                )
            return self.quiz.build(
                word_id=word_id, senses=senses, example=example, forms=forms,
                fallback_glosses=fallback_glosses, preferred_sense_id=preferred_sense_id,
            )
        primary = next((sense for sense in senses if sense.get("is_primary")), senses[0] if senses else None)
        gloss = short_gloss(primary["gloss_zh"]) if primary else None
        if mode == "spell" and not gloss:
            return None
        return Question(
            word_id=word_id,
            sense_id=primary["id"] if primary else None,
            pos=(primary or {}).get("pos") or "",
            correct=gloss or "",
            options=[],
            example=example,
        )
