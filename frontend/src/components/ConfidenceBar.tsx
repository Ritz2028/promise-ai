export function ConfidenceBar({ value, label }: { value: number; label?: string }) {
  const pct = Math.round(Math.max(0, Math.min(1, value)) * 100);
  const barColor =
    pct >= 85 ? 'bg-blue-600' : pct >= 65 ? 'bg-violet-500' : 'bg-amber-500';
  return (
    <div className="flex items-center gap-2">
      {label && <span className="text-[11px] text-slate-500 w-16 shrink-0">{label}</span>}
      <div className="flex-1 h-1.5 bg-slate-200 rounded-full overflow-hidden min-w-[60px]">
        <div className={`h-full rounded-full ${barColor}`} style={{ width: `${pct}%` }} />
      </div>
      <span className="text-[11px] font-semibold text-slate-700 tabular-nums w-9 text-right">
        {pct}%
      </span>
    </div>
  );
}
