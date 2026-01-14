# 🌌 Game Ark (Project Aeternum)

> **Your Digital Soul, Cryptographically Secured.**
> 基于 RSA-2048 签名的全平台数字资产离线存证协议。

![License](https://img.shields.io/badge/license-MIT-blue.svg) ![Python](https://img.shields.io/badge/python-3.9%2B-yellow.svg) ![Platform](https://img.shields.io/badge/platform-Steam-black.svg)

## 📖 Introduction
**Game Ark** 是一个去中心化的数字资产证明生成器。它旨在解决 Web 2.0 时代“租赁许可”的数据主权问题。
项目通过 Steam API 抓取你的游戏库、时长与成就数据，并利用 **RSA-2048 非对称加密**技术生成一份带有防伪签名的数字证书。

**核心特性：**

* 🛡️ **密码学验证**：生成不可篡改的 `signed_proof.json`，哈希锁定每一秒游玩记录。
* 👻 **幽灵资产**：独有的 Ghost Protocol 支持抓取家庭共享/已下架游戏的元数据。（需手动添加游戏ID）
* 💎 **赛博 UI**：带有流光效果的科幻风格管理中心。
* 🔒 **隐私优先**：所有数据处理均在本地运行，私钥不上云。

## 🗺️ Roadmap (发展路线) 

目前 **Steam 协议** 已完全投入运行 ，包括steam成就具体信息，获得时间等。

正在积极开发其他生态系统的适配器（例如EPIC等），以最终实现“全平台数字资产枢纽”的愿景。

后续可能将数字资产证明移植至微型 OLED 终端，打造可随身携带的赛博电子名片，实现离线状态下的成就展示，满足全成就玩家的最终幻想。

## 📸 Snapshot
![Dashboard Screenshot](assets/screenshot_demo.jpg)

## 🛠️ Project Structure
```text
Game-Ark/
├── src/               # 核心源码 (main.py, sign_proof.py)
├── output/            # [自动生成] 证书与密钥产出目录
├── assets/            # 静态资源
├── index.html         # 赛博指挥中心 (前端入口)
├── config.example.json # 配置文件模板
└── requirements.txt   # 依赖列表
```

## 🚀 Quick Start

### 1. 环境准备

确保你安装了 Python 3.9+。

Bash

```
git clone [https://github.com/XunFengqi/Game-Ark.git](https://github.com/XunFengqi/Game-Ark.git)
cd Game-Ark
pip install -r requirements.txt
```

### 2. 配置密钥

1. 复制 `config.example.json` 并重命名为 `config.json`。
2. 在 `config.json` 中填入你的 Steam API Key 和 Steam ID。
   - [获取 Steam API Key](https://steamcommunity.com/dev/apikey)
   - [查询 Steam ID](https://steamid.io/)

### 3. 运行协议

Bash

```
# 步骤 1: 抓取数据
python src/main.py

# 步骤 2: 生成 RSA 密钥对 & 数字签名
python src/sign_proof.py
```

### 4. 查看证书

使用 VS Code 的 **Live Server** 插件打开根目录下的 `index.html`，即可查阅你的数字资产证明。

## ⚙️ Configuration

`config.json` 示例：

JSON

```
{
    "api_key": "YOUR_STEAM_API_KEY",
    "steam_id": "YOUR_STEAM_ID",
    "family_share_ids": [
        3489700, 
        3008130 
    ]
}
```

## ⚠️ Privacy & Security

- **私钥安全**：生成的 `private_key.pem` 存储在 `output/` 目录下，**请勿分享给任何人**，也不要上传到 GitHub。
- **数据隐私**：本项目不会将你的数据上传到任何第三方服务器，所有逻辑均在本地运行。

## ⚖️ License

MIT License. Designed by **XunFengqi**.