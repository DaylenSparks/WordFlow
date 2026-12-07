"""WordFlow private MCP endpoint. Run with python -m wordflow.mcp_server."""
import argparse
import hmac
import inspect
import ipaddress
import json
import os
import re
import sqlite3
import sys
from datetime import timedelta
from functools import wraps
from typing import Annotated

import anyio
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from pydantic import BaseModel, ConfigDict, Field
from starlette.responses import JSONResponse

from wordflow import coach_contract as coach
from wordflow.dictionary import normalize_pos
from wordflow.paths import database_path
from wordflow.store import Store
from wordflow.timeutil import now_local

BUDGET = 8192
RULES = ("按总熟词本(global_known)优先选陪练目标，穿插在学本(studying)和少量生词本(new_words)词义。"
         "课包的 known_book_sample 是熟词样本，完整排课前请用 list_vocab(scope='global_known', filter='all') 翻页读取。"
         "headword 只表示词头熟悉，具体用法结合原句核对。语音提问的背景词取 known_listen_pool，"
         "要求主动说出的背景词取 known_speak_pool。词池不足时用基础英语过渡，池为空也可开课，无需先做看拼写或盲听。"
         "每轮带入 1–2 个目标，未验证或待复查时用简短例句示范，再换情境让学习者独立说出。"
         "刚在对话中练过 1 次的生词不要立刻调用 add_known_words 加入熟词本，请调用 add_studying_words 放入在学本累计练习次数；"
         "多次对话熟练或经我确认后再加入熟词本。不要朗读 ID、JSON 或词表。"
         "正式课次课后先调用 preview_lesson_result，核对后调用 commit_lesson_result，按回执报告结果。")


