#!/usr/bin/env python3
"""
每日「宏观/地缘 · AI/前沿科技与加密安全 · 大宗商品」外文多源交叉深度简报云端生成脚本
- 第一阶段：并发抓取五层外文免费 RSS 源（覆盖宏观/地缘、原油/大宗、AI/科技、密码学/比特币与金融市场），并对非付费墙原文并发抓取正文段落
- 第二阶段：调用可用免费 Gemini 模型，按具体细分事件聚类，严格按“多源交叉热度”自然选取 2–3 个当日最强细分热点（不人为偏科），强制每条观点附带具名人物、原文显著金句（中英对照）与硬数据依据
- 第三阶段：确定性渲染为 7 段式 HTML 简报页（含暖金边原句摘录块与可点击原文链接）、Obsidian Markdown 与 data/archive.js
"""

from __future__ import annotations

import concurrent.futures
import datetime as dt
import html
import json
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

from google import genai
from google.genai import errors as genai_errors
from google.genai import types

ROOT = Path(__file__).resolve().parent.parent
BRIEFINGS_DIR = ROOT / "briefings"
ARCHIVE_JS = ROOT / "data" / "archive.js"

# 五层外文免费 RSS 源头清单（tuple: tier, name, url, fetch_fulltext）
# 铁律：使用“大类头版 + 宽泛赛道词”，绝不写死特定单一事件词，确保真正搅动全球股市/大宗/科技的大事件自然浮现
RSS_FEEDS = [
    # L1 深度分析与全球头版
    ("L1 深度分析", "Financial Times World", "https://www.ft.com/world?format=rss", False),
    ("L1 深度分析", "The Economist Finance", "https://www.economist.com/finance-and-economics/rss.xml", False),
    ("L1 深度分析", "The Guardian Business & Tech", "https://www.theguardian.com/uk/business/rss", True),
    ("L1 深度分析", "The Guardian US News", "https://www.theguardian.com/us-news/rss", True),
    # L2 通讯社与财经头版（覆盖美股、国会听证、央行、AI巨头、能源大宗）
    ("L2 财经快讯", "CNBC Top News", "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=100003114", True),
    ("L2 财经快讯", "CNBC Technology", "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=19854910", True),
    ("L2 财经快讯", "CNBC Finance & Markets", "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=10000664", True),
    ("L2 财经快讯", "CNBC Energy", "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=19836768", True),
    ("L2 通讯社", "Reuters Top Markets & Tech (Google News)", "https://news.google.com/rss/search?q=site:reuters.com+(markets+OR+Nvidia+OR+Congress+OR+Fed+OR+tariffs+OR+semiconductor)+when:2d&hl=en-US&gl=US&ceid=US:en", False),
    ("L2 通讯社", "Reuters Energy & Geopolitics (Google News)", "https://news.google.com/rss/search?q=site:reuters.com+(oil+OR+copper+OR+gold+OR+OPEC+OR+sanctions+OR+export+controls)+when:2d&hl=en-US&gl=US&ceid=US:en", False),
    ("L2 通讯社", "Bloomberg Top News (Google News)", "https://news.google.com/rss/search?q=site:bloomberg.com+(stocks+OR+AI+OR+Nvidia+OR+oil+OR+copper+OR+Fed+OR+bitcoin)+when:2d&hl=en-US&gl=US&ceid=US:en", False),
    # L3 华盛顿政策、区域与垂直行业媒体
    ("L3 政策媒体", "Politico / Axios (Google News)", "https://news.google.com/rss/search?q=(site:politico.com+OR+site:axios.com)+(China+OR+AI+OR+Nvidia+OR+hearing+OR+tariffs+OR+energy)+when:2d&hl=en-US&gl=US&ceid=US:en", False),
    ("L3 区域媒体", "Al Jazeera", "https://www.aljazeera.com/xml/rss/all.xml", True),
    ("L3 科技/加密媒体", "CoinDesk", "https://www.coindesk.com/arc/outboundfeeds/rss/", True),
    ("L3 科技/加密媒体", "TechCrunch AI", "https://techcrunch.com/category/artificial-intelligence/feed/", True),
    # L4 顶级智库
    ("L4 顶级智库", "CSIS", "https://www.csis.org/analysis/feed", True),
    ("L4 顶级智库", "Atlantic Council", "https://www.atlanticcouncil.org/feed/", True),
    # L5 垂直行业与硬数据
    ("L5 垂直数据", "OilPrice.com", "https://oilprice.com/rss/main", True),
    ("L5 垂直数据", "EIA Today in Energy", "https://www.eia.gov/rss/todayinenergy.xml", True),
]

