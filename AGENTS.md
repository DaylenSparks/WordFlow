# WordFlow（词流）开发与 AI 协作指南

> 本文件是所有开发者与 AI 助手（Codex、Antigravity、Cursor 等）进入本仓库的**第一入口**。
> 产品架构取舍与暂缓项见 [docs/DECISIONS.md](docs/DECISIONS.md)；Windows UI 视觉与布局规范见 [windows/DESIGN.md](windows/DESIGN.md)；Windows 操作手册见 [windows/使用说明.md](windows/使用说明.md)。

## 一分钟了解项目

WordFlow 是双端离线优先英语学习应用，仓库按平台拆分为两个独立应用目录：
- **`windows/`**：Windows 桌面端（Python 3.11+、PySide6、SQLite、FSRS-6、faster-whisper、ffmpeg、ECDICT），同时承载自托管同步与 MCP 服务入口。启动入口为 `cd windows && python -m wordflow`（`windows/wordflow/main.py` 创建 `AppContext` 与 `MainWindow`）。
- **`android/`**：Android 手机端（React + TypeScript + Vite + Capacitor），完整对齐 Windows 端核心学习功能与能力模型，构建产物通过 Capacitor 打包为 Android 原生工程。

- **分工边界**：WordFlow 负责**材料管理、原声切片与词义级长期进度**；口语陪练使用独立语音对话；AI 简报继续留在 Dot，不与口语练习混用。
- **三大核心计划入口**：**MP4 演讲**（`video_talk`，全文 + 完整句原声）、**MP3 对话**（`audio_dialogue`，支持短句 / 完整句 / 相邻句组三档可控切句粒度）与**截图提词**（`screenshot_vocab`，OCR 提取词汇，无语境标待确认）。文章、普通文件、旧 `decks` 与独立音频文件夹保留兼容入口。
- **核心模型**：**材料保有原句与原声，词义保有全局进度。** 同句中先后出现的两个 `bank` 可分别指向“河岸”与“银行”；跨计划用到同一词义时直接共享进度。**总熟词本**始终看全局，**计划词本**只展示本材料用到的词义与待确认位置。

## 改动前必须守住的红线

1. **区分三种身份，勿混用旧 `senses`**：
   - `words.id` 标识词头；`learning_senses.id`（稳定 UUID）标识长期学习义项；`usage_occurrences.id` 标识原句中的一次具体出现（带 `segment_id`、`char_start`、`char_end`）。
   - `Store.replace_senses()` 会整词删除再重插旧 `senses` 行——长期进度、出现位置和能力证据**只能**引用 `learning_senses.id`。编辑中文释义或用法说明必须原地更新；在总熟词本删除/归档一个义项时绝不能连带删除同拼写的其他义项或整词头。
2. **区分“词义确认”与“能力验证”**：
   - 确认用法只建立出现位置到 `learning_senses.id` 的绑定，新建义项的三项能力均从待验证开始；无语境截图（含横排多词裸词表）一律进入 `needs_confirmation`。
   - v6 升 v7 原地迁移前先备份 `.bak.db` 并在显式事务内校验；完整保留旧 `learning_states`、日志与计划，升级本身产生**零条**能力通过记录。旧计划打开时通过 `Importer.ensure_document_occurrences()` 从已有正文懒回填出现位置。
3. **v7 能力作答统一走 `Store.record_attempt()`**：
   - 实现位于 `wordflow/sense_store.py`。单事务内校验 `occurrence_id` 当前归属、`idempotency_key` 幂等去重/冲突检测、写入 `ability_events` 并更新 `ability_states(sense_id, ability)` 的独立 FSRS 调度。
   - 撤销只允许直接回滚该 `(sense_id, ability)` 的最后一条有效事件，释放原幂等键支持重答、扣回日统计，并重算 `verified` 以免复活已作废的通过资格；旧词头练习（`StudyService.answer()`）保留既有入口，勿与 v7 能力账本混写。
4. **按实际获得的帮助与音源计分**：
   - `listen`（只听声音能懂）必须先播音、隐藏原句与「编辑释义」、按需点「显示原句」；按**实际成功播放的音源**（`original` 或 `tts`）入账，揭句后答对记 `assisted`，播放失败禁止提交；专项验证必须凑齐 4 个互不冲突选项。
   - `speak`（聊天能独立说出）严格区分 `independent`、`prompted`、`imitated`、`unobserved`；课后 `independent` 必须带非空学习者原话且显式提供为空的 `prompt_given`，并核对 `coach_lesson` 课次与开课目标清单。
   - 总熟词本（`WordListPage("mastered")`）固定全局范围，不接入 `MainWindow.plan_filters`；语音陪练背景池分别取听懂池（原声优先）与独立说出池，`read`-only 词义不得混入语音对话背景词。
