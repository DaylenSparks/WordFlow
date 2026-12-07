"""后台任务用自己的数据库连接，避免和界面线程共用 SQLite。"""

from __future__ import annotations

from pathlib import Path

from wordflow.dictionary import Dictionary
from wordflow.importer import ImportResult, Importer, ScanReport
from wordflow.store import Store
from wordflow.study import StudyService


def scan_documents(db_path, dict_path, root, mode, options, worker, ocr_max_pages: int = 40):
    store = Store(Path(db_path))
    dictionary = Dictionary(Path(dict_path) if dict_path else None)
    try:
        importer = Importer(store, dictionary, options, ocr_max_pages=ocr_max_pages)
        return importer.scan(
            Path(root),
            mode,
            cancel=worker.cancelled,
            progress=lambda current, total, label: worker.progress.emit(current, total, label),
        )
    finally:
        store.close()
        dictionary.close()


def import_files(db_path, dict_path, paths, options, worker, ocr_max_pages: int = 40,
                 *, data_dir=None, retry_document_id=None, entry_kind=None, segmentation=None) -> ScanReport:
    store = Store(Path(db_path))
    dictionary = Dictionary(Path(dict_path) if dict_path else None)
    try:
        importer = Importer(store, dictionary, options, ocr_max_pages=ocr_max_pages)
        report = ScanReport()
        files = [Path(path) for path in paths]
        if data_dir is not None:
            from wordflow.materials import import_material_file, material_kind
        retry = store.get_material(retry_document_id) if retry_document_id is not None else None
        if retry_document_id is not None and retry is None:
            raise ValueError("找不到要补齐的学习素材。")
        batches = [(path,) for path in files]
        if data_dir is not None and not retry and len(files) > 1 and all(material_kind(path) == "image" for path in files):
            batches = [tuple(files)]
            report.grouped_paths = tuple(str(path) for path in files)
        total = len(batches)
        for index, batch in enumerate(batches, start=1):
            if worker.cancelled():
                report.cancelled = True
                break
            path = batch[0]
            label = f"{len(batch)} 张截图" if len(batch) > 1 else path.name
            worker.progress.emit(index, total, label)
            try:
                if data_dir is not None and (retry or material_kind(path)):
                    def progress(message):
                        worker.progress.emit(index - 1, total, f"{label} · {message}")

                    item = import_material_file(
                        importer, path, Path(data_dir), progress, worker.cancelled, retry,
                        entry_kind=entry_kind, segmentation=segmentation,
                        additional_images=batch[1:],
                    )
                    if len(batch) > 1:
                        item.path = label
                else:
                    item = importer.import_file(path)
                report.add(item)
            except Exception as exc:
                if not worker.cancelled():
                    report.add(ImportResult("failed", str(exc), path=label if len(batch) > 1 else str(path)))
            if worker.cancelled():
                report.cancelled = True
                break
        return report
    finally:
        store.close()
        dictionary.close()


def import_article_text(db_path, dict_path, title, text, tags, options):
    store = Store(Path(db_path))
    dictionary = Dictionary(Path(dict_path) if dict_path else None)
    try:
        return Importer(store, dictionary, options).import_article(title, text, tags)
    finally:
        store.close()
        dictionary.close()


def import_article_file(db_path, dict_path, path, options, ocr_max_pages: int = 40):
    store = Store(Path(db_path))
    dictionary = Dictionary(Path(dict_path) if dict_path else None)
    try:
        return Importer(store, dictionary, options, ocr_max_pages=ocr_max_pages).import_file(Path(path), kind="article")
    finally:
        store.close()
        dictionary.close()


def start_session(db_path, dict_path, kind: str, payload: dict, *, data_dir=None) -> dict:
    store = Store(Path(db_path))
    dictionary = Dictionary(Path(dict_path) if dict_path else None)
    try:
        service = StudyService(store, dictionary)
        if kind == "placement":
            return service.start_placement(**payload)
        if kind == "learn":
            return service.start_learn(**payload)
        if kind == "review":
            return service.start_review(**payload)
        if kind in {"verify_read", "verify_listen"}:
            ability = "read" if kind == "verify_read" else "listen"
            return service.start_ability_verification(
                ability=ability,
                data_dir=Path(data_dir) if data_dir else None,
                **payload,
            )
        raise ValueError(kind)
    finally:
        store.close()
        dictionary.close()