SYSTEM_PROMPT = """你是一位服务于顶级宏观对冲基金与地缘科技研究团队的情报分析师。
你的任务是基于提供给你的五层外文实时资讯与原文正文摘录，筛选当日最值得深研的 **2–3 个「多源交叉覆盖的细分热点」**（硬性要求至少 2 篇、最佳 3 篇）。

核心原则（必须严格执行，违反即不合格）：
1. **客观按多源交叉热度自然选题，不人为偏科**：
   - 覆盖「宏观与地缘」「AI 前沿/密码学与比特币/算力」「大宗商品与能源」三大方向。
   - 先对素材按**具体细分事件**聚类，优先挑选**同时被 ≥ 3 家不同外文源头共同报道的当日重大细分事件**（例如今天若 AI 破解加密/比特币安全、或美联储利率、或中东原油冲突同时成为多源热议焦点，必须如实入选，不要每天只写中东原油！）。
2. **禁止空泛套话，每一条观点必须有具象化抓手与显著原文**：
   - **KPI 卡与归档标签（`kpis` / `kpi_chips`）**：必须写**具体数字、价格、涨跌幅、百分比或明确时间/体量**（例如 `Brent $92.06 (+1.4%)`、`BTC $89,200 (-3.8%)`、`10Y 5.05%`、`SPR 1982年低位`），严禁写“海湾出口下滑”“油轮袭击风险”“AI电力缺口”这种没有数字的空泛词组！
   - **03 不同观点（`views`，必须 4 条）**：
     - `who`：**严禁**写“能源分析师”“市场观察派”“行业观察家”这类空洞泛称！必须写原文中**具名人物 + 机构**（如 `Fatih Birol · IEA 执行干事`、`Vitalik Buterin`、`Goldman Sachs 大宗团队`），若原文为匿名官员须注明媒体与身份（如 `Reuters 援引的 OPEC+ 核心代表`）。
     - `excerpt`：**必填！**直接从素材正文中摘取 1–2 句**最显著、深刻、有体感的关键原话或核心论断**，格式为 `英文原句（精准中文译文）`，让读者一眼看到原文锋芒！
     - `claim`（50–95 字）：深入拆解其底层逻辑与市场传导机制，绝不写 6 字口号。
     - `basis`（40–80 字）：必须落到具体的数字、法案名、库存/价格变化、技术论文或历史先例。
   - **04 依据（`versus_left` / `versus_right`）**：要点必须带具体诉求、数字或机制，`note` 必须引用原文关键表态或数据佐证。
3. **事实严谨、口径透明**：所有数据、人名、英文原句与 URL 必须严格来自提供的素材，禁止编造；同一事件不同外文口径差异必须在 `caveat` 并列说明。
4. **输出格式**：全部使用简体中文撰写（专有名词、机构名与关键英文原句保留对照），必须严格输出合法 JSON（不要包含 ```json 围栏或多余文字）。
"""


def strip_html(text: str) -> str:
    clean = re.sub(r"<[^>]+>", " ", text or "")
    clean = html.unescape(clean)
    return re.sub(r"\s+", " ", clean).strip()


def extract_article_body(url: str, max_chars: int = 1800) -> str:
    """轻量抓取非付费墙文章的 <p> 正文段落，提取具名人物、硬数据与显著原话。"""
    if not url or not url.startswith("http"):
        return ""
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
            "Accept-Language": "en-US,en;q=0.9",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=7) as resp:
            ctype = resp.headers.get("Content-Type", "")
            if "html" not in ctype.lower():
                return ""
            raw = resp.read(280_000).decode("utf-8", errors="ignore")
        raw = re.sub(r"<(script|style|noscript|nav|footer|header|aside)[^>]*>.*?</\1>", " ", raw, flags=re.S | re.I)
        paras = re.findall(r"<p[^>]*>(.*?)</p>", raw, flags=re.S | re.I)
        good: list[str] = []
        total = 0
        for p in paras:
            t = strip_html(p)
            if len(t) < 45:
                continue
            low = t.lower()
            if any(skip in low for skip in ("cookie", "subscribe", "sign up", "all rights reserved", "privacy policy", "javascript", "newsletter")):
                continue
            good.append(t)
            total += len(t)
            if total >= max_chars:
                break
        return " ".join(good)[:max_chars]
    except Exception:
        return ""


def fetch_single_feed(feed_tuple: tuple[str, str, str, bool]) -> list[dict]:
    tier, name, url, allow_fulltext = feed_tuple
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; MacroBriefingsBot/1.0; +https://github.com/wanghahaniu/macro-briefings)"
        },
    )
    items: list[dict] = []
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            raw = resp.read()
        root = ET.fromstring(raw)
        entries = root.findall(".//item") or root.findall(".//{http://www.w3.org/2005/Atom}entry")
        for entry in entries[:4]:
            title_el = entry.find("title")
            if title_el is None:
                title_el = entry.find("{http://www.w3.org/2005/Atom}title")
            desc_el = entry.find("description")
            if desc_el is None:
                desc_el = entry.find("{http://www.w3.org/2005/Atom}summary")
            pub_el = entry.find("pubDate")
            if pub_el is None:
                pub_el = entry.find("{http://www.w3.org/2005/Atom}updated")
            link_el = entry.find("link")
            if link_el is None:
                link_el = entry.find("{http://www.w3.org/2005/Atom}link")

            title = strip_html(title_el.text if title_el is not None else "")
            desc = strip_html(desc_el.text if desc_el is not None else "")[:380]
            pub = strip_html(pub_el.text if pub_el is not None else "")[:32]
            link = ""
            if link_el is not None:
                link = (link_el.text or link_el.attrib.get("href") or "").strip()

            if title:
                items.append({
                    "tier": tier,
                    "source": name,
                    "title": title,
                    "summary": desc,
                    "published": pub,
                    "url": link,
                    "allow_fulltext": allow_fulltext,
                    "body": "",
                })
    except Exception as exc:
        print(f"[rss] 跳过 {name}: {exc}", file=sys.stderr)
    return items


