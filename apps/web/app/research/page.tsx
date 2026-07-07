import { ResearchDashboard } from "@/components/research-dashboard";
import { TerminalShell } from "@/components/terminal-shell";

export default function ResearchPage() {
  return (
    <TerminalShell title="回测研究台" subtitle="按市场、窗口和置信度复盘收益、命中率与回撤">
      <ResearchDashboard />
    </TerminalShell>
  );
}

