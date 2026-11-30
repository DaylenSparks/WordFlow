# WordFlow（词流）

把自己的英文音视频、截图和文档变成学习材料的 Windows 本地桌面程序。支持 **MP4 演讲**、**MP3 对话（可控制切句粒度）** 和 **截图提词** 三种核心学习计划入口，按词义共享一份全局进度，分别验证看拼写、听声音和口语独立说出三种能力，并可导出陪练包接入独立语音聊天。

首页的「当前学习计划」可以切换计划，点「打开学习材料」即可接着读、听。新材料从「学习材料 → 导入素材」导入，计划内的待学、熟词与待确认词义在「词库与统计 → 计划词表」，全局已验证词义固定汇总在「词库与统计 → 总熟词本」。需要配置或更换 DeepSeek 等服务的密钥时，直接点侧栏「设置与 API Key」。

- 安装、操作与打包见 [使用说明.md](使用说明.md)
- 开发与 AI 协作入口见 [AGENTS.md](AGENTS.md)（架构取舍见 [docs/DECISIONS.md](docs/DECISIONS.md)，UI 约定见 [DESIGN.md](DESIGN.md)）
- 独立按英文句子剪辑 MP3 的工作流见 [TED 视频剪辑 Skill](skill/ted-video-to-sentence-clips/SKILL.md)

在 Windows 上安装 Python 3.11 或以上版本后，从仓库根目录运行：

```powershell
.\scripts\run.ps1
```

可选本地词典可通过 `.\scripts\fetch_dict.ps1` 下载。运行 `.\scripts\build.ps1` 可生成 `dist\WordFlow\WordFlow.exe`。

## 许可证

WordFlow 的原创代码和文档采用 [MIT 许可证](LICENSE)。第三方依赖、词典和语音识别模型遵循各自的许可证。
