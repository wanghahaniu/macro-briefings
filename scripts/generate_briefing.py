#!/usr/bin/env python3
"""
每日「宏观/地缘 × AI × 大宗商品」外文交叉热点云端生成脚本（方案 A：免费五层 RSS 抓源 + Gemini 模型自动降级）
- 零额外搜索费用：直接并发抓取五层外文高质量 RSS 源（FT / CNBC / Al Jazeera / OilPrice / EIA / CSIS / Google News Reuters&Bloomberg 等）
- 智能模型发现与降级：自动尝试可用且有额度的 Gemini Flash / Flash-Lite 模型，支持纯 JSON 输出
- 确定性渲染：
  1) briefings/YYYY-MM-DD.html（7 段式编辑风简报页）
  2) briefings/YYYY-MM-DD.md（Obsidian 兼容 Markdown 存档）
  3) data/archive.js（自动更新归档索引顶部记录）
"""

from __future__ import annotations

import concurrent.futures
import datetime as dt
import html
import json
import os
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

from google import genai
from google.genai import errors as genai_errors
from google.genai import types

ROOT = Path(__file__).resolve().parent.parent
BRIEFINGS_DIR = ROOT / "briefings"
ARCHIVE_JS = ROOT / "data" / "archive.js"

# 五层外文免费 RSS 源头清单
RSS_FEEDS = [
    ("L1 深度分析", "Financial Times", "https://www.ft.com/world?format=rss"),
    ("L1 深度分析", "The Economist", "https://www.economist.com/finance-and-economics/rss.xml"),
    ("L2 通讯社", "Reuters (via Google News)", "https://news.google.com/rss/search?q=site:reuters.com+(oil+OR+OPEC+OR+Hormuz+OR+geopolitics+OR+commodities)+when:3d&hl=en-US&gl=US&ceid=US:en"),
    ("L2 通讯社", "Bloomberg (via Google News)", "https://news.google.com/rss/search?q=site:bloomberg.com+(crude+oil+OR+AI+energy+OR+Fed+OR+copper+OR+OPEC)+when:3d&hl=en-US&gl=US&ceid=US:en"),
    ("L2 财经快讯", "CNBC Energy & World", "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=19836768"),
    ("L2 财经快讯", "CNBC World", "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=100727362"),
    ("L3 区域媒体", "Al Jazeera", "https://www.aljazeera.com/xml/rss/all.xml"),
    ("L3 区域媒体", "The National (via Google News)", "https://news.google.com/rss/search?q=site:thenationalnews.com+(oil+OR+OPEC+OR+Iran+OR+AI+energy)+when:3d&hl=en-US&gl=US&ceid=US:en"),
    ("L4 顶级智库", "CSIS", "https://www.csis.org/analysis/feed"),
    ("L4 顶级智库", "Atlantic Council", "https://www.atlanticcouncil.org/feed/"),
    ("L5 垂直数据", "OilPrice.com", "https://oilprice.com/rss/main"),
    ("L5 垂直数据", "EIA Today in Energy", "https://www.eia.gov/rss/todayinenergy.xml"),
    ("L5 垂直数据", "AI & Energy (via Google News)", "https://news.google.com/rss/search?q=(AI+data+center+energy+OR+natural+gas+OR+copper+OR+Pax+Silica)+when:3d&hl=en-US&gl=US&ceid=US:en"),
]

