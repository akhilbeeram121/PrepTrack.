// End-to-end smoke test: drives the real UI in your installed Google Chrome (no browser download).
// Run via ../e2e/run-e2e.sh, which starts a throwaway server on 127.0.0.1:8001.
import { mkdirSync } from "node:fs";
import { chromium } from "playwright-core";

const BASE = process.env.BASE_URL ?? "http://127.0.0.1:8001";
import { fileURLToPath } from "node:url";
const OUT = fileURLToPath(new URL("./screenshots/", import.meta.url));
mkdirSync(OUT, { recursive: true });

const results = [];
const problems = [];
const step = async (name, fn) => {
  const started = Date.now();
  try {
    await fn();
    results.push(`✔ ${name} (${Date.now() - started} ms)`);
  } catch (error) {
    const log = error.message.split("\n").filter((line) => line.trim()).slice(0, 12).join("\n      ");
    results.push(`✘ ${name}: ${log}`);
    problems.push(name);
    const slug = name.toLowerCase().replace(/[^a-z0-9]+/g, "-").slice(0, 40);
    await Promise.all(
      [page, globalThis.mobilePage].filter(Boolean).map((p, i) => p.screenshot({ path: `${OUT}fail-${slug}-${i}.png` }).catch(() => {})),
    );
  }
};

const browser = await chromium.launch({ channel: "chrome", headless: true });
const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
const page = await context.newPage();
const consoleErrors = [];
page.on("console", (msg) => msg.type() === "error" && consoleErrors.push(msg.text()));
page.on("pageerror", (err) => consoleErrors.push(err.message));

const api = (path) => page.waitForResponse((r) => r.url().includes(path) && r.request().method() !== "GET", { timeout: 15000 });
const shot = (name, full = true) => page.screenshot({ path: `${OUT}${name}.png`, fullPage: full });
const settle = () => page.waitForLoadState("networkidle").catch(() => {});

// Every /api/ call costs database egress on the server, so a few flows have a request budget.
// A failure here means a page or action started fetching more than it needs.
const apiCalls = [];
const trackApi = (p, calls) => p.on("request", (r) => r.url().includes("/api/") && calls.push(`${r.method()} ${new URL(r.url()).pathname}`));
trackApi(page, apiCalls);
const budgets = [];
const expectCalls = (label, calls, max) => {
  budgets.push(`  ${label}: ${calls.length} API call${calls.length === 1 ? "" : "s"} (budget ${max})${calls.length ? "\n      " + calls.join("\n      ") : ""}`);
  if (calls.length > max) throw new Error(`${label}: ${calls.length} API calls, budget ${max}:\n${calls.join("\n")}`);
};

await step("Dashboard renders KPIs, charts and today's plan", async () => {
  await page.goto(BASE + "/", { waitUntil: "networkidle" });
  await page.getByText("Today's plan").first().waitFor();
  await page.locator("summary").filter({hasText:"Weekly report"}).click();
  await page.locator(".recharts-surface").first().waitFor();
  await page.waitForTimeout(1300);
  if (await page.getByTestId("trial-banner").count()) throw new Error("no trial banner while Pro is switched off");
  // auth config, meta, dashboard and the top bar's /today/ (+1 margin).
  expectCalls("First load of the dashboard", apiCalls.slice(), 5);
  await shot("desktop-dashboard");
});

await step("Dashboard: streak calendar with emojis and the sidebar contest card", async () => {
  if (await page.locator("details").filter({has: page.getByTestId("streak-calendar")}).count()) throw new Error("Calendar must stay open");
  const calendar = page.getByTestId("streak-calendar");
  await calendar.waitFor();
  await calendar.locator("[data-today]").waitFor();
  await calendar.locator('[data-mood="fire"], [data-mood="ok"], [data-mood="sad"]').first().waitFor();
  if ((await calendar.locator("[data-today]").count()) !== 1) throw new Error("exactly one cell is today");
  if (await calendar.getByRole("button", { name: "Next month" }).isEnabled()) throw new Error("the calendar must not go past the current month");
  const contest = page.getByTestId("contest-card");
  await contest.waitFor();
  await contest.getByRole("tab", { name: "CodeChef" }).click();
  await contest.getByText("Starters").waitFor();
  const cc = await contest.getByRole("link").getAttribute("href");
  if (cc !== "https://www.codechef.com/contests") throw new Error(`CodeChef link ${cc}`);
  await contest.getByRole("tab", { name: "Codeforces" }).click();
  await contest.getByText("No fixed slot").waitFor();
  await contest.getByRole("tab", { name: "LeetCode" }).click();
  await contest.getByText(/Weekly Contest|Biweekly Contest/).waitFor();
  await page.reload({ waitUntil: "networkidle" });
  if ((await page.getByTestId("contest-card").getByRole("tab", { selected: true }).textContent()) !== "LC") throw new Error("platform choice must persist");
});

