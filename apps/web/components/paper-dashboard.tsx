"use client";

import { useMemo } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { App, Button, Form, Input, InputNumber, Select, Space, Table, Tag, Typography } from "antd";

import { ChartPanel } from "@/components/chart-panel";
import { createPaperOrder, getPaperPortfolio, getUniverse } from "@/lib/api";
import { formatCurrency, formatDateTime, formatPercent, marketLabelMap } from "@/lib/formatters";

export function PaperDashboard() {
  const [form] = Form.useForm();
  const { message } = App.useApp();
  const queryClient = useQueryClient();

  const portfolioQuery = useQuery({
    queryKey: ["paper-portfolio"],
    queryFn: getPaperPortfolio,
  });
  const universeQuery = useQuery({
    queryKey: ["paper-universe"],
    queryFn: () => getUniverse(),
  });

  const orderMutation = useMutation({
    mutationFn: createPaperOrder,
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["paper-portfolio"] });
      form.resetFields();
      message.success("纸面订单已提交");
    },
  });

  const chartOption = useMemo(() => {
    if (!portfolioQuery.data) {
      return undefined;
    }
    return {
      tooltip: { trigger: "axis" },
      grid: { left: 20, right: 16, top: 20, bottom: 24, containLabel: true },
      xAxis: {
        type: "category",
        data: portfolioQuery.data.equity_curve.map((item) => item.timestamp.slice(5, 10)),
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
          data: portfolioQuery.data.equity_curve.map((item) => item.equity),
          smooth: true,
          lineStyle: { color: "#31c48d", width: 2 },
          areaStyle: { color: "rgba(49, 196, 141, 0.14)" },
        },
      ],
    };
  }, [portfolioQuery.data]);

  return (
    <div className="terminal-stack">
      <section className="terminal-panel">
        <Typography.Title level={4} className="panel-title">
          组合总览
        </Typography.Title>
        <div className="stat-grid">
          <div className="stat-box">
            <Typography.Text type="secondary">总权益</Typography.Text>
            <div className="metric-highlight">{formatCurrency(portfolioQuery.data?.total_equity ?? 0)}</div>
          </div>
          <div className="stat-box">
            <Typography.Text type="secondary">现金</Typography.Text>
            <div className="metric-highlight">{formatCurrency(portfolioQuery.data?.cash ?? 0)}</div>
          </div>
          <div className="stat-box">
            <Typography.Text type="secondary">浮动收益</Typography.Text>
            <div className="metric-highlight">{formatPercent(portfolioQuery.data?.total_return_pct ?? 0)}</div>
          </div>
          <div className="stat-box">
            <Typography.Text type="secondary">胜率</Typography.Text>
            <div className="metric-highlight">
              {formatPercent((portfolioQuery.data?.win_rate ?? 0) * 100)}
            </div>
          </div>
        </div>
      </section>

      <div className="workspace-grid">
        <section className="terminal-panel">
          <Typography.Title level={4} className="panel-title">
            权益曲线
          </Typography.Title>
          {chartOption ? <ChartPanel option={chartOption} /> : null}
        </section>

        <section className="terminal-panel">
          <Typography.Title level={4} className="panel-title">
            新建纸面订单
          </Typography.Title>
          <Form
            form={form}
            layout="vertical"
            onFinish={(values) =>
              orderMutation.mutate({
                symbol: values.symbol,
                side: values.side,
                quantity: values.quantity,
                note: values.note ?? "",
              })
            }
          >
            <Form.Item name="symbol" label="标的" rules={[{ required: true, message: "请选择标的" }]}>
              <Select
                showSearch
                placeholder="选择标的"
                options={(universeQuery.data?.instruments ?? []).map((instrument) => ({
                  value: instrument.symbol,
                  label: `${instrument.symbol} · ${instrument.name}`,
                }))}
                optionFilterProp="label"
              />
            </Form.Item>
            <Form.Item name="side" label="方向" rules={[{ required: true, message: "请选择方向" }]}>
              <Select
                options={[
                  { value: "buy", label: "买入" },
                  { value: "sell", label: "卖出" },
                ]}
              />
            </Form.Item>
            <Form.Item name="quantity" label="数量" rules={[{ required: true, message: "请输入数量" }]}>
              <InputNumber min={1} style={{ width: "100%" }} />
            </Form.Item>
            <Form.Item name="note" label="备注">
              <Input placeholder="开仓理由" />
            </Form.Item>
            <Button type="primary" htmlType="submit" loading={orderMutation.isPending}>
              提交纸面单
            </Button>
          </Form>
        </section>
      </div>

      <div className="workspace-grid">
        <section className="terminal-panel">
          <Typography.Title level={4} className="panel-title">
            当前持仓
          </Typography.Title>
          <Table
            rowKey="symbol"
            loading={portfolioQuery.isLoading}
            dataSource={portfolioQuery.data?.positions ?? []}
            pagination={false}
            columns={[
              { title: "标的", dataIndex: "symbol" },
              {
                title: "市场",
                dataIndex: "market",
                render: (value: keyof typeof marketLabelMap) => marketLabelMap[value],
              },
              { title: "数量", dataIndex: "quantity" },
              {
                title: "成本",
                dataIndex: "average_cost",
                render: (value: number) => value.toFixed(2),
              },
              {
                title: "现价",
                dataIndex: "mark_price",
                render: (value: number) => value.toFixed(2),
              },
              {
                title: "浮盈",
                dataIndex: "unrealized_pnl",
                render: (value: number) => (
                  <Tag color={value >= 0 ? "green" : "volcano"}>{formatCurrency(value)}</Tag>
                ),
              },
              {
                title: "收益率",
                dataIndex: "unrealized_pnl_pct",
                render: (value: number) => (
                  <Tag color={value >= 0 ? "green" : "volcano"}>{formatPercent(value)}</Tag>
                ),
              },
            ]}
          />
        </section>

        <section className="terminal-panel">
          <Typography.Title level={4} className="panel-title">
            订单回报
          </Typography.Title>
          <Table
            rowKey="id"
            loading={portfolioQuery.isLoading}
            dataSource={portfolioQuery.data?.orders ?? []}
            pagination={{ pageSize: 6, showSizeChanger: false }}
            columns={[
              { title: "标的", dataIndex: "symbol" },
              {
                title: "方向",
                dataIndex: "side",
                render: (value: string) => (
                  <Tag color={value === "buy" ? "green" : "volcano"}>{value === "buy" ? "买入" : "卖出"}</Tag>
                ),
              },
              { title: "数量", dataIndex: "quantity" },
              {
                title: "成交价",
                dataIndex: "fill_price",
                render: (value: number) => value.toFixed(2),
              },
              {
                title: "滑点",
                dataIndex: "slip_bp",
                render: (value: number) => `${value}bp`,
              },
              {
                title: "成交时间",
                dataIndex: "filled_at",
                render: (value: string) => formatDateTime(value),
              },
            ]}
          />
        </section>
      </div>
    </div>
  );
}
