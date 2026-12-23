import clsx from "clsx";
import { AnimatePresence, motion } from "framer-motion";
import {
  BookMarked,
  CalendarCheck,
  CalendarClock,
  ClipboardCheck,
  Flame,
  LayoutDashboard,
  Map as MapIcon,
  Menu as MenuIcon,
  Moon,
  Plus,
  Settings,
  Sun,
  TrendingUp,
  X,
  Zap,
} from "lucide-react";
import { type ReactNode, useEffect, useState } from "react";
import { Link, NavLink, useLocation } from "react-router";

import { fmtDate, fmtMinutes, greeting } from "../lib/format";
import { setTheme, useTheme } from "../lib/theme";
import { useMeta, useToday } from "../lib/queries";
import { ContestCard } from "./Contests";
import { useRef } from "react";
import { useTaskActions } from "./TaskActions";
import { TrialBanner } from "./Trial";
import { Button, ProgressBar } from "./ui";

const NAV = [
  { to: "/", label: "Dashboard", short: "Home", icon: LayoutDashboard, end: true },
  { to: "/planner", label: "Daily Planner", short: "Planner", icon: CalendarCheck },
  { to: "/roadmap", label: "6-Month Roadmap", short: "Roadmap", icon: MapIcon },
  { to: "/schedule", label: "Smart Schedule", short: "Schedule", icon: CalendarClock },
  { to: "/progress", label: "Progress Tracker", short: "Progress", icon: TrendingUp },
  { to: "/assessments", label: "Weekly Assessments", short: "Quizzes", icon: ClipboardCheck },
  { to: "/questions", label: "Interview Questions", short: "Questions", icon: BookMarked },
  { to: "/revision", label: "Quick Revision", short: "Revision", icon: Zap },
  { to: "/settings", label: "Settings", short: "Settings", icon: Settings },
];
const MOBILE_PRIMARY = ["/", "/planner", "/roadmap", "/progress", "/assessments"];

function ThemeToggle() {
  const theme = useTheme();
  const next = theme === "dark" ? "light" : "dark";
  return (
    <button
      type="button"
      onClick={() => setTheme(next)}
      aria-label={`Switch to ${next} mode`}
      title={`Switch to ${next} mode`}
      className="grid size-10 shrink-0 cursor-pointer place-items-center rounded-xl bg-white text-ink-700 ring-1 ring-sand-200 transition hover:text-ink-900 hover:ring-sand-400"
    >
      {theme === "dark" ? <Sun className="size-[18px]" /> : <Moon className="size-[18px]" />}
    </button>
  );
}

export function Logo({ className }: { className?: string }) {
  return (
    <Link to="/" className={clsx("group inline-flex items-center gap-2.5", className)} aria-label="PrepTrack home">
      <span className="relative grid size-9 place-items-center rounded-[11px] bg-ink-900 shadow-[0_6px_16px_-6px_rgb(31_27_22/0.55)]">
        <svg viewBox="0 0 64 64" className="size-6">
          <path d="M22 44V20h11.5a8.5 8.5 0 0 1 0 17H28" fill="none" stroke="var(--color-sand-100)" strokeWidth="5.5" strokeLinecap="round" strokeLinejoin="round" />
          <circle cx="44" cy="44" r="4.5" fill="#C2693E" />
        </svg>
      </span>
      <span className="leading-none">
        <span className="font-display text-[21px] font-semibold tracking-[-0.03em] text-ink-900">
          PrepTrack<span className="text-accent">.</span>
        </span>
        <span className="mt-1 block text-[10px] font-semibold tracking-[0.14em] text-ink-500 uppercase">FAANG SDE planner</span>
      </span>
    </Link>
  );
}

