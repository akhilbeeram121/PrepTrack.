import type { CheckoutOrder } from "./types";

export interface PaymentResult {
  razorpay_order_id: string;
  razorpay_payment_id: string;
  razorpay_signature: string;
}

interface RazorpayCheckout {
  open: () => void;
  on: (event: "payment.failed", callback: (response: { error?: { description?: string } }) => void) => void;
}

declare global {
  interface Window {
    Razorpay?: new (options: Record<string, unknown>) => RazorpayCheckout;
  }
}

export class CheckoutClosed extends Error {
  constructor() {
    super("Payment window closed.");
  }
}

let loader: Promise<void> | null = null;

/** Razorpay's official Checkout script, loaded only when a learner chooses a paid plan. */
function loadCheckout(): Promise<void> {
  loader ??= new Promise<void>((resolve, reject) => {
    if (window.Razorpay) return resolve();
    const script = document.createElement("script");
    script.src = "https://checkout.razorpay.com/v1/checkout.js";
    script.async = true;
    script.onload = () => resolve();
    script.onerror = () => {
      loader = null;
      script.remove();
      reject(new Error("Couldn't load Razorpay Checkout. Check your connection and try again."));
    };
    document.head.appendChild(script);
  });
  return loader;
}

/** Opens Checkout for a server-created order. Resolves with the signed result for the server to verify. */
export async function pay(order: CheckoutOrder, onFailedAttempt: (message: string) => void): Promise<PaymentResult> {
  await loadCheckout();
  const Checkout = window.Razorpay;
  if (!Checkout) throw new Error("Razorpay Checkout is unavailable.");
  const color = getComputedStyle(document.documentElement).getPropertyValue("--color-accent").trim() || "#c2693e";
  return new Promise<PaymentResult>((resolve, reject) => {
    const checkout = new Checkout({
      key: order.key_id,
      order_id: order.order_id,
      amount: order.amount,
      currency: order.currency,
      name: order.name,
      description: order.description,
      prefill: order.prefill,
      theme: { color },
      handler: (response: PaymentResult) => resolve(response),
      modal: { ondismiss: () => reject(new CheckoutClosed()) },
    });
    // A failed attempt keeps the window open so the learner can retry another method.
    checkout.on("payment.failed", (response) => onFailedAttempt(response?.error?.description || "That payment attempt failed."));
    checkout.open();
  });
}
