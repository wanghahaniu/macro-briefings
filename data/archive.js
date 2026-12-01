// 每日宏观·地缘·AI·大宗简报归档索引（纯 JS 变量，兼容本地 file:// 双击打开与 GitHub Pages）
window.BRIEFING_ARCHIVE = [
  {
    "date": "2026-12-01",
    "issue": "第 001 期",
    "focus": "中东地缘冲突升级与OPEC+产量博弈，叠加AI技术出口管制与安全合规压力。",
    "file": "briefings/2026-12-01.html",
    "markdown": "briefings/2026-12-01.md",
    "topics": [
      {
        "id": "t1",
        "num": "01",
        "title": "中东地缘冲突加剧：胡塞武装袭击与OPEC+产量决策的博弈",
        "tags": [
          "地缘",
          "原油"
        ],
        "crossLabel": "地缘/原油 · 6源交叉",
        "verdict": "中东地缘风险溢价与OPEC+产量僵局形成对冲，市场处于供应中断担忧与需求疲软的拉锯中，地缘冲突已直接威胁能源基础设施安全。",
        "kpis": [
          "SPR历史低位",
          "OPEC配额僵局",
          "地缘风险溢价"
        ],
        "sourcesCount": 5
      },
      {
        "id": "t2",
        "num": "02",
        "title": "AI技术出口管制与企业合规：中国与美国的双向博弈",
        "tags": [
          "AI",
          "宏观"
        ],
        "crossLabel": "AI/宏观 · 4源交叉",
        "verdict": "全球AI技术竞争已进入“合规与管制”深水区，中国加强出口管制与美国强化企业合规审查，标志着AI技术已成为地缘政治核心资产。",
        "kpis": [
          "出口管制清单",
          "合规成本激增",
          "技术生态割裂"
        ],
        "sourcesCount": 4
      }
    ]
  }
];

// 升级版五层外文源头库（适配：宏观/地缘 × AI × 大宗商品）
window.SOURCE_LIBRARY = [
  {
    tier: "L1",
    name: "深度分析 / 评论",
    role: "研究骨架 · 最高优先",
    desc: "提供结构性框架、核心分歧轴与长周期判断，避免陷入碎片化快讯噪音。",
    items: [
      { name: "Financial Times (FT)", focus: "宏观 / 地缘 / 能源 / 欧亚资本", bias: "全球自由市场与金融建制视角" },
      { name: "The Economist", focus: "地缘政治 / 宏观政策 / AI 产业周期", bias: "经典英美自由主义分析框架" },
      { name: "Foreign Affairs / Foreign Policy", focus: "大国博弈 / 制裁机制 / 中东与亚太安全", bias: "华盛顿外交与安全建制派" },
      { name: "Bloomberg Opinion", focus: "央行政策 / 大宗商品周期 / 能源转型", bias: "华尔街与全球宏观市场视角" },
      { name: "SemiAnalysis / Stratechery", focus: "AI 算力芯片 / 数据中心电力瓶颈", bias: "半导体与科技产业硬核一线视角" },
      { name: "Project Syndicate / War on the Rocks", focus: "全球经济学家专栏 / 军事冲突推演", bias: "多国前政要、学者与防务专家" }
    ]
  },
  {
    tier: "L2",
    name: "通讯社 / 财经快讯",
    role: "事实基线 · 时效与报价",
    desc: "第一时间锁定原话、收盘价、会议决议与独家消息源，作为 01 事实基线的锚点。",
    items: [
      { name: "Reuters", focus: "OPEC+ 独家消息 / 原油与航运突发", bias: "中性事实基线，善用匿名高级信源" },
      { name: "Bloomberg", focus: "跨资产定价 / 美联储 / 大宗与科技 CapEx", bias: "市场交易与机构资金视角" },
      { name: "CNBC / WSJ", focus: "美国内政治与能源政策 / 华尔街情绪", bias: "美股与美国政策风向" },
      { name: "AP / BBC", focus: "地缘冲突现场事实交叉核验", bias: "公共通讯社基线" }
    ]
  },
  {
    tier: "L3",
    name: "区域与产业媒体",
    role: "当事方视角 · 必标立场",
    desc: "补齐欧美主流媒体盲区，捕捉海湾、亚洲供应链与欧洲监管的真实底线与情绪。",
    items: [
      { name: "Al Jazeera / The National / Gulf News", focus: "海湾产油国、伊朗、霍尔木兹与中东 AI 布局", bias: "卡塔尔/阿联酋区域当事方视角" },
      { name: "Middle East Eye / Al Arabiya", focus: "中东幕后博弈、伊拉克/沙特官方表态", bias: "分别偏独立/海湾亲沙特立场，需对照读" },
      { name: "Politico / Euractiv", focus: "美欧关税、能源安全与 AI 监管立法", bias: "华盛顿与布鲁塞尔政策圈内视角" },
      { name: "SCMP / Nikkei Asia / DigiTimes", focus: "中国补库需求、亚洲半导体与关键矿产供应链", bias: "亚太与中国周边产业链视角" }
    ]
  },
  {
    tier: "L4",
    name: "智库与国际机构",
    role: "专家判断源头",
    desc: "追踪有长期研究积累的具名专家（如 ICG、CSIS、IISS），用于提炼 03 分歧与 06 推演路径。",
    items: [
      { name: "CSIS / Atlantic Council", focus: "关键矿产、Pax Silica 算力安全、中东能源", bias: "美国战略与技术政策智库" },
      { name: "ICG / IISS / Carnegie / Brookings", focus: "冲突升级阈值、军事能力评估、外交博弈", bias: "防务与危机预防专家源头" },
      { name: "PIIE / Bruegel / IMF / BIS", focus: "关税通胀测算、全球利率与财政债务", bias: "宏观经济与国际金融权威机构" },
      { name: "Goldman / JPM / ING / RBC 公开观点", focus: "原油过剩平衡表、铜/金跨资产周期", bias: "卖方大宗与宏观研究框架" }
    ]
  },
  {
    tier: "L5",
    name: "垂直行业与硬数据",
    role: "事实锚点 · 反证叙事",
    desc: "用高频物理数据（船期、通行率、库存、装机量）检验政治表态与媒体叙事的真伪。",
    items: [
      { name: "Kpler / Baird Maritime", focus: "霍尔木兹通行率、油轮追踪、影子船队与库存", bias: "高频航运与实物货流硬数据" },
      { name: "IEA / EIA", focus: "全球原油供需平衡表、战略储备与过剩预测", bias: "官方能源统计与预测基准" },
      { name: "Argus Media / S&P Global Platts / ICIS", focus: "OPEC+ 产能评估、现货升贴水与炼厂利润", bias: "大宗商品定价基准机构" },
      { name: "BloombergNEF (BNEF) / Epoch AI", focus: "全球 AI 数据中心用电、燃气轮机与电网负荷", bias: "能源转型与算力基础设施量化预测" },
      { name: "Fastmarkets / Wood Mackenzie", focus: "铜、锂、铀、稀土供需缺口与矿山资本开支", bias: "上游矿产与金属垂直研究" }
    ]
  }
];
