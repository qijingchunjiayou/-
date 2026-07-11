# 🎙️ 小智AI + PC操控 项目

> ESP32S3 语音助手 + 自建服务器 + PC Agent = 语音操控电脑

---

## 📂 项目结构

```
XiaoZhi-PC-Project/
├── README.md                    ← 本文件
├── esp32-firmware/              ← ① ESP32S3 固件
│   ├── main/
│   │   ├── boards/bread-compact-wifi/  ← 面包板板级配置
│   │   └── audio/codecs/               ← INMP441 BCLK修复
│   └── sdkconfig.defaults.esp32s3
├── pc-agent/                    ← ② PC端 MCP Agent
│   ├── pc_agent.py              ← 提供11个PC操控工具
│   ├── requirements.txt
│   └── README.md
└── server/                      ← ③ 自建服务器
    ├── docker-compose.yml
    └── .config.yaml             ← 服务器配置 (需填入API Key)
```

## 🏗️ 架构图

```
┌──────────────────┐         WiFi          ┌────────────────────────┐
│   ESP32S3 设备    │ ──────────────────→  │     你的电脑 (一台搞定)  │
│                  │                      │                        │
│  INMP441 麦克风   │    音频流上传         │  Docker 服务器           │
│  MAX98357 喇叭    │ ←── TTS 音频 ────── │  ├─ STT 语音识别        │
│                  │                      │  ├─ LLM 大模型 (千问)   │
│  "你好小智"       │     WebSocket        │  ├─ TTS 语音合成        │
│  "帮我创建文件"   │ ←─────────────────→ │  └─ MCP 工具路由        │
└──────────────────┘                      │         │ localhost    │
                                          │  ┌──────▼───────────┐  │
                                          │  │ pc_agent.py       │  │
                                          │  │ 创建文件/打开网页  │  │
                                          │  │ 执行命令/启动程序  │  │
                                          │  └──────────────────┘  │
                                          └────────────────────────┘
```

## 🚀 启动步骤

### 第 1 步：准备 API Key

去 [阿里云百炼](https://bailian.console.aliyun.com/) 注册并获取 API Key（有免费额度）。
编辑 `server/.config.yaml`，填入 API Key。

### 第 2 步：启动 PC Agent

```bash
cd pc-agent
pip install -r requirements.txt
python pc_agent.py --sse 9999
```

看到 `🚀 小智AI PC Agent 启动 (SSE模式)` 就是成功了。

### 第 3 步：启动服务器

```bash
cd server
docker-compose up -d
```

### 第 4 步：配置 ESP32 连接你的服务器

```bash
cd esp32-firmware
idf.py set-target esp32s3
idf.py menuconfig
```

在 menuconfig 中修改:
- `Xiaozhi Assistant → Default OTA URL` 改为 `http://你的电脑IP:8000/`
- `Board Type` 选 `Bread Compact WiFi`
- 配置 WiFi SSID 和密码

```bash
idf.py build flash monitor
```

### 第 5 步：测试

对着 ESP32 说: **"帮我在桌面创建一个 test.txt 文件，里面写上 Hello World"**

---

## 🔌 硬件接线

```
ESP32S3-DevKitC          INMP441
──────────────          ──────
  3V3          ────→    VDD
  GND          ────→    GND
  GPIO 4       ────→    WS
  GPIO 5       ────→    SCK
  GPIO 6       ────→    SD
```

## 📦 发给小组时

打包整个 `XiaoZhi-PC-Project\` 文件夹即可。

对方需要:
1. 修改 `server/.config.yaml` 填入自己的 API Key
2. 在 `esp32-firmware/` 中 `idf.py menuconfig` 配置 WiFi
3. 按上面步骤启动

## 🔗 参考

- ESP32 固件: https://github.com/78/xiaozhi-esp32
- 后端服务器: https://github.com/xinnan-tech/xiaozhi-esp32-server
- 阿里云百炼: https://bailian.console.aliyun.com/
