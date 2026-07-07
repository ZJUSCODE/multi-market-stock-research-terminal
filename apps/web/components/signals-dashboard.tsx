"use client";

import { useEffect, useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import type { ColumnsType } from "antd/es/table";
import {
  Button,
  Descriptions,
  Empty,
  Progress,
  Segmented,
  Select,
  Space,
  Spin,
  Table,
  Tag,
  Typography,
} from "antd";
import Link from "next/link";

import { ChartPanel } from "@/components/chart-panel";
import { MarketStrip } from "@/components/market-strip";
import { getMarketStatuses, getSignalDetail, getSignals, getUniverse } from "@/lib/api";
import {
  formatBasisPoints,
  formatConfidence,
  formatDateTime,
  formatPercent,
  marketLabelMap,
  riskColorMap,
  riskLabelMap,
  signalColorMap,
  signalLabelMap,
} from "@/lib/formatters";
import type { SignalCard } from "@/lib/types";

export function SignalsDashboard() {
  const [market, setMarket] = useState<string | undefined>(undefined);
  const [horizon, setHorizon] = useState<string | undefined>(undefined);
  const [action, setAction] = useState<string | undefined>(undefined);
  const [selectedSignalId, setSelectedSignalId] = useState<string | undefined>(undefined);

  const marketQuery = useQuery({
    queryKey: ["market-status"],
    queryFn: getMarketStatuses,
    refetchInterval: 15_000,
  });
  const signalQuery = useQuery({
    queryKey: ["signals", market, horizon, action],
    queryFn: () => getSignals({ market, horizon, action }),
    refetchInterval: 15_000,
  });
  const universeQuery = useQuery({
    queryKey: ["universe", market],
    queryFn: () => getUniverse(market),
  });

  useEffect(() => {
    if (!signalQuery.data?.length) {
      setSelectedSignalId(undefined);
      return;
    }

    setSelectedSignalId((current) =>
      signalQuery.data?.some((item) => item.id === current)
        ? current
        : signalQuery.data[0]?.id,
    );
  }, [signalQuery.data]);

  const detailQuery = useQuery({
    queryKey: ["signal-detail", selectedSignalId],
    queryFn: () => getSignalDetail(selectedSignalId!),
    enabled: Boolean(selectedSignalId),
  });

  const cards = signalQuery.data ?? [];
  const leadSignal = cards[0];
  const universe = universeQuery.data?.instruments ?? [];
  const activeStatus = useMemo(
    () =>
      (marketQuery.data?.statuses ?? []).find((item) => item.market === market) ??
      marketQuery.data?.statuses[0],
    [market, marketQuery.data],
  );

  const stats = useMemo(() => {
    const strong = cards.filter(
      (card) => card.action === "strong_buy" || card.action === "strong_sell",
    ).length;
    const lowRisk = cards.filter((card) => card.risk_level === "low").length;
    const watchlisted = cards.filter((card) => card.watchlisted).length;
    const buyBias = cards.filter(
      (card) => card.action === "strong_buy" || card.action === "buy",
    ).length;

    return {
      total: cards.length,
      strong,
      lowRisk,
      watchlisted,
      buyBias,
    };
  }, [cards]);

  const columns: ColumnsType<SignalCard> = [
    {
      title: "标的",
      dataIndex: "symbol",
      render: (_, record) => (
        <Space direction="vertical" size={0}>
          <Link href={`/instruments/${record.symbol}`} className="table-link">
            {record.symbol}
          </Link>
          <Typography.Text type="secondary">{record.instrument_name}</Typography.Text>
        </Space>
      ),
    },
    {
      title: "市场",
      dataIndex: "market",
      width: 86,
      render: (value: SignalCard["market"]) => marketLabelMap[value],
    },
    {
      title: "动作",
      dataIndex: "action",
      width: 92,
      render: (value: SignalCard["action"]) => (
        <Tag color={signalColorMap[value]}>{signalLabelMap[value]}</Tag>
      ),
    },
    {
      title: "置信度",
      dataIndex: "confidence",
      width: 98,
      render: (value: number) => formatConfidence(value),
      sorter: (a, b) => a.confidence - b.confidence,
    },
    {
      title: "预期波动",
      dataIndex: "expected_move_bp",
      width: 112,
      render: (value: number) => formatBasisPoints(value),
    },
    {
      title: "风险",
      dataIndex: "risk_level",
      width: 96,
      render: (value: SignalCard["risk_level"]) => (
        <Tag color={riskColorMap[value]}>{riskLabelMap[value]}</Tag>
      ),
    },
    {
      title: "主因子",
      dataIndex: "top_reasons",
      render: (value: string[]) => value[0],
    },
    {
      title: "更新时间",
      dataIndex: "updated_at",
      width: 110,
      render: (value: string) => formatDateTime(value),
    },
  ];

  const factorOption = detailQuery.data
    ? {
        tooltip: { trigger: "axis" },
        grid: { left: 16, right: 20, top: 18, bottom: 18, containLabel: true },
        xAxis: {
          type: "value",
          axisLabel: { color: "#c8d0d9" },
          splitLine: { lineStyle: { color: "#223038" } },
        },
        yAxis: {
          type: "category",
          data: detailQuery.data.feature_contributions.map((item) => item.factor),
          axisLabel: { color: "#c8d0d9" },
        },
        series: [
          {
            type: "bar",
            data: detailQuery.data.feature_contributions.map((item) => ({
              value: Number((item.impact * 100).toFixed(1)),
              itemStyle: {
                color:
                  item.direction === "positive"
                    ? "#33d1a0"
                    : item.direction === "negative"
                      ? "#ff6b6b"
                      : "#f0b85d",
              },
            })),
            barWidth: 14,
          },
        ],
      }
    : undefined;

  return (
    <div className="terminal-stack">
      {marketQuery.data ? <MarketStrip statuses={marketQuery.data.statuses} /> : <Spin size="large" />}

      <section className="terminal-panel">
        <div className="panel-header panel-header-start">
          <div>
            <Typography.Title level={4} className="panel-title">
              盘中操作台
            </Typography.Title>
            <Typography.Paragraph className="panel-description">
              先锁定市场，再看强信号，最后进入单标的确认。系统会把当前优先级最高的机会排在最前面。
            </Typography.Paragraph>
          </div>
          <div className="command-controls">
            <Segmented
              value={market ?? "ALL"}
              options={[
                { label: "全部", value: "ALL" },
                { label: "美股", value: "US" },
                { label: "港股", value: "HK" },
                { label: "A 股", value: "CN" },
              ]}
              onChange={(value) => setMarket(value === "ALL" ? undefined : String(value))}
            />
            <Select
              allowClear
              placeholder="时间窗"
              style={{ width: 132 }}
              value={horizon}
              onChange={setHorizon}
              options={[
                { value: "15m", label: "15 分钟" },
                { value: "60m", label: "60 分钟" },
                { value: "rest_of_day", label: "当日剩余时段" },
              ]}
            />
            <Select
              allowClear
              placeholder="动作"
              style={{ width: 124 }}
              value={action}
              onChange={setAction}
              options={[
                { value: "strong_buy", label: "强买" },
                { value: "buy", label: "买入" },
                { value: "hold", label: "观望" },
                { value: "sell", label: "卖出" },
                { value: "strong_sell", label: "强卖" },
              ]}
            />
          </div>
        </div>

        <div className="metric-ribbon">
          <div className="metric-item">
            <Typography.Text className="metric-label">当前覆盖</Typography.Text>
            <div className="metric-highlight">{stats.total}</div>
            <Typography.Text type="secondary">符合筛选的信号数</Typography.Text>
          </div>
          <div className="metric-item">
            <Typography.Text className="metric-label">强信号</Typography.Text>
            <div className="metric-highlight">{stats.strong}</div>
            <Typography.Text type="secondary">强买 / 强卖合计</Typography.Text>
          </div>
          <div className="metric-item">
            <Typography.Text className="metric-label">低风险</Typography.Text>
            <div className="metric-highlight">{stats.lowRisk}</div>
            <Typography.Text type="secondary">更适合先做确认</Typography.Text>
          </div>
          <div className="metric-item">
            <Typography.Text className="metric-label">市场状态</Typography.Text>
            <div className="metric-highlight">
              {activeStatus ? marketLabelMap[activeStatus.market] : "—"}
            </div>
            <Typography.Text type="secondary">
              {activeStatus ? `下次刷新 ${formatDateTime(activeStatus.next_refresh_at)}` : "等待状态数据"}
            </Typography.Text>
          </div>
        </div>

        {leadSignal ? (
          <div className="lead-signal">
            <div className="lead-signal-main">
              <Space wrap className="signal-chip-row">
                <Tag color={signalColorMap[leadSignal.action]}>
                  {signalLabelMap[leadSignal.action]}
                </Tag>
                <Tag color={riskColorMap[leadSignal.risk_level]}>
                  {riskLabelMap[leadSignal.risk_level]}
                </Tag>
                <Tag color="default">{marketLabelMap[leadSignal.market]}</Tag>
                <Tag color="default">{leadSignal.horizon}</Tag>
              </Space>
              <Typography.Title level={2} className="lead-signal-symbol">
                {leadSignal.symbol}
              </Typography.Title>
              <Typography.Text className="lead-signal-name">
                {leadSignal.instrument_name}
              </Typography.Text>
              <Typography.Paragraph className="lead-signal-copy">
                {leadSignal.event_summary}
              </Typography.Paragraph>
              <div className="lead-signal-metrics">
                <div className="lead-signal-metric">
                  <Typography.Text className="metric-label">置信度</Typography.Text>
                  <strong>{formatConfidence(leadSignal.confidence)}</strong>
                </div>
                <div className="lead-signal-metric">
                  <Typography.Text className="metric-label">预期波动</Typography.Text>
                  <strong>{formatBasisPoints(leadSignal.expected_move_bp)}</strong>
                </div>
                <div className="lead-signal-metric">
                  <Typography.Text className="metric-label">价格变动</Typography.Text>
                  <strong>{formatPercent(leadSignal.price_change_pct)}</strong>
                </div>
              </div>
              <Space wrap>
                {leadSignal.top_reasons.map((reason) => (
                  <Tag key={reason}>{reason}</Tag>
                ))}
              </Space>
            </div>

            <div className="lead-signal-side">
              <Typography.Text className="section-kicker">下一步</Typography.Text>
              <div className="action-list">
                <div className="action-list-item">
                  <strong>先看 {leadSignal.symbol}</strong>
                  <Typography.Text type="secondary">
                    把最强机会先拉到单标的页，确认分时、K 线和基本面快照。
                  </Typography.Text>
                </div>
                <div className="action-list-item">
                  <strong>再做人工确认</strong>
                  <Typography.Text type="secondary">
                    当前系统不自动下单，纸面交易页会按照统一滑点模型回放执行。
                  </Typography.Text>
                </div>
                <div className="action-list-item">
                  <strong>最后决定是否跟踪</strong>
                  <Typography.Text type="secondary">
                    如果暂不交易，可以直接加入观察列表，等待下一轮信号变化。
                  </Typography.Text>
                </div>
              </div>
              <Space wrap>
                <Link href={`/instruments/${leadSignal.symbol}`}>
                  <Button type="primary">打开标的详情</Button>
                </Link>
                <Link href="/paper">
                  <Button>去纸面交易</Button>
                </Link>
              </Space>
            </div>
          </div>
        ) : (
          <Empty description="当前筛选条件下暂无信号" />
        )}
      </section>

      <div className="workspace-grid">
        <section className="terminal-panel">
          <div className="panel-header panel-header-start">
            <div>
              <Typography.Title level={4} className="panel-title">
                扫描结果
              </Typography.Title>
              <Typography.Paragraph className="panel-description">
                点击任意一行即可在右侧查看解释和风控。结果已按置信度与预期波动排序。
              </Typography.Paragraph>
            </div>
          </div>
          <Table
            rowKey="id"
            columns={columns}
            dataSource={cards}
            loading={signalQuery.isLoading}
            pagination={{ pageSize: 8, showSizeChanger: false }}
            onRow={(record) => ({
              onClick: () => setSelectedSignalId(record.id),
            })}
            rowClassName={(record) =>
              record.id === selectedSignalId ? "ant-table-row-selected" : ""
            }
            locale={{ emptyText: "暂无符合条件的信号" }}
          />
        </section>

        <section className="terminal-panel">
          <div className="panel-header">
            <div>
              <Typography.Title level={4} className="panel-title">
                信号解释
              </Typography.Title>
              <Typography.Paragraph className="panel-description">
                先看原因，再看止损和失效条件。不要只盯结论。
              </Typography.Paragraph>
            </div>
            {detailQuery.data ? (
              <Link href={`/instruments/${detailQuery.data.symbol}`}>
                <Button type="primary">查看标的页</Button>
              </Link>
            ) : null}
          </div>

          {detailQuery.isLoading ? (
            <Spin />
          ) : detailQuery.data ? (
            <div className="detail-list">
              <Space wrap className="signal-chip-row">
                <Tag color={signalColorMap[detailQuery.data.action]}>
                  {signalLabelMap[detailQuery.data.action]}
                </Tag>
                <Tag color={riskColorMap[detailQuery.data.risk_level]}>
                  {riskLabelMap[detailQuery.data.risk_level]}
                </Tag>
                <Tag color="default">{detailQuery.data.symbol}</Tag>
                <Tag color="default">{detailQuery.data.horizon}</Tag>
              </Space>

              <div className="metric-ribbon metric-ribbon-compact">
                <div className="metric-item">
                  <Typography.Text className="metric-label">置信度</Typography.Text>
                  <div className="metric-highlight">{formatConfidence(detailQuery.data.confidence)}</div>
                </div>
                <div className="metric-item">
                  <Typography.Text className="metric-label">止损</Typography.Text>
                  <div className="metric-highlight">{formatBasisPoints(detailQuery.data.stop_loss_bp)}</div>
                </div>
                <div className="metric-item">
                  <Typography.Text className="metric-label">止盈</Typography.Text>
                  <div className="metric-highlight">{formatBasisPoints(detailQuery.data.take_profit_bp)}</div>
                </div>
              </div>

              <div className="detail-section">
                <Typography.Text className="section-kicker">触发逻辑</Typography.Text>
                <Typography.Paragraph>{detailQuery.data.event_summary}</Typography.Paragraph>
              </div>

              <div className="detail-section">
                <Typography.Text className="section-kicker">执行提醒</Typography.Text>
                <Typography.Paragraph>{detailQuery.data.risk_advice}</Typography.Paragraph>
              </div>

              <div className="detail-section">
                <Typography.Text className="section-kicker">前五驱动因子</Typography.Text>
                {factorOption ? <ChartPanel option={factorOption} height={232} /> : null}
              </div>

              <div className="detail-section">
                <Typography.Text className="section-kicker">回测表现</Typography.Text>
                <Progress
                  percent={Math.round(detailQuery.data.backtest_stats.hit_rate * 100)}
                  strokeColor="#33d1a0"
                  trailColor="#223038"
                />
                <Descriptions
                  column={1}
                  size="small"
                  items={[
                    {
                      key: "precision",
                      label: "Top Decile",
                      children: formatPercent(
                        detailQuery.data.backtest_stats.precision_top_decile * 100,
                      ),
                    },
                    {
                      key: "return",
                      label: "净收益",
                      children: formatPercent(detailQuery.data.backtest_stats.net_return_pct),
                    },
                    {
                      key: "drawdown",
                      label: "最大回撤",
                      children: formatPercent(-detailQuery.data.backtest_stats.max_drawdown_pct),
                    },
                  ]}
                />
              </div>

              <div className="detail-section">
                <Typography.Text className="section-kicker">失效条件</Typography.Text>
                <Space wrap>
                  {detailQuery.data.invalidation_conditions.map((item) => (
                    <Tag key={item}>{item}</Tag>
                  ))}
                </Space>
              </div>
            </div>
          ) : (
            <Empty description="请选择一条信号查看详情" />
          )}
        </section>
      </div>

      <div className="workspace-grid">
        <section className="terminal-panel">
          <div className="panel-header panel-header-start">
            <div>
              <Typography.Title level={4} className="panel-title">
                当前覆盖股票池
              </Typography.Title>
              <Typography.Paragraph className="panel-description">
                先看覆盖范围，再决定要不要缩小筛选条件。
              </Typography.Paragraph>
            </div>
          </div>
          <Table
            rowKey="symbol"
            size="small"
            pagination={{ pageSize: 6, showSizeChanger: false }}
            dataSource={universe}
            columns={[
              {
                title: "标的",
                dataIndex: "symbol",
                render: (_: unknown, record: { symbol: string; name: string }) => (
                  <Space direction="vertical" size={0}>
                    <Link href={`/instruments/${record.symbol}`} className="table-link">
                      {record.symbol}
                    </Link>
                    <Typography.Text type="secondary">{record.name}</Typography.Text>
                  </Space>
                ),
              },
              { title: "行业", dataIndex: "sector" },
              {
                title: "流动性",
                dataIndex: "liquidity_tier",
                render: (value: string) => <Tag color="cyan">{value}</Tag>,
              },
              {
                title: "日均成交额",
                dataIndex: "average_turnover_million",
                render: (value: number) => `${value.toLocaleString()} 百万`,
              },
            ]}
          />
        </section>

        <section className="terminal-panel">
          <div className="panel-header panel-header-start">
            <div>
              <Typography.Title level={4} className="panel-title">
                行动序列
              </Typography.Title>
              <Typography.Paragraph className="panel-description">
                把决定留给人，把排序、提醒和解释交给系统。
              </Typography.Paragraph>
            </div>
          </div>
          {cards.length ? (
            <div className="action-list">
              {cards.slice(0, 5).map((card, index) => (
                <div key={card.id} className="action-list-item">
                  <div className="action-list-row">
                    <Space align="center" wrap>
                      <Tag color="default">#{index + 1}</Tag>
                      <Typography.Text strong>{card.symbol}</Typography.Text>
                      <Tag color={signalColorMap[card.action]}>{signalLabelMap[card.action]}</Tag>
                      <Tag color={riskColorMap[card.risk_level]}>{riskLabelMap[card.risk_level]}</Tag>
                    </Space>
                    <Typography.Text type="secondary">
                      {formatConfidence(card.confidence)}
                    </Typography.Text>
                  </div>
                  <Typography.Paragraph className="action-list-copy">
                    {card.event_summary}
                  </Typography.Paragraph>
                  <Space wrap>
                    {card.top_reasons.map((reason) => (
                      <Tag key={reason}>{reason}</Tag>
                    ))}
                  </Space>
                </div>
              ))}
            </div>
          ) : (
            <Empty description="暂无行动序列" />
          )}
        </section>
      </div>
    </div>
  );
}
