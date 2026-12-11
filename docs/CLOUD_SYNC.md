# WordFlow 自托管云同步

Windows 的「设置 → 云同步」使用同一份服务器学习库来比较、上传和下载学习数据。服务器上的 `wordflow.db` 可由 WordFlow 手机插件同时使用。导出的 `wordflow-study.json` 是可用于迁移和恢复的独立文件，包含学习计划文字和作答内容，请保存在私人目录。

## 启动同步服务

将同版 WordFlow 源码放到服务器，进入 `windows/` 目录使用 Python 3.11+ 创建虚拟环境。以下是 Linux 启动示例。用服务管理器保存随机密钥并管理进程。

```bash
cd windows
python3 -m venv .venv
.venv/bin/python -m pip install 'fsrs>=6.3,<7'
export WORDFLOW_DB="$HOME/.local/share/wordflow/wordflow.db"
read -rsp 'WordFlow sync token: ' WORDFLOW_SYNC_TOKEN
export WORDFLOW_SYNC_TOKEN
.venv/bin/python -m wordflow.sync_server --port 8766
```

`WORDFLOW_SYNC_TOKEN` 使用至少 32 个随机字符，可用 Python 的 `secrets.token_urlsafe(32)` 生成。进程只监听 `127.0.0.1:8766`。

## 通过 SSH 密钥同步

在每台要同步的电脑上，使用该设备已获授权的 SSH 密钥建立转发。把下面的用户名和地址替换为平时连接服务器时使用的值：

```text
ssh -NT -o ExitOnForwardFailure=yes -L 127.0.0.1:18766:127.0.0.1:8766 SSH用户名@服务器地址
```

保持连接，在 WordFlow 的「设置 → 云同步」填写 `http://127.0.0.1:18766/sync` 和服务器的同步密钥。电脑与服务器之间的传输经 SSH 加密，使用现有 SSH 入口即可。重启电脑后重新建立转发，再点击同步。

如部署公网 HTTPS，在 HTTPS 站点把 `/sync` 和 `/sync/media/` 下的请求转发到同步服务，保留请求路径、`Authorization`、`If-Match` 请求头和 `ETag` 响应头。允许 GET、HEAD、PUT 和最多 128 MiB 的请求体，并关闭这两处的缓存。WordFlow 验证 HTTPS 证书。

成功运行后，在主电脑设置同步地址和密钥，再同步学习进度。云端与本机是独立的事务库。两个设备同时更新时，程序会停在版本选择，保留两份进度。替换前的云端快照保存在 `wordflow.db` 同级的 `sync-history`，本机快照保存在应用的 `backups` 目录。

## 同步逐句原声

先同步学习进度，将计划和当前切句版本写入云端。在有片段的电脑打开该计划，在「原声与素材工具」点击「上传逐句原声」。在另一台电脑拉取同一份计划后，点击「下载逐句原声」，即可在原文中点句播放。已一致的原声包会跳过传输。

每份原声包包括该切句版本的 MP3 与播放索引，上限 128 MiB。服务器将原声留在数据库同级的 `sync-media` 目录，学习进度同步单独进行。若重切音频，先同步学习计划，再上传新的切句版本。

## 安卓 App 首次连接

安装新版 APK，打开「设置 → 自托管云同步」，连接方式选「SSH 密钥（手机直连）」。打开「连接设置」，填写自己的 SSH 主机、端口、用户名和服务器 ECDSA 主机指纹并保存；App 不再预填个人服务器。升级时已保存的连接会保留；如果此前只使用预填值，需手动填写并保存一次。App 会在 Android Keystore 中生成本机私钥。复制页面上的**手机公钥**，交给有权限登记设备的管理员。

管理员通过自己原有的 SSH 连接登录服务器，运行以下命令，按提示粘贴手机公钥并按回车。脚本为这把密钥添加专用的 SSH 强制命令，权限仅限手机同步。重复登记同一把公钥会提示已登记。

```sh
/usr/local/libexec/wordflow-phone-sync --authorize
```

登记后，在手机点「同步学习进度」。第一次会读取云端的计划、词义和能力进度。之后同一按钮也会回传手机对这些词义的阅读、听力作答及支持的撤销。手机新建的计划、口语课次和媒体文件留在本机。云端学习库为空时，先在 Windows 端上传学习数据。换机、清除应用数据或卸载后重装需要登记新公钥。撤销一台手机的访问权限时，管理员从 `/root/.ssh/authorized_keys` 移除该设备对应的授权行。

**服务器部署**需要运行同版本的 `wordflow.sync_server`。以 root 安装仓库附带的设备命令，确保 SSH 使用 OpenSSH 的 `authorized_keys`，然后重新启动更新后的同步服务。

```sh
install -D -o root -g root -m 0755 windows/scripts/wordflow-phone-sync /usr/local/libexec/wordflow-phone-sync
```

设备命令使用 `/etc/wordflow/sync.env` 内的 `WORDFLOW_SYNC_TOKEN` 访问 `127.0.0.1:8766/sync`。此文件应由管理员保护。手机只需连接已有的 SSH 端口；同步令牌保存在服务器。可在「连接设置」修改主机、用户名、端口和指纹，并从服务器控制台运行 `ssh-keygen -E sha256 -lf /etc/ssh/ssh_host_ecdsa_key.pub` 核对后填入 ECDSA P-256 指纹。

## 连接手机插件

在服务器安装 `requirements-mcp.txt`，根据项目的手机接入步骤配置私有隧道或已认证的插件。MCP 服务的 `WORDFLOW_DB` 必须指向同步服务使用的同一个 `wordflow.db`，并使用自己独立的访问认证。首次从桌面上传后，再通过手机读取词本和提交学习记录。手机的练习会直接写入服务器，另一台电脑下次同步时可获取这些进度。[手机插件接入](MCP_CHATGPT_VOICE.md)
