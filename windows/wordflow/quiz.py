"""四选一题目。正确项和干扰项都来自已有释义，凑不齐四个互不冲突的选项就不出题。"""

from __future__ import annotations

import random
from collections.abc import Iterable
from dataclasses import dataclass

from wordflow.context_pos import guess_pos, pos_matches
from wordflow.dictionary import _parse_translation, normalize_pos
from wordflow.gloss import conflicts, forbidden_norms, norm_gloss, short_gloss


@dataclass
class Question:
    word_id: int
    sense_id: int | None
    pos: str
    correct: str
    options: list[str]
    example: str | None


class QuizBuilder:
    def __init__(self, dictionary):
        self.dictionary = dictionary

    def build(
        self,
        *,
        word_id: int,
        senses: list[dict],
        example: str | None,
        forms: list[str] | None = None,
        fallback_glosses: Iterable[tuple[str, str]] = (),
        preferred_sense_id: int | None = None,
    ) -> Question | None:
        usable = []
        for sense in senses:
            gloss = short_gloss(sense.get("gloss_zh"))
            if gloss:
                usable.append((sense, gloss))
        if not usable:
            return None
        preferred = None
        if preferred_sense_id is not None:
            preferred = next((pair for pair in usable if pair[0].get("id") == preferred_sense_id), None)
        primary_sense, correct = preferred or _sense_for_sentence(usable, example, forms or [])
        blocked = forbidden_norms([sense.get("gloss_zh") or "" for sense in senses])
        blocked.add(norm_gloss(correct))
        distractors = self._distractors(primary_sense.get("pos") or "", blocked, correct, fallback_glosses)
        if len(distractors) < 3:
            return None
        options = distractors[:3] + [correct]
        random.shuffle(options)
        normalized = [norm_gloss(option) for option in options]
        if len(set(normalized)) != 4 or normalized.count(norm_gloss(correct)) != 1:
            return None
        return Question(
            word_id=word_id,
            sense_id=primary_sense.get("id"),
            pos=primary_sense.get("pos") or "",
            correct=correct,
            options=options,
            example=example,
        )

    def _distractors(self, pos: str, blocked: set[str], correct: str,
                     fallback_glosses: Iterable[tuple[str, str]]) -> list[str]:
        fallback = list(fallback_glosses)
        random.shuffle(fallback)

        def candidates():
            if self.dictionary and self.dictionary.available:
                for _ in range(8):
                    for row in self.dictionary.sample_rows(60):
                        for sense in _parse_translation(row["translation"] or "", ""):
                            yield sense.pos, sense.gloss_zh
            yield from fallback

        found: list[str] = []
        seen: set[str] = set()
        pos = normalize_pos(pos)
        for strict in (True, False):
            for sense_pos, translation in candidates():
                if strict and pos != normalize_pos(sense_pos):
                    continue
                gloss = short_gloss(translation)
                if not gloss:
                    continue
                key = norm_gloss(gloss)
                if key in seen or conflicts(gloss, blocked):
                    continue
                if strict and abs(len(gloss) - len(correct)) > max(8, len(correct)):
                    continue
                found.append(gloss)
                seen.add(key)
                blocked.update(forbidden_norms([gloss]))
                if len(found) >= 3:
                    return found
        return found


def _sense_for_sentence(usable: list[tuple[dict, str]], example: str | None, forms: list[str]) -> tuple[dict, str]:
    primary = next(((sense, gloss) for sense, gloss in usable if sense.get("is_primary")), usable[0])
    if not example or not forms:
        return primary
    guessed = guess_pos(example, forms)
    if not guessed:
        return primary
    for sense, gloss in usable:
        if pos_matches(sense.get("pos") or "", guessed):
            return sense, gloss
    return primary
