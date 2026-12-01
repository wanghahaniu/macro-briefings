# 宏观 · 地缘 · AI · 大宗商品 每日深度简报站

基于「五层外文信源库 + 7 段式情报简报骨架」构建的纯静态研究站点，零构建依赖，支持本地双击阅读与 GitHub Pages 一键发布。

## 目录结构

```text
macro-briefings/
├── index.html                  # 站点归档主页（含象限筛选、搜索与五层外文源头库视图）
├── data/
│   └── archive.js              # 每日简报元数据索引 + 五层外文源头库数据
├── briefings/
│   ├── 2026-12-01.html         # 当日 3 热点高密度 HTML 简报页
│   └── 2026-12-01.md           # 同日 Obsidian 兼容 Markdown 存档
└── README.md
```

## 本地预览

直接双击打开 `index.html` 即可（采用 `data/archive.js` 脚本注入而非 `fetch`，避免本地 `file://` 协议下的跨域限制）。

## 部署到 GitHub Pages

1. 将 `macro-briefings/` 目录推送到你的 GitHub 仓库（如 `macro-briefings`）。
2. 在仓库页面进入 **设置（Settings） → 页面（Pages）**。
3. 在 **构建与部署（Build and deployment）** 中选择 **从分支部署（Deploy from a branch）**，分支选择 `main`，目录选择 `/ (root)`，保存即可生效。

## 每日更新流程（2 步）

1. 将新生成的当日简报保存为 `briefings/YYYY-MM-DD.html`（及可选 `YYYY-MM-DD.md`）。
2. 在 `data/archive.js` 的 `window.BRIEFING_ARCHIVE` 数组**顶部**追加一条当日元数据对象，刷新主页即可自动呈现。
