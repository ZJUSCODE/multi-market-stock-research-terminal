import { SignalsDashboard } from "@/components/signals-dashboard";
import { TerminalShell } from "@/components/terminal-shell";

export default function SignalsPage() {
  return (
    <TerminalShell title="实时信号台" subtitle="三市高流动池统一信号、风险与解释">
      <SignalsDashboard />
    </TerminalShell>
  );
}