def encode(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def size(data):
    return len(encode(data).encode("utf-8"))


def fields(row, names, max_chars=240):
    result = {}
    for key in names.split():
        value = row.get(key)
        if isinstance(value, str) and len(value) > max_chars:
            value = value[:max_chars - 1] + "…"
        result[key] = value
    return result


def page(key, rows, offset, total, **extra):
    result = {**extra, key: [], "total": total, "has_more": True, "next_offset": offset}
    for row in rows:
        result[key].append(row)
        result["next_offset"] += 1
        if size(result) > BUDGET - 8:
            result[key].pop()
            result["next_offset"] -= 1
            break
    result["has_more"] = result["next_offset"] < total
    return result


def page_limits(limit, offset):
    if not 1 <= limit <= 100 or offset < 0:
        raise ValueError("limit 须为 1–100，offset 须为非负数。")


def lesson_view(snap):
    view = fields(snap, "lesson_id scene status needs_material_preparation request_id replayed commit_receipt")
    view.update(plan={"plan_id": snap["plan_id"], "title": snap["plan_title"][:180]}, instructions=RULES,
                targets=[fields(t, "sense_id lemma pos usage_en gloss_zh example_en translation_zh familiarity abilities", 300)
                         for t in snap["targets"]], has_more=False, pool_counts={})
    pools = {}
    for scope, key, columns in (
        ("listen", "known_listen_pool", "lemma pos gloss_zh audio_source"),
        ("speak", "known_speak_pool", "lemma pos gloss_zh"),
        ("known_book", "known_book_sample", "lemma pos gloss_zh record_type"),
    ):
        if key not in snap:
            continue
        pool = [fields(row, columns, 96) for row in snap[key]]
        view[key] = pool
        pools[scope] = pool
        total = snap.get("pool_counts", {}).get(scope, len(pool))
        view["pool_counts"][scope] = {"available": total, "returned": len(pool)}
        view["has_more"] |= total > len(pool)
    while size(view) > BUDGET - 16 and any(pools.values()):
        max(pools.values(), key=len).pop()
        view["has_more"] = True
    for scope, pool in pools.items():
        view["pool_counts"][scope]["returned"] = len(pool)
    # Extreme source text (including escaped control characters) or a long receipt.
    while size(view) > BUDGET:
        candidates = [(t, k) for t in view["targets"] for k in
                      ("example_en", "translation_zh", "usage_en", "gloss_zh", "lemma", "pos")
                      if len(t[k] or "") > 8]
        if not candidates:
            raise ValueError("该课快照超出传输预算。")
        row, key = max(candidates, key=lambda item: len(item[0][item[1]]))
        row[key] = row[key][:len(row[key]) // 2] + "…"
    return view


def plan_matches(store, query):
    return store._all(
        """SELECT d.id plan_id, d.title, coalesce(nullif(m.entry_kind,''), d.kind) entry_kind
           FROM documents d LEFT JOIN study_materials m ON m.document_id=d.id
           WHERE d.study_plan=1 AND instr(lower(d.title),lower(?))>0 ORDER BY d.updated_at DESC,d.id DESC""",
        (query.strip(),),
    )


class AmbiguousPlan(ValueError):
    def __init__(self, matches):
        self.result = page("candidates", [fields(r, "plan_id title") for r in matches[:20]], 0, len(matches),
                           error="ambiguous_plan", message="请确认具体计划名称或编号。")


def resolve_plan(store, plan_id, query):
    if plan_id is not None:
        if not store.is_study_plan(plan_id):
            raise coach.LessonError("plan_not_found", "未找到学习计划。")
        return plan_id
    if not query.strip():
        raise ValueError("请指定计划编号或名称，或明确选择全局。")
    matches = plan_matches(store, query)
    exact = [m for m in matches if m["title"].casefold() == query.strip().casefold()]
    matches = exact or matches
    if not matches:
        raise coach.LessonError("plan_not_found", "未找到学习计划。")
    if len(matches) > 1:
        raise AmbiguousPlan(matches)
    return matches[0]["plan_id"]


def list_plans(store, query: str = "", limit: int = 20, offset: int = 0):
    """列出匹配的学习计划、已绑定词义数和材料准备状态。"""
    page_limits(limit, offset)
    matches = plan_matches(store, query)
    rows = []
    for plan in matches[offset:offset + limit]:
        pid = plan["plan_id"]
        count = store._one(
            """SELECT count(DISTINCT o.sense_id) n FROM usage_occurrences o JOIN material_segments s
               ON s.id=o.segment_id WHERE o.document_id=? AND s.content_version=?""",
            (pid, store.latest_content_version(pid)))["n"]
        rows.append(dict(**fields(plan, "plan_id title entry_kind"), sense_count=count,
                         needs_material_preparation=coach.needs_material_preparation(store, pid)))
    return page("plans", rows, offset, len(matches), global_option={"scope": "global", "title": "全局复习"})


def start_lesson(store, scope: str = "plan", plan_id: int | None = None, plan_query: str = "",
                 scene: str = "", request_id: str = "", target_limit: int = 2, listen_limit: int = 60,
                 speak_limit: int = 40, target_sense_ids: list[str] | None = None):
    """生成并保存语音课包。排课先读取总熟词本。自动选目标时优先从熟词取词，对话背景词按听懂与能说能力池取用。
    每次新课提供唯一 request_id，网络重试沿用。遇 ambiguous_plan 先询问。"""
    if scope == "plan":
        plan_id = resolve_plan(store, plan_id, plan_query)
    elif scope != "global" or plan_id is not None or plan_query.strip():
        raise ValueError("scope 须为 plan 或 global，global 不接受计划参数。")
    snap = coach.start_remote_lesson(store, plan_id, scene=scene, request_id=request_id, target_limit=target_limit,
                                     listen_limit=listen_limit, speak_limit=speak_limit, target_sense_ids=target_sense_ids)
    return lesson_view(snap)


def get_lesson(store, lesson_id: str):
    """恢复课包、状态及结课回执。"""
    return lesson_view(coach.get_remote_lesson(store, lesson_id))


def preview_lesson_result(store, lesson_id: str, observations: list[dict]):
    """核对观察。每项含 round（正整数）、sense_id、result、utterance、prompt_given。
    result 可为 independent/prompted/imitated/fail/unobserved；独立须有实际英文原话且 prompt_given 为空字符串。"""
    return coach.preview_remote_lesson_result(store, lesson_id, observations)


def commit_lesson_result(store, lesson_id: str, observations: list[dict], notes: str = ""):
    """提交预览核对过的 observations 和笔记。遇冲突或需核对项整批拒绝。重试请原样发送。"""
    return coach.commit_remote_lesson_result(store, lesson_id, observations, notes=notes)


class KnownSenseInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sense_id: str = Field(default="", max_length=64, description="已有词义的 ID。提供时不再填写其他字段。")
    lemma: str = Field(default="", max_length=64, description="英文词头，例如 apple。")
    gloss_zh: str = Field(default="", max_length=240, description="具体中文释义。创建词义时必填。")
    pos: str = Field(default="", max_length=32, description="可选词性，例如 n 或 adj。")


def _resolve_sense_inputs(store, items: list[KnownSenseInput]) -> list[tuple[str, str]]:
    senses: list[tuple[str, str]] = []
    for index, item in enumerate(items, 1):
        sense_id = item.sense_id.strip()
        lemma = item.lemma.strip().lower().replace("’", "'")
        gloss = " ".join(item.gloss_zh.split())
        pos = normalize_pos(item.pos)
        if sense_id:
            if lemma or gloss or pos:
                raise ValueError(f"第 {index} 项提供 sense_id 时，请省略其他字段。")
            sense = store.get_learning_sense(sense_id)
            if not sense or sense["archived"]:
                raise ValueError(f"第 {index} 项的词义不存在或已归档。")
            senses.append((sense["id"], sense["lemma"]))
            continue

        if not re.fullmatch(r"[a-z]+(?:['-][a-z]+)*", lemma):
            raise ValueError(f"第 {index} 项请提供有效的英文词头或 sense_id。")
        word = store.get_word_by_lemma(lemma)
        candidates = [
            sense for sense in (store.learning_senses_of(word["id"]) if word else [])
            if (not gloss or " ".join(sense["gloss_zh"].split()).casefold() == gloss.casefold())
            and (not pos or not sense["pos"] or normalize_pos(sense["pos"]) == pos)
        ]
        if len(candidates) > 1 or (not candidates and not gloss):
            raise ValueError(f"第 {index} 项（{lemma}）的词义未确定，请提供具体中文释义或 sense_id。")
        if candidates:
            sense = candidates[0]
        else:
            word_id = word["id"] if word else store.ensure_word(lemma, lemma, None)
            sense = store.create_learning_sense(word_id, pos=pos, gloss_zh=gloss)
        senses.append((sense["id"], lemma))
    return senses


def add_known_words(store, items: Annotated[list[KnownSenseInput], Field(min_length=1, max_length=50)]):
    """按用户明确要求批量加入总熟词本，标记为自认（同时从生词本与在学本移除）。可提交 sense_id，或提交 lemma 和具体释义。
    只填 lemma 时须能匹配唯一已有词义。词义不明确时先问用户。查询结果用 list_vocab(scope="global_known")。"""
    with store.tx():
        senses = _resolve_sense_inputs(store, items)
        added = store.mark_senses_known([sid for sid, _ in senses])
        result = {"added": sum(added), "items": [
            {"sense_id": sid, "lemma": lemma, "added": is_new}
            for (sid, lemma), is_new in zip(senses, added)
        ]}
        if size(result) > BUDGET:
            raise ValueError("添加回执超出传输预算，请减少本次词数。")
    return result


def add_studying_words(
    store,
    items: Annotated[list[KnownSenseInput], Field(min_length=1, max_length=50)],
    notes: str = "",
):
    """将对话中练过但尚未熟练的生词放入「在学本」（介于生词本与熟词本之间），累计练习次数并移出生词本，不加入熟词本。
    查询在学本用 list_vocab(scope="studying")。"""
    if len(notes or "") > 500:
        raise ValueError("notes 最多 500 字。")
    with store.tx():
        senses = _resolve_sense_inputs(store, items)
        receipts = store.mark_senses_studying([sid for sid, _ in senses], notes=notes, increment=True)
        result = {
            "added": sum(1 for r in receipts if r["added"]),
            "updated": sum(1 for r in receipts if not r["added"]),
            "items": [
                {
                    "sense_id": sid,
                    "lemma": lemma,
                    "added": r["added"],
                    "practice_count": r["practice_count"],
                }
                for (sid, lemma), r in zip(senses, receipts)
            ],
        }
        if size(result) > BUDGET:
            raise ValueError("添加回执超出传输预算，请减少本次词数。")
    return result


def list_vocab(store, scope: str = "global_verified", plan_id: int | None = None, plan_query: str = "",
               filter: str = "all", query: str = "", limit: int = 40, offset: int = 0):
    """分页查词本。
    - global_known：总熟词本，all 包含已验证词义、自认词义、按词头标记的熟词。
      record_type=headword 的记录没有 sense_id，开课指定词义时须从计划词本核对具体用法。
    - global_verified：仅查已验证词义。
    - studying：在学本（已对话/练习接触过、尚未加入熟词本的过渡集合，支持可选 plan_id/plan_query）。
    - new_words：生词本（学习计划全部词义扣除总熟词本与在学本后剩下的生词，支持可选 plan_id/plan_query）。
    - plan：计划词本（支持 all/to_learn/studying/verified/needs_confirmation）。继续翻页用 next_offset。"""
    page_limits(limit, offset)
    if scope in ("global_known", "global_verified"):
        if plan_id is not None or plan_query or filter not in (
            "all", "read", "listen", "listen_original", "listen_tts", "speak", "needs_review"
        ):
            raise ValueError("全局熟词本不接受计划参数，请检查能力筛选。")
        rows, total = store.list_verified_senses(query=query, ability_filter=filter, limit=limit, offset=offset,
                                                include_manual=scope == "global_known",
                                                include_headwords=scope == "global_known")
    elif scope == "studying":
        pid = resolve_plan(store, plan_id, plan_query) if (plan_id is not None or plan_query.strip()) else None
        rows, total = store.list_studying_senses(query=query, document_id=pid, limit=limit, offset=offset)
    elif scope == "new_words":
        pid = resolve_plan(store, plan_id, plan_query) if (plan_id is not None or plan_query.strip()) else None
        rows, total = store.list_new_word_senses(query=query, document_id=pid, limit=limit, offset=offset)
    elif scope == "plan":
        pid = resolve_plan(store, plan_id, plan_query)
        groups = ("verified", "to_learn", "needs_confirmation")
        if filter == "studying":
            rows, total = store.list_studying_senses(query=query, document_id=pid, limit=limit, offset=offset)
        else:
            if filter != "all" and filter not in groups:
                raise ValueError("未知计划词本分组。")
            book = store.plan_sense_book(pid)
            matches = []
            for group in groups if filter == "all" else (filter,):
                for row in book[group]:
                    item = {**row, "group": group}
                    if group == "needs_confirmation":
                        item.update(occurrence_id=row["id"], sample_sentence=row["sentence"])
                    if any(query.casefold() in (item.get(k) or "").casefold() for k in ("lemma", "gloss_zh", "usage_en")):
                        matches.append(item)
            rows, total = matches[offset:offset + limit], len(matches)
    else:
        raise ValueError("未知词本范围。")
    items = []
    for row in rows:
        item = fields(row, "sense_id lemma pos gloss_zh usage_en")
        item.update({k: row[k] for k in ("group", "occurrence_id") if k in row})
        if row.get("abilities"):
            item["verified"] = [k for k, v in row["abilities"].items() if v["verified"]]
        if scope == "global_known":
            item["manual_added"] = bool(row["manual_added_at"])
            item["record_type"] = "sense" if row["sense_id"] else "headword"
        if scope == "studying" or (scope == "plan" and filter == "studying"):
            item["practice_count"] = int(row.get("practice_count") or 1)
            if row.get("studying_notes"):
                item["notes"] = str(row["studying_notes"])[:160]
            if row.get("last_practiced_at"):
                item["last_practiced_at"] = row["last_practiced_at"]
        items.append(item)
    return page("items", items, offset, total)


def get_examples(store, sense_id: str, plan_id: int | None = None, limit: int = 5):
    """返回该词义在当前材料版本中的原句、译文与字符位置。可限定计划。"""
    page_limits(limit, 0)
    if plan_id is not None:
        resolve_plan(store, plan_id, "")
    rows = coach.remote_examples(store, sense_id, plan_id, limit + 1)
    items = [fields(row, "occurrence_id document_id char_start char_end sentence translation", 600) for row in rows[:limit]]
    result = page("examples", items, 0, len(rows))
    del result["total"], result["next_offset"]
    return result


def get_progress(store, plan_id: int | None = None, plan_query: str = ""):
    """查看全局或计划的三能力已验证/到期数、连续学习天数及最近七天的活动。"""
    if plan_id is not None or plan_query.strip():
        plan_id = resolve_plan(store, plan_id, plan_query)
    summary = store.ability_due_summary(plan_id)
    days = set(store.activity_days(plan_id))
    rows = store._all(
        """SELECT DISTINCT day FROM ability_events e WHERE undone=0 AND invalidated=0 AND outcome!='unobserved'
           AND (? IS NULL OR EXISTS (SELECT 1 FROM usage_occurrences o JOIN material_segments s ON s.id=o.segment_id
               WHERE o.document_id=? AND o.sense_id=e.sense_id AND s.content_version=?))""",
        (plan_id, plan_id, store.latest_content_version(plan_id) if plan_id is not None else 0))
    days.update(r["day"] for r in rows)
    today = now_local().date()
    cursor = today if today.isoformat() in days else today - timedelta(days=1)
    streak = 0
    while cursor.isoformat() in days:
        streak += 1
        cursor -= timedelta(days=1)
    return dict(plan_id=plan_id, ability_due_summary=summary, verified_senses_global=summary["verified_senses_global"],
                streak=streak, recent_activity_days=sorted(d for d in days if (today-timedelta(days=6)).isoformat() <= d <= today.isoformat()))


TOOLS = (list_plans, start_lesson, get_lesson, preview_lesson_result, commit_lesson_result,
         list_vocab, add_studying_words, add_known_words, get_examples, get_progress)
WRITES = (start_lesson, commit_lesson_result, add_studying_words, add_known_words)


def _invoke(func, read_only, kwargs):
    if read_only and func in WRITES:
        return {"error": "read_only", "message": "服务当前为只读。"}
    try:
        store = Store.open_existing(database_path())
        try:
            if func not in WRITES:
                store.conn.execute("PRAGMA query_only=ON")
                store.conn.execute("BEGIN")
            return func(store, **kwargs)
        finally:
            store.close()
    except AmbiguousPlan as exc:
        return exc.result
    except (FileNotFoundError, ValueError) as exc:
        return {"error": getattr(exc, "code", "invalid_request"), "message": str(exc)}
    except sqlite3.OperationalError as exc:
        if getattr(exc, "sqlite_errorcode", 0) & 255 in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
            return {"error": "db_busy", "retryable": True, "message": "数据库正忙，请使用相同参数重试。"}
        raise


def _tool_handler(func, read_only):
    @wraps(func)
    async def handler(**kwargs):
        result = await anyio.to_thread.run_sync(_invoke, func, read_only, kwargs)
        if size(result) > BUDGET:
            raise ValueError("工具输出超出 8 KiB。")
        return encode(result)

    signature = inspect.signature(func)
    handler.__signature__ = signature.replace(parameters=list(signature.parameters.values())[1:])
    return handler


def create_server(*, read_only=False, host="127.0.0.1", port=8765):
    server = FastMCP("WordFlow", instructions=RULES, host=host, port=port, stateless_http=True)
    for func in TOOLS:
        server.tool(annotations=ToolAnnotations(readOnlyHint=func not in WRITES, destructiveHint=False,
                                               openWorldHint=False))(_tool_handler(func, read_only))
    return server


class BearerAuth:
    def __init__(self, app, token):
        self.app = app
        self.expected = ("Bearer " + token).encode("utf-8")

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            values = [v for k, v in scope["headers"] if k.lower() == b"authorization"]
            if len(values) != 1 or not hmac.compare_digest(values[0], self.expected):
                response = JSONResponse({"error": "unauthorized"}, status_code=401, headers={"WWW-Authenticate": "Bearer"})
                return await response(scope, receive, send)
        return await self.app(scope, receive, send)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--transport", choices=("stdio", "streamable-http"), default="stdio")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--token", default=os.getenv("WORDFLOW_MCP_TOKEN", ""))
    parser.add_argument("--read-only", action="store_true")
    args = parser.parse_args()
    server = create_server(read_only=args.read_only, host=args.host, port=args.port)
    if args.transport == "stdio":
        server.run(transport="stdio")
        return
    import uvicorn
    if not args.token:
        try:
            loopback = ipaddress.ip_address(args.host).is_loopback
        except ValueError:
            loopback = args.host == "localhost"
        if not loopback:
            parser.error("非回环地址必须配置 Bearer Token。")
        print("未设置 Token，本机回环上的调用者可访问服务。", file=sys.stderr)
    app = server.streamable_http_app()
    if args.token:
        app = BearerAuth(app, args.token)
    uvicorn.run(app, host=args.host, port=args.port, access_log=False, proxy_headers=False)


if __name__ == "__main__":
    main()
