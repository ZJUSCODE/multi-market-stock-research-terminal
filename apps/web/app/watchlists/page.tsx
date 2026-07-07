import { TerminalShell } from "@/components/terminal-shell";
import { WatchlistsDashboard } from "@/components/watchlists-dashboard";

export default function WatchlistsPage() {
  return (
    <TerminalShell title="观察列表" subtitle="自选、预警与订阅状态集中管理">
      <WatchlistsDashboard />
    </TerminalShell>
  );
}