5. **保留材料来源与版本化切片**：
   - 媒体按原文件 SHA-256 去重；MP3 重切只写入 `clip_sets/<version>/`，校验全部 MP3 后原子切换 `active_clip_set.json` 并同事务更新数据库活动版本与片段映射（读取时兼容旧 `sentences_by_sentence/`）；在线补译同步写入活动切片目录。
   - 在线词义消歧默认关闭（`settings.py` 中 `ai_sense_disambiguate = "0"`），需同时满足 `ai_enabled`、`ai_consent`、`ai_material_consent` 与 `ai_sense_disambiguate` 才会执行；允许翻译或造句不会自动开启判义。后台任务一律使用独立 SQLite 连接。

## 按任务找入口

Windows 端源码路径相对 `windows/wordflow/`，测试路径相对 `windows/tests/`；Android 端位于 `android/src/`。先读命中的一行，再沿调用链扩展：

| 要改什么 | 先读哪里 | 优先验证 |
| --- | --- | --- |
| 数据库、v7 迁移、备份恢复 | `db.py`（v7 五表 DDL 与原子迁移）、`store.py`（连接/事务/旧词头）、`sense_store.py`（词义/证据/双词本/陪练池）、`backup.py`（备份与素材可用性检查） | `test_v7_sense_framework.py`、`test_backup.py` |
| 导入、OCR、按句判义 | `jobs.py` → `materials.py` / `importer.py`（含旧计划回填 `ensure_document_occurrences`）；`extract.py`（字符区间提取）、`context_pos.py`（按位置判词性）、`sense_matcher.py`、`image_material.py` | `test_v7_sense_framework.py`、`test_material_store.py`、`test_screenshot_workflow.py`、`test_import.py` |
| MP3 切句粒度、原声、阅读器 | `talk_clips.py`（转录与版本化重切）、`materials.py`（活动目录解析与重切事务）、`ui/reader.py`（点句播放与按出现位置点词）、`playback.py` | `test_talk_clips.py`、`test_material_media.py`、`test_material_reader_workspace.py` |
| 三能力验证、FSRS、双词本与范围 | `study.py`（出题与记分）、`srs.py`、`ui/study_widget.py`（盲听揭句与实际音源）、`ui/plans.py`（计划页与计划词本）、`ui/word_list.py`（总熟词本）、`ui/main_window.py`（活动计划范围） | `test_v7_sense_framework.py`、`test_srs.py`、`test_dashboard_plan.py`、`test_material_workflow.py`、`test_ui_smoke.py` |
| 口语陪练契约与 Page 适配 | `coach_contract.py`（`build_lesson` / `parse_lesson_result` / `preview_lesson_result` / `apply_lesson_result`）、`coach_page.py`、`page_transport.py`、`ui/coach_records.py` | `test_v7_sense_framework.py`、`test_coach_records.py`、`test_coach_page.py`、`test_page_transport.py` |

## 开发与验证命令（Windows PowerShell）

Windows 桌面端在 `windows/` 目录执行：

```powershell
cd windows

# 准备开发环境
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt

# 启动应用
.\.venv\Scripts\python.exe -m wordflow

# 1) 核心词义框架与跨计划验收
.\.venv\Scripts\python.exe -m pytest tests/test_v7_sense_framework.py

# 2) 界面冒烟与导航范围
.\.venv\Scripts\python.exe -m pytest tests/test_ui_smoke.py

# 3) 全量测试（本机桌面环境）
.\.venv\Scripts\python.exe -m pytest
```

Android 手机端在 `android/` 目录执行：

```powershell
cd android
npm install
npm run build
```

- `tests/conftest.py` 默认启用 `QT_QPA_PLATFORM=offscreen`；离屏测试通过不代表真实声卡、Windows OCR 语言包或本机 SAPI 语音必然可用：
  - `tests/test_listen.py::test_clip_player_reaches_active_device` 依赖 Qt Multimedia 与真实音频输出设备（缺素材目录或设备时会直接返回）；
  - `tests/test_deep.py::test_scanned_pdf_is_ocr_and_imported` 依赖真实 Windows OCR 语言包；
  - `tests/test_tts.py` 构造的是替身状态，验证真实朗读需在本机桌面实测。
- 手动测试导入或迁移时，请设置临时 `WORDFLOW_DATA` 并确认 `WORDFLOW_DB` 未指向个人正式库；数据路径由 `paths.py` 解析。打包入口为 `scripts/build.ps1`。
