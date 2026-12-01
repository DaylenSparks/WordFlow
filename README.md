# WordFlow（词流）

把自己的英文音视频、截图和文档变成学习材料的双端离线优先英语学习应用。支持 **MP4 演讲**、**MP3 对话（可控制切句粒度）**、**截图提词** 和 **文本计划**，按词义共享一份全局进度，分别验证看拼写、听声音和口语独立说出三种能力，并可导出陪练包接入独立语音聊天及通过自托管服务在多端间同步。

## 仓库目录结构

- **`windows/`**：Windows 桌面端（Python 3.11+、PySide6、SQLite、FSRS-6、faster-whisper、ffmpeg、ECDICT），同时承载自托管同步与 MCP 服务入口。
  - 操作与打包手册见 [windows/使用说明.md](windows/使用说明.md)
  - Windows 桌面界面规范见 [windows/DESIGN.md](windows/DESIGN.md)
- **`android/`**：Android 手机端（React + TypeScript + Vite + Capacitor），完整覆盖 Windows 端的学习计划、材料阅读与原声跟读、三能力练习与摸底、三词本与计划词表、学习统计、口语陪练、模型接入与云同步设置，可直接打包为 Android APK，并支持在 Windows 浏览器中本地预览与调试。
- **`docs/`**：跨端共享文档，包括 [架构决策记录](docs/DECISIONS.md)、[自托管云同步](docs/CLOUD_SYNC.md) 与 [手机插件接入](docs/MCP_CHATGPT_VOICE.md)。
- **`skill/`**：独立按英文句子剪辑 MP3 的工作流，见 [TED 视频剪辑 Skill](skill/ted-video-to-sentence-clips/SKILL.md)。
- **开发与 AI 协作入口**：见 [AGENTS.md](AGENTS.md)。

## 快速启动

### Windows 桌面端

在 Windows 上安装 Python 3.11 或以上版本后，进入 `windows/` 目录运行：

```powershell
cd windows
.\scripts\run.ps1
```

可选本地词典可通过 `.\scripts\fetch_dict.ps1` 下载。运行 `.\scripts\build.ps1` 可生成 `windows\dist\WordFlow\WordFlow.exe`。

### Android 手机端

安装 Node.js 20+ 后，进入 `android/` 目录：

```powershell
cd android
npm install
npm run dev      # 本地预览与界面调试
npm run build    # 构建生产包（随后可通过 npx cap sync android 同步到原生 Android 工程）
```

## 许可证

WordFlow 的原创代码和文档采用 [MIT 许可证](LICENSE)。第三方依赖、词典和语音识别模型遵循各自的许可证。