SYSTEM_PROMPT = """你是一位服务于顶级宏观对冲基金与地缘研究团队的情报分析师。
你的任务是基于提供给你的五层外文实时资讯素材（来自 FT、Economist、Reuters、Bloomberg、CNBC、Al Jazeera、The National、CSIS、Atlantic Council、OilPrice、EIA 等），筛选当日最值得深研的 2–3 个「多源交叉覆盖的细分热点」。

核心选题原则（极其重要）：
1. **领域范围**：聚焦「宏观/地缘」「AI」「大宗商品（尤其原油/能源/金属）」三大领域。
2. **什么是“交叉热点”**：指**信源交叉（Multi-source Convergence）**，而不是强行把不同领域拼在一起！必须先将素材按**具体细分事件**聚类，优先挑选**同时被多家（≥ 3 家）不同外文源头、尤其是跨不同层级或不同立场（如通讯社 + 区域媒体 + 智库/垂直数据）共同报道的单一细分话题**。
3. **切口要细、深挖透彻**：就像围绕“某一句关键表态 + 某次具体冲突/会议/政策”展开 6 源细读那样，聚焦具体细分事件，严禁写成泛泛的大行业综述，也严禁为了跨界而硬凑不相关的话题。
4. **事实严谨**：所有数据、价格、人物姓名、机构观点必须严格基于提供的实时新闻素材，禁止编造；同一细分事件若不同外文口径存在差异，必须在 caveat 中并列说明，绝不强行合并。
5. **输出格式**：全部使用简体中文撰写（专有名词、机构名、原话关键短语可保留英文对照），必须严格输出合法 JSON（不要包含 ```json 代码块围栏或额外解释文字）。
"""


def strip_html(text: str) -> str:
    clean = re.sub(r"<[^>]+>", " ", text or "")
    clean = html.unescape(clean)
    return re.sub(r"\s+", " ", clean).strip()


def fetch_single_feed(feed_tuple: tuple[str, str, str]) -> list[dict]:
    tier, name, url = feed_tuple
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
        # 兼容 RSS 2.0 (<item>) 与 Atom (<entry>)
        entries = root.findall(".//item") or root.findall(".//{http://www.w3.org/2005/Atom}entry")
        for entry in entries[:6]:
            title_el = entry.find("title")
            if title_el is None:
                title_el = entry.find("{http://www.w3.org/2005/Atom}title")
            desc_el = entry.find("description")
            if desc_el is None:
                desc_el = entry.find("{http://www.w3.org/2005/Atom}summary")
            pub_el = entry.find("pubDate")
            if pub_el is None:
                pub_el = entry.find("{http://www.w3.org/2005/Atom}updated")

            title = strip_html(title_el.text if title_el is not None else "")
            desc = strip_html(desc_el.text if desc_el is not None else "")[:280]
            pub = strip_html(pub_el.text if pub_el is not None else "")[:32]
            if title:
                items.append({
                    "tier": tier,
                    "source": name,
                    "title": title,
                    "summary": desc,
                    "published": pub,
                })
    except Exception as exc:
        print(f"[rss] 跳过 {name}: {exc}", file=sys.stderr)
    return items


def harvest_five_tier_news() -> str:
    all_items: list[dict] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        for batch in pool.map(fetch_single_feed, RSS_FEEDS):
            all_items.extend(batch)

    print(f"[rss] 共抓取五层外文资讯 {len(all_items)} 条")
    lines = []
    for idx, it in enumerate(all_items[:60], 1):
        lines.append(
            f"{idx}. [{it['tier']} | {it['source']} | {it['published']}] {it['title']} — {it['summary']}"
        )
    return "\n".join(lines)


