// Run from dev.py with an isolated backend and the dashboard's bundled test video.
const { chromium, expect } = require("./frontend/node_modules/@playwright/test");

async function check() {
  const browser = await chromium.launch({ channel: "chromium" });
  try {
    const page = await browser.newPage();
    const url = "http://127.0.0.1:3000/monitor";
    const hydrated = page.waitForResponse("http://127.0.0.1:8000/monitor", { timeout: 100000 });
    await expect.poll(async () => {
      try {
        return (await page.goto(url, { timeout: 60000 })).ok();
      } catch {
        return false;
      }
    }, { timeout: 90000 }).toBe(true);
    await hydrated;
    let frames = 0;
    page.on("websocket", socket => {
      if (!socket.url().startsWith("ws://127.0.0.1:8000/monitor?")) return;
      socket.on("framereceived", ({ payload }) => {
        const reply = JSON.parse(payload);
        if (reply.type === "observation" && Number.isFinite(reply.metrics?.inference_ms)) frames++;
      });
    });
    await page.getByLabel("Watch").selectOption("A video file");
    await page.getByLabel("Video", { exact: true }).setInputFiles("e2e/fixtures/test-pattern.webm");
    await page.getByRole("button", { name: "Start monitoring" }).click();
    await expect.poll(() => frames, { timeout: 60000 }).toBeGreaterThan(0);
    const status = await (await fetch("http://127.0.0.1:8000/monitor")).json();
    console.log("Monitor received inference results", status.detector, status.human);
    expect(status.detector.loaded).toBe(true);
    expect(status.human).toMatchObject({ pose: "loaded", faces: "loaded" });
    await expect(page.getByText("The video has finished.")).toBeVisible({ timeout: 30000 });
    console.log(`Monitor passed with ${frames} analysed frames.`);
  } finally {
    await browser.close();
  }
}

check().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