function Sidebar({mode,change}:{mode:string;change:(value:string)=>void}) {
  const [over,setOver]=useState(false);
  const [focused,setFocused]=useState(false);
  const narrow=mode==="rail" || (mode==="hover" && !over && !focused);

  const { data: meta } = useMeta();
  const plan = meta?.plan;
  return (
    <aside data-narrow={narrow} onPointerEnter={e=>setOver(e.pointerType==="mouse" && matchMedia("(hover:hover)").matches)} onPointerLeave={()=>setOver(false)}
    onFocus={e=>setFocused(e.target.matches(":focus-visible"))} onBlur={e=>{if(!e.currentTarget.contains(e.relatedTarget))setFocused(false)}}
    onKeyDown={e=>{if(e.key==="Escape"){setOver(false);setFocused(false)}}}
    className="v5-side fixed inset-y-0 left-0 z-30 hidden w-[264px] flex-col border-r border-sand-200/80 bg-sidebar/85 backdrop-blur-xl lg:flex">
      <div className="flex shrink-0 flex-wrap justify-center gap-1 py-2 text-xs">
        <button className="min-h-11 rounded-lg bg-white px-2" title="Manual sidebar" aria-label="Manual sidebar" onClick={()=>change(mode==="wide"?"rail":"wide")}>{narrow?"☰":mode==="wide"?"‹ Collapse":"Manual"}</button>
        <button className="min-h-11 rounded-lg px-2 aria-pressed:bg-accent-soft" title="Hover overlay" aria-label="Hover overlay" aria-pressed={mode==="hover"} onClick={()=>change(mode==="hover"?"rail":"hover")}>{narrow?"↗":"Hover overlay"}</button>
      </div>
      <div className="px-6 pt-2 pb-4">
        <Logo />
      </div>
      <nav className="flex-1 space-y-0.5 overflow-y-auto px-3 scrollbar-thin" aria-label="Main">
        {NAV.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            aria-label={item.label} title={item.label}
            end={item.end}
            className={({ isActive }) =>
              clsx(
                "relative flex items-center gap-3 rounded-xl px-3 py-2.5 text-[13.5px] font-medium transition-colors",
                isActive ? "text-ink-900" : "text-ink-600 hover:bg-white/60 hover:text-ink-900",
              )
            }
          >
            {({ isActive }) => (
              <>
                {isActive && (
                  <motion.span
                    layoutId="sidebar-active"
                    className="absolute inset-0 rounded-xl bg-white shadow-[var(--shadow-soft)] ring-1 ring-sand-200"
                    transition={{ type: "spring", stiffness: 480, damping: 38 }}
                  />
                )}
                <item.icon className={clsx("relative size-[18px]", isActive ? "text-accent" : "text-ink-500")} />
                <span className="relative">{item.label}</span>
              </>
            )}
          </NavLink>
        ))}
      </nav>
      <ContestCard className="mx-3 mt-3" />
      {plan && (
        <div className="m-3 rounded-2xl bg-white p-4 ring-1 ring-sand-200 shadow-[var(--shadow-soft)]">
          <div className="flex items-center justify-between">
            <span className="label-caps">Week {plan.current_week} of {plan.total_weeks}</span>
            <span className="text-[11px] font-medium text-ink-500">Day {plan.day_number}/{plan.total_days}</span>
          </div>
          <p className="mt-2 line-clamp-2 text-[12.5px] leading-snug font-medium text-ink-800">{plan.week_theme}</p>
          <ProgressBar value={plan.time_elapsed_percent} color="var(--color-accent)" className="mt-3" height={6} />
          <p className="mt-2 text-[11.5px] text-ink-500">
            {plan.days_left} days left · deadline {fmtDate(plan.deadline, "MMM d, yyyy")}
          </p>
        </div>
      )}
    </aside>
  );
}

/** The bar is `hidden lg:flex`, so its data is only fetched where it is shown. */
function useIsLargeScreen() {
  const query = "(min-width: 1024px)";
  const [large, setLarge] = useState(() => window.matchMedia(query).matches);
  useEffect(() => {
    const media = window.matchMedia(query);
    const update = () => setLarge(media.matches);
    media.addEventListener("change", update);
    return () => media.removeEventListener("change", update);
  }, []);
  return large;
}

