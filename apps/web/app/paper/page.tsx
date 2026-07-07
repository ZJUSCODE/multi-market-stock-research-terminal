import { PaperDashboard } from "@/components/paper-dashboard";
import { TerminalShell } from "@/components/terminal-shell";

export default function PaperPage() {
  return (
    <TerminalShell title="纸面交易" subtitle="人工确认执行、统一滑点模型与绩效复盘">
      <PaperDashboard />
    </TerminalShell>
  );
}

