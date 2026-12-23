import clsx from "clsx";
import { AnimatePresence, motion, useIsPresent } from "framer-motion";
import { X } from "lucide-react";
import { type ReactNode, useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";

/** Full-screen layer that stops catching clicks as soon as it starts closing. */
export function OverlayRoot({ className, children, ...rest }: { className: string; children: ReactNode } & React.HTMLAttributes<HTMLDivElement>) {
  const present = useIsPresent();
  const root=useRef<HTMLDivElement>(null);
  useEffect(()=>{
    const panel=root.current;
    if(!panel || !present || rest.role!=="dialog")return;
    const previous=document.activeElement;
    const controls=()=>Array.from(panel.querySelectorAll<HTMLElement>(
      'button:enabled, input:enabled, textarea:enabled, select:enabled, a[href], summary, [tabindex="0"]'
    )).filter(el=>el.tabIndex>=0 && el.getClientRects().length);
    if(!panel.contains(previous))controls()[0]?.focus({preventScroll:true});
    function cycle(event:KeyboardEvent){
      if(event.key!=="Tab")return;
      const items=controls();
      const index=items.findIndex(el=>el===document.activeElement);
      if(index===-1 || (event.shiftKey ? index===0 : index===items.length-1)){
        event.preventDefault();
        items[event.shiftKey ? items.length-1 : 0]?.focus();
      }
    }
    panel.addEventListener("keydown",cycle);
    return ()=>{
      panel.removeEventListener("keydown",cycle);
      if(previous instanceof HTMLElement && previous.isConnected)previous.focus({preventScroll:true});
    };
  },[present,rest.role]);
  return (
    <div ref={root} className={className} style={{ pointerEvents: present ? undefined : "none" }} {...rest}>
      {children}
    </div>
  );
}

function useLockScroll(open: boolean) {
  useEffect(() => {
    if (!open) return;
    const previous = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = previous;
    };
  }, [open]);
}

