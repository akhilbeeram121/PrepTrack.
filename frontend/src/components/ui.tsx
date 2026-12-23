import clsx from "clsx";
import { animate, motion, useInView, useMotionValue, useTransform } from "framer-motion";
import { AlertTriangle, Loader2, RefreshCw } from "lucide-react";
import { type ButtonHTMLAttributes, type ReactNode, forwardRef, useEffect, useRef } from "react";
import { Link } from "react-router";

export { clsx as cx };

// --------------------------------------------------------------------------- layout

export function Card({
  children,
  className,
  interactive = false,
  as: Tag = "section",
  ...rest
}: {
  children: ReactNode;
  className?: string;
  interactive?: boolean;
  as?: "section" | "div" | "article";
} & React.HTMLAttributes<HTMLElement>) {
  return (
    <Tag
      className={clsx(
        "card relative",
        interactive && "transition duration-300 hover:-translate-y-0.5 hover:shadow-[var(--shadow-lift)]",
        className,
      )}
      {...rest}
    >
      {children}
    </Tag>
  );
}

export function CardHeader({
  title,
  subtitle,
  icon,
  action,
  className,
}: {
  title: ReactNode;
  subtitle?: ReactNode;
  icon?: ReactNode;
  action?: ReactNode;
  className?: string;
}) {
  return (
    <div className={clsx("flex items-start justify-between gap-3", className)}>
      <div className="flex min-w-0 items-start gap-3">
        {icon && (
          <span className="mt-0.5 grid size-9 shrink-0 place-items-center rounded-xl bg-sand-100 text-ink-700 ring-1 ring-sand-200">
            {icon}
          </span>
        )}
        <div className="min-w-0">
          <h2 className="text-[15px] font-semibold tracking-tight text-ink-900">{title}</h2>
          {subtitle && <p className="mt-0.5 text-[13px] leading-relaxed text-ink-500">{subtitle}</p>}
        </div>
      </div>
      {action && <div className="shrink-0">{action}</div>}
    </div>
  );
}

export function PageHeader({
  eyebrow,
  title,
  subtitle,
  actions,
}: {
  eyebrow?: ReactNode;
  title: ReactNode;
  subtitle?: ReactNode;
  actions?: ReactNode;
}) {
  return (
    <div className="mb-3 flex flex-col gap-2 sm:mb-6 sm:gap-4 md:flex-row md:items-end md:justify-between">
      <div className="min-w-0">
        {eyebrow && <div className="label-caps mb-2 flex items-center gap-2">{eyebrow}</div>}
        <h1 className="font-display text-[23px] leading-[1.1] font-medium tracking-[-0.02em] text-ink-900 sm:text-[38px]">
          {title}
        </h1>
        {subtitle && <p className="mt-1 max-w-2xl text-[13px] leading-snug sm:mt-2 sm:text-[14.5px] sm:leading-relaxed text-ink-600">{subtitle}</p>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </div>
  );
}

export function FadeIn({ children, delay = 0, className }: { children: ReactNode; delay?: number; className?: string }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.45, delay, ease: [0.22, 1, 0.36, 1] }}
      className={className}
    >
      {children}
    </motion.div>
  );
}

// --------------------------------------------------------------------------- buttons

type ButtonVariant = "primary" | "secondary" | "ghost" | "subtle" | "danger" | "accent";
type ButtonSize = "sm" | "md" | "lg" | "icon";

const variants: Record<ButtonVariant, string> = {
  primary: "bg-ink-900 text-sand-50 hover:bg-ink-800 shadow-[0_1px_0_rgb(255_255_255/0.12)_inset,0_6px_16px_-6px_rgb(31_27_22/0.45)]",
  accent: "bg-accent text-[#fff] hover:bg-accent-strong shadow-[0_6px_16px_-6px_rgb(194_105_62/0.6)]",
  secondary: "bg-white text-ink-800 ring-1 ring-sand-300 hover:bg-sand-50 hover:ring-sand-400 shadow-[var(--shadow-soft)]",
  ghost: "text-ink-700 hover:bg-sand-100",
  subtle: "bg-sand-100 text-ink-800 hover:bg-sand-200",
  danger: "bg-brick text-[#fff] hover:brightness-95",
};