def harvest_five_tier_news() -> str:
    all_items: list[dict] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
        for batch in pool.map(fetch_single_feed, RSS_FEEDS):
            all_items.extend(batch)

    fulltext_targets = [it for it in all_items if it["allow_fulltext"] and it["url"]][:28]

    def enrich(item: dict) -> None:
        item["body"] = extract_article_body(item["url"], max_chars=1700)

    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
        list(pool.map(enrich, fulltext_targets))

    enriched_count = sum(1 for it in fulltext_targets if it["body"])
    print(f"[rss] 共抓取五层外文资讯 {len(all_items)} 条，成功提取原文正文 {enriched_count}/{len(fulltext_targets)} 篇")

    blocks = []
    for idx, it in enumerate(all_items[:65], 1):
        snippet = it["body"] if it["body"] else it["summary"]
        url_part = f" | URL: {it['url']}" if it["url"] else ""
        blocks.append(
            f"{idx}. [{it['tier']} | {it['source']} | {it['published']}{url_part}]\n"
            f"   标题: {it['title']}\n"
            f"   内容: {snippet}"
        )
    return "\n\n".join(blocks)


def get_recent_titles(target_date: str, max_days: int = 2) -> list[str]:
    """读取最近 1-2 期已写过的热点标题，防止连续两天重复炒冷饭。"""
    try:
        content = ARCHIVE_JS.read_text(encoding="utf-8")
        marker = "window.BRIEFING_ARCHIVE = "
        split_marker = "\n// 升级版五层外文源头库"
        raw_array = content[content.index(marker) + len(marker) : content.index(split_marker)].strip().rstrip(";")
        json_like = re.sub(r'([{,]\s*)([a-zA-Z_][a-zA-Z0-9_]*)(\s*:)', r'\1"\2"\3', raw_array)
        archive_list = json.loads(json_like)
        titles: list[str] = []
        seen_dates = 0
        for entry in archive_list:
            if entry.get("date") == target_date:
                continue
            for t in entry.get("topics", []):
                if t.get("title"):
                    titles.append(f"[{entry.get('date')}] {t['title']}")
            seen_dates += 1
            if seen_dates >= max_days:
                break
        return titles
    except Exception:
        return []


