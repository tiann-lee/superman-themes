# 超人电影感反重力皮肤（Superman Themes）

一套包含 **3 套中文主题** 的 Antigravity UI 皮肤插件，覆盖 **Home + Chat** 双端动态壁纸（全部 `<= 512 KiB` 原生 60fps 动效 SVG）。

![首页预览](./previews/homes-preview.png)

## 主题一览

| ID | 名称 | 模式 | Home 壁纸 | Chat 壁纸 |
| :--- | :--- | :--- | :--- | :--- |
| `01-prism-cinema-dark` | **超人 · 棱镜升空（电影暗）** | Dark | 2.7K (`2688×1512`) 棱镜光幕 + 浮空超人 + 独立丝绒红披风光波 & 风向光尘 | 深钴净空 + 边缘柔光漏光与散景 |
| `02-prism-cinema-light` | **超人 · 晴空炫彩（电影亮）** | Light | 晴空 22° 日晕 + 浮空超人 + 音爆水汽环 & 珊瑚金光轨 | 纯净冷白 + 双侧柔光呼吸 |
| `03-rift-cinema-dark` | **超人 · 钢铁裂隙（电影暗）** | Dark | 19° 倾斜水墨刮刀峡谷 + 浮空黑墨剪影 + 血红干笔披风 & 暗红墨屑余烬 | 哑光墨黑 + 左侧冷雾与右侧红烟余烬 |

## 安装到 Antigravity

```bash
mkdir -p ~/.gemini/config/plugins/superman-themes
cp -R ./plugin/. ~/.gemini/config/plugins/superman-themes/
```

然后在 Antigravity 中打开 **Settings → Appearance → Preset** 选择对应主题即可。

## 目录结构

```text
superman-themes/
├── plugin/                       # 可直接安装的 Antigravity 插件本体
│   ├── plugin.json
│   ├── themes/                   # 3 套主题配色与语法高亮 JSON
│   └── assets/                   # 6 张 60fps 动效 SVG 壁纸
├── previews/
│   └── homes-preview.png         # 最终 Chrome 安全图像渲染核验图
├── scripts/
│   └── build_from_user_layers.py # 基于本地 图1/图2 分层素材的构建脚本
└── README.md
```

> 本地高分辨率原始分层目录（`图1/`、`图2/`）已通过 `.gitignore` 排除，仅保留在本地用于二次重渲染。
