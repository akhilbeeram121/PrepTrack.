import { Sparkles } from "lucide-react";
import { type KeyboardEvent, type PointerEvent, useEffect, useRef, useState } from "react";

type Point = { x: number; y: number };
const KEY = "preptrack.ai.launcher.v1";
const HOME: Point = { x: 1, y: 1 };
const SIZE = 56;
const EDGE = 12;
const unit = (n: number) => Math.max(0, Math.min(1, n));

function saved(): Point {
  try {
    const p = JSON.parse(localStorage.getItem(KEY) ?? "null");
    if (p && Number.isFinite(p.x) && Number.isFinite(p.y)) return { x: unit(p.x), y: unit(p.y) };
  } catch { /* Storage is optional in private browsing. */ }
  return HOME;
}

function bounds() {
  const width = document.documentElement.clientWidth;
  const nav = document.querySelector('nav[aria-label="Primary"]')?.getBoundingClientRect();
  const floor = nav?.height ? nav.top : window.innerHeight - (width < 1024 ? 82 : 0);
  const mobile = width < 1024;
  const size = mobile ? 40 : SIZE;
  return { mobile, size, x: Math.max(1, width - 2 * EDGE - size), y: Math.max(1, floor - 2 * EDGE - size) };
}

export function TutorLauncher({ open, onOpen }: { open: boolean; onOpen: (left: boolean) => void }) {
  // Fractions of usable space survive zoom, resizing, rotation and a different screen size.
  const [position, setPosition] = useState(saved);
  const [area, setArea] = useState(bounds);
  const start = useRef<{ id: number; pointer: Point; position: Point } | null>(null);
  const dragged = useRef(false);
  const touchHandled = useRef(false);
  useEffect(() => {
    const resize = () => setArea(bounds());
    resize();
    window.addEventListener("resize", resize);
    const nav = document.querySelector('nav[aria-label="Primary"]');
    const observer = new ResizeObserver(resize);
    if (nav) observer.observe(nav);
    return () => { observer.disconnect(); window.removeEventListener("resize", resize); };
  }, []);

  // On mobile the default position sits in the header, clear of the task controls.
  const docked = area.mobile && position.x === HOME.x && position.y === HOME.y;
  const originPoint = docked ? { x: 1 - 100 / area.x, y: 0 } : position;
  function move(point: Point, persist: boolean) {
    const next = { x: unit(point.x), y: unit(point.y) };
    setPosition(next);
    if (persist) {
      try { localStorage.setItem(KEY, JSON.stringify(next)); } catch { /* Still movable without storage. */ }
    }
  }
  function drag(event: PointerEvent<HTMLButtonElement>, finish: boolean) {
    const origin = start.current;
    if (!origin || event.pointerId !== origin.id) return;
    const dx = event.clientX - origin.pointer.x, dy = event.clientY - origin.pointer.y;
    if (Math.hypot(dx, dy) > 6) dragged.current = true;
    if (dragged.current) move({ x: origin.position.x + dx / area.x, y: origin.position.y + dy / area.y }, finish);
    if (finish) start.current = null;
  }
  function keyMove(event: KeyboardEvent<HTMLButtonElement>) {
    const offsets: Record<string, Point> = { ArrowLeft: { x: -1, y: 0 }, ArrowRight: { x: 1, y: 0 }, ArrowUp: { x: 0, y: -1 }, ArrowDown: { x: 0, y: 1 } };
    if (event.key === "Home") { event.preventDefault(); move(HOME, true); }
    else if (offsets[event.key]) {
      event.preventDefault();
      const delta = offsets[event.key];
      move({ x: originPoint.x + (24 * delta.x) / area.x, y: originPoint.y + (24 * delta.y) / area.y }, true);
    }
  }
  return (
    <>
      <span id="prep-ai-move-hint" className="sr-only">Drag or use the arrow keys to move. Home resets the position. Press Enter to open.</span>
      <button type="button" aria-label="Open PrepTrack AI" aria-haspopup="dialog" aria-controls="prep-ai-panel" aria-expanded={open}
        aria-describedby="prep-ai-move-hint" title="PrepTrack AI · click to chat, drag to move"
        className="fixed z-[45] flex cursor-grab touch-none flex-col items-center justify-center rounded-full border-2 border-accent bg-ink-900 text-white shadow-[var(--shadow-lift)] select-none hover:bg-ink-800 active:cursor-grabbing"
        style={{ left: EDGE + originPoint.x * area.x, top: docked ? 10 : EDGE + position.y * area.y, width: area.size, height: area.size }}
        onPointerDown={(e) => {
          if (!e.isPrimary || e.button !== 0) return;
          dragged.current = false;
          touchHandled.current = false;
          start.current = { id: e.pointerId, pointer: { x: e.clientX, y: e.clientY }, position: originPoint };
          e.currentTarget.setPointerCapture(e.pointerId);
        }}
        onPointerMove={(e) => drag(e, false)}
        onPointerUp={(event) => {
          if (start.current?.id !== event.pointerId) return;
          drag(event, true);
          // Browsers can suppress the synthetic click after a touch drag.
          if (event.pointerType === "touch" && !dragged.current) {
            touchHandled.current = true;
            onOpen(originPoint.x < 0.5);
          }
        }}
        onLostPointerCapture={() => { start.current = null; }} onKeyDown={keyMove}
        onClick={(event) => {
          if (event.detail === 0 || (!dragged.current && !touchHandled.current)) onOpen(originPoint.x < 0.5);
          touchHandled.current = false;
          dragged.current = false;
        }}>
        <Sparkles aria-hidden="true" className="pointer-events-none size-4 lg:size-5 text-accent-soft" />
        <span aria-hidden="true" className="pointer-events-none mt-0.5 text-[9px] lg:text-[10px] leading-none font-bold tracking-widest">AI</span>
      </button>
    </>
  );
}