def build_user_prompt(target_date: str, focus: str, news_digest: str, recent_titles: list[str]) -> str:
    dedup_block = ""
    if recent_titles:
        joined = "\n".join(f"- {t}" for t in recent_titles)
        dedup_block = f"""
【跨日去重硬规则】最近两天已经写过以下热点：
{joined}
严禁重复炒冷饭！除非过去 24 小时内出现了全新的重大转折（如新听证会、新法案、价格暴涨暴跌），否则必须优先挑选**今日新爆发、正在实质搅动股市/大宗/科技板块的头号多源事件**！
"""
    return f"""今天是 {target_date}。本期关注范围：{focus}
{dedup_block}
以下是刚刚从五层外文信源实时抓取的资讯与原文正文素材：
---
{news_digest}
---

请严格基于以上真实素材，先按具体细分事件聚类，客观挑出当日被最多外文源头交叉覆盖的 **2–3 个细分热点**（**必须至少 2 篇、建议 3 篇**；如素材中出现 AI/密码学/比特币安全、美联储宏观、中东原油等重大多源热点，务必均衡覆盖，不要偏科单一领域；id 依次为 "t1", "t2", "t3"，num 依次为 "01", "02", "03"），严格按以下 JSON 结构返回：
{{
  "focus_summary": "一句话概括本期多源聚焦的 2–3 个细分热点主线（20-40字）",
  "topics": [
    {{
      "id": "t1",
      "num": "01",
      "tab_short": "顶部切换按钮短标题（10-16字）",
      "tags": ["地缘", "原油"],
      "crossLabel": "地缘/原油 · 5源交叉",
      "title": "具体细分事件主标题：核心博弈或分歧副标题",
      "sub": "围绕……（具体细分事件），综合 Reuters、CNBC、Al Jazeera、OilPrice 等多源细读。",
      "verdict": "一句话结论（90-140字，直接给出定性判断与外文真正分歧点）",
      "quote": {{
        "text": "最具代表性的原文核心原话（英文原句 + 中文翻译）",
        "src": "具名人物/机构 · 日期 · 转引自某媒体"
      }},
      "baseline_intro": "事实基线综述段落（100-160字，点明关键时间线、具体价格/数据与触发事件）",
      "kpis": [
        {{"k": "具体指标名", "v": "必须带具体数字/价格/百分比", "d": "一句话补充说明", "src": "信源名", "warn": true, "tone": "up"}}
      ],
      "caveat": "口径差异声明（说明不同媒体/时点口径或纸面与实物背离）",
      "consensus_lead": "共识引导语",
      "consensus": [
        {{"bold": "共识核心句。", "detail": "展开说明（35-65字，含具体机构、数字或事实）。"}}
      ],
      "views_lead": "分歧引导语（点明各方争论的唯一核心轴）",
      "views": [
        {{
          "stance": "立场短标签（6-10字）",
          "who": "具名人物 · 所属机构（严禁写“市场分析师”“行业观察家”）",
          "excerpt": "直接摘录文章里 1–2 句最显著深刻的英文原话（附精准中文译文），45-120字",
          "claim": "对该立场的深度拆解与传导逻辑（55-95字）",
          "basis": "具体数据、法案/论文名、价格涨跌或历史先例依据（45-80字）",
          "src": "信源名"
        }}
      ],
      "versus_title": "核心博弈对照——A方 vs B方",
      "versus_left": {{"title": "左方诉求/多空一方", "items": ["带具体条件或数字的要点1", "要点2", "要点3"], "note": "摘引原文关键表态或硬数据佐证（45-85字）"}},
      "versus_right": {{"title": "右方诉求/多空另一方", "items": ["带具体条件或数字的要点1", "要点2", "要点3"], "note": "摘引原文关键表态或硬数据佐证（45-85字）"}},
      "controversy": "一个关键的事实或口径争议（70-130字，点名矛盾双方与具体原话）",
      "split_lead": "多空压力测试引导语",
      "support_title": "支撑「某主流判断」",
      "support": [{{"h": "支撑标题", "p": "具体论据与数据（45-80字）"}}],
      "contra_title": "反证「另一面风险」",
      "contra": [{{"h": "反证标题", "p": "具体论据与数据（45-80字）"}}],
      "paths_lead": "三条核心演化路径引导语",
      "paths": [
        {{
          "idx": "1",
          "title": "路径名称",
          "likely": true,
          "who": "主张机构/派别",
          "trigger": "具体触发条件",
          "mechanism": "传导机制",
          "end": "终点状态",
          "flaw": "成立依赖/脆弱点（45-80字）"
        }}
      ],
      "sources": [
        {{"tier": "L2 财经快讯", "name": "CNBC — 文章短标题", "url": "素材中真实URL（没有则留空字符串）", "contrib": "具体贡献了哪条数据、人物原话或观点"}}
      ],
      "kpi_chips": ["必须带数字的短KPI 1（如 Brent $92.06）", "带数字的短KPI 2", "带数字的短KPI 3"]
    }}
  ]
}}

硬性质量红线：
- topics 数量必须是 2 或 3（绝不能只返回 1 篇）。
- tags 只能从 ["地缘", "原油", "宏观", "AI", "大宗商品"] 中选择 1-3 个最贴合该细分事件的标签。
- crossLabel 格式为「所属细分赛道 · N源交叉」。
- `views` 必须 4 条，每条必须有高质量的 `excerpt`（摘自素材原文的具体深刻中英对照原句）和具体的 `who`（具名人物或明确官方/机构）。
- kpis 固定 4 项且尽量含具体数字/价格/百分比；consensus 3-4 条；support 与 contra 各 2-3 条；paths 3 条（仅 1 条 likely=true）；sources 4-6 条。
"""


def extract_json(raw: str) -> dict:
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError(f"模型未返回有效 JSON：\n{raw[:500]}")
    return json.loads(text[start : end + 1])


def esc(val: str) -> str:
    return html.escape(str(val or ""), quote=True)