const sizes: Record<ButtonSize, string> = {
  sm: "h-8 px-3 text-[12.5px] gap-1.5 rounded-lg",
  md: "h-10 px-4 text-[13.5px] gap-2 rounded-xl",
  lg: "h-12 px-5 text-[14.5px] gap-2 rounded-xl",
  icon: "size-9 rounded-xl",
};

export function ButtonLink({
  to,
  variant = "secondary",
  size = "md",
  icon,
  className,
  children,
}: {
  to: string;
  variant?: ButtonVariant;
  size?: ButtonSize;
  icon?: ReactNode;
  className?: string;
  children: ReactNode;
}) {
  return (
    <Link
      to={to}
      className={clsx(
        "inline-flex shrink-0 items-center justify-center font-medium whitespace-nowrap transition duration-200 select-none active:scale-[0.98]",
        variants[variant],
        sizes[size],
        className,
      )}
    >
      {icon}
      {children}
    </Link>
  );
}

export const Button = forwardRef<
  HTMLButtonElement,
  ButtonHTMLAttributes<HTMLButtonElement> & { variant?: ButtonVariant; size?: ButtonSize; loading?: boolean; icon?: ReactNode }
>(function Button({ variant = "secondary", size = "md", loading, icon, className, children, disabled, ...rest }, ref) {
  return (
    <button
      ref={ref}
      disabled={disabled || loading}
      className={clsx(
        "inline-flex shrink-0 cursor-pointer items-center justify-center font-medium whitespace-nowrap transition duration-200 select-none active:scale-[0.98] disabled:cursor-not-allowed disabled:opacity-50",
        variants[variant],
        sizes[size],
        className,
      )}
      {...rest}
    >
      {loading ? <Loader2 className="size-4 animate-spin" /> : icon}
      {children}
    </button>
  );
});

// --------------------------------------------------------------------------- data display

export function Badge({
  children,
  tone = "neutral",
  className,
  dot,
}: {
  children: ReactNode;
  tone?: "neutral" | "accent" | "sage" | "amber" | "brick" | "slate" | "plum" | "ink";
  className?: string;
  dot?: string;
}) {
  const tones = {
    neutral: "bg-sand-100 text-ink-700 ring-sand-200",
    accent: "bg-accent-soft text-accent-strong ring-accent/15",
    sage: "bg-sage-soft text-sage ring-sage/15",
    amber: "bg-amber-soft text-amber ring-amber/15",
    brick: "bg-brick-soft text-brick ring-brick/15",
    slate: "bg-slate-soft text-slate ring-slate/15",
    plum: "bg-plum-soft text-plum ring-plum/15",
    ink: "bg-ink-900 text-sand-50 ring-ink-900",
  };
  return (
    <span
      className={clsx(
        "inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 text-[11.5px] font-medium whitespace-nowrap ring-1 ring-inset",
        tones[tone],
        className,
      )}
    >
      {dot && <span className="size-1.5 rounded-full" style={{ background: dot }} />}
      {children}
    </span>
  );
}

export function ProgressBar({
  value,
  color = "var(--color-ink-900)",
  marker,
  className,
  height = 8,
  animated = true,
}: {
  value: number;
  color?: string;
  marker?: number;
  className?: string;
  height?: number;
  animated?: boolean;
}) {
  const width = Math.max(0, Math.min(100, value));
  return (
    <div className={clsx("relative w-full overflow-visible rounded-full bg-sand-100", className)} style={{ height }}>
      <motion.div
        className="h-full rounded-full"
        style={{ background: color }}
        initial={animated ? { width: 0 } : false}
        animate={{ width: `${width}%` }}
        transition={{ duration: 0.9, ease: [0.22, 1, 0.36, 1] }}
      />
      {marker !== undefined && (
        <span
          title={`Expected by today: ${Math.round(marker)}%`}
          className="absolute top-1/2 h-[calc(100%+6px)] w-[2px] -translate-y-1/2 rounded bg-ink-700/70"
          style={{ left: `calc(${Math.max(0, Math.min(100, marker))}% - 1px)` }}
        />
      )}
    </div>
  );
}