await step("Checkbox completes a task and persists after reload", async () => {
  const box = page.locator('[role="checkbox"][aria-checked="false"]').first();
  const label = await box.getAttribute("aria-label");
  const before = apiCalls.length;
  const done = api("/complete/");
  await box.click();
  const res = await done;
  if (res.status() !== 200) throw new Error(`complete returned ${res.status()}`);
  await settle();
  // The POST, then the dashboard and the top bar refresh; meta and the rest stay cached (+1 margin).
  expectCalls("Ticking a task on the dashboard", apiCalls.slice(before), 4);
  await page.reload({ waitUntil: "networkidle" });
  const title = label.replace(/^Complete "/, "").replace(/"$/, "");
  await page.locator("summary").filter({hasText:"Completed today"}).click();
  const after = page.locator(`[role="checkbox"][aria-label='Mark "${title}" as not done']`).first();
  await after.waitFor({ timeout: 8000 });
});

await step("Weekly chart toggles to the 8-week trend", async () => {
  await page.locator("summary").filter({hasText:"Weekly report"}).click();
  await page.getByRole("tab", { name: "8 weeks" }).click();
  await page.getByText("Coverage %").first().waitFor();
});

await step("Planner: Study more +60 extends today and pulls tasks", async () => {
  await page.goto(BASE + "/planner", { waitUntil: "networkidle" });
  await page.getByRole("button", {name:/^Study budget/}).click();
  await page.getByRole("button", { name: "Study more" }).last().click();
  await page.getByRole("dialog").getByText("+60").click();
  const res = api("/today/extend/");
  await page.getByRole("button", { name: /Add 1h today/ }).click();
  const body = await (await res).json();
  if (body.capacity < 240) throw new Error(`capacity ${body.capacity}`);
  await page.getByText(/today's budget is 4h/i).first().waitFor();
  await settle();
  await page.getByText(/Extended to 4h/).first().waitFor();
  await page.waitForTimeout(600);
  await shot("desktop-planner");
});

await step("Planner: move a task to tomorrow from its menu", async () => {
  await page.getByRole("button",{name:/^Today.s tasks/}).click();
  const todays = page.getByTestId("day-tasks").locator('[data-testid="task-item"]');
  await todays.first().getByRole("button", { name: /More actions/ }).click();
  const res = api("/move/");
  await page.getByRole("menuitem", { name: "Move to tomorrow" }).click();
  const response = await res;
  if (response.status() !== 200) throw new Error("move failed");
  const moved = await response.json();
  await page.getByText(/Moved to Tomorrow|Scheduled for/).first().waitFor();
  await settle();
  // The task has left today's list (it may show under "Next up"). Counting items across the
  // page is not a reliable signal: freeing budget can bring a postponed task back into today.
  await todays.filter({ has: page.getByText(moved.title, { exact: true }) }).waitFor({ state: "detached", timeout: 8000 });
});

await step("Planner: 'Do today' on a full day asks before extending", async () => {
  await page.getByRole("button", { name: "Lighter day" }).click();
  await page.getByRole("dialog").getByRole("button", { name: /Reset to 3h/ }).click();
  await page.getByText(/Reset: today's budget/).first().waitFor();
  await settle();
  await page.getByRole("button",{name:/^Next up/}).click();
  const doToday = page.getByRole("button", { name: "Do today" }).first();
  const res = api("/move/");
  await doToday.click();
  const status = (await res).status();
  if (status === 409) {
    await page.getByText("Extend today's study time?").waitFor();
    const confirm = api("/move/");
    await page.getByRole("button", { name: /& move/ }).click();
    if ((await confirm).status() !== 200) throw new Error("extend & move failed");
  } else if (status !== 200) {
    throw new Error(`move returned ${status}`);
  }
  await page.getByText("Moved into today").first().waitFor();
});

await step("Planner: add a custom task", async () => {
  await page.getByRole("button", { name: "Add task", exact: true }).last().click();
  await page.getByPlaceholder("e.g. Mock interview with a friend").fill("E2E: review graph notes");
  const res = api("/api/tasks/");
  await page.getByRole("dialog").getByRole("button", { name: "Add task" }).click();
  if ((await res).status() !== 201) throw new Error("create failed");
  await page.getByText(/Task added|Added for/).first().waitFor();
});

await step("Planner: task details sheet opens with history", async () => {
  await page.locator('[data-testid="task-item"] button.text-left').first().click();
  await page.getByText("Originally planned").waitFor();
  await page.getByPlaceholder("Approach, mistakes, key insight…").fill("Use a monotonic stack of indices.");
  const res = api("/api/tasks/");
  await page.getByRole("button", { name: "Save changes" }).click();
  if ((await res).status() !== 200) throw new Error("saving notes failed");
  await page.getByText("Saved", { exact: true }).waitFor();
  await page.waitForTimeout(400);
  await shot("desktop-task-sheet", false);
  await page.keyboard.press("Escape");
});

await step("Planner: daily FAANG assignment, GFG links, videos and the optional track", async () => {
  await page.goto(BASE + "/planner", { waitUntil: "networkidle" });
  await page.getByRole("button",{name:/^Daily FAANG assignment/}).click();
  const card = page.getByTestId("daily-assignment");
  await card.waitFor();
  await card.locator("summary").first().click();
  const gfg = await card.getByRole("link", { name: /GeeksforGeeks reading/ }).first().getAttribute("href");
  if (!gfg.startsWith("https://www.geeksforgeeks.org/")) throw new Error(`GFG link ${gfg}`);
  const box = card.locator('[role="checkbox"][aria-checked="false"]').first();
  const title = (await box.getAttribute("aria-label")).replace(/^Mark "/, "").replace(/" as solved$/, "");
  const solveCalls = apiCalls.length;
  const saved = api("/api/practice/");
  await box.click();
  if ((await saved).status() !== 200) throw new Error("solving failed");
  await settle();
  // The PATCH and the day's refresh; the question bank and quizzes aren't open (+1 margin).
  expectCalls("Solving an assignment question on the planner", apiCalls.slice(solveCalls), 3);
  await page.reload({ waitUntil: "networkidle" });
  await page.getByRole("button",{name:/^Daily FAANG assignment/}).click();
  await card.locator("summary").first().click();
  await page.getByTestId("daily-assignment").getByRole("checkbox", { name: `Mark "${title}" as unsolved`, exact: true }).waitFor();
  const optional = page.getByTestId("optional-track");
  await page.getByRole("button",{name:/^Optional ·/}).first().click();
  await optional.locator("summary").filter({hasText:"Lessons"}).first().click();
  await optional.waitFor();
  await optional.getByText("Optional · not counted").first().waitFor();
  await optional.getByTestId("optional-assignment").waitFor();
  const before = await page.getByText(/planned today/).first().textContent();
  const calls = apiCalls.length;
  const done = api("/complete/");
  await optional.getByRole("checkbox", { name: /^Complete optional lesson/ }).first().click();
  if ((await done).status() !== 200) throw new Error("optional lesson failed");
  await page.getByText("Optional lesson done").first().waitFor();
  await settle();
  // The POST, then the day and the top bar refresh (+1 margin).
  expectCalls("Ticking a task on the planner", apiCalls.slice(calls), 4);
  const after = await page.getByText(/planned today/).first().textContent();
  if (before !== after) throw new Error(`optional work changed the budget: ${before} -> ${after}`);
  await optional.getByRole("checkbox", { name: /^Mark optional lesson .* as not done$/ }).first().waitFor();
  await optional.locator('[data-testid="task-item"]').first().getByRole("button", { name: /More actions/ }).click();
  if (await page.getByRole("menuitem", { name: "Move to tomorrow" }).count()) throw new Error("optional lessons must not be movable");
  await page.getByRole("menuitem", { name: "Details & notes" }).click();
  await page.getByText(/do it any day/).waitFor();
  await page.getByText(/^Video lessons ·/).waitFor();
  await page.keyboard.press("Escape");
  await card.scrollIntoViewIfNeeded();
  await shot("desktop-planner-assignment", false);
});

await step("Planner: tasks show only main tags + a criticality dot; resources float on hover", async () => {
  await page.getByRole("button",{name:/^Today.s tasks/}).click();
  const items = page.locator('[data-testid="task-item"]');
  await items.first().waitFor();
  if (await items.getByText(/\d+ videos$/).count()) throw new Error("video tags must not be shown at first glance");
  if (await items.getByRole("link", { name: /^GeeksforGeeks reading/ }).count()) throw new Error("GFG tags must not be shown at first glance");
  await page.getByTestId("criticality").first().waitFor();
  const task = items.filter({ has: page.getByRole("button", { name: /^Resources for/ }) }).first();
  await task.scrollIntoViewIfNeeded();
  await task.hover();
  const resources = page.getByTestId("task-resources");
  await resources.waitFor();
  const video = await resources.getByRole("link", { name: /YouTube/ }).first().getAttribute("href");
  if (!video.startsWith("https://www.youtube.com/watch?v=")) throw new Error(`video link ${video}`);
  const gfg = await resources.getByRole("link", { name: /^GeeksforGeeks reading/ }).first().getAttribute("href");
  if (!gfg.startsWith("https://www.geeksforgeeks.org/")) throw new Error(`GFG link ${gfg}`);
  await shot("desktop-task-resources", false);
  await page.mouse.move(5, 5);
  await resources.waitFor({ state: "detached" });
  await task.getByRole("button", { name: /^Resources for/ }).click();
  await resources.waitFor();
  await page.keyboard.press("Escape");
  await resources.waitFor({ state: "detached" });
});

await step("Questions: company-wise and topic-wise bank", async () => {
  await page.goto(BASE + "/questions", { waitUntil: "networkidle" });
  await page.getByText("Previously asked FAANG questions").waitFor();
  await page.getByRole("heading", { name: "Amazon", exact: true }).waitFor();
  const score = page.getByRole("button", {name:/^Expected score /}).first();
  await score.click();
  await page.getByRole("dialog").getByText(/Last 30 days count/).waitFor();
  if (await page.getByRole("dialog").getByText(/private notes/i).count()) throw new Error("Score opened tags");
  await page.keyboard.press("Escape");
  await page.getByRole("group", { name: "Company" }).getByRole("button", { name: /^Google/ }).click();
  await page.getByRole("heading", { name: "Google", exact: true }).waitFor();
  if (await page.getByRole("heading", { name: "Amazon", exact: true }).count()) throw new Error("company filter still shows Amazon");
  await page.getByRole("tab", { name: "Topic-wise" }).click();
  await page.getByText("Advanced filters").click();
  await page.getByLabel("Topic", { exact: true }).selectOption("sliding-window");
  await page.getByRole("heading", { name: "Sliding Window", exact: true }).waitFor();
  await page.getByRole("link", { name: /Longest substring without repeats/ }).waitFor();
  await shot("desktop-questions", false);
  await page.getByRole("button", { name: /Clear \d+ filters?/ }).click();
  await page.getByPlaceholder("Search title, topic or tag").fill("meeting rooms");
  await page.locator('[data-testid="question-row"]').filter({hasText:/meeting rooms/i}).first().getByText("Tags").click();
  await page.getByRole("dialog").getByText("Premium", { exact: true }).waitFor();
  await page.keyboard.press("Escape");
  // Filters live in the URL, which React Router updates in a transition; wait for the result.
  await page.getByLabel("Free problems only").click();
  await page.getByText("Nothing matches these filters").waitFor();
});

await step("Assessments: weekly interview set (type 2)", async () => {
  await page.goto(BASE + "/assessments", { waitUntil: "networkidle" });
  await page.locator("#month-1 > summary").click();
  await page.getByRole("link",{name:/Interview set/}).first().waitFor();
  await page.goto(BASE + "/assessments/1", { waitUntil: "networkidle" });
  await page.getByRole("tab", { name: /Interview set/ }).click();
  const set = page.getByTestId("interview-set");
  await set.locator("summary").first().click();
  await set.waitFor();
  const [solved, total] = (await set.getByText(/^\d+\/\d+ solved$/).first().textContent()).match(/\d+/g).map(Number);
  const saved = api("/api/practice/");
  await set.locator('[role="checkbox"][aria-checked="false"]').first().click();
  if ((await saved).status() !== 200) throw new Error("solving failed");
  await set.getByText(`${solved + 1}/${total} solved`, { exact: true }).first().waitFor();
  await page.getByRole("tab", { name: `Interview set (${solved + 1}/${total})` }).waitFor();
  await shot("desktop-interview-set", false);
});

await step("Assessments: optional quiz is taken like the main quiz", async () => {
  await page.goto(BASE + "/assessments", { waitUntil: "networkidle" });
  await page.locator("summary").filter({hasText:"Scores & revision"}).click();
  await page.locator("#month-1 > summary").click();
  await page.locator("#month-1 section summary").first().click();
  await page.getByTestId("optional-quiz-stats").waitFor();
  await page.getByRole("link", { name: /Week 1 optional Java & Spring Boot quiz/ }).click();
  await page.getByRole("tab", { name: /Optional · Java & Spring Boot/ }).waitFor();
  await page.getByRole("heading", { name: "Optional · Java & Spring Boot" }).waitFor();
  await page.getByRole("button", { name: /Start quiz|Retake this set/ }).click();
  for (let i = 0; i < 6; i++) {
    await page.getByRole("radio").first().click();
    const next = page.getByRole("button", { name: "Next" });
    if (await next.count()) await next.click();
  }
  const submitted = api("/optional/submit/");
  await page.getByRole("button", { name: "Submit quiz" }).click();
  if ((await submitted).status() !== 201) throw new Error("optional quiz submit failed");
  await page.getByText("Topic breakdown").waitFor();
  await page.getByText(/Below 60% is weak and gets an optional revision lesson/).waitFor();
});

await step("No horizontal overflow on mobile pages", async () => {
  const probe = await browser.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
  const p = await probe.newPage();
  const bad = [];
  for (const path of ["/", "/planner", "/roadmap", "/schedule", "/progress", "/assessments", "/assessments/4", "/assessments/4?set=interview", "/assessments/4?track=optional", "/questions", "/settings"]) {
    await p.goto(BASE + path, { waitUntil: "networkidle" });
    await p.waitForTimeout(700);
    const width = await p.evaluate(() => document.documentElement.scrollWidth);
    if (width > 391) bad.push(`${path}=${width}px`);
  }
  await probe.close();
  if (bad.length) throw new Error(`pages wider than the screen: ${bad.join(", ")}`);
});

await step("Planner: previous day shows history", async () => {
  await page.goto(BASE + "/planner", { waitUntil: "networkidle" });
  await page.getByRole("button", { name: "Previous day" }).click();
  await page.getByRole("button",{name:/^Day summary/}).waitFor();
});

await step("Roadmap: every track filter, optional Java and topic sheets", async () => {
  await page.goto(BASE + "/roadmap", { waitUntil: "networkidle" });
  await page.getByText("Your six-month plan").waitFor();
  const filters = page.getByRole("group", { name: "Filter by track" });
  const weeks = page.locator('details[id^="week-"]');
  if ((await weeks.count()) !== 26) throw new Error(`All tracks shows ${await weeks.count()} weeks`);
  for (const chip of ["DSA", "CS Core", "Python", "Design", "AI", "Interview", "Java"]) {
    await filters.getByRole("button", { name: new RegExp(`^${chip}`) }).click();
    const summary = await page.getByText(/\d+ topics? across \d+ weeks?/).first().textContent();
    const expected = Number(/across (\d+) week/.exec(summary)[1]);
    const shown = await weeks.count();
    if (!expected || shown !== expected) throw new Error(`${chip}: ${shown} weeks shown, summary says ${expected}`);
    if (chip !== "DSA" && shown >= 26) throw new Error(`${chip} filter did not hide weeks without its topics`);
  }
  await page.locator("#month-1 > summary").click();
  await page.locator("#week-1 > summary").click();
  await page.getByRole("button", { name: /Java Fundamentals & OOP in Java/ }).first().click();
  await page.getByText("Optional lessons", { exact: true }).waitFor();
  await page.getByText("Optional · not counted", { exact: true }).first().waitFor();
  await page.getByText("Video lessons", { exact: true }).waitFor();
  await page.keyboard.press("Escape");
  await filters.getByRole("button", { name: /^Python/ }).click();
  await page.getByRole("button", { name: /Python Fundamentals & Objects/ }).first().waitFor();
  if (await page.getByRole("button", { name: /Arrays & Hashing/ }).count()) throw new Error("Python filter still shows DSA topics");
  await page.waitForTimeout(500);
  await shot("desktop-roadmap", false);
  await filters.getByRole("button", { name: "All tracks" }).click();
  await page.getByRole("button", { name: /Arrays & Hashing/ }).first().click();
  await page.getByText("Free resources & practice").waitFor();
  await page.getByRole("link", { name: /Previously asked FAANG questions on this topic/ }).waitFor();
  await shot("desktop-roadmap-topic", false);
  await page.keyboard.press("Escape");
});

await step("Schedule: health, load chart and re-optimize", async () => {
  await page.goto(BASE + "/schedule", { waitUntil: "networkidle" });
  await page.getByText("Deadline health").waitFor();
  const res = api("/schedule/replan/");
  await page.getByRole("button", { name: "Re-optimize now" }).click();
  if ((await res).status() !== 200) throw new Error("replan failed");
  await page.getByText("Schedule re-optimized").waitFor();
  await page.waitForTimeout(800);
  await shot("desktop-schedule");
});

await step("Progress: dashboards, heatmap and monthly view", async () => {
  await page.goto(BASE + "/progress", { waitUntil: "networkidle" });
  await page.getByText("Where to put more effort").waitFor();
  await page.getByText("Study heatmap").waitFor();
  if ((await page.locator("main h2").first().innerText()) !== "Study heatmap") throw new Error("Heatmap should be first");
  if (await page.getByText("Track balance", {exact:true}).count()) throw new Error("Track balance still present");
  for (const label of ["Topic-wise progress", "Burndown to your deadline", "Insights"]) {
    const summary = page.locator("main summary").filter({hasText:label});
    const panel = summary.locator("..");
    if (await panel.evaluate(el=>el.open)) throw new Error(label+" should start closed");
    await summary.click();
    await panel.locator("summary + div").waitFor();
    await summary.click();
  }
  await page.waitForTimeout(1300);
  await shot("desktop-progress");
  await page.getByRole("tab", { name: "Monthly" }).click();
  await page.getByText("Monthly performance", { exact: true }).waitFor();
});

await step("Assessments: list and quiz flow with results", async () => {
  await page.goto(BASE + "/assessments", { waitUntil: "networkidle" });
  await page.getByText("Quizzes & assignments").waitFor();
  if (await page.locator('details[id^="month-"]').count() !== 6) throw new Error("Expected six curriculum months");
  await shot("desktop-assessments", false);
  await page.getByRole("link",{name:/^Open week/}).click();
  await page.getByRole("button", { name: /Start quiz|Retake this set/ }).click();
  for (let i = 0; i < 10; i++) {
    await page.getByRole("radio").first().click();
    const next = page.getByRole("button", { name: "Next" });
    if (await next.count()) await next.click();
  }
  await shot("desktop-quiz", false);
  const res = api("/submit/");
  await page.getByRole("button", { name: "Submit quiz" }).click();
  if ((await res).status() !== 201) throw new Error("submit failed");
  await page.getByText("Topic breakdown").waitFor();
  await page.waitForTimeout(1300);
  await shot("desktop-quiz-results");
});

await step("Settings: rename and save", async () => {
  await page.goto(BASE + "/settings", { waitUntil: "networkidle" });
  const name = page.locator("input[maxlength='60']");
  await name.fill("E2E Tester");
  const res = api("/api/settings/");
  await page.getByRole("button", { name: "Save changes" }).click();
  if ((await res).status() !== 200) throw new Error("save failed");
  await page.getByText("Settings saved").waitFor();
  await page.getByTestId("stack-lock").getByText("Python full stack").waitFor();
  await page.getByTestId("feedback").waitFor();
  // The PrepTrack Pro switch is off: no plans, prices or trial anywhere.
  for (const text of ["PrepTrack Pro", "₹77", "₹399", "Free trial"]) {
    if (await page.getByText(text).count()) throw new Error(`"${text}" must not be shown while Pro is switched off`);
  }
  if (await page.getByTestId("pro-card").count()) throw new Error("the Pro card must not be shown while Pro is switched off");
  await shot("desktop-settings", false);
});

await step("404 page for unknown routes", async () => {
  await page.goto(BASE + "/does-not-exist", { waitUntil: "networkidle" });
  await page.getByText("This page isn't on the roadmap").waitFor();
});

// ---------------------------------------------------------------- mobile
const mobile = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
const m = await mobile.newPage();
globalThis.mobilePage = m;
m.on("pageerror", (err) => consoleErrors.push(err.message));

await step("Mobile: dashboard with bottom navigation", async () => {
  const mobileCalls = [];
  trackApi(m, mobileCalls);
  await m.goto(BASE + "/", { waitUntil: "networkidle" });
  await m.getByRole("navigation", { name: "Primary" }).waitFor();
  await m.waitForTimeout(1300);
  // No top bar on small screens, so no /today/: auth config, meta, dashboard (+1 margin).
  expectCalls("First load of the dashboard on mobile", mobileCalls.slice(), 4);
  if (mobileCalls.some((c) => c.endsWith("/api/today/"))) throw new Error("the hidden top bar must not fetch /today/ on mobile");
  await m.screenshot({ path: `${OUT}mobile-dashboard.png`, fullPage: false });
  await m.screenshot({ path: `${OUT}mobile-dashboard-full.png`, fullPage: true });
});

await step("Mobile: bottom nav goes to planner", async () => {
  await m.getByRole("navigation", { name: "Primary" }).getByText("Planner").click();
  await m.getByRole("button", {name:/^Study budget/}).click();
  await m.waitForTimeout(700);
  await m.screenshot({ path: `${OUT}mobile-planner.png`, fullPage: false });
});

await step("Mobile: menu opens schedule", async () => {
  await m.getByRole("button", { name: "Open menu" }).click();
  await m.getByRole("link", { name: "Schedule", exact: true }).click();
  await m.getByText("Deadline health").waitFor();
});

await step("Mobile: progress page", async () => {
  await m.getByRole("navigation", { name: "Primary" }).getByText("Progress").click();
  await m.getByText("Where to put more effort").waitFor();
  await m.waitForTimeout(1200);
  await m.screenshot({ path: `${OUT}mobile-progress.png`, fullPage: false });
});

await step("Manual task edits survive a reload", async () => {
  await page.goto(BASE + "/planner", { waitUntil: "networkidle" });
  await page.getByRole("button", { name: "Add task", exact: true }).last().click();
  await page.getByPlaceholder("e.g. Mock interview with a friend").fill("E2E custom draft");
  const created = api("/api/tasks/");
  await page.getByRole("dialog").getByRole("button", { name: "Add task" }).click();
  const task = await (await created).json();
  const openEditor = async (date, title) => {
    await page.goto(BASE + "/planner/" + date, { waitUntil: "networkidle" });
    await page.getByRole("button", { name: /^(Today.s tasks|Planned tasks)/ }).click();
    await page.getByRole("button", { name: "More actions for " + title, exact: true }).click();
    await page.getByRole("menuitem", { name: "Edit task & notes" }).click();
  };
  await openEditor(task.scheduled_date, task.title);
  const form = page.getByRole("dialog").locator("form");
  const title = form.locator("input[maxlength='200']");
  await title.fill("  ");
  if (await form.getByText("Save task").isEnabled()) throw new Error("Blank title allowed");
  await title.fill("E2E revised draft");
  await form.locator("textarea").fill("Test a boundary case");
  await form.locator("input[type=number]").fill("35");
  await form.locator("select").selectOption("1");
  const saved = api("/tasks/" + task.id + "/");
  await form.getByText("Save task").click();
  const updated = await (await saved).json();
  if (updated.id !== task.id || updated.estimated_minutes !== 35 || updated.priority !== 1) throw new Error("Task fields did not save");
  await openEditor(updated.scheduled_date, "E2E revised draft");
  if (await form.locator("textarea").inputValue() !== "Test a boundary case") throw new Error("Description did not persist");
});

await browser.close();

console.log(results.join("\n"));
if (budgets.length) console.log("\nAPI request budgets:\n" + budgets.join("\n"));
const realErrors = consoleErrors.filter((e) => !/Failed to load resource: the server responded with a status of (409|404)/.test(e));
if (realErrors.length) console.log("\nConsole errors:\n" + [...new Set(realErrors)].join("\n"));
console.log(`\n${results.length - problems.length}/${results.length} steps passed. Screenshots: ${OUT}`);
process.exit(problems.length || realErrors.length ? 1 : 0);