function TopBar() {
  const { data: meta } = useMeta();
  const { data: summary } = useToday(useIsLargeScreen());
  const actions = useTaskActions();
  return (
    <header className="sticky top-0 z-20 hidden h-[68px] items-center justify-between gap-4 border-b border-sand-200/60 bg-canvas/75 px-8 backdrop-blur-xl lg:flex">
      <div className="min-w-0">
        <p className="text-[13px] text-ink-500">
          {greeting()}, <span className="font-medium text-ink-800">{meta?.plan?.display_name ?? ""}</span>
        </p>
        <p className="text-[12px] text-ink-400">{meta ? fmtDate(meta.today, "EEEE, MMMM d, yyyy") : ""}</p>
      </div>
      <div className="flex items-center gap-2.5">
        {summary && (
          <div className="flex items-center gap-2 rounded-xl bg-white px-3 py-2 text-[12.5px] ring-1 ring-sand-200" title="Today's study budget">
            <span className={clsx("size-2 rounded-full", summary.free_minutes > 0 ? "bg-sage" : "bg-accent")} />
            <span className="tabular text-ink-700">
              {fmtMinutes(summary.completed_planned_minutes + summary.scheduled_minutes)} / {fmtMinutes(summary.capacity)} planned today
            </span>
          </div>
        )}
        {summary && summary.streak_days > 0 && (
          <div className="flex items-center gap-1.5 rounded-xl bg-accent-soft px-3 py-2 text-[12.5px] font-medium text-accent-strong" title="Current study streak">
            <Flame className="size-4" /> {summary.streak_days}-day streak
          </div>
        )}
        <ThemeToggle />
        <Button size="md" variant="secondary" icon={<Plus className="size-4" />} onClick={() => actions.openAddTask()}>
          Add task
        </Button>
        <Button size="md" variant="primary" icon={<Zap className="size-4" />} onClick={() => actions.openBudget("more")}>
          Study more today
        </Button>
      </div>
    </header>
  );
}

function MobileHeader({ onMenu }: { onMenu: () => void }) {
  return (
    <header className="sticky top-0 z-30 flex h-[60px] items-center justify-between border-b border-sand-200/60 bg-canvas/80 px-4 backdrop-blur-xl lg:hidden">
      <Logo className="max-[365px]:[&>span:last-child]:hidden" />
      <div className="flex items-center gap-2">
        <ThemeToggle />
        <button onClick={onMenu} aria-label="Open menu" className="grid size-10 cursor-pointer place-items-center rounded-xl bg-white ring-1 ring-sand-200">
          <MenuIcon className="size-5 text-ink-700" />
        </button>
      </div>
    </header>
  );
}

function BottomNav() {
  const items = NAV.filter((n) => MOBILE_PRIMARY.includes(n.to));
  return (
    <nav
      aria-label="Primary"
      className="fixed inset-x-3 bottom-3 z-40 rounded-[22px] border border-sand-200/80 bg-white/85 px-1.5 pt-1.5 pb-[max(0.375rem,env(safe-area-inset-bottom))] shadow-[var(--shadow-lift)] backdrop-blur-xl lg:hidden"
    >
      <ul className="grid grid-cols-5">
        {items.map((item) => (
          <li key={item.to}>
            <NavLink to={item.to} end={item.end} className="relative flex flex-col items-center gap-0.5 rounded-2xl px-1 py-2 text-[10.5px] font-medium">
              {({ isActive }) => (
                <>
                  {isActive && (
                    <motion.span
                      layoutId="bottom-active"
                      className="absolute inset-0 rounded-2xl bg-sand-100"
                      transition={{ type: "spring", stiffness: 500, damping: 40 }}
                    />
                  )}
                  <item.icon className={clsx("relative size-5", isActive ? "text-accent" : "text-ink-500")} />
                  <span className={clsx("relative", isActive ? "text-ink-900" : "text-ink-500")}>{item.short}</span>
                </>
              )}
            </NavLink>
          </li>
        ))}
      </ul>
    </nav>
  );
}

