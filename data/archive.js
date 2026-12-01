// 每日宏观·地缘·AI·大宗简报归档索引（纯 JS 变量，兼容本地 file:// 双击打开与 GitHub Pages）
window.BRIEFING_ARCHIVE = [
  {
    date: "2026-12-01",
    issue: "第 001 期",
    focus: "地缘 × 原油为主线，延伸宏观通胀与 AI 能源交叉",
    file: "briefings/2026-12-01.html",
    markdown: "briefings/2026-12-01.md",
    topics: [
      {
        id: "t1",
        num: "01",
        title: "OPEC+ 2027 配额难产与伊拉克“退群”风波：战时产能基线失灵下的卡特尔权威危机",
        tags: ["地缘", "原油"],
        crossLabel: "地缘 × 原油 × 卡特尔治理",
        verdict: "伊拉克“考虑暂停会籍”的放风与随后否认，表面是一场 100 万桶/日的产能评估技术争执，实质暴露出中东冲突延宕近一年后，OPEC+ 已陷入“产能不可验证、配额难以硬约束”的治理困境。",
        kpis: ["评估缺口 100 万桶/日", "配额延至 2027-06-06", "Brent $90–91"],
        sourcesCount: 8
      },
      {
        id: "t2",
        num: "02",
        title: "11 月油价暴跌 20% 与 IEA“花瓶已碎”警告：霍尔木兹实物风险 vs 2027 过剩与美联储喘息",
        tags: ["地缘", "原油", "宏观"],
        crossLabel: "地缘 × 原油 × 宏观通胀",
        verdict: "全球原油正处于“纸面过剩”与“物理脆弱”的极端撕裂中：11 月近 20% 的暴跌为美联储送来通胀喘息，但 Kpler 仅 55% 的霍尔木兹通行率说明物理供应链并未修复。",
        kpis: ["11月暴跌 19–20%", "霍尔木兹通行 ~55%", "IEA 过剩 +1.7~2.0 mb/d"],
        sourcesCount: 9
      },
      {
        id: "t3",
        num: "03",
        title: "海湾“油气换算力”与美国《硅和平》（Pax Silica）：AI 电力饥渴如何改写全球能源地缘版图",
        tags: ["地缘", "AI", "大宗商品"],
        crossLabel: "地缘 × 油气能源 × AI 算力",
        verdict: "AI 集群对 24/7 稳定电力的饥渴正在给天然气续命，并把阿联酋、卡塔尔推入美国主导的《硅和平》技术安全圈——但霍尔木兹战火暴露出把主权 AI 建在油气火药桶上的地缘悖论。",
        kpis: ["2035 用电 >2,350 TWh", "Pax Silica 联盟", "铜/气跑赢原油"],
        sourcesCount: 8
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
