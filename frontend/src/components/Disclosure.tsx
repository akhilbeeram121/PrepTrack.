import { ChevronDown } from "lucide-react";
import { useState, type ReactNode } from "react";

export function Disclosure({ title, detail, children }: {
  title: string;
  detail?: ReactNode;
  children: ReactNode;
}) {
  const [opened, setOpened] = useState(false);
  return (
    <details className="card group/disclosure min-w-0" onToggle={event => {
      if (event.currentTarget.open) setOpened(true);
    }}>
      <summary className="flex min-h-12 items-center gap-3 px-4 py-3 text-sm font-semibold">
        <span className="min-w-0 flex-1">{title}</span>
        {detail && <span className="text-xs font-medium text-ink-600">{detail}</span>}
        <ChevronDown aria-hidden className="size-4 shrink-0 text-accent-strong transition-transform group-open/disclosure:rotate-180" />
      </summary>
      {opened && <div className="min-w-0 border-t border-sand-100">{children}</div>}
    </details>
  );
}
