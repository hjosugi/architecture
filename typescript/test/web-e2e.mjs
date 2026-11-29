import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { mkdtemp, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { createServer } from "node:net";
import { once } from "node:events";
import { setTimeout as sleep } from "node:timers/promises";
import { chromium } from "playwright";

const root = fileURLToPath(new URL("../../", import.meta.url));
const directory = await mkdtemp(join(tmpdir(), "designs-ui-"));
const children = [];
let browser;
let page;

async function freePort() {
  const probe = createServer();
  probe.listen(0, "127.0.0.1");
  await once(probe, "listening");
  const port = probe.address().port;
  await new Promise(resolve => probe.close(resolve));
  return port;
}

function run(command, args, cwd, extraEnv) {
  const child = spawn(command, args, { cwd, env: { ...process.env, ...extraEnv }, stdio: "inherit" });
  children.push(child);
  return child;
}

async function ready(child, url) {
  const deadline = Date.now() + 60_000;
  while (Date.now() < deadline && child.exitCode === null) {
    try { if ((await fetch(url)).ok) return; } catch { /* Server is starting. */ }
    await sleep(200);
  }
  throw new Error(`Not ready: ${url}`);
}

try {
  const apiPort = await freePort();
  const base = `http://127.0.0.1:${apiPort}`;
  const java = process.env.UI_BACKEND === "java";
  const api = java
    ? run("java", ["-jar", "target/designs-1.0.0.jar"], join(root, "java"), {
        SERVER_PORT: String(apiPort), BOOKING_JDBC_URL: `jdbc:h2:file:${directory}/booking`,
      })
    : run(process.env.PYTHON || "python", ["-m", "uvicorn", "app:app", "--port", String(apiPort)],
          join(root, "python/api"), { BOOKING_DB: join(directory, "booking.db") });
  await ready(api, base + "/slots/general");
  const webPort = await freePort();
  const web = run(process.execPath, ["node_modules/next/dist/bin/next", "start", "-H", "127.0.0.1", "-p", String(webPort)],
                  join(root, "typescript"), { BOOKING_API_URL: base });
  const pageUrl = `http://127.0.0.1:${webPort}`;
  await ready(web, pageUrl);
  browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH || undefined });
  page = await browser.newPage();
  await page.goto(pageUrl);
  await page.getByRole("link", {name: "少人数研修"}).click();
  await page.getByRole("heading", {name: "少人数研修", exact: true}).waitFor();
  await page.getByLabel("予約する席数").fill("2");
  await page.getByRole("button", {name: "予約する", exact: true}).click();
  await page.getByText("2席を予約しました。", {exact: true}).waitFor();
  await page.getByText("4席", {exact: true}).waitFor();
  assert.equal(await page.locator("dd").first().innerText(), "4席");
  await page.getByRole("link", {name: "研修別の予約集計を見る"}).click();
  const row = page.getByRole("row", {name: /少人数研修/});
  await row.getByRole("cell", {name: "0席"}).waitFor();
  await page.getByRole("button", {name: "集計を更新"}).click();
  await row.getByRole("cell", {name: "2席"}).waitFor();
  await page.goto(pageUrl);
  await page.getByRole("link", {name: "教材注文を取り消す"}).click();
  await page.getByRole("button", {name: "注文を取り消す"}).click();
  await page.getByRole("status").filter({hasText: "800円"}).waitFor();
  await page.getByLabel("教材注文", {exact: true}).selectOption("shipped");
  await page.getByRole("button", {name: "注文を取り消す"}).click();
  await page.getByRole("status").filter({hasText: "発送済み"}).waitFor();
  console.log(`Browser E2E passed: Next.js + ${java ? "Spring" : "FastAPI"}`);
} catch (error) {
  if (page) console.error(await page.locator("main").innerText({timeout: 3000}).catch(() => "No main content"));
  throw error;
} finally {
  if (browser) await browser.close();
  for (const child of children.reverse()) {
    if (child.exitCode !== null || child.signalCode) continue;
    const stopped = once(child, "exit");
    child.kill();
    await stopped;
  }
  await rm(directory, { recursive: true, force: true });
}
