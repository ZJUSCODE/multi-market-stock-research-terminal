"use client";

import { useMemo } from "react";
import { useQuery } from "@tanstack/react-query";
import { Descriptions, Empty, Space, Table, Tag, Typography } from "antd";

import { ChartPanel } from "@/components/chart-panel";
import { getInstrument } from "@/lib/api";
import {
  formatBasisPoints,
  formatDateTime,
  formatPercent,
  riskColorMap,
  riskLabelMap,
  signalColorMap,
  signalLabelMap,
} from "@/lib/formatters";

function formatOptionalNumber(value: number | null | undefined, digits = 1) {
  return value == null ? "暂无" : value.toFixed(digits);
}

function formatOptionalPercent(value: number | null | undefined) {
  return value == null ? "暂无" : formatPercent(value);
}

export function InstrumentDashboard({ symbol }: { symbol: string }) {
  const instrumentQuery = useQuery({
    queryKey: ["instrument", symbol],
    queryFn: () => getInstrument(symbol),
  });

  const intradayOption = useMemo(() => {
    if (!instrumentQuery.data) {
      return undefined;
    }
    return {
      tooltip: { trigger: "axis" },
      grid: { left: 20, right: 16, top: 20, bottom: 24, containLabel: true },
      xAxis: {
        type: "category",
        data: instrumentQuery.data.intraday_series.map((item) => item.timestamp.slice(11, 16)),
        axisLabel: { color: "#c8d0d9" },
      },
      yAxis: {
        type: "value",
        axisLabel: { color: "#c8d0d9" },
        splitLine: { lineStyle: { color: "#2a3038" } },
      },
      series: [
        {
          type: "line",
          smooth: true,
          data: instrumentQuery.data.intraday_series.map((item) => item.value),
          lineStyle: { color: "#31c48d", width: 2 },
          areaStyle: { color: "rgba(49, 196, 141, 0.14)" },
        },
      ],
    };
  }, [instrumentQuery.data]);

  const candleOption = useMemo(() => {
    if (!instrumentQuery.data) {
      return undefined;
    }
    return {
      tooltip: { trigger: "axis" },
      grid: { left: 20, right: 16, top: 20, bottom: 24, containLabel: true },
      xAxis: {
        type: "category",
        data: instrumentQuery.data.candle_series.map((item) => item.timestamp.slice(5, 10)),
        axisLabel: { color: "#c8d0d9" },
      },
      yAxis: {
        scale: true,
        axisLabel: { color: "#c8d0d9" },
        splitLine: { lineStyle: { color: "#2a3038" } },
      },
      series: [
        {
          type: "candlestick",
          data: instrumentQuery.data.candle_series.map((item) => [
            item.open,
            item.close,
            item.low,
            item.high,
          ]),
          itemStyle: {
            color: "#31c48d",
            color0: "#ff6b6b",
            borderColor: "#31c48d",
            borderColor0: "#ff6b6b",
          },
        },
      ],
    };
  }, [instrumentQuery.data]);

  if (instrumentQuery.isLoading) {
    return <Typography.Paragraph>加载中...</Typography.Paragraph>;
  }

  if (!instrumentQuery.data) {
    return <Empty description="未找到标的" />;
  }

  const instrument = instrumentQuery.data;

  return (
    <div className="terminal-stack">
      <section className="terminal-panel">
        <div className="panel-header">
          <div>
            <Typography.Title level={4} className="panel-title">
              {instrument.name}
            </Typography.Title>
            <Typography.Text type="secondary">{instrument.description}</Typography.Text>
          </div>
          <Space wrap>
            <Tag color={instrument.price_change_pct >= 0 ? "green" : "volcano"}>
              {formatPercent(instrument.price_change_pct)}
            </Tag>
            {instrument.tags.map((tag) => (
              <Tag key={tag}>{tag}</Tag>
            ))}
          </Space>
        </div>
        <Descriptions
          column={4}
          items={[
            { key: "symbol", label: "代码", children: instrument.symbol },
            { key: "sector", label: "行业", children: instrument.sector },
            { key: "price", label: "现价", children: instrument.last_price.toFixed(2) },
            { key: "hint", label: "仓位建议", children: instrument.paper_position_hint },
          ]}
        />
      </section>

      <div className="workspace-grid-compact">
        <section className="terminal-panel">
          <Typography.Title level={4} className="panel-title">
            分时走势
          </Typography.Title>
          {intradayOption ? <ChartPanel option={intradayOption} /> : null}
        </section>
        <section className="terminal-panel">
          <Typography.Title level={4} className="panel-title">
            日线 K 线
          </Typography.Title>
          {candleOption ? <ChartPanel option={candleOption} /> : null}
        </section>
      </div>

      <div className="workspace-grid">
        <section className="terminal-panel">
          <Typography.Title level={4} className="panel-title">
            相关信号
          </Typography.Title>
          <Table
            rowKey="id"
            dataSource={instrument.related_signals}
            pagination={false}
            columns={[
              { title: "窗口", dataIndex: "horizon" },
              {
                title: "方向",
                dataIndex: "action",
                render: (value: keyof typeof signalLabelMap) => (
                  <Tag color={signalColorMap[value]}>{signalLabelMap[value]}</Tag>
                ),
              },
              {
                title: "风险",
                dataIndex: "risk_level",
                render: (value: keyof typeof riskLabelMap) => (
                  <Tag color={riskColorMap[value]}>{riskLabelMap[value]}</Tag>
                ),
              },
              {
                title: "预期波动",
                dataIndex: "expected_move_bp",
                render: (value: number) => formatBasisPoints(value),
              },
              {
                title: "主因子",
                dataIndex: "top_reasons",
                render: (value: string[]) => value[0],
              },
            ]}
          />
        </section>

        <section className="terminal-panel">
          <Typography.Title level={4} className="panel-title">
            基本面快照
          </Typography.Title>
          <Descriptions
            column={1}
            items={[
              { key: "pe", label: "PE(TTM)", children: formatOptionalNumber(instrument.fundamentals.pe_ttm, 1) },
              { key: "rev", label: "营收增速", children: formatOptionalPercent(instrument.fundamentals.revenue_growth_pct) },
              { key: "margin", label: "毛利率", children: formatOptionalPercent(instrument.fundamentals.gross_margin_pct) },
              { key: "debt", label: "资产负债", children: formatOptionalNumber(instrument.fundamentals.debt_to_equity, 2) },
              { key: "quality", label: "质量判断", children: instrument.fundamentals.quality_note },
            ]}
          />
        </section>
      </div>

      <div className="workspace-grid">
        <section className="terminal-panel">
          <Typography.Title level={4} className="panel-title">
            历史信号命中
          </Typography.Title>
          <Table
            rowKey="timestamp"
            dataSource={instrument.historical_signals}
            pagination={false}
            columns={[
              {
                title: "时间",
                dataIndex: "timestamp",
                render: (value: string) => formatDateTime(value),
              },
              {
                title: "信号",
                dataIndex: "action",
                render: (value: keyof typeof signalLabelMap) => (
                  <Tag color={signalColorMap[value]}>{signalLabelMap[value]}</Tag>
                ),
              },
              {
                title: "实际变动",
                dataIndex: "realized_move_bp",
                render: (value: number) => formatBasisPoints(value),
              },
              {
                title: "结果",
                dataIndex: "was_correct",
                render: (value: boolean) => (
                  <Tag color={value ? "green" : "volcano"}>{value ? "命中" : "失效"}</Tag>
                ),
              },
            ]}
          />
        </section>

        {instrument.news.length ? (
          <section className="terminal-panel">
            <Typography.Title level={4} className="panel-title">
              新闻与公告
            </Typography.Title>
            <div className="news-list">
              {instrument.news.map((item) => (
                <div key={`${item.headline}-${item.published_at}`} className="news-item">
                  <Typography.Text strong>{item.headline}</Typography.Text>
                  <br />
                  <Typography.Text type="secondary">
                    {item.source} · {formatDateTime(item.published_at)}
                  </Typography.Text>
                </div>
              ))}
            </div>
          </section>
        ) : null}
      </div>
    </div>
  );
}

