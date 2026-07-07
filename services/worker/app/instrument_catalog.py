from __future__ import annotations

from dataclasses import dataclass

from app.config import WorkerSettings


@dataclass(frozen=True)
class InstrumentProfile:
    symbol: str
    vendor_symbol: str
    market: str
    name: str
    sector: str
    tags: tuple[str, ...]
    description: str
    paper_position_hint: str
    liquidity_tier: str = "high"
    kind: str = "stock"
    currency: str = "USD"


CATALOG: tuple[InstrumentProfile, ...] = (
    InstrumentProfile(
        symbol="AAPL",
        vendor_symbol="AAPL",
        market="US",
        name="苹果",
        sector="消费电子",
        tags=("美股核心", "现金流稳定", "AI终端"),
        description="全球消费电子龙头，适合作为美股大盘科技的核心观察样本。",
        paper_position_hint="趋势单优先分批跟随，日内追价仓位控制在半仓以内。",
        currency="USD",
    ),
    InstrumentProfile(
        symbol="NVDA",
        vendor_symbol="NVDA",
        market="US",
        name="英伟达",
        sector="半导体",
        tags=("高弹性", "AI算力", "龙头"),
        description="AI算力链最强贝塔之一，适合验证高景气成长信号。",
        paper_position_hint="高波动标的只做分批进出，止损阈值要明显严于组合均值。",
        currency="USD",
    ),
    InstrumentProfile(
        symbol="MSFT",
        vendor_symbol="MSFT",
        market="US",
        name="微软",
        sector="云计算",
        tags=("现金流稳定", "云平台", "大盘权重"),
        description="云和企业软件权重股，适合作为低波动科技样本。",
        paper_position_hint="更适合中等仓位滚动持有，不建议在尾盘追高。",
        currency="USD",
    ),
    InstrumentProfile(
        symbol="0700.HK",
        vendor_symbol="00700.HK",
        market="HK",
        name="腾讯控股",
        sector="互联网平台",
        tags=("港股核心", "南向偏好", "平台权重"),
        description="港股平台权重核心样本，适合观察南向资金与科技权重共振。",
        paper_position_hint="午后量能确认后再加仓，午休前后注意流动性切换。",
        currency="HKD",
    ),
    InstrumentProfile(
        symbol="9988.HK",
        vendor_symbol="09988.HK",
        market="HK",
        name="阿里巴巴-SW",
        sector="电商平台",
        tags=("港股互联网", "政策敏感", "高弹性"),
        description="政策和业绩预期都较敏感，适合观察港股互联网风险偏好。",
        paper_position_hint="反转信号只能轻仓试，趋势未修复前不做隔夜重仓。",
        currency="HKD",
        liquidity_tier="core",
    ),
    InstrumentProfile(
        symbol="0005.HK",
        vendor_symbol="00005.HK",
        market="HK",
        name="汇丰控股",
        sector="银行",
        tags=("红利风格", "金融权重", "低波动"),
        description="港股金融红利代表，适合平衡科技高弹性组合的波动。",
        paper_position_hint="更适合作为防守腿，方向性交易不宜放大杠杆。",
        currency="HKD",
        liquidity_tier="core",
    ),
    InstrumentProfile(
        symbol="600519.SH",
        vendor_symbol="600519.SH",
        market="CN",
        name="贵州茅台",
        sector="白酒",
        tags=("A股核心", "机构重仓", "高盈利"),
        description="A股消费核心资产，用来跟踪大票风格和北向偏好更稳定。",
        paper_position_hint="更适合低频确认，不追尾盘加速。",
        currency="CNY",
    ),
    InstrumentProfile(
        symbol="300750.SZ",
        vendor_symbol="300750.SZ",
        market="CN",
        name="宁德时代",
        sector="新能源",
        tags=("创业板核心", "高弹性", "景气成长"),
        description="新能源链龙头，高弹性强趋势，适合测试A股成长风格。",
        paper_position_hint="高波动标的必须带止损，仓位上限应低于低波动蓝筹。",
        currency="CNY",
    ),
    InstrumentProfile(
        symbol="601318.SH",
        vendor_symbol="601318.SH",
        market="CN",
        name="中国平安",
        sector="保险",
        tags=("金融权重", "红利属性", "低估值"),
        description="A股金融权重样本，适合观察低估值和红利风格的承接强度。",
        paper_position_hint="更适合做组合稳定器，短线追涨性价比不高。",
        currency="CNY",
        liquidity_tier="core",
    ),
)


def select_profiles(settings: WorkerSettings) -> list[InstrumentProfile]:
    limits = {
        "CN": max(settings.cn_universe_limit, 0),
        "HK": max(settings.hk_universe_limit, 0),
        "US": max(settings.us_universe_limit, 0),
    }
    selected: list[InstrumentProfile] = []
    seen_per_market = {"CN": 0, "HK": 0, "US": 0}
    for profile in CATALOG:
        if seen_per_market[profile.market] >= limits[profile.market]:
            continue
        seen_per_market[profile.market] += 1
        selected.append(profile)
    return selected


def normalize_symbol(symbol: str) -> str:
    clean = symbol.strip().upper()
    if clean.endswith(".HK"):
        code, suffix = clean.split(".", maxsplit=1)
        return f"{int(code):04d}.{suffix}"
    return clean


def to_vendor_symbol(symbol: str) -> str:
    clean = symbol.strip().upper()
    if clean.endswith(".HK"):
        code, suffix = clean.split(".", maxsplit=1)
        return f"{int(code):05d}.{suffix}"
    return clean

