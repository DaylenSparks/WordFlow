"""将同一素材的正文、版本化句子音频与学习计划关联起来。"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from PySide6.QtCore import QLockFile

from wordflow.ai import material_client_from_settings
from wordflow.constants import (
    ENTRY_AUDIO_DIALOGUE,
    ENTRY_SCREENSHOT_VOCAB,
    ENTRY_VIDEO_TALK,
    MP3_GRANULARITY_SENTENCE,
)
from wordflow.image_material import IMAGE_EXTENSIONS, classify_ocr_lines, enrich_image, prepare_image
from wordflow.ocr import OCRUnavailable
from wordflow.settings import Settings
from wordflow.talk_clips import (
    AUDIO_EXTENSIONS,
    MEDIA_EXTENSIONS,
    SegmentationConfig,
    enrich_material_talk,
    prepare_material_talk,
    resegment_material_talk,
)


def material_kind(path: Path) -> str | None:
    suffix = path.suffix.lower()
    if suffix in MEDIA_EXTENSIONS:
        return "media"
    if suffix in IMAGE_EXTENSIONS:
        return "image"
    return None


def entry_kind_for_path(path: Path, preferred: str | None = None) -> str | None:
    if preferred in {ENTRY_VIDEO_TALK, ENTRY_AUDIO_DIALOGUE, ENTRY_SCREENSHOT_VOCAB}:
        return preferred
    suffix = Path(path).suffix.lower()
    if suffix in IMAGE_EXTENSIONS:
        return ENTRY_SCREENSHOT_VOCAB
    if suffix in AUDIO_EXTENSIONS:
        return ENTRY_AUDIO_DIALOGUE
    if suffix in MEDIA_EXTENSIONS:
        return ENTRY_VIDEO_TALK
    return None


def material_folder(data_dir: Path, pack_path: str) -> Path:
    path = (data_dir / pack_path).resolve()
    root = (data_dir / "materials").resolve()
    if path == root or not path.is_relative_to(root):
        raise ValueError("素材目录不在词流的数据目录中。")
    return path


def active_clip_info(folder: Path) -> dict | None:
    pointer = Path(folder) / "active_clip_set.json"
    if not pointer.is_file():
        return None
    try:
        data = json.loads(pointer.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("clip_dir"), str):
            return data
    except (OSError, ValueError):
        return None
    return None


def active_clip_dir(folder: Path, version_id: str | None = None) -> Path:
    folder = Path(folder)
    if version_id is not None:
        return folder / "clip_sets" / version_id if version_id else folder / "sentences_by_sentence"
    info = active_clip_info(folder)
    if info:
        candidate = folder / info["clip_dir"]
        if candidate.is_dir():
            return candidate
    return folder / "sentences_by_sentence"


def active_clip_version(folder: Path) -> str:
    info = active_clip_info(folder)
    return str(info.get("version") or "") if info else ""


def has_media_source_cache(folder: Path) -> bool:
    wav = folder / "talk.wav"
    if wav.is_file() and wav.stat().st_size:
        return True
    try:
        manifest = json.loads((folder / "output" / "material_talk.json").read_text(encoding="utf-8"))
        spans = manifest["spans"]
        if not isinstance(spans, list) or not spans:
            return False
        clips = active_clip_dir(folder)
        return all((clips / f"{n:03d}.mp3").stat().st_size > 0 for n in range(1, len(spans) + 1))
    except (OSError, ValueError, KeyError, TypeError):
        return False


def sentence_rows(folder: Path, version_id: str | None = None) -> list[dict]:
    clip_dir = active_clip_dir(folder, version_id)
    try:
        rows = json.loads((clip_dir / "index.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    if not isinstance(rows, list):
        return []
    return [row for row in rows if isinstance(row, dict) and isinstance(row.get("text"), str)]


def source_fingerprint(path: Path, cancelled) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        while block := source.read(1024 * 1024):
            if cancelled():
                raise InterruptedError("已取消。")
            digest.update(block)
    return digest.hexdigest()


def _segments_from_clips(rows: list[dict], *, default_audio_source: str = "original") -> list[dict]:
    segments: list[dict] = []
    for index, row in enumerate(rows):
        segments.append(
            {
                "seq": index,
                "text": row["text"],
                "translation": row.get("translation") or "",
                "segment_kind": row.get("segment_kind") or "sentence",
                "start_sec": row.get("start"),
                "end_sec": row.get("end"),
                "audio_source": row.get("audio_source") or default_audio_source,
                "clip_id": str(row.get("id") or "") or None,
            }
        )
    return segments


def import_material_file(
    importer,
    path,
    data_dir,
    report,
    cancelled,
    retry=None,
    *,
    entry_kind: str | None = None,
    segmentation: SegmentationConfig | dict | None = None,
    additional_images: tuple[Path, ...] = (),
):
    store = importer.store
    path = Path(path)
    image_sources: list[tuple[Path, str]] = []
    if additional_images:
        paths = (path, *additional_images)
        for image in paths:
            if material_kind(image) != "image":
                raise ValueError(f"{image.name} 不是支持的图片格式。")
            try:
                image_sources.append((image, source_fingerprint(image, cancelled)))
            except OSError as exc:
                raise ValueError(f"无法读取截图 {image.name}。{exc}") from exc
        hashes = ":".join(digest for _, digest in image_sources)
        fingerprint = hashlib.sha256(f"wordflow:screenshot-batch:v1:{hashes}".encode("ascii")).hexdigest()
        kind, resolved_entry = "image", ENTRY_SCREENSHOT_VOCAB
    elif retry:
        fingerprint, kind = retry["fingerprint"], retry["material_kind"]
        resolved_entry = retry.get("entry_kind") or entry_kind_for_path(path, entry_kind) or (
            ENTRY_SCREENSHOT_VOCAB if kind == "image" else ENTRY_VIDEO_TALK
        )
        if path.is_file() and source_fingerprint(path, cancelled) != fingerprint:
            raise ValueError("这个文件的内容与计划中的原素材不同。请选择原文件，或把新文件作为新素材导入。")
    else:
        kind = material_kind(path)
        resolved_entry = entry_kind_for_path(path, entry_kind) or (
            ENTRY_SCREENSHOT_VOCAB if kind == "image" else ENTRY_VIDEO_TALK
        )
        fingerprint = source_fingerprint(path, cancelled)
    existing = retry or store.find_material(fingerprint)
    pack_path = existing["pack_path"] if existing else f"materials/{fingerprint}"
    folder = material_folder(data_dir, pack_path)
    folder.mkdir(parents=True, exist_ok=True)
    lock = QLockFile(str(folder / "import.lock"))
    lock.setStaleLockTime(0)
    if not lock.tryLock(0):
        raise RuntimeError("这份素材正在另一项导入任务中处理。")
    try:
        settings = Settings(store)
        seg_cfg: SegmentationConfig | None = None
        if isinstance(segmentation, SegmentationConfig):
            seg_cfg = segmentation
        elif isinstance(segmentation, dict) and segmentation:
            seg_cfg = SegmentationConfig.from_dict(segmentation)
        elif resolved_entry == ENTRY_AUDIO_DIALOGUE and not existing:
            default_granularity = settings.get("mp3_granularity", MP3_GRANULARITY_SENTENCE)
            if default_granularity != MP3_GRANULARITY_SENTENCE:
                seg_cfg = SegmentationConfig.preset(default_granularity)

        clip_version = ""
        material_segments: list[dict] | None = None
        if kind == "image":
            if existing:
                text = store.get_document(existing["document_id"])["content"]
            elif image_sources:
                texts = []
                for number, (image, digest) in enumerate(image_sources, 1):
                    if cancelled():
                        raise InterruptedError("已取消。")
                    report(f"正在识别第 {number} / {len(image_sources)} 张截图：{image.name}")
                    try:
                        texts.append(prepare_image(image, folder / "screenshots" / digest))
                    except (OSError, ValueError, OCRUnavailable) as exc:
                        raise ValueError(f"{image.name}：{exc}") from exc
                text = "\n".join(texts)
            else:
                report("正在本机识别截图中的英文。")
                text = prepare_image(path, folder)
            if cancelled():
                raise InterruptedError("已取消。")
            if image_sources:
                sources = [{"path": str(image.resolve()), "sha256": digest} for image, digest in image_sources]
                (folder / "screenshots.json").write_text(json.dumps(sources, ensure_ascii=False, indent=2), encoding="utf-8")
            material_segments = classify_ocr_lines(text)
        else:
            local = prepare_material_talk(
                path,
                folder,
                settings.get("talk_model", "small"),
                data_dir / "models",
                progress=report,
                cancelled=cancelled,
                segmentation=seg_cfg,
            )
            text = local.full_text
            clip_version = local.clip_version or active_clip_version(folder)
            material_segments = _segments_from_clips(sentence_rows(folder, clip_version), default_audio_source="original")
        title = f"截图 {fingerprint[:8]}" if path.parent == data_dir / "screenshots" else path.stem
        if image_sources:
            title = f"{title} 等 {len(image_sources)} 张截图"
        ai_client = None
        if settings.flag("ai_sense_disambiguate"):
            try:
                ai_client = material_client_from_settings(Settings(store))
            except Exception:
                ai_client = None
        result = importer.import_material(
            title,
            text,
            fingerprint,
            path if not image_sources and path.is_file() else None,
            kind,
            pack_path,
            entry_kind=resolved_entry,
            segmentation=seg_cfg.to_dict() if seg_cfg else None,
            active_clip_version=clip_version,
            segments=material_segments,
            ai_client=ai_client,
        )
        if not result.document_id:
            return result
        try:
            if cancelled():
                raise InterruptedError("已取消。")
            client = material_client_from_settings(Settings(store))
            if kind == "image":
                words = store.document_words(result.document_id)
                targets = [row["lemma"] for row in words if row["status"] != "mastered"]
                if not targets:
                    targets = [row["lemma"] for row in words]
                known, _ = store.list_words(statuses=("mastered",), limit=32)
                note = enrich_image(
                    folder,
                    targets,
                    [row["lemma"] for row in known],
                    client,
                    settings,
                    progress=report,
                    cancelled=cancelled,
                )
            else:
                talk = local
                if client and local.pending_translations:
                    talk = enrich_material_talk(folder, client, progress=report, cancelled=cancelled)
                note = talk.warning
                if talk.pending_translations and not client:
                    note = f"{note} 有 {talk.pending_translations} 句待译，可启用在线助手的素材自动处理后补齐。".strip()
            result.message = "已关联学习计划。" + (note or "")
        except Exception as exc:
            result.message = f"本地学习计划已保存，可在计划中补齐素材。{exc}"
        return result
    finally:
        lock.unlock()


def resegment_plan_audio(
    store,
    document_id: int,
    data_dir: Path,
    config: SegmentationConfig,
    *,
    source_override: Path | None = None,
    client=None,
    progress=None,
    cancelled=None,
) -> dict:
    """按新粒度重切 MP3 对话并原子切换活动版本，不丢失原有词义确认与能力进度。"""
    material = store.get_material(document_id)
    if not material:
        raise ValueError("这份计划没有关联的音视频素材。")
    folder = material_folder(Path(data_dir), material["pack_path"])
    source = source_override or (Path(material["source_path"]) if material.get("source_path") else None)
    lock = QLockFile(str(folder / "import.lock"))
    lock.setStaleLockTime(0)
    if not lock.tryLock(0):
        raise RuntimeError("这份素材正在另一项任务中处理。")
    try:
        talk = resegment_material_talk(
            folder,
            config,
            source=source,
            client=client,
            progress=progress,
            cancelled=cancelled,
        )
        # 在同一事务内更新活动版本指针与片段映射；若原段被拆成多段且任一新段不含完整原段，则清空 clip_id 由听测按目标词精确匹配
        new_rows = sentence_rows(folder, talk.clip_version)
        existing_segs = store.document_segments(document_id)
        with store.tx():
            store.update_material_config(
                document_id,
                entry_kind=material.get("entry_kind") or ENTRY_AUDIO_DIALOGUE,
                segmentation=config.to_dict(),
                active_clip_version=talk.clip_version,
            )
            if existing_segs and new_rows:
                for seg in existing_segs:
                    matched_clip = _match_clip_for_segment(seg, new_rows)
                    store.conn.execute(
                        "UPDATE material_segments SET clip_id = ?, audio_source = ? WHERE id = ?",
                        (matched_clip, "original" if matched_clip else "none", seg["id"]),
                    )
        return {
            "document_id": document_id,
            "clip_version": talk.clip_version,
            "clips": talk.clips,
            "warning": talk.warning,
        }
    finally:
        lock.unlock()


def _match_clip_for_segment(seg: dict, clips: list[dict]) -> str | None:
    """只有当单个新片段完整覆盖该段文本时才直接绑定 clip_id，避免一段拆成两句后播错词。"""
    seg_text = " ".join((seg.get("text") or "").lower().split())
    if seg_text:
        for row in clips:
            clip_text = " ".join((row.get("text") or "").lower().split())
            if seg_text in clip_text:
                return str(row.get("id") or "")
    s_start = seg.get("start_sec")
    s_end = seg.get("end_sec")
    if s_start is not None and s_end is not None:
        covering = [
            row
            for row in clips
            if row.get("start") is not None
            and row.get("end") is not None
            and float(row["start"]) <= float(s_start) + 0.15
            and float(row["end"]) >= float(s_end) - 0.15
        ]
        if len(covering) == 1:
            return str(covering[0].get("id") or "")
    return None