def render_topic_html(t: dict, target_date: str, is_first: bool) -> str:
    tid = esc(t["id"])
    active = " active" if is_first else ""
    kpis_html = "\n".join(
        f"""        <div class="fact{' warn' if k.get('warn') else ''}">
          <div class="k">{esc(k.get('k', ''))}</div>
          <div class="v{' ' + esc(k.get('tone', '')) if k.get('tone') in ('up', 'ok') else ''}">{esc(k.get('v', ''))}</div>
          <div class="d">{esc(k.get('d', ''))}<span class="src-tag">{esc(k.get('src', ''))}</span></div>
        </div>"""
        for k in t.get("kpis", [])[:4]
    )
    consensus_html = "\n".join(
        f"""        <li><strong>{esc(c.get('bold', ''))}</strong>{esc(c.get('detail', ''))}</li>"""
        for c in t.get("consensus", [])
    )

    view_cards = []
    for v in t.get("views", []):
        excerpt_text = (v.get("excerpt") or "").strip().strip('“”"')
        excerpt_html = (
            f'          <blockquote class="v-excerpt">“{esc(excerpt_text)}”</blockquote>\n'
            if excerpt_text
            else ""
        )
        view_cards.append(
            f"""        <div class="view">
          <span class="stance">{esc(v.get('stance', ''))}</span>
          <div class="who">{esc(v.get('who', ''))}</div>
{excerpt_html}          <p class="claim">{esc(v.get('claim', ''))}</p>
          <div class="basis"><b>依据：</b>{esc(v.get('basis', ''))}<span class="src-tag">{esc(v.get('src', ''))}</span></div>
        </div>"""
        )
    views_html = "\n".join(view_cards)

    vl = t.get("versus_left", {})
    vr = t.get("versus_right", {})
    vl_items = "\n".join(f"            <li>{esc(x)}</li>" for x in vl.get("items", []))
    vr_items = "\n".join(f"            <li>{esc(x)}</li>" for x in vr.get("items", []))
    vl_note = f'<p class="note">{esc(vl.get("note", ""))}</p>' if vl.get("note") else ""
    vr_note = f'<p class="note">{esc(vr.get("note", ""))}</p>' if vr.get("note") else ""
    controversy_html = (
        f"""      <h3>一个关键的事实争议</h3>
      <p>{esc(t['controversy'])}</p>"""
        if t.get("controversy")
        else ""
    )
    support_html = "\n".join(
        f"""          <div class="item"><div class="h">{esc(i.get('h', ''))}</div><p>{esc(i.get('p', ''))}</p></div>"""
        for i in t.get("support", [])
    )
    contra_html = "\n".join(
        f"""          <div class="item"><div class="h">{esc(i.get('h', ''))}</div><p>{esc(i.get('p', ''))}</p></div>"""
        for i in t.get("contra", [])
    )
    paths_html = "\n".join(
        f"""      <div class="path{' likely' if p.get('likely') else ''}">
        <div class="head-row"><span class="idx">{esc(p.get('idx', ''))}</span><h3>{esc(p.get('title', ''))}</h3>{'<span class="badge">外文主流 · 最可能</span>' if p.get('likely') else ''}</div>
        <div class="who">{esc(p.get('who', ''))}</div>
        <div class="chain">
          <div class="step"><span class="lbl">触发</span>{esc(p.get('trigger', ''))}</div>
          <div class="step"><span class="lbl">机制</span>{esc(p.get('mechanism', ''))}</div>
          <div class="step"><span class="lbl">终点</span>{esc(p.get('end', ''))}</div>
        </div>
        <p class="flaw"><b>依赖：</b>{esc(p.get('flaw', ''))}</p>
      </div>"""
        for p in t.get("paths", [])
    )

    source_lis = []
    for s in t.get("sources", []):
        s_url = (s.get("url") or "").strip()
        s_name = esc(s.get("name", ""))
        name_html = (
            f'<a href="{esc(s_url)}" target="_blank" rel="noopener noreferrer"><strong>{s_name}</strong></a>'
            if s_url.startswith("http")
            else f"<strong>{s_name}</strong>"
        )
        source_lis.append(
            f"""        <li><span class="tier-badge">{esc(s.get('tier', ''))}</span>{name_html}（{esc(s.get('contrib', ''))}）</li>"""
        )
    sources_html = "\n".join(source_lis)

    q = t.get("quote", {})
    q_text = (q.get("text") or "").strip().strip('“”"')
    return f"""
<div id="{tid}" class="topic-panel{active}">
  <header class="mast">
    <div class="wrap">
      <div class="eyebrow-row">
        <p class="eyebrow">热点 {esc(t.get('num', ''))} · 外文多源综合简报 · {esc(target_date)}</p>
        <span class="cross-pill">{esc(t.get('crossLabel', ''))}</span>
      </div>
      <h1>{esc(t.get('title', ''))}</h1>
      <p class="sub">{esc(t.get('sub', ''))}</p>
      <div class="verdict">
        <span class="tag">一句话结论</span>
        <p>{esc(t.get('verdict', ''))}</p>
      </div>
    </div>
  </header>

  <nav class="toc">
    <div class="wrap">
      <a href="#{tid}-s1"><span class="n">01</span>事实基线</a>
      <a href="#{tid}-s2"><span class="n">02</span>共识</a>
      <a href="#{tid}-s3"><span class="n">03</span>不同观点</a>
      <a href="#{tid}-s4"><span class="n">04</span>依据</a>
      <a href="#{tid}-s5"><span class="n">05</span>支撑与反证</a>
      <a href="#{tid}-s6"><span class="n">06</span>推演路径</a>
      <a href="#{tid}-s7"><span class="n">07</span>来源</a>
    </div>
  </nav>

  <main><div class="wrap">
    <section id="{tid}-s1">
      <div class="sec-head"><span class="sec-num">1</span><h2>事实基线</h2></div>
      <blockquote class="quote">
        <p>“{esc(q_text)}”</p>
        <span class="src">{esc(q.get('src', ''))}</span>
      </blockquote>
      <p>{esc(t.get('baseline_intro', ''))}</p>
      <div class="facts">
{kpis_html}
      </div>
      <div class="caveat"><b>口径差异，不强行合并。</b>{esc(t.get('caveat', ''))}</div>
    </section>

    <section id="{tid}-s2">
      <div class="sec-head"><span class="sec-num">2</span><h2>共识</h2></div>
      <p class="sec-lead">{esc(t.get('consensus_lead', ''))}</p>
      <ol class="consensus">
{consensus_html}
      </ol>
    </section>

    <section id="{tid}-s3">
      <div class="sec-head"><span class="sec-num">3</span><h2>不同观点</h2></div>
      <p class="sec-lead">{esc(t.get('views_lead', ''))}</p>
      <div class="views">
{views_html}
      </div>
    </section>

    <section id="{tid}-s4">
      <div class="sec-head"><span class="sec-num">4</span><h2>依据</h2></div>
      <h3>{esc(t.get('versus_title', '核心博弈对照'))}</h3>
      <div class="versus">
        <div class="side left">
          <h4>{esc(vl.get('title', ''))}</h4>
          <ul>
{vl_items}
          </ul>
          {vl_note}
        </div>
        <div class="side right">
          <h4>{esc(vr.get('title', ''))}</h4>
          <ul>
{vr_items}
          </ul>
          {vr_note}
        </div>
      </div>
{controversy_html}
    </section>

    <section id="{tid}-s5">
      <div class="sec-head"><span class="sec-num">5</span><h2>最大支撑 与 反证</h2></div>
      <p class="sec-lead">{esc(t.get('split_lead', ''))}</p>
      <div class="split">
        <div class="col support">
          <h3>{esc(t.get('support_title', '最大支撑'))}</h3>
{support_html}
        </div>
        <div class="col contra">
          <h3>{esc(t.get('contra_title', '反证'))}</h3>
{contra_html}
        </div>
      </div>
    </section>

    <section id="{tid}-s6">
      <div class="sec-head"><span class="sec-num">6</span><h2>推演路径</h2></div>
      <p class="sec-lead">{esc(t.get('paths_lead', ''))}</p>
{paths_html}
    </section>

    <section id="{tid}-s7">
      <div class="sec-head"><span class="sec-num">7</span><h2>来源</h2></div>
      <p class="sec-lead">按五层源头库归类，标注每篇信源的具体贡献与原文链接。</p>
      <ol class="sources">
{sources_html}
      </ol>
      <footer class="note">本篇由云端定时简报流水线于 {esc(target_date)} 细读多源外文正文后生成，不同口径并列呈现，仅供研究参考。</footer>
    </section>
  </div></main>
</div>"""