function useEscape(open: boolean, onClose: () => void) {
  useEffect(() => {
    if (!open) return;
    const handler = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, [open, onClose]);
}

export function Modal({
  open,
  onClose,
  title,
  description,
  children,
  footer,
  size = "md",
}: {
  open: boolean;
  onClose: () => void;
  title: ReactNode;
  description?: ReactNode;
  children?: ReactNode;
  footer?: ReactNode;
  size?: "sm" | "md" | "lg";
}) {
  useLockScroll(open);
  useEscape(open, onClose);
  const width = { sm: "max-w-md", md: "max-w-lg", lg: "max-w-2xl" }[size];
  return createPortal(
    <AnimatePresence>
      {open && (
        <OverlayRoot key="modal" className="fixed inset-0 z-[60] flex items-end justify-center p-0 sm:items-center sm:p-6" role="dialog" aria-modal="true">
          <motion.div
            className="absolute inset-0 bg-scrim/30 backdrop-blur-[3px]"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={onClose}
          />
          <motion.div
            className={clsx("relative w-full rounded-t-3xl bg-white shadow-[var(--shadow-lift)] ring-1 ring-sand-200 sm:rounded-3xl", width)}
            initial={{ opacity: 0, y: 40, scale: 0.98 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 30, scale: 0.98 }}
            transition={{ type: "spring", stiffness: 420, damping: 36 }}
          >
            <div className="flex items-start justify-between gap-4 border-b border-sand-100 px-6 pt-6 pb-4">
              <div>
                <h3 className="font-display text-[22px] leading-tight font-medium tracking-tight">{title}</h3>
                {description && <p className="mt-1.5 text-[13.5px] leading-relaxed text-ink-600">{description}</p>}
              </div>
              <button onClick={onClose} aria-label="Close" className="grid size-8 cursor-pointer place-items-center rounded-lg text-ink-500 hover:bg-sand-100">
                <X className="size-4" />
              </button>
            </div>
            {children && <div className="max-h-[65vh] overflow-y-auto px-6 py-5 scrollbar-thin">{children}</div>}
            {footer && <div className="flex flex-wrap justify-end gap-2 border-t border-sand-100 px-6 py-4 pb-[max(1rem,env(safe-area-inset-bottom))]">{footer}</div>}
          </motion.div>
        </OverlayRoot>
      )}
    </AnimatePresence>,
    document.body,
  );
}

function useIsDesktop() {
  const query = "(min-width: 768px)";
  const [desktop, setDesktop] = useState(() => window.matchMedia(query).matches);
  useEffect(() => {
    const media = window.matchMedia(query);
    const update = () => setDesktop(media.matches);
    media.addEventListener("change", update);
    return () => media.removeEventListener("change", update);
  }, []);
  return desktop;
}

export function Sheet({
  open,
  onClose,
  children,
  title,
  width = 480,
}: {
  open: boolean;
  onClose: () => void;
  children: ReactNode;
  title?: ReactNode;
  width?: number;
}) {
  useLockScroll(open);
  useEscape(open, onClose);
  const desktop = useIsDesktop();
  const hidden = desktop ? { x: "105%", y: "0%" } : { x: "0%", y: "100%" };
  return createPortal(
    <AnimatePresence>
      {open && (
        <OverlayRoot key="sheet" className="fixed inset-0 z-[55]" role="dialog" aria-modal="true">
          <motion.div
            className="absolute inset-0 bg-scrim/25 backdrop-blur-[2px]"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={onClose}
          />
          <motion.aside
            className="absolute inset-x-0 bottom-0 flex max-h-[92dvh] flex-col rounded-t-3xl bg-canvas shadow-[var(--shadow-lift)] ring-1 ring-sand-200 md:inset-y-3 md:right-3 md:left-auto md:max-h-none md:rounded-3xl"
            style={{ width: "100%", maxWidth: width }}
            initial={{ ...hidden, opacity: 0.6 }}
            animate={{ x: "0%", y: "0%", opacity: 1 }}
            exit={{ ...hidden, opacity: 0 }}
            transition={{ type: "spring", stiffness: 360, damping: 38 }}
          >
            <div className="flex items-center justify-between border-b border-sand-200/70 px-5 py-3.5">
              <div className="min-w-0 truncate text-[13px] font-medium text-ink-600">{title}</div>
              <button onClick={onClose} aria-label="Close" className="grid size-8 cursor-pointer place-items-center rounded-lg text-ink-500 hover:bg-sand-100">
                <X className="size-4" />
              </button>
            </div>
            <div className="flex-1 overflow-y-auto px-5 py-5 pb-[max(1.25rem,env(safe-area-inset-bottom))] scrollbar-thin">{children}</div>
          </motion.aside>
        </OverlayRoot>
      )}
    </AnimatePresence>,
    document.body,
  );
}

export interface MenuItem {
  label: string;
  icon?: ReactNode;
  onSelect: () => void;
  tone?: "default" | "danger";
  disabled?: boolean;
}

export function Menu({ trigger, items, align = "right" }: { trigger: ReactNode; items: MenuItem[]; align?: "left" | "right" }) {
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!open) return;
    const close = (event: MouseEvent) => {
      if (ref.current && !ref.current.contains(event.target as Node)) setOpen(false);
    };
    const escape = (event: KeyboardEvent) => event.key === "Escape" && setOpen(false);
    document.addEventListener("mousedown", close);
    document.addEventListener("keydown", escape);
    return () => {
      document.removeEventListener("mousedown", close);
      document.removeEventListener("keydown", escape);
    };
  }, [open]);
  return (
    <div className="relative" ref={ref}>
      <div
        onClick={(event) => {
          event.stopPropagation();
          setOpen((v) => !v);
        }}
      >
        {trigger}
      </div>
      <AnimatePresence>
        {open && (
          <motion.div
            initial={{ opacity: 0, y: -4, scale: 0.97 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: -4, scale: 0.97 }}
            transition={{ duration: 0.14 }}
            className={clsx(
              "absolute z-40 mt-1.5 min-w-[200px] rounded-2xl bg-white p-1.5 shadow-[var(--shadow-lift)] ring-1 ring-sand-200",
              align === "right" ? "right-0" : "left-0",
            )}
            role="menu"
          >
            {items.map((item) => (
              <button
                key={item.label}
                role="menuitem"
                disabled={item.disabled}
                onClick={(event) => {
                  event.stopPropagation();
                  setOpen(false);
                  item.onSelect();
                }}
                className={clsx(
                  "flex w-full cursor-pointer items-center gap-2.5 rounded-xl px-3 py-2 text-left text-[13px] transition disabled:cursor-not-allowed disabled:opacity-40",
                  item.tone === "danger" ? "text-brick hover:bg-brick-soft" : "text-ink-800 hover:bg-sand-100",
                )}
              >
                <span className="text-ink-500">{item.icon}</span>
                {item.label}
              </button>
            ))}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