function MobileMenu({ open, onClose }: { open: boolean; onClose: () => void }) {
  const { data: meta } = useMeta();
  const actions = useTaskActions();
  const drawer=useRef<HTMLDialogElement>(null);
  useEffect(()=>{
    const el=drawer.current;
    if(open) el?.showModal();
    return ()=>el?.close();
  },[open]);
  return (
    <AnimatePresence>
      {open && (
        <dialog ref={drawer} aria-label="Menu" onCancel={onClose} key="mobile-menu" className="fixed inset-0 m-0 h-dvh max-h-none w-screen max-w-none bg-transparent text-ink-900 lg:hidden">
          <motion.div className="absolute inset-0 bg-scrim/25 backdrop-blur-[2px]" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} onClick={onClose} />
          <motion.div
            className="absolute inset-x-0 top-0 max-h-dvh overflow-y-auto rounded-b-3xl bg-canvas p-4 pb-5 shadow-[var(--shadow-lift)]"
            initial={{ y: "-100%" }}
            animate={{ y: "0%" }}
            exit={{ y: "-100%" }}
            transition={{ type: "spring", stiffness: 380, damping: 38 }}
          >
            <div className="flex items-center justify-between">
              <Logo />
              <button onClick={onClose} aria-label="Close menu" className="grid size-10 cursor-pointer place-items-center rounded-xl bg-white ring-1 ring-sand-200">
                <X className="size-5" />
              </button>
            </div>
            <div className="mt-5 grid grid-cols-2 gap-2">
              {NAV.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.end}
                  onClick={onClose}
                  className={({ isActive }) =>
                    clsx(
                      "flex items-center gap-2.5 rounded-2xl px-3.5 py-3 text-[13.5px] font-medium ring-1",
                      isActive ? "bg-white text-ink-900 ring-sand-300" : "bg-sand-50 text-ink-700 ring-sand-200",
                    )
                  }
                >
                  <item.icon className="size-[18px] text-accent" />
                  {item.short === "Quizzes" ? "Assessments" : item.short}
                </NavLink>
              ))}
            </div>
            <div className="mt-3 grid grid-cols-2 gap-2">
              <Button
                variant="secondary"
                icon={<Plus className="size-4" />}
                onClick={() => {
                  onClose();
                  actions.openAddTask();
                }}
              >
                Add task
              </Button>
              <Button
                variant="primary"
                icon={<Zap className="size-4" />}
                onClick={() => {
                  onClose();
                  actions.openBudget("more");
                }}
              >
                Study more
              </Button>
            </div>
            {meta?.plan && (
              <p className="mt-4 text-center text-[11.5px] text-ink-500">
                Week {meta.plan.current_week} of {meta.plan.total_weeks} · {meta.plan.days_left} days to your deadline
              </p>
            )}
          </motion.div>
        </dialog>
      )}
    </AnimatePresence>
  );
}

function DemoBanner() {
  const { data: meta } = useMeta();
  const [hidden, setHidden] = useState(() => sessionStorage.getItem("preptrack-demo-banner") === "hidden");
  if (!meta?.plan?.is_demo || hidden) return null;
  return (
    <div className="mb-3 flex flex-wrap items-center justify-between gap-1 rounded-xl bg-ink-900 px-2 py-1 text-xs sm:px-4 sm:py-2 text-sand-100 shadow-[var(--shadow-lift)]">
      <span>
        <span className="font-semibold text-white">Demo<span className="hidden sm:inline"> data loaded.</span></span><span className="hidden lg:inline"> Explore freely or start your own six-month plan.</span>
      </span>
      <span className="flex items-center gap-2">
        <Link to="/settings" className="rounded-lg bg-white/10 px-3 py-1.5 font-medium text-white hover:bg-white/20">
          Start my plan
        </Link>
        <button
          className="cursor-pointer rounded-lg px-2 py-1.5 text-sand-300 hover:text-white"
          onClick={() => {
            sessionStorage.setItem("preptrack-demo-banner", "hidden");
            setHidden(true);
          }}
        >
          Dismiss
        </button>
      </span>
    </div>
  );
}

export function AppShell({ children }: { children: ReactNode }) {
  const [mode,setMode]=useState(()=>localStorage.getItem("prep.sidebar")||"wide");
  const desktop=useIsLargeScreen();
  const [menu, setMenu] = useState(false);
  const location = useLocation();
  useEffect(()=>{if(desktop)setMenu(false)},[desktop]);
  useEffect(() => {
    window.scrollTo({ top: 0 });
    setMenu(false);
  }, [location.pathname]);
  return (
    <div className="app-backdrop min-h-dvh">
      {desktop && <Sidebar mode={mode} change={value=>{localStorage.setItem("prep.sidebar",value);setMode(value)}}/>}
      <div className={mode==="wide"?"lg:pl-[264px]":"lg:pl-[72px]"}>
        <MobileHeader onMenu={() => setMenu(true)} />
        <TopBar />
        <main className="mx-auto w-full max-w-[1320px] px-4 pt-5 pb-32 sm:px-6 lg:px-8 lg:pt-8 lg:pb-16">
          <DemoBanner />
          <TrialBanner />
          {children}
        </main>
      </div>
      <BottomNav />
      <MobileMenu open={menu} onClose={() => setMenu(false)} />
    </div>
  );
}