def build_user_prompt(target_date: str, focus: str, news_digest: str) -> str:
    return f"""今天是 {target_date}。本期重点关注方向：{focus}

以下是刚刚从五层外文信源实时抓取的最新资讯素材（共 {len(news_digest.splitlines())} 条）：
---
{news_digest}
---

请严格基于以上真实素材，先按具体细分事件聚类，挑出被最多外文源头交叉覆盖的 2–3 个细分热点（默认 3 个，若当天高质量多源重叠事件仅 2 个则输出 2 个；id 依次为 "t1", "t2", "t3"，num 依次为 "01", "02", "03"），严格按以下 JSON 结构返回：
{{
  "focus_summary": "一句话概括本期多源聚焦的细分热点主线（20-35字）",
  "topics": [
    {{
      "id": "t1",
      "num": "01",
      "tab_short": "顶部切换按钮短标题（10-16字）",
      "tags": ["地缘", "原油"],
      "crossLabel": "地缘/原油 · 5源交叉",
      "title": "具体细分事件主标题：核心博弈或分歧副标题",
      "sub": "围绕……（具体细分事件），综合 Reuters、Bloomberg、Al Jazeera、OilPrice 等多源细读。",
      "verdict": "一句话结论（80-130字，直接给出定性判断与外文真正分歧点）",
      "quote": {{
        "text": "最具代表性的原话或核心报道判断",
        "src": "人物/机构 · 日期 · 转引自某媒体"
      }},
      "baseline_intro": "事实基线综述段落（80-150字）",
      "kpis": [
        {{"k": "指标名", "v": "核心数值", "d": "一句话补充说明", "src": "信源名", "warn": true, "tone": "up"}}
      ],
      "caveat": "口径差异声明（说明不同媒体/时点口径或纸面与实物背离）",
      "consensus_lead": "共识引导语",
      "consensus": [
        {{"bold": "共识核心句。", "detail": "展开说明。"}}
      ],
      "views_lead": "分歧引导语",
      "views": [
        {{"stance": "立场短标签", "who": "人物/机构", "claim": "核心主张", "basis": "支撑依据", "src": "信源"}}
      ],
      "versus_title": "核心博弈对照——A方 vs B方",
      "versus_left": {{"title": "左方诉求/多空一方", "items": ["要点1", "要点2", "要点3"], "note": "补充注释"}},
      "versus_right": {{"title": "右方诉求/多空另一方", "items": ["要点1", "要点2", "要点3"], "note": "补充注释"}},
      "controversy": "一个关键事实争议（60-120字，如无则留空字符串）",
      "split_lead": "多空压力测试引导语",
      "support_title": "支撑「某主流判断」",
      "support": [{{"h": "支撑标题", "p": "具体论据"}}],
      "contra_title": "反证「另一面风险」",
      "contra": [{{"h": "反证标题", "p": "具体论据"}}],
      "paths_lead": "三条核心演化路径引导语",
      "paths": [
        {{
          "idx": "1",
          "title": "路径名称",
          "likely": true,
          "who": "主张机构/派别",
          "trigger": "触发条件",
          "mechanism": "传导机制",
          "end": "终点状态",
          "flaw": "成立依赖/脆弱点"
        }}
      ],
      "sources": [
        {{"tier": "L2 通讯社", "name": "Reuters / Bloomberg", "contrib": "具体贡献了什么信息"}}
      ],
      "kpi_chips": ["归档卡片短KPI 1", "归档卡片短KPI 2", "归档卡片短KPI 3"]
    }}
  ]
}}

要求：
- tags 只能从 ["地缘", "原油", "宏观", "AI", "大宗商品"] 中选择 1-3 个最贴合该细分事件的标签。
- crossLabel 格式为「所属细分赛道 · N源交叉」（N 为该话题实际交叉覆盖的独立外文源头数量）。
- kpis 固定 4 项；tone 可为 "up"、"ok" 或 ""。
- consensus 3-4 条；views 4 条；support 与 contra 各 2-3 条；paths 3 条（仅 1 条 likely=true）；sources 4-6 条（务必列出实际交叉报道该细分事件的多家不同层级源头）。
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
    views_html = "\n".join(
        f"""        <div class="view">
          <span class="stance">{esc(v.get('stance', ''))}</span>
          <div class="who">{esc(v.get('who', ''))}</div>
          <p class="claim">{esc(v.get('claim', ''))}</p>
          <div class="basis"><b>依据：</b>{esc(v.get('basis', ''))}<span class="src-tag">{esc(v.get('src', ''))}</span></div>
        </div>"""
        for v in t.get("views", [])
    )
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
    sources_html = "\n".join(
        f"""        <li><span class="tier-badge">{esc(s.get('tier', ''))}</span><strong>{esc(s.get('name', ''))}</strong>（{esc(s.get('contrib', ''))}）</li>"""
        for s in t.get("sources", [])
    )

    q = t.get("quote", {})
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
        <p>“{esc(q.get('text', ''))}”</p>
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
      <p class="sec-lead">按五层源头库归类，标注每篇信源的具体贡献。</p>
      <ol class="sources">
{sources_html}
      </ol>
      <footer class="note">本篇由云端定时简报流水线于 {esc(target_date)} 生成，多源口径并列呈现，仅供研究参考。</footer>
    </section>
  </div></main>
</div>"""