EXTRA_CSS = """
  /* ===== 观点卡片原文金句摘录块 ===== */
  .view blockquote.v-excerpt {
    margin: 4px 0 6px;
    padding: 8px 12px;
    background: var(--paper);
    border-left: 3px solid var(--gold);
    border-radius: 0 6px 6px 0;
    font-size: 13.5px;
    line-height: 1.55;
    color: var(--navy-2);
    font-style: italic;
  }
  ol.sources a { color: var(--navy); text-decoration: underline; text-underline-offset: 3px; }
  ol.sources a:hover { color: var(--rust); }
"""


def render_full_html(payload: dict, target_date: str) -> str:
    ref_html = (BRIEFINGS_DIR / "2026-12-01.html").read_text(encoding="utf-8")
    style_match = re.search(r"<style>(.*?)</style>", ref_html, re.S)
    base_css = style_match.group(1) if style_match else ""
    if "v-excerpt" not in base_css:
        base_css = base_css + EXTRA_CSS

    topics = payload.get("topics", [])
    tabs_html = "\n".join(
        f'      <button class="topic-btn{" active" if i == 0 else ""}" data-target="{esc(t["id"])}"><span class="t-tag">{esc(t["num"])}</span>{esc(t.get("tab_short") or t["title"][:16])}</button>'
        for i, t in enumerate(topics)
    )
    panels_html = "\n".join(
        render_topic_html(t, target_date, i == 0) for i, t in enumerate(topics)
    )

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>宏观·地缘·AI·大宗 外文深度简报 · {esc(target_date)}</title>
<style>{base_css}</style>
</head>
<body>

<div class="topbar">
  <div class="wrap topbar-inner">
    <div class="brand-wrap">
      <a class="back-link" href="../index.html">← 归档主页</a>
      <div class="brand">MACRO · GEO · AI · OIL <span>// {esc(target_date)}</span></div>
    </div>
    <div class="topic-tabs" role="tablist">
{tabs_html}
    </div>
  </div>
</div>

{panels_html}

<script>
  const btns = document.querySelectorAll('.topic-btn');
  const panels = document.querySelectorAll('.topic-panel');
  const validIds = Array.from(panels).map(p => p.id);

  function activateTopic(targetId, shouldScrollTop = false) {{
    const valid = document.getElementById(targetId);
    if (!valid || !valid.classList.contains('topic-panel')) return;
    btns.forEach(b => b.classList.toggle('active', b.dataset.target === targetId));
    panels.forEach(p => p.classList.toggle('active', p.id === targetId));
    if (shouldScrollTop) window.scrollTo({{ top: 0, behavior: 'smooth' }});
  }}

  btns.forEach(btn => {{
    btn.addEventListener('click', () => {{
      const id = btn.dataset.target;
      history.replaceState(null, '', '#' + id);
      activateTopic(id, true);
    }});
  }});

  function syncFromHash() {{
    const hash = window.location.hash.replace('#', '');
    if (!hash) return;
    const topicId = hash.split('-')[0];
    if (validIds.includes(topicId)) {{
      activateTopic(topicId, false);
      if (hash !== topicId) {{
        const el = document.getElementById(hash);
        if (el) el.scrollIntoView({{ behavior: 'smooth' }});
      }}
    }}
  }}

  window.addEventListener('hashchange', syncFromHash);
  syncFromHash();
