# 超人电影感反重力皮肤（Superman Themes）

精简打磨后的 **Antigravity 深色超人电影感主题插件**，包含 **Home + Chat** 双端原生 60fps 动态 SVG 壁纸（均 `<= 512 KiB`）。

### Home 首页预览

![首页预览](./previews/home-preview.png)

### Chat 对话页预览

![对话页预览](./previews/chat-preview.png)

## 主题信息

| ID | 名称 | 模式 | 配色 | Home 壁纸 | Chat 壁纸 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `01-prism-cinema-dark` | **超人 · 棱镜升空（电影暗）** | Dark | 深钴蓝 `#0B1630` + 天穹冰蓝 `#3B9EFF` + 暖金代码 `#F2C86B` | 原生 **2.7K (`2688×1512`)** 对称蓝青金红棱镜光幕 + **背光轮廓超人缓缓悬浮** + 零重影单层丝绒红披风光波 + 顺风散景光尘 | 深钴净空中央阅读区 + 双侧柔和漏光与散景 |

## 安装到 Antigravity

```bash
mkdir -p ~/.gemini/config/plugins/superman-themes
cp -R ./plugin/. ~/.gemini/config/plugins/superman-themes/
```

然后在 Antigravity 中打开 **Settings → Appearance → Preset** 选择 **超人 · 棱镜升空（电影暗）** 即可。

## 目录结构

```text
superman-themes/
├── plugin/                       # 可直接安装的 Antigravity 插件本体
│   ├── plugin.json
│   ├── themes/
│   │   └── 01-prism-cinema-dark.json
│   └── assets/
│       ├── prism-cinema-dark-home.svg
│       └── prism-cinema-dark-chat.svg
├── previews/
│   ├── home-preview.png          # Chrome 安全图像模式 Home 预览
│   └── chat-preview.png          # Chrome 安全图像模式 Chat 预览
├── scripts/
│   └── build_from_user_layers.py # 基于本地 图1/ 分层素材的构建脚本
└── README.md
```

> 本地高分辨率原始分层目录（`图1/`、`图2/`）已通过 `.gitignore` 排除，仅保留在本地用于二次重渲染。