def render_full_html(payload: dict, target_date: str) -> str:
    ref_html = (BRIEFINGS_DIR / "2026-12-01.html").read_text(encoding="utf-8")
    style_match = re.search(r"<style>.*?</style>", ref_html, re.S)
    style_block = style_match.group(0) if style_match else ""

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
<title>宏观·地缘·原油·AI 外文深度简报 · {esc(target_date)}</title>
{style_block}
</head>
<body>

<div class="topbar">
  <div class="wrap topbar-inner">
    <div class="brand-wrap">
      <a class="back-link" href="../index.html">← 归档主页</a>
      <div class="brand">MACRO · GEO · OIL · AI <span>// {esc(target_date)}</span></div>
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
        f"# 宏观·地缘·原油·AI 每日深度简报（{target_date}）",
        "",
        f"> {payload.get('focus_summary', '')}",
        "",
    ]
    for t in payload.get("topics", []):
        lines.extend([
            "---", "",
            f"## 热点 {t.get('num', '')}：{t.get('title', '')}", "",
            f"- **交叉标签**：`{t.get('crossLabel', '')}`",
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
            lines.append(f"- **{v.get('who', '')}（{v.get('stance', '')}）**：{v.get('claim', '')} 依据：{v.get('basis', '')}（{v.get('src', '')}）")
        lines.extend(["", "### 04 依据（核心博弈对照）"])
        vl = t.get("versus_left", {})
        vr = t.get("versus_right", {})
        lines.append(f"- **{vl.get('title', '')}**：" + "；".join(vl.get("items", [])))
        lines.append(f"- **{vr.get('title', '')}**：" + "；".join(vr.get("items", [])))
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
            lines.append(f"- `[{s.get('tier', '')}]` **{s.get('name', '')}**：{s.get('contrib', '')}")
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
        "focus": payload.get("focus_summary", "宏观/地缘 × AI × 大宗商品交叉热点"),
        "file": f"briefings/{target_date}.html",
        "markdown": f"briefings/{target_date}.md",
        "topics": [
            {
                "id": t["id"],
                "num": t["num"],
                "title": t["title"],
                "tags": t.get("tags", ["地缘", "原油"]),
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
    # 优先尝试当前轻量/高额度 Flash 系列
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

    # 动态探测账号下支持 generateContent 的其余可用模型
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
    focus = os.environ.get("BRIEFING_FOCUS", "").strip() or "宏观/地缘、AI、大宗商品（优先筛选多家外文源头交叉覆盖的原油与地缘细分事件）"
    preferred_model = os.environ.get("GEMINI_MODEL", "").strip() or None
    skip_if_exists = os.environ.get("SKIP_IF_EXISTS", "").strip().lower() == "true"

    if skip_if_exists and (BRIEFINGS_DIR / f"{target_date}.html").exists():
        print(f"[macro-briefings] {target_date} 简报已存在，本次定时兜底自动跳过。")
        return

    print(f"[macro-briefings] 正在生成 {target_date} 简报 | 关注方向: {focus}")
    news_digest = harvest_five_tier_news()
    if not news_digest.strip():
        raise RuntimeError("五层外文 RSS 源均未返回数据，请检查网络连通性。")

    client = genai.Client(api_key=api_key)
    raw_text = call_gemini_with_fallback(client, build_user_prompt(target_date, focus, news_digest), preferred_model)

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