export function ProgressRing({
  value,
  size = 120,
  stroke = 10,
  color = "var(--color-accent)",
  track = "var(--color-sand-100)",
  children,
}: {
  value: number;
  size?: number;
  stroke?: number;
  color?: string;
  track?: string;
  children?: ReactNode;
}) {
  const radius = (size - stroke) / 2;
  const circumference = 2 * Math.PI * radius;
  const clamped = Math.max(0, Math.min(100, value));
  return (
    <div className="relative grid place-items-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <circle cx={size / 2} cy={size / 2} r={radius} fill="none" stroke={track} strokeWidth={stroke} />
        <motion.circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={color}
          strokeWidth={stroke}
          strokeLinecap="round"
          strokeDasharray={circumference}
          initial={{ strokeDashoffset: circumference }}
          animate={{ strokeDashoffset: circumference * (1 - clamped / 100) }}
          transition={{ duration: 1.2, ease: [0.22, 1, 0.36, 1] }}
        />
      </svg>
      <div className="absolute inset-0 grid place-items-center text-center">{children}</div>
    </div>
  );
}

export function AnimatedNumber({ value, decimals = 0, suffix = "", className }: { value: number; decimals?: number; suffix?: string; className?: string }) {
  const ref = useRef<HTMLSpanElement>(null);
  const inView = useInView(ref, { once: true });
  const motionValue = useMotionValue(0);
  const text = useTransform(motionValue, (v) => `${v.toFixed(decimals)}${suffix}`);
  useEffect(() => {
    if (!inView) return;
    const controls = animate(motionValue, value, { duration: 1.1, ease: [0.22, 1, 0.36, 1] });
    return () => controls.stop();
  }, [inView, motionValue, value]);
  return (
    <motion.span ref={ref} className={clsx("tabular", className)}>
      {text}
    </motion.span>
  );
}

export function Stat({
  label,
  value,
  hint,
  icon,
  tone = "neutral",
  className,
}: {
  label: string;
  value: ReactNode;
  hint?: ReactNode;
  icon?: ReactNode;
  tone?: "neutral" | "accent" | "sage" | "amber" | "brick" | "slate";
  className?: string;
}) {
  const chip = {
    neutral: "bg-sand-100 text-ink-700",
    accent: "bg-accent-soft text-accent-strong",
    sage: "bg-sage-soft text-sage",
    amber: "bg-amber-soft text-amber",
    brick: "bg-brick-soft text-brick",
    slate: "bg-slate-soft text-slate",
  }[tone];
  return (
    <Card className={clsx("p-4 sm:p-5", className)} interactive>
      <div className="flex items-center justify-between gap-2">
        <span className="label-caps">{label}</span>
        {icon && <span className={clsx("grid size-8 place-items-center rounded-lg", chip)}>{icon}</span>}
      </div>
      <div className="mt-3 font-display text-[30px] leading-none font-medium tracking-tight text-ink-900">{value}</div>
      {hint && <div className="mt-2 text-[12.5px] text-ink-500">{hint}</div>}
    </Card>
  );
}

