import { fileURLToPath } from "node:url";
// Run via Django's TutorBrowserTests: real Django + React, a fixture FreeLLMAPI router and search provider.
import assert from "node:assert/strict";
import { chromium } from "playwright-core";

const base = new URL(process.env.BASE_URL);
assert.equal(base.hostname, "127.0.0.1", "Tutor tests require an isolated local Django server");
const routerUrl = process.env.FREELLMAPI_URL;
assert.ok(routerUrl?.startsWith("http://127.0.0.1:"), "The FreeLLMAPI fixture URL is required");
const UNIFIED_KEY = "freellmapi-test-unified-key-0000ABCD";
const API_KEY = "gsk_browser_test_key_000001234";
const ROUTED = "groq/llama-3.3-70b-versatile";
const launch = { name: "Open PrepTrack AI", exact: true };
const panelName = { name: "PrepTrack AI", exact: true };
const browser = await chromium.launch({ channel: "chrome", headless: true });
const errors = [];
const outbound = [];

function watch(page) {
  page.setDefaultTimeout(8000);
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("request", (r) => { if (/^https?:/.test(r.url()) && new URL(r.url()).origin !== base.origin) outbound.push(r.url()); });
}

try {
  const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
  watch(page);
  await page.goto(base.href, { waitUntil: "networkidle" });
  const button = page.getByRole("button", launch);
  const panel = page.getByRole("dialog", panelName);
  const before = await button.boundingBox();
  assert.ok(before && before.width === before.height);
  await page.mouse.move(before.x + 28, before.y + 28);
  await page.mouse.down();
  await page.mouse.move(before.x - 180, before.y - 110, { steps: 8 });
  await page.mouse.up();
  const moved = await button.boundingBox();
  assert.ok(moved.x < before.x - 150 && moved.y < before.y - 90, "Launcher moved in both dimensions");
  assert.equal(await panel.count(), 0, "Dragging is not a click");
  await page.reload({ waitUntil: "networkidle" });
  const restored = await button.boundingBox();
  assert.ok(Math.abs(restored.x - moved.x) < 1 && Math.abs(restored.y - moved.y) < 1, "Position persisted");
  await button.focus();
  await page.keyboard.press("ArrowLeft");
  assert.ok((await button.boundingBox()).x < moved.x - 20);
  await page.keyboard.press("Enter");

  // No key yet: PrepTrack AI points to FreeLLMAPI's own install guide.
  await panel.getByText(/Install FreeLLMAPI, then paste its unified key/).waitFor();
  await panel.getByRole("button", { name: /Set up FreeLLMAPI/ }).click();
  assert.equal(await panel.getByLabel("Provider").inputValue(), "freellmapi", "FreeLLMAPI is the default provider");
  const install = await panel.getByRole("link", { name: /Install FreeLLMAPI/ }).getAttribute("href");
  assert.equal(install, "https://github.com/tashfeenahmed/freellmapi/blob/main/docs/en/install/01-install.md");
  assert.equal(await panel.getByText(/ollama/i).count(), 0, "Ollama is gone");
  await panel.getByLabel("FreeLLMAPI URL").fill(routerUrl);
  await panel.getByLabel("API key", { exact: true }).fill(UNIFIED_KEY);
  await panel.getByRole("button", { name: "Save settings" }).click();
  await panel.getByText("Connected to FreeLLMAPI. Your key works.").waitFor();
  assert.equal(await panel.getByLabel("API key", { exact: true }).inputValue(), "", "The key field clears after saving");
  const model = panel.getByLabel("Model");
  assert.equal(await model.inputValue(), "auto", "Auto mode is the default model");
  const options = await model.locator("option").allTextContents();
  assert.ok(options.includes("Auto · fastest models") && options.includes("Fusion (several models, one merged answer)") && options.includes(ROUTED), options.join(", "));

  await panel.getByRole("button", { name: "Ask a doubt" }).click();
  await panel.getByText("FreeLLMAPI · auto").waitFor();
  const question = panel.getByLabel("Your interview question");
  await question.fill("Explain binary search");
  await question.press("Enter");
  await panel.getByText(/Keep the target inside/).waitFor();
  await panel.getByText(`Answered by ${ROUTED} via FreeLLMAPI (auto)`).waitFor();
  const related = await panel.getByRole("link", { name: /Binary search: invariants/i }).getAttribute("href");
  assert.ok(related.startsWith("https://cp-algorithms.com/"));
  await question.fill("Another example?");
  await panel.getByRole("button", { name: "Send", exact: true }).click();
  await panel.locator("article").nth(1).getByText(/Keep the target inside/).waitFor();
  await panel.getByRole("button", { name: "Explore more links" }).last().click();
  await panel.getByRole("heading", { name: /Results for/ }).waitFor();
  assert.ok(await panel.getByRole("link").count() > 5, "Extended library list");
  const keywords = panel.getByLabel("Topic keywords");
  await keywords.fill("priority queues");
  await panel.getByRole("button", { name: "Search Stack Overflow" }).click();
  const online = panel.getByRole("link", { name: /Example community question/ });
  await online.waitFor();
  assert.equal(await online.getAttribute("href"), "https://stackoverflow.com/questions/123");
  await page.keyboard.press("Escape");
  assert.equal(await button.evaluate((el) => el === document.activeElement), true, "Restores keyboard focus");
  await page.getByRole("navigation", { name: "Main" }).getByRole("link", { name: "Daily Planner" }).click();
  await button.click();
  await panel.getByRole("button", { name: "Ask a doubt" }).click();
  assert.equal(await panel.locator("article").count(), 2, "Chat survives navigation");

  // The window grows from the corner opposite its docked edges, and remembers its size.
  const grip = panel.getByRole("button", { name: "Resize PrepTrack AI window" });
  const start = await panel.boundingBox();
  const handle = await grip.boundingBox();
  await page.mouse.move(handle.x + handle.width / 2, handle.y + handle.height / 2);
  await page.mouse.down();
  await page.mouse.move(handle.x - 150, handle.y - 60, { steps: 8 });
  await page.mouse.up();
  const grown = await panel.boundingBox();
  assert.ok(Math.abs(grown.width - start.width - 150 - handle.width / 2) < 6, `width ${start.width} -> ${grown.width}`);
  assert.ok(grown.height > start.height + 40, `height ${start.height} -> ${grown.height}`);
  assert.ok(Math.abs(grown.x + grown.width - (start.x + start.width)) < 2, "The docked right edge stays put");
  await grip.focus();
  await page.keyboard.press("ArrowLeft");
  assert.ok((await panel.boundingBox()).width > grown.width + 20, "Arrow keys resize too");
  await page.reload({ waitUntil: "networkidle" });
  await button.click();
  const remembered = await panel.boundingBox();
  assert.ok(remembered.width > start.width + 150, "Size persisted across reloads");
  await panel.getByRole("button", { name: "Maximize PrepTrack AI" }).click();
  const max = await panel.boundingBox();
  assert.ok(max.width >= 1280 - 34 && max.height >= 800 - 26, `maximized ${max.width}x${max.height}`);
  await page.screenshot({ path: fileURLToPath(new URL("./screenshots/desktop-ai-maximized.png", import.meta.url)) });
  await panel.getByRole("button", { name: "Restore PrepTrack AI size" }).click();
  await grip.dblclick();
  const reset = await panel.boundingBox();
  assert.ok(Math.abs(reset.width - start.width) < 2 && Math.abs(reset.height - start.height) < 2, "Double-click restores the default size");

  // A direct provider key. The Django test answers Groq calls with a 401.
  const leaked = [];
  page.on("response", async (r) => {
    const text = r.url().includes("/api/tutor/") ? await r.text().catch(() => "") : "";
    if (text.includes(API_KEY) || text.includes(UNIFIED_KEY)) leaked.push(r.url());
  });
  await panel.getByRole("button", { name: "AI settings", exact: true }).click();
  await panel.getByLabel("Provider").selectOption("groq");
  await panel.getByLabel("API key", { exact: true }).fill(API_KEY);
  await panel.getByRole("button", { name: "Save settings" }).click();
  await panel.getByText(/Groq rejected the API key/).waitFor();
  assert.equal(await panel.getByLabel("API key", { exact: true }).inputValue(), "", "The key field clears after saving");
  assert.ok((await panel.getByLabel("API key", { exact: true }).getAttribute("placeholder")).includes("…1234"), "Only a hint of the key is shown");
  await panel.getByRole("button", { name: "Ask a doubt" }).click();
  await question.fill("Explain heaps");
  await question.press("Enter");
  await panel.getByText(/No AI answer yet/).waitFor();
  await panel.getByRole("button", { name: "AI settings", exact: true }).click();
  await panel.getByRole("button", { name: "Remove saved key" }).click();
  await page.getByText("API key removed").first().waitFor();
  await panel.getByLabel("Provider").selectOption("freellmapi");
  await panel.getByRole("button", { name: "Save settings" }).click();
  await page.getByText("PrepTrack AI settings saved").first().waitFor();
  await panel.getByRole("button", { name: "Ask a doubt" }).click();
  await panel.getByText("FreeLLMAPI · auto").waitFor();
  assert.deepEqual(leaked, [], "No API response ever contains a key");

  const mobile = await browser.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
  const m = await mobile.newPage();
  watch(m);
  await m.goto(base.href, { waitUntil: "networkidle" });
  const mb = m.getByRole("button", launch);
  const mp = m.getByRole("dialog", panelName);
  const box = await mb.boundingBox();
  const nav = await m.getByRole("navigation", { name: "Primary" }).boundingBox();
  assert.ok(box.y + box.height < nav.y, "Clears the mobile bottom navigation");
  const cdp = await mobile.newCDPSession(m);
  const touch = (type, points) => cdp.send("Input.dispatchTouchEvent", { type, touchPoints: points });
  await touch("touchStart", [{ x: box.x + 28, y: box.y + 28 }]);
  await touch("touchMove", [{ x: 50, y: 140 }]);
  await touch("touchEnd", []);
  assert.ok((await mb.boundingBox()).x < 80, "Native touch drag moves the launcher");
  assert.equal(await mp.count(), 0);
  await mb.tap();
  await mp.waitFor();
  const frame = await mp.boundingBox();
  assert.ok(frame.width > 250 && frame.x >= 0 && frame.x + frame.width <= 390 && frame.y >= 0 && frame.y + frame.height <= 844, "Mobile panel fits the viewport");
  assert.equal(await mp.getByRole("button", { name: "Resize PrepTrack AI window" }).isVisible(), false, "No resize grip on small screens");
  await mp.getByRole("button", { name: "Find resources" }).tap();
  await mp.getByLabel("Topic keywords").fill("SQL joins");
  await mp.getByRole("button", { name: "Find library links" }).tap();
  await mp.getByRole("link", { name: /Joins between tables/ }).waitFor();
  await mp.getByRole("button", { name: "Close PrepTrack AI" }).tap();
  await mp.waitFor({ state: "hidden" });
  assert.deepEqual(errors, []);
  assert.deepEqual(outbound, [], "The browser never contacts FreeLLMAPI, AI providers or search directly");
  console.log("Tutor browser checks passed: drag, touch, keyboard, saved position, FreeLLMAPI auto mode, follow-ups, links, provider keys, resizable window and responsive dialog.");
} finally {
  await browser.close();
}