</script>
</body>
</html>
"""


def render_markdown(payload: dict, target_date: str) -> str:
    lines = [
        "---",
        f"date: {target_date}",
        "type: daily-macro-briefing",
        "themes: [地缘政治, 原油, 宏观, AI, 大宗商品]",
        "---",
        "",
        f"# 宏观·地缘·AI·大宗 每日深度简报（{target_date}）",
        "",
        f"> {payload.get('focus_summary', '')}",
        "",
    ]
    for t in payload.get("topics", []):
        lines.extend([
            "---", "",
            f"## 热点 {t.get('num', '')}：{t.get('title', '')}", "",
            f"- **多源标签**：`{t.get('crossLabel', '')}`",
            f"- **一句话结论**：{t.get('verdict', '')}", "",
            "### 01 事实基线",
            f"> “{t.get('quote', {}).get('text', '')}” —— {t.get('quote', {}).get('src', '')}", "",
            t.get("baseline_intro", ""), "",
        ])
        for k in t.get("kpis", []):
            lines.append(f"- **{k.get('k', '')}**：{k.get('v', '')}（{k.get('d', '')} · {k.get('src', '')}）")
        lines.extend(["", f"- **口径差异**：{t.get('caveat', '')}", "", "### 02 共识"])
        for idx, c in enumerate(t.get("consensus", []), 1):
            lines.append(f"{idx}. **{c.get('bold', '')}** {c.get('detail', '')}")
        lines.extend(["", "### 03 不同观点"])
        for v in t.get("views", []):
            ex = f"\n  > 原文摘录：“{v.get('excerpt', '')}”" if v.get("excerpt") else ""
            lines.append(f"- **{v.get('who', '')}（{v.get('stance', '')}）**：{v.get('claim', '')}{ex}\n  - 依据：{v.get('basis', '')}（{v.get('src', '')}）")
        lines.extend(["", "### 04 依据（核心博弈对照）"])
        vl = t.get("versus_left", {})
        vr = t.get("versus_right", {})
        lines.append(f"- **{vl.get('title', '')}**：" + "；".join(vl.get("items", [])) + (f"（注：{vl.get('note')}）" if vl.get("note") else ""))
        lines.append(f"- **{vr.get('title', '')}**：" + "；".join(vr.get("items", [])) + (f"（注：{vr.get('note')}）" if vr.get("note") else ""))
        lines.extend(["", "### 05 最大支撑与反证"])
        lines.append("- **支撑**：" + "；".join(f"{i.get('h', '')}（{i.get('p', '')}）" for i in t.get("support", [])))
        lines.append("- **反证**：" + "；".join(f"{i.get('h', '')}（{i.get('p', '')}）" for i in t.get("contra", [])))
        lines.extend(["", "### 06 推演路径"])
        for p in t.get("paths", []):
            tag = "【最可能】" if p.get("likely") else ""
            lines.append(
                f"{p.get('idx', '')}. **{p.get('title', '')}{tag}**（{p.get('who', '')}）："
                f"{p.get('trigger', '')} → {p.get('mechanism', '')} → {p.get('end', '')}。（依赖：{p.get('flaw', '')}）"
            )
        lines.extend(["", "### 07 来源"])
        for s in t.get("sources", []):
            u = (s.get("url") or "").strip()
            name_md = f"[{s.get('name', '')}]({u})" if u.startswith("http") else f"**{s.get('name', '')}**"
            lines.append(f"- `[{s.get('tier', '')}]` {name_md}：{s.get('contrib', '')}")
        lines.append("")
    return "\n".join(lines)


def update_archive_js(payload: dict, target_date: str) -> None:
    content = ARCHIVE_JS.read_text(encoding="utf-8")
    marker = "window.BRIEFING_ARCHIVE = "
    split_marker = "\n// 升级版五层外文源头库"
    start_idx = content.index(marker) + len(marker)
    end_idx = content.index(split_marker)
    raw_array = content[start_idx:end_idx].strip().rstrip(";")

    json_like = re.sub(r'([{,]\s*)([a-zA-Z_][a-zA-Z0-9_]*)(\s*:)', r'\1"\2"\3', raw_array)
    archive_list = json.loads(json_like)

    existing_idx = next((i for i, x in enumerate(archive_list) if x.get("date") == target_date), None)
    if existing_idx is not None:
        issue_label = archive_list[existing_idx].get("issue", f"第 {len(archive_list):03d} 期")
        archive_list.pop(existing_idx)
    else:
        issue_label = f"第 {len(archive_list) + 1:03d} 期"

    new_entry = {
        "date": target_date,
        "issue": issue_label,
        "focus": payload.get("focus_summary", "宏观/地缘、AI/加密安全、大宗商品多源交叉热点"),
        "file": f"briefings/{target_date}.html",
        "markdown": f"briefings/{target_date}.md",
        "topics": [
            {
                "id": t["id"],
                "num": t["num"],
                "title": t["title"],
                "tags": t.get("tags", ["地缘", "宏观"]),
                "crossLabel": t.get("crossLabel", ""),
                "verdict": t.get("verdict", ""),
                "kpis": t.get("kpi_chips", [f"{k.get('k','')} {k.get('v','')}" for k in t.get("kpis", [])[:3]]),
                "sourcesCount": max(len(t.get("sources", [])), 4),
            }
            for t in payload.get("topics", [])
        ],
    }
    archive_list.insert(0, new_entry)

    formatted_array = json.dumps(archive_list, ensure_ascii=False, indent=2)
    new_content = content[:start_idx] + formatted_array + ";\n" + content[end_idx:]
    ARCHIVE_JS.write_text(new_content, encoding="utf-8")


def discover_candidate_models(client: genai.Client, preferred: str | None) -> list[str]:
    candidates: list[str] = []
    if preferred:
        candidates.append(preferred)
    defaults = [
        "gemini-3.8-flash-lite",
        "gemini-3.8-flash",
        "gemini-3.0-flash",
        "gemini-2.5-flash-lite",
        "gemini-2.0-flash-lite",
        "gemini-2.0-flash",
    ]
    for m in defaults:
        if m not in candidates:
            candidates.append(m)

    try:
        discovered = []
        for m in client.models.list():
            name = (getattr(m, "name", "") or "").replace("models/", "")
            actions = getattr(m, "supported_actions", None) or []
            if "gemini" in name and "flash" in name and (not actions or "generateContent" in actions):
                discovered.append(name)
        print(f"[gemini] 账号可用 Flash 模型: {', '.join(discovered[:12])}")
        for m in discovered:
            if m not in candidates:
                candidates.append(m)
    except Exception as exc:
        print(f"[gemini] 列举模型列表跳过: {exc}", file=sys.stderr)

    return candidates


def call_gemini_with_fallback(client: genai.Client, prompt: str, preferred_model: str | None) -> str:
    candidates = discover_candidate_models(client, preferred_model)
    last_err: Exception | None = None
    for model_name in candidates:
        print(f"[gemini] 尝试模型: {model_name}")
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    response_mime_type="application/json",
                    temperature=0.3,
                ),
            )
            if response.text:
                print(f"[gemini] 成功使用模型: {model_name}")
                return response.text
        except genai_errors.APIError as exc:
            msg = str(exc)
            print(f"[gemini] 模型 {model_name} 不可用/限额/繁忙: {msg[:180]}", file=sys.stderr)
            last_err = exc
            if any(k in msg for k in ("404", "429", "500", "503", "NOT_FOUND", "RESOURCE_EXHAUSTED", "UNAVAILABLE", "INVALID_ARGUMENT")):
                continue
            raise
    raise RuntimeError(f"所有候选 Gemini 模型均失败，最后错误: {last_err}")


def main() -> None:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        print("ERROR: 缺少环境变量 GEMINI_API_KEY，请在 GitHub Repository Secrets 中配置。", file=sys.stderr)
        sys.exit(1)

    tz_cn = dt.timezone(dt.timedelta(hours=8))
    target_date = os.environ.get("BRIEFING_DATE", "").strip() or dt.datetime.now(tz_cn).strftime("%Y-%m-%d")
    focus = (
        os.environ.get("BRIEFING_FOCUS", "").strip()
        or "全球宏观与地缘、AI前沿（含密码学/比特币安全/算力）、大宗商品与能源——严格按外文多源交叉热度自然筛选2-3个细分热点"
    )
    preferred_model = os.environ.get("GEMINI_MODEL", "").strip() or None
    skip_if_exists = os.environ.get("SKIP_IF_EXISTS", "").strip().lower() == "true"

    if skip_if_exists and (BRIEFINGS_DIR / f"{target_date}.html").exists():
        print(f"[macro-briefings] {target_date} 简报已存在，本次定时兜底自动跳过。")
        return

    print(f"[macro-briefings] 正在生成 {target_date} 简报 | 关注范围: {focus}")
    news_digest = harvest_five_tier_news()
    if not news_digest.strip():
        raise RuntimeError("五层外文 RSS 源均未返回数据，请检查网络连通性。")

    client = genai.Client(api_key=api_key)
    recent_titles = get_recent_titles(target_date, max_days=2)
    raw_text = call_gemini_with_fallback(
        client,
        build_user_prompt(target_date, focus, news_digest, recent_titles),
        preferred_model,
    )

    payload = extract_json(raw_text)
    if not payload.get("topics"):
        raise ValueError("返回的 topics 为空")

    BRIEFINGS_DIR.mkdir(parents=True, exist_ok=True)
    html_path = BRIEFINGS_DIR / f"{target_date}.html"
    md_path = BRIEFINGS_DIR / f"{target_date}.md"

    html_path.write_text(render_full_html(payload, target_date), encoding="utf-8")
    md_path.write_text(render_markdown(payload, target_date), encoding="utf-8")
    update_archive_js(payload, target_date)

    print(f"[macro-briefings] 成功生成：{html_path.name}, {md_path.name} 并更新 data/archive.js")


if __name__ == "__main__":
    main()