export function Segmented<T extends string>({
  value,
  onChange,
  options,
  className,
  size = "md",
}: {
  value: T;
  onChange: (value: T) => void;
  options: { value: T; label: ReactNode }[];
  className?: string;
  size?: "sm" | "md";
}) {
  return (
    <div role="tablist" className={clsx("inline-flex rounded-xl bg-sand-100 p-1 ring-1 ring-sand-200", className)}>
      {options.map((option) => {
        const active = option.value === value;
        return (
          <button
            key={option.value}
            role="tab"
            aria-selected={active}
            onClick={() => onChange(option.value)}
            className={clsx(
              "relative cursor-pointer rounded-lg font-medium transition-colors",
              size === "sm" ? "px-2.5 py-1 text-[12px]" : "px-3.5 py-1.5 text-[13px]",
              active ? "text-ink-900" : "text-ink-500 hover:text-ink-800",
            )}
          >
            {active && (
              <motion.span
                layoutId={`seg-${options.map((o) => o.value).join("-")}`}
                className="absolute inset-0 rounded-lg bg-white shadow-[var(--shadow-soft)] ring-1 ring-sand-200"
                transition={{ type: "spring", stiffness: 500, damping: 38 }}
              />
            )}
            <span className="relative">{option.label}</span>
          </button>
        );
      })}
    </div>
  );
}

export function Skeleton({ className }: { className?: string }) {
  return <div className={clsx("skeleton rounded-xl", className)} />;
}

export function PageSkeleton() {
  return (
    <div className="space-y-6">
      <Skeleton className="h-10 w-72" />
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        {Array.from({ length: 4 }).map((_, i) => (
          <Skeleton key={i} className="h-32" />
        ))}
      </div>
      <div className="grid gap-4 lg:grid-cols-3">
        <Skeleton className="h-80 lg:col-span-2" />
        <Skeleton className="h-80" />
      </div>
    </div>
  );
}

export function EmptyState({ icon, title, detail, action }: { icon?: ReactNode; title: string; detail?: string; action?: ReactNode }) {
  return (
    <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-sand-300 bg-sand-50/60 px-6 py-10 text-center">
      {icon && <div className="mb-3 grid size-11 place-items-center rounded-2xl bg-white text-ink-600 ring-1 ring-sand-200">{icon}</div>}
      <p className="text-[14px] font-semibold text-ink-800">{title}</p>
      {detail && <p className="mt-1 max-w-sm text-[13px] text-ink-500">{detail}</p>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export function ErrorState({ error, onRetry }: { error: unknown; onRetry?: () => void }) {
  const message = error instanceof Error ? error.message : "Something went wrong.";
  return (
    <Card className="mx-auto mt-10 max-w-lg p-8 text-center">
      <div className="mx-auto mb-4 grid size-12 place-items-center rounded-2xl bg-brick-soft text-brick">
        <AlertTriangle className="size-5" />
      </div>
      <h2 className="font-display text-xl font-medium">Couldn't load this page</h2>
      <p className="mt-2 text-sm text-ink-600">{message}</p>
      {onRetry && (
        <Button className="mt-5" onClick={onRetry} icon={<RefreshCw className="size-4" />}>
          Try again
        </Button>
      )}
    </Card>
  );
}

export function Field({ label, hint, children }: { label: string; hint?: ReactNode; children: ReactNode }) {
  return (
    <label className="block">
      <span className="mb-1.5 block text-[12.5px] font-medium text-ink-700">{label}</span>
      {children}
      {hint && <span className="mt-1.5 block text-[12px] text-ink-500">{hint}</span>}
    </label>
  );
}

export const inputClass =
  "w-full rounded-xl border border-sand-300 bg-white px-3.5 py-2.5 text-[14px] text-ink-900 shadow-[var(--shadow-inset)] outline-none transition placeholder:text-ink-400 focus:border-ink-700 focus:ring-4 focus:ring-sand-200";

export function KeyValue({ label, value, className }: { label: string; value: ReactNode; className?: string }) {
  return (
    <div className={clsx("flex items-center justify-between gap-3 py-2 text-[13px]", className)}>
      <span className="text-ink-500">{label}</span>
      <span className="font-medium text-ink-900 tabular">{value}</span>
    </div>
  );
}
