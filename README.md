# 宏观 · 地缘 · AI · 大宗商品 每日深度简报站

基于「五层外文信源库 + 7 段式情报简报骨架」构建的纯静态研究站点，支持**云端 GitHub Actions 全自动日更**（电脑关机也可按时发布）与 GitHub Pages 一键托管。

- **在线站点**：https://wanghahaniu.github.io/macro-briefings/

## 目录结构

```text
macro-briefings/
├── .github/workflows/
│   └── daily-briefing.yml      # GitHub Actions 云端定时工作流（工作日 08:30 北京时间）
├── scripts/
│   └── generate_briefing.py    # Gemini + Google Search Grounding 抓源与渲染脚本
├── index.html                  # 归档主页（象限筛选、搜索 + 五层外文源头库视图）
├── data/
│   └── archive.js              # 每日简报元数据索引 + 五层源头库配置
├── briefings/
│   ├── 2026-12-01.html         # 当日 3 热点高密度 HTML 简报页
│   └── 2026-12-01.md           # 同日 Obsidian 兼容 Markdown 存档
└── README.md
```

## 云端全自动启用（仅需 1 步：配置 API Key）

工作流已预设为**每个工作日（周一至周五）早上 08:30（北京时间）**自动运行，无需本地电脑开机。你只需在 GitHub 仓库里填入 `GEMINI_API_KEY`：

1. 前往 [Google AI Studio](https://aistudio.google.com/apikey) 获取一个免费或付费的 Gemini API Key。
2. 打开仓库密钥设置页：https://github.com/wanghahaniu/macro-briefings/settings/secrets/actions
3. 点击 **新建仓库密钥（New repository secret）**：
   - Name 填：`GEMINI_API_KEY`
   - Secret 填：你的 Gemini API Key，保存即可。
4. （可选）立刻测试一次：打开 https://github.com/wanghahaniu/macro-briefings/actions → 左侧选 **Daily Macro Briefing (Cloud Auto)** → 点击右侧 **运行工作流（Run workflow）**，可自定义本期关注方向并一键触发。

## 本地预览

直接双击打开 `index.html` 即可（采用 `data/archive.js` 脚本注入，无本地跨域问题）。
