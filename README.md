# muse_to_wechat

将已有 **Meta Muse** 对话接入 **微信**（腾讯 iLink / ClawBot 私聊）的单用户、自托管桥接服务。

**0.1.0b7 · Beta · 非官方项目**。各服务商没有为本项目提供稳定性承诺，适合个人在自有 Linux 主机上自托管使用。

[变更记录](CHANGELOG.md) · [微信完整文档](docs/weixin.md) · [CI 运行记录](https://github.com/zhangsanbase/muse_to_wechat/actions/workflows/test.yml) · [问题反馈](https://github.com/zhangsanbase/muse_to_wechat/issues)

---

## 核心能力（微信端 `0.1.0b7`）

- **双向消息与多媒体**：文字、语音转文字（`voice_item.text`）、引用回复（含图文与历史图片/文件引用）、静态图片双向收发与 Muse 识图、普通文件双向传输（已有真实账号往返验收达 200 MiB）。
- **多会话与实时控制**：支持 `/stop` 立即中止生成、查看/新建/切换/重命名侧边会话（主聊天主动提醒仍照常到达并加 `【主聊天】` 前缀）。
- **审批弹窗同步与远程批复**：监听 Muse `sentinel` 审批服务（`egress.approvals` / `approvals.snapshot`），可在微信内直接回数字、长按引用回数字或用 `/approve` 处理，提交前校验 `expected_message_revision` 防止误批。
- **对话选项与展示卡片**：自动解析 `options_widget` 快捷选项与非媒体 `delta.presentation` 卡片，支持回复数字或 `/pick` 回传并跨端同步状态。
- **本机直推网关（`/v1/notify`）**：默认关闭，仅监听回环地址（`127.0.0.1` / `::1` / `localhost`），支持独立 Bearer / `X-Bridge-Token` 鉴权、限流、TTL 过期与 `replace_key` 覆盖淘汰，可承接外部低频通知且不污染 Muse 主聊天。
- **外部查询指令与链接精简**：可在 `config.json` 的 `commands` 中注册自定义斜杠指令（回环 HTTP/HTTPS 或本地只读文件），支持 `/<指令> ask <问题>` 转交 Muse；可选 `strip_links=true` 精简链接排版。
- **出站敏感词热加载过滤**：默认读取 `filter_words.txt`（支持关键词与 `re:` 正则，按 mtime 热加载），分段前整条替换为安全提示。
- **连接与体验优化**：「正在输入中…」提示、Markdown 微信友好排版与智能分段、Muse 鉴权缓存、VM 自动唤醒与渐进退避、WebSocket `PING` 保活、回复后快速补查、iLink/CDN 连接复用、SQLite WAL 优化与持久去重。

图片代码上限为每张 10,000,000 字节、2400 万像素、最长边 12000 像素；静态 WebP/GIF 转 PNG，动画请作为文件发送。微信支持同一消息最多 10 张图片及说明文字，同批最多 30,000,000 字节。

### 微信本地指令速查

| 指令 | 作用 |
|---|---|
| `/help` / `/status` | 查看指令帮助、连接与队列状态 |
| `/wake` | 手动唤醒 Muse VM |
| `/stop`（`/cancel`） | 中止当前会话正在生成的回复 |
| `/sessions`（`/session`） | 查看未归档会话列表；`/session <编号>` 快捷切换 |
| `/new [标题]` | 新建侧边会话并立即切换 |
| `/switch <编号\|关键词>` / `/main` | 切换侧边会话或返回主聊天 |
| `/rename <新标题>` | 重命名当前侧边会话 |
| `/approve [#编号] [选项]` | 查看、刷新或批复 Muse 审批弹窗 |
| `/pick <序号>` | 选择对话选项卡片中的预设项 |
| `/notify [on\|off] [来源]` | 查看或启停本机直推通知（支持按来源静音） |
| `/filter [on\|off\|reload]` | 查看、启停或热重载出站敏感词过滤 |

---

## 部署方式

运行环境要求：**Ubuntu 24.04** 或 **Debian 12/13**、Python **3.11+**、`python3-venv`、`systemd`。Windows 可用于开发和离线测试。

### 方式一：交给 Agent 或 Muse 直接执行（推荐）

你可以把下面这段指令直接发给具备终端/SSH 权限的 coding agent，或直接发给 Muse 执行：

```text
请帮我在这台 Linux 服务器上部署 https://github.com/zhangsanbase/muse_to_wechat.git 的微信桥（muse-bridge.service）。

执行要求：
1. 先确认系统为 Ubuntu 24.04 或 Debian 12/13、已安装 Python 3.11+（含 python3-venv）和 running systemd。
2. 将仓库克隆到临时目录（如 /tmp/muse_to_wechat），先运行：
   sudo bash deploy/install.sh --channel weixin --check
   （如果是升级且 muse-bridge.service 正在运行，先告知我确认后再 stop。）
3. 预检通过后执行：
   sudo bash deploy/install.sh --channel weixin
   若还没有 /etc/muse-domestic-bridge/config.json，初始化配置：
   sudo -u muse-bridge /opt/muse-domestic-bridge/venv/bin/muse-bridge init weixin --directory /etc/muse-domestic-bridge
4. 安全边界（必须遵守）：
   - 不要读取、打印、记录或外传我的 Muse Cookie、secrets.json、微信 token、notify_token 或二维码内容。
   - 不要把任何凭据写进命令行历史或 git 仓库。
   - 需要我输入 Muse Cookie（configure）和手机微信扫码（login-weixin）时，停下来提示我自己执行这两条交互命令，完成后再继续。
5. 等我完成 configure 和 login-weixin 后，运行：
   sudo -u muse-bridge /opt/muse-domestic-bridge/venv/bin/muse-bridge check weixin --config /etc/muse-domestic-bridge/config.json
   确认通过后启动并设置开机自启：
   sudo systemctl enable --now muse-bridge.service
   sudo systemctl status muse-bridge.service --no-pager
6. 完成后列出需要我在微信端验收的项目（/status、文字、图片、文件、重连恢复）。
```

> **安全提示**：如果让 Muse 直接执行，仅在你明确授权的服务器和私有会话中使用；**不要在公开或不受信任的对话中直接粘贴明文 Cookie 或 token**，仍建议通过 `configure` 隐藏输入或本机 `0600` 文件写入。

### 方式二：手动部署（systemd 常驻）

```bash
git clone https://github.com/zhangsanbase/muse_to_wechat.git
cd muse_to_wechat

# 1. 前置检查与安装（仅安装微信渠道依赖，不启动服务、不写入凭据）
sudo bash deploy/install.sh --channel weixin --check
sudo bash deploy/install.sh --channel weixin

# 2. 初始化与凭据录入（仅全新安装需要 init；Cookie 通过隐藏输入保存，权限 0600）
sudo -u muse-bridge /opt/muse-domestic-bridge/venv/bin/muse-bridge init weixin --directory /etc/muse-domestic-bridge
sudo -u muse-bridge /opt/muse-domestic-bridge/venv/bin/muse-bridge configure weixin --config /etc/muse-domestic-bridge/config.json
sudo -u muse-bridge /opt/muse-domestic-bridge/venv/bin/muse-bridge login-weixin --config /etc/muse-domestic-bridge/config.json

# 3. 校验并启动服务
sudo -u muse-bridge /opt/muse-domestic-bridge/venv/bin/muse-bridge check weixin --config /etc/muse-domestic-bridge/config.json
sudo systemctl enable --now muse-bridge.service
```

升级已有部署前请先执行 `sudo systemctl stop muse-bridge.service`，安装脚本会保留历史发布目录；只允许同时运行一个消费者进程。目录结构与运维维护见 [部署说明](docs/deployment.md)，本机直推口、外部指令、敏感词过滤等进阶配置见 [微信完整文档](docs/weixin.md)。

### 方式三：前台试运行（调试/验证用）

```bash
python3 -m venv .venv
.venv/bin/python -m pip install '.[weixin]'
.venv/bin/muse-bridge init weixin --directory ./config
.venv/bin/muse-bridge configure weixin --config ./config/config.json
.venv/bin/muse-bridge login-weixin --config ./config/config.json
.venv/bin/muse-bridge check weixin --config ./config/config.json
.venv/bin/muse-bridge run weixin --config ./config/config.json
```

---

## 需要了解的边界

- Muse 使用内部接口与你自己的网页登录 Cookie，失效后需要重新执行 `configure` 更新，说明见 [账号与隐私](docs/credentials.md)。
- 微信上下文和发送额度由腾讯控制；长期未交互后的主动发送可能被拒绝。
- 网络中断时若已开始提交而回执不明，任务会标记为 `unknown`，不会自动重放；请核对 Muse 对话记录。历史补漏窗口有限，不保证超长停机后的完整回补。
- 默认聚焦单个微信用户私聊；群聊、多用户接入、独立视频不在此版本范围。
- 本仓库继承自多渠道桥接架构，源码中保留了历史 `feishu` / `qq` 适配器目录（详情见 [飞书](docs/feishu.md)、[QQ](docs/qq.md)），当前主要维护与迭代聚焦微信端。

---

## 开发与验证

微信单渠道开发与离线测试（无需飞书 / QQ 依赖）：

```bash
python -m pip install '.[weixin,test]'
python -m pytest tests/weixin tests/public -q
python scripts/check_public_tree.py
```

如需运行全部渠道测试并构建分发包：

```bash
python -m pip install '.[all,dev]'
python -m pytest -q
python scripts/check_public_tree.py
python -m build
```

测试使用假凭据和假网络，不要求真实账号。GitHub Actions 按渠道验证 Python 3.11、3.12、3.13；历史候选版验证记录见 [验证范围](docs/validation.md)。

---

## 许可证与来源

本项目采用 [Apache-2.0](LICENSE) 许可证，并保留上游及第三方版权声明（见 [NOTICE](NOTICE)、[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) 和 `licenses/`）：

- 源自 `muse-domestic-bridge`（Apache-2.0），当前仓库聚焦微信端持续维护。
- 依赖 `muse-cli`（MIT），参考 Meta Muse Gadget SDK 协议（Apache-2.0）与腾讯 `openclaw-weixin` 协议实现（MIT）。
- 与 Meta、腾讯及相关上游作者没有官方隶属或背书关系。
- 仓库不包含任何真实凭据、服务器配置、二维码、聊天数据库或 NapCat/QQ 程序。
