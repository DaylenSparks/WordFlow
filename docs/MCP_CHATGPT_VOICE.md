# 在 ChatGPT Live 里练习 WordFlow 计划

WordFlow 提供词义、例句和学习进度，ChatGPT Live 负责说和听。电脑需保持开机，并运行 MCP 服务或由隧道启动它。连接后，调用者可以读取这一个学习库，开课时会传出精选词义和原句，结课时会将指定的学习者英文原话写入本机。

## 本机启动

在 `windows/` 目录执行。首次体验可先将 WORDFLOW_DATA 和 WORDFLOW_DB 指向自己的测试目录及其中的 wordflow.db，用桌面端初始化并导入一个计划。服务仅打开已有 v7 库。旧计划显示 needs_material_preparation 时，在桌面端打开该计划完成回填，再以新的 request_id 开课。

~~~powershell
cd windows
.\.venv\Scripts\python.exe -m pip install -r requirements-mcp.txt
.\scripts\run_mcp.ps1 -Transport streamable-http -Port 8765 -ReadOnly
~~~

本地地址为 http://127.0.0.1:8765/mcp。只读模式可查计划、熟词和已有课次。需要开课、提交结果或添加熟词时，Ctrl+C 停止服务，去掉 `-ReadOnly` 后重启。HTTP 支持 WORDFLOW_MCP_TOKEN 环境变量或 -Token 参数，客户端在 Authorization 请求头发送 Bearer 加空格和令牌。建议用凭据管理器注入环境变量；裸令牌出现在命令行时可能被历史记录或进程列表记录。无令牌仅允许绑定本机回环，本机其他进程也能访问。

本地 stdio 客户端可使用下列配置。将 cwd 或启动目录设成 `windows/` 目录，也可以像示例一样指定 PYTHONPATH。客户端负责启动子进程，标准输出专用于 MCP。

~~~json
{
  "mcpServers": {
    "wordflow": {
      "command": "D:\\github\\WordFlow\\windows\\.venv\\Scripts\\python.exe",
      "args": ["-m", "wordflow.mcp_server", "--transport", "stdio"],
      "env": {"PYTHONPATH": "D:\\github\\WordFlow\\windows"}
    }
  }
}
~~~

## 用私有隧道连接网页和手机

1. 在 OpenAI Platform 的 tunnel settings 创建或选择隧道，关联实际使用的 ChatGPT 工作区。创建需要 Tunnels Read + Manage，运行需要 Read + Use，工作区还须允许安装私有插件。使用官方发布的 tunnel-client，在本机安全配置运行所需的 CONTROL_PLANE_API_KEY。[官方隧道指南](https://developers.openai.com/api/docs/guides/secure-mcp-tunnels)
2. **个人单用户测试优先选 stdio。** 在 `windows/` 目录运行以下命令，把示例 ID 换成自己的。这个配置让隧道直接启动本机服务。只给可信账号使用该隧道与插件；共享给他人也会给对方访问同一学习库的权限。

~~~powershell
cd windows
$env:PYTHONPATH = (Get-Location).Path
tunnel-client help quickstart
tunnel-client init --sample sample_mcp_stdio_local --profile wordflow --tunnel-id tunnel_YOUR_ID --mcp-command "D:\github\WordFlow\windows\.venv\Scripts\python.exe -m wordflow.mcp_server"
tunnel-client doctor --profile wordflow --explain
tunnel-client run --profile wordflow
~~~

3. 在 ChatGPT 网页的 Plugins 中添加 custom MCP server，Connection 选 Tunnel，选择同一隧道，创建并安装私有插件。上述 stdio 服务没有终端用户 OAuth，单用户测试可选择无应用层认证。先在网页调用 list_plans，核对一个只有测试库才有的计划名称，再在手机使用同一账号与工作区，开启 **Live 语音**并点名 WordFlow。部分写操作需要在屏幕上批准。[插件接入](https://developers.openai.com/api/docs/guides/custom-mcp-server) · [Live 语音说明](https://help.openai.com/en/articles/20001274-chatgpt-voice)
4. 使用 HTTPS 反向代理时，将后端保持在回环，代理验证 ChatGPT 支持的 OAuth 访问令牌、受众、用户与权限，仅为获准的单一学习库转发，并在后端请求注入独立 Bearer，Host 设置为上游回环地址。ChatGPT 配置填代理的稳定 HTTPS /mcp 地址。此仓库实现静态 Bearer 校验；公网 OAuth 网关须单独部署。单纯公开转发到无认证服务会暴露词本和写权限。

## 语音开场白

> 调用 WordFlow，选名称里带“机场”的计划。如果有两个，请先念标题让我选。我们模拟航班取消后改签。用我能听懂的熟词和我聊天，每轮自然带一两个目标词义。先示范，再换个场景让我自己说。别念词表或编号。我说下课时，用我实际说过的英文区分独立说出、提示后说出和跟读，先核对，再提交，告诉我实际记了几条。

排课用 `list_vocab(scope="global_known", filter="all")` 读取总熟词本，按 `next_offset` 翻页。按词头标记的记录是 `record_type="headword"`，其 `sense_id` 为空。手动指定本课目标前，先到计划词本核对具体词义。自动选词会优先考虑熟词，同时保留需要复查的词义。语音提问的背景词取已验证听懂池，要求学习者主动说出的背景词取独立说出池。能力池为空时仍可开课，用基础英语过渡。

说“今天做全局复习”可跨计划选目标。常规对话无需每轮调用工具。课包最多 8 KiB，pool_counts 给出可用和已返回数量，可用 list_vocab 继续查。重连后用 get_lesson 恢复；遇 db_busy 以同一 request_id 或原封不动的结课观察与笔记重试。遇 conflicts 或 needs_review 时没有新增入账，先检查目标、回合、提示和原话。已完成课次重放返回历史回执，当前掌握状态以词本及进度查询为准。

## 添加熟词

可以对 WordFlow 说「把 `apple`（苹果）和 `bank`（河岸）加入我的总熟词本」。对应的 `add_known_words` 参数如下。

```json
{
  "items": [
    {"lemma": "apple", "pos": "n", "gloss_zh": "苹果"},
    {"lemma": "bank", "pos": "n", "gloss_zh": "河岸"}
  ]
}
```

每次可提交 1–50 个词义。已有词义可以只传 `sense_id`，或用英文词头、中文释义和可选词性匹配。只填词头时须能唯一匹配已有词义。每项回执包含 `sense_id`、`lemma` 和 `added`。重复提交沿用同一词义，遇到无法确定的项时整批回滚。

桌面「总熟词本」将这些词义标记为「自认」。调用 `list_vocab` 时传 `scope: "global_known"` 可查到它们。能力统计、复习调度和语音陪练背景词池继续依据实际验证记录。

## MCP 工具清单

| 工具 | 用途 | 权限 |
| --- | --- | --- |
| `list_plans` | 搜索学习计划，查看词义数量和材料准备状态 | 读取 |
| `list_vocab` | 分页查总熟词本、已验证词义或计划词表 | 读取 |
| `get_examples` | 查看词义在材料中的原句、译文及出现位置 | 读取 |
| `get_progress` | 查看学习进度、到期数、连续学习天数和近期活动 | 读取 |
| `start_lesson` | 创建并保存口语陪练课包 | 写入 |
| `get_lesson` | 恢复已保存课包，查询课次状态与结课回执 | 读取 |
| `preview_lesson_result` | 核对语音课的观察记录，预览入账结果 | 读取 |
| `commit_lesson_result` | 提交语音课的观察和笔记 | 写入 |
| `add_known_words` | 批量将指定词义标记为自认熟词 | 写入 |
