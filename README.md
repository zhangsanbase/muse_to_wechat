<div align="center">

# muse_to_wechat

**把 Meta Muse 接入你的微信，随时随地私聊、审批、切会话。**

单用户 · 自托管 · 仅依赖微信通道 · 非官方开源项目

[![Version](https://img.shields.io/badge/version-0.1.0b7-2563eb?style=flat-square)](https://github.com/zhangsanbase/muse_to_wechat/releases/tag/v0.1.0b7)
[![CI](https://img.shields.io/github/actions/workflow/status/zhangsanbase/muse_to_wechat/test.yml?branch=main&label=CI&style=flat-square)](https://github.com/zhangsanbase/muse_to_wechat/actions/workflows/test.yml)
[![Python](https://img.shields.io/badge/python-3.11%2B-3776ab?style=flat-square&logo=python&logoColor=white)](pyproject.toml)
[![Platform](https://img.shields.io/badge/linux-Ubuntu%2024.04%20%7C%20Debian%2012%2F13-16a34a?style=flat-square)](deploy/install.sh)
[![License](https://img.shields.io/badge/license-Apache--2.0-slate?style=flat-square)](LICENSE)

[快速部署](#-快速部署) · [功能一览](#-功能一览) · [指令速查](#-指令速查) · [完整文档](docs/weixin.md) · [变更记录](CHANGELOG.md)

</div>

---

## 🧭 工作原理（需要自备服务器）

> **前提**：需要一台**你自己的常在线 Linux 服务器**（VPS、家里常开 Ubuntu/Debian 小主机或 NAS 虚拟机）。  
> **不要直接装在 Muse 自带的云端 VM 里**——Muse VM 会空闲休眠/回收重启，会导致微信长轮询中断收不到消息，且队列与登录态有丢失风险。

```mermaid
flowchart TB
    WX["📱 手机微信 · ClawBot"]
    subgraph SRV["🖥️ 你的常在线 Linux 服务器 (Ubuntu 24.04 / Debian 12/13)"]
        direction LR
        DB[("SQLite · 0600 凭据")]
        BR["muse_to_wechat (systemd)"]
        API["/v1/notify (可选)"]
        DB --- BR
        API --> BR
    end
    MUSE["☁️ Meta Muse 云端 VM (按需休眠 / 自动唤醒)"]

    WX <-->|"iLink 长轮询 / CDN"| BR
    BR <-->|"WebSocket"| MUSE
```

---

## ✨ 功能一览

| 场景 | 能力 |
|---|---|
| **日常聊天** | 文字、语音转文字、引用回复、静态图片识图、普通文件双向传输（实测 200 MiB） |
| **体验优化** | 「正在输入中…」提示、Markdown 微信排版与智能分段、可选 `strip_links` 链接精简 |
| **多会话控制** | `/stop` 立即中止生成，新建 / 切换 / 重命名侧边会话，主聊天主动提醒自动标 `【主聊天】` |
| **审批与卡片** | Muse 审批弹窗同步并支持微信内回复数字 / `/approve` 批复；选项与展示卡片支持 `/pick` |
| **本机直推网关** | 默认关闭，仅监听回环地址 `127.0.0.1`，支持 Bearer 鉴权、限流、TTL 与覆盖淘汰（`/v1/notify`） |
| **定制与安全** | 自定义外部查询指令（`commands`）、敏感词词库热加载整条替换（`/filter`）、持久去重与重启恢复 |

---

## 🚀 快速部署

> **环境要求**：一台**自备常在线 Linux 服务器**（`Ubuntu 24.04` 或 `Debian 12/13`）· `Python 3.11+`（含 `python3-venv`）· `systemd`

### 方式一：让 Agent 或 Muse 远程部署到你的服务器（推荐）

复制下面这段话，发给有 SSH / 远程终端权限的 coding agent 或 Muse（**指远程装到你自己的 VPS，不是装在 Muse VM 内**）：

```text
请在这台 Linux 服务器上部署 https://github.com/zhangsanbase/muse_to_wechat.git 的微信桥（muse-bridge.service）：

1. 确认系统为 Ubuntu 24.04 / Debian 12/13，已安装 Python 3.11+（含 python3-venv）和 systemd。
2. 克隆仓库到 /tmp/muse_to_wechat，先运行：
   sudo bash deploy/install.sh --channel weixin --check
   （若已有 muse-bridge.service 正在运行，先告知我确认后再 stop。）
3. 预检通过后执行：
   sudo bash deploy/install.sh --channel weixin
   若无 /etc/muse-domestic-bridge/config.json，初始化配置：
   sudo -u muse-bridge /opt/muse-domestic-bridge/venv/bin/muse-bridge init weixin --directory /etc/muse-domestic-bridge
4. 安全边界：不要读取、打印或外传我的 Muse Cookie、secrets.json、微信 token、notify_token 或二维码。
   到了 configure（输入 Cookie）和 login-weixin（手机扫码）这两步，停下来让我本人交互执行。
5. 等我完成后运行 check 校验，再启用并启动 muse-bridge.service，最后列出微信端验收清单。
```

> 请仅在你授权的私有环境中使用；**不要在公开对话里直接粘贴明文 Cookie 或 token**。

### 方式二：手动 systemd 部署

```bash
git clone https://github.com/zhangsanbase/muse_to_wechat.git && cd muse_to_wechat

# 1. 预检 & 安装（仅安装微信依赖，不启动服务、不写入凭据）
sudo bash deploy/install.sh --channel weixin --check
sudo bash deploy/install.sh --channel weixin

# 2. 首次初始化 & 交互配置（Cookie 隐藏输入，权限 0600）
sudo -u muse-bridge /opt/muse-domestic-bridge/venv/bin/muse-bridge init weixin --directory /etc/muse-domestic-bridge
sudo -u muse-bridge /opt/muse-domestic-bridge/venv/bin/muse-bridge configure weixin --config /etc/muse-domestic-bridge/config.json
sudo -u muse-bridge /opt/muse-domestic-bridge/venv/bin/muse-bridge login-weixin --config /etc/muse-domestic-bridge/config.json

# 3. 校验 & 启动
sudo -u muse-bridge /opt/muse-domestic-bridge/venv/bin/muse-bridge check weixin --config /etc/muse-domestic-bridge/config.json
sudo systemctl enable --now muse-bridge.service
```

<sub>升级现有部署前先执行 `sudo systemctl stop muse-bridge.service`，脚本会自动保留旧版本目录并保留配置与 SQLite 状态。</sub>

<details>
<summary><b>方式三：前台试运行（本地调试）</b></summary>

```bash
python3 -m venv .venv
.venv/bin/python -m pip install '.[weixin]'
.venv/bin/muse-bridge init weixin --directory ./config
.venv/bin/muse-bridge configure weixin --config ./config/config.json
.venv/bin/muse-bridge login-weixin --config ./config/config.json
.venv/bin/muse-bridge check weixin --config ./config/config.json
.venv/bin/muse-bridge run weixin --config ./config/config.json
```

</details>

---

## 💬 指令速查

| 指令 | 说明 |
|---|---|
| `/help` · `/status` | 帮助与连接 / 队列状态 |
| `/wake` | 手动唤醒 Muse VM |
| `/stop`（`/cancel`） | 立即中止当前会话生成 |
| `/sessions` · `/session <n>` | 查看未归档会话 / 快捷切换 |
| `/new [标题]` · `/rename <新标题>` | 新建或重命名侧边会话 |
| `/switch <编号\|关键词>` · `/main` | 切换侧边会话 / 返回主聊天 |
| `/approve [#编号] [选项]` | 查看或批复 Muse 审批弹窗 |
| `/autoapprove [on\|off] [时长]` | 启停服务端自动审批（不填时长则一直保持开启） |
| `/pick <序号>` | 选择对话选项卡片中的预设项 |
| `/notify [on\|off] [来源]` | 启停本机直推通知（支持按来源静音） |
| `/filter [on\|off\|reload]` | 启停或热重载出站敏感词词库 |

---

## 📚 文档与开发

| 文档 | 内容 |
|---|---|
| [docs/weixin.md](docs/weixin.md) | 审批、卡片、直推口、外部指令、敏感词过滤详细配置 |
| [docs/deployment.md](docs/deployment.md) | 目录结构、升级、回退与运维排障 |
| [docs/credentials.md](docs/credentials.md) | Muse Cookie 获取、扫码登录与隐私边界 |
| [docs/validation.md](docs/validation.md) | 历史验证范围与新部署验收清单 |

```bash
python -m pip install '.[weixin,test]'
python -m pytest -q
python scripts/check_public_tree.py
```

---

## ⚠️ 使用边界

- 使用个人 Muse 网页 Cookie 与微信 iLink 协议，均为非官方接入；Cookie 失效后需重新执行 `configure`。
- 微信发送额度与主动推送窗口由腾讯控制；网络中断时回执不明的任务会标为 `unknown`，不会自动重放。
- 图片上限：单张 10 MB / 2400 万像素 / 最长边 12000 像素；单批最多 10 张 / 30 MB；静态 WebP/GIF 自动转 PNG。
- 本仓仅保留微信渠道（`muse_bridge` + `muse_weixin_bridge`），保持 `/opt/muse-domestic-bridge` 与 `muse-bridge.service` 路径兼容已有部署。

---

<div align="center">

**Apache-2.0** · 源自 `muse-domestic-bridge`，第三方声明见 [NOTICE](NOTICE) 与 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)

<sub>与 Meta、腾讯及上游作者无官方隶属或背书关系 · 仓库不包含任何真实凭据、二维码或聊天数据</sub>

</div>
