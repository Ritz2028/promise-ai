import { CheckCircle2, HelpCircle, XCircle } from 'lucide-react';
import type { PromiseStatus } from '../lib/types';

export function StatusBadge({ status, size = 'sm' }: { status: PromiseStatus; size?: 'sm' | 'md' | 'lg' }) {
  const styles: Record<PromiseStatus, { bg: string; text: string; ring: string; Icon: typeof CheckCircle2 }> = {
    KEPT: {
      bg: 'bg-emerald-50',
      text: 'text-emerald-700',
      ring: 'ring-emerald-200',
      Icon: CheckCircle2,
    },
    MISSED: {
      bg: 'bg-rose-50',
      text: 'text-rose-700',
      ring: 'ring-rose-200',
      Icon: XCircle,
    },
    UNCLEAR: {
      bg: 'bg-amber-50',
      text: 'text-amber-700',
      ring: 'ring-amber-200',
      Icon: HelpCircle,
    },
  };
  const cfg = styles[status] || styles.UNCLEAR;
  const Icon = cfg.Icon;
  const sizeCls =
    size === 'lg'
      ? 'px-3.5 py-1.5 text-sm gap-2'
      : size === 'md'
      ? 'px-3 py-1 text-xs gap-1.5'
      : 'px-2.5 py-0.5 text-[11px] gap-1';

  return (
    <span
      className={`inline-flex items-center font-semibold rounded-full ring-1 ring-inset ${cfg.bg} ${cfg.text} ${cfg.ring} ${sizeCls}`}
    >
      <Icon className={size === 'lg' ? 'w-4 h-4' : 'w-3.5 h-3.5'} />
      {status}
    </span>
  );
}
