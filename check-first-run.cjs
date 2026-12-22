// The whole first run, in a real browser against the real program, with nothing pretended but
// the camera, which plays a video. It shows that the steps work together. It says nothing about
// how accurate the models are.
//
//   DEMO_DATA_DIR=$(mktemp -d) ./start.sh             in one window
//   node check-first-run.cjs plan.json camera.mjpeg   in another
//
// plan.json lists footage of two people to upload: [{file, person, purpose, session, scenario,
// labels: [[label, start, end], ...]}]. camera.mjpeg shows the first of them, for the webcam.
const fs = require("node:fs");
const path = require("node:path");
const { chromium, expect } = require("./frontend/node_modules/@playwright/test");

const UI = "http://localhost:3000";
const API = "http://127.0.0.1:8000";
const [plan, camera, shots] = process.argv.slice(2);
const takes = JSON.parse(fs.readFileSync(plan));
const people = [...new Set(takes.map((take) => take.person))];
const get = async (url) => (await fetch(API + url)).json();
const began = Date.now();
const done = (what) => console.log(`${((Date.now() - began) / 1000).toFixed(0).padStart(4)} s  ${what}`);

async function run(page) {
  if ((await get("/people")).length || (await get("/dataset/recordings")).length)
    throw new Error("There is data here already. Start the program with an empty DEMO_DATA_DIR");
  const shot = (name) => shots && page.screenshot({ path: path.join(shots, `${name}.png`), fullPage: true });
  // Next.js keeps the pages you have left, hidden.
  const field = (name, options) => page.getByLabel(name, options).filter({ visible: true });
  const list = (name) => page.getByRole("combobox", { name, exact: true });
  const button = (name) => page.getByRole("button", { name, exact: true });
  const tab = async (name) => {
    await page.getByRole("link", { name, exact: true }).click();
    await expect(page.getByRole("heading", { level: 1, name, exact: true })).toBeVisible();
  };

  await page.goto(UI);
  await expect(page.getByRole("link", { name: /^Next: Set up a room/ })).toBeVisible();
  done("the overview says what to do first");

  await tab("Check");
  await expect(page.getByText("Enough light")).toBeVisible({ timeout: 30000 });
  await expect(page.getByText("pose landmarker starts")).toBeVisible({ timeout: 30000 });
  expect(await page.getByText("Problem", { exact: true }).count()).toBe(0);
  const [download] = await Promise.all([page.waitForEvent("download"), button("Download the report").click()]);
  const report = JSON.parse(fs.readFileSync(await download.path()));
  expect(report.camera.width).toBeGreaterThan(0);
  await shot("1-check");
  done(`camera seen (${report.camera.width}×${report.camera.height}, ${report.camera.fps} fps), report downloaded`);

  await tab("Collect");
  await button("Rooms").click();
  await field("Room name").fill("Living room");
  await field("Default camera position").fill("shelf");
  await button("Add room").click();
  await expect(page.getByText("shelf · daylight")).toBeVisible();
  done("room set up");

  await button("Guided recording").click();
  await expect(page.getByText("Nobody has been added yet.")).toBeVisible();
  await tab("People");
  for (const name of people) {
    await field("Name").fill(name);
    expect(await button("Add person").isDisabled()).toBe(true); // not without their agreement
    await field(/They agree to being recorded/).check();
    await button("Add person").click();
    await expect(page.locator("li").filter({ visible: true, hasText: name })).toBeVisible();
    await expect(field("Name")).toHaveValue("");
  }
  done(`${people.length} people added, with their agreement`);

  await tab("Collect");
  await page.getByRole("button", { name: /1\. Standing still/ }).click();
  await list("Room").selectOption("Living room");
  await expect(field("Camera position")).toHaveValue("shelf");
  const start = page.getByRole("button", { name: /Start guided recording/ });
  await expect(start).toBeEnabled({ timeout: 30000 });
  await start.click();
  await expect(page.getByText("Choose who is being recorded.")).toBeVisible();
  await list("Participant").selectOption(people[0]);
  await start.click();
  await expect(page.getByText("Tick the consent checkbox first.")).toBeVisible();
  await field(/Everyone in view agrees/).check();
  await start.click();
  await expect(page.getByText(/^Saved recording/)).toBeVisible({ timeout: 90000 });
  await shot("2-recorded");
  const [webcam] = await get("/dataset/recordings");
  expect(webcam.source).toBe("webcam");
  expect(Math.abs(webcam.duration_s - 20)).toBeLessThan(1.5);
  done(`webcam recorded: ${webcam.duration_s} s, ${webcam.width}×${webcam.height}`);

  await page.getByRole("link", { name: "Label this recording" }).click();
  await expect(list("Recording")).toHaveValue(webcam.id);
  await expect.poll(() => page.locator("video").filter({ visible: true }).evaluate((v) => v.readyState)).toBeGreaterThan(0);
  await button("Generate AI suggestions").click();
  await expect(page.getByText(/Pending AI suggestions \(/)).toBeVisible({ timeout: 90000 });
  expect(await get(`/dataset/recordings/${webcam.id}/annotations`)).toEqual([]); // only suggested
  await button("Confirm").first().click();
  await expect(page.getByText("Saved ground-truth intervals (1)")).toBeVisible();
  done("the recording plays, and a suggestion became a label only when confirmed");
  await button("Delete").click();
  await button("Delete").click();
  await expect(page.getByText("Saved ground-truth intervals (0)")).toBeVisible();
  done("label deleted");

  for (const take of takes) {
    await tab("Collect");
    await page.getByRole("button", { name: new RegExp(`\\d+\\. ${take.scenario}\\b`) }).click();
    await list("Participant").selectOption(take.person);
    await list("Room").selectOption("Living room");
    await list("Use for").selectOption(take.purpose);
    await field("Session name (optional)").fill(take.session);
    await field(/Everyone in view agrees/).check();
    await page.locator('input[type="file"]').filter({ visible: true }).setInputFiles(take.file);
    await button("Upload video").click();
    const saved = page.getByText(/^Saved recording/).filter({ visible: true });
    await expect(saved).toBeVisible({ timeout: 90000 });
    if (take.purpose === "test") await expect(saved).toContainText("kept back for testing");
    await page.getByRole("link", { name: "Label this recording" }).click();
    await expect(page.getByText("Saved ground-truth intervals (0)").filter({ visible: true })).toBeVisible();
    for (const [index, [label, from, to]] of take.labels.entries()) {
      await field("Start (s)").fill(String(from));
      await field("End (s)").fill(String(to));
      await list("Label (keys 1–8)").selectOption(label);
      await button("Save interval").click();
      await expect(page.getByText(`Saved ground-truth intervals (${index + 1})`).filter({ visible: true })).toBeVisible();
    }
  }
  await shot("3-labelled");
  const recordings = await get("/dataset/recordings");
  expect(recordings.length).toBe(takes.length + 1);
  done(`${takes.length} videos uploaded and labelled, ${takes.filter((t) => t.purpose === "test").length} kept back`);

  await tab("Collect");
  await button("Coverage & dataset").click();
  await expect(page.getByText(/Leakage check: PASS/)).toBeVisible();
  await shot("4-coverage");

  await tab("Train");
  await button("Train posture model").click();
  await expect(button("Training posture model…")).toBeVisible();
  await expect(button("Train posture model")).toBeVisible({ timeout: 300000 });
  const trained = (await get("/dataset/models")).versions.find((v) => !v.builtin);
  if (!trained) throw new Error((await get("/dataset/models")).training.error);
  expect(trained.active).toBe(false);
  done(`trained ${trained.version_id} (${trained.selected_model}); checks ${trained.gates.passed ? "passed" : "not passed: " + trained.gates.checks.filter((c) => !c.passed).map((c) => c.detail)}`);

  const row = page.getByRole("row").filter({ hasText: trained.version_id }).first();
  await row.getByRole("button", { name: "Test" }).click();
  await expect(page.getByRole("region", { name: "Test on kept-back footage" })).toBeVisible({ timeout: 300000 });
  await shot("5-tested");
  const [test] = (await get("/dataset/models")).evaluations;
  expect(test.recordings).toBe(takes.filter((take) => take.purpose === "test").length);
  done(`tested on ${test.recordings} kept-back recordings, ${test.labelled_seconds} labelled seconds (${test.independence})`);

  if (trained.gates.passed) {
    await row.getByRole("button", { name: "Activate" }).click();
    await expect(row.getByText("active", { exact: true })).toBeVisible();
    await button("Roll back to the previous one").click();
    await expect(row.getByText("active", { exact: true })).toBeHidden();
    await row.getByRole("button", { name: "Activate" }).click();
    await expect(row.getByText("active", { exact: true })).toBeVisible();
    done("activated, rolled back, activated again");
  } else {
    await expect(row.getByRole("button", { name: "Activate" })).toHaveCount(0);
    done("a model that didn't pass can't be activated");
  }

  await tab("Monitor");
  await button("Start monitoring").click();
  await expect(page.getByText("Monitoring. Frames are being analysed.")).toBeVisible({ timeout: 60000 });
  await expect.poll(async () => (await get("/monitor")).watching?.tracks?.length ?? 0, { timeout: 60000 }).toBeGreaterThan(0);
  await page.waitForTimeout(20000);
  await shot("6-monitoring");
  const { watching } = await get("/monitor");
  await button("Stop").click();
  await expect(page.getByText("Not monitoring. The camera is off.")).toBeVisible();
  done(`monitored the webcam: ${watching.frames} frames, ${watching.processing_fps} a second`);

  await page.reload();
  const [session] = await get("/monitor/sessions?source=camera");
  const detail = await get(`/monitor/sessions/${session.id}`);
  expect(detail.segments.length).toBeGreaterThan(0);
  await page.locator(`[aria-labelledby="open-${session.id} times-${session.id}"]`).click();
  await shot("7-history");
  done(`history kept: ${detail.segments.length} stretches, ${detail.events.length} events`);

  await page.goto(UI);
  await expect(field("Household workflow")).toBeVisible();
  await shot("8-overview");
  const learned = trained.training_recording_ids[0];
  const reply = await (await fetch(`${API}/dataset/recordings/${learned}`, { method: "DELETE" })).json();
  expect(reply.retrain_recommended).toBe(true);
  await tab("Train");
  await expect(page.getByText("data deleted")).toBeVisible();
  done("deleting footage marks the model that learned from it");

  await tab("People");
  const person = page.locator("li").filter({ visible: true, hasText: people[1] });
  await person.getByRole("button", { name: "Delete", exact: true }).click();
  await person.getByRole("button", { name: "Delete", exact: true }).click();
  await expect(person).toBeHidden();
  const left = await get("/dataset/recordings");
  expect(left.filter((r) => r.participants.includes(people[1]))).toEqual([]);
  expect((await get("/dataset/models")).evaluations).toEqual([]);
  done(`deleting ${people[1]} deleted all footage of them`);
}

(async () => {
  const browser = await chromium.launch({
    channel: "chromium",
    args: ["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream", `--use-file-for-fake-video-capture=${path.resolve(camera)}`],
  });
  const page = await browser.newPage({ viewport: { width: 1360, height: 900 } });
  page.setDefaultTimeout(20000);
  const problems = [];
  page.on("pageerror", (error) => problems.push(String(error)));
  page.on("request", (request) => {
    const { protocol, hostname } = new URL(request.url());
    if (/^(https?|wss?):$/.test(protocol) && !["localhost", "127.0.0.1"].includes(hostname))
      problems.push(`asked for something outside this computer: ${request.url()}`);
  });
  page.on("console", (message) => message.type() === "error" && problems.push(message.text()));
  try {
    await run(page);
    if (problems.length) throw new Error(`Errors in the browser: ${[...new Set(problems)].join("; ")}`);
    console.log("The first run works.");
  } catch (error) {
    if (shots) await page.screenshot({ path: path.join(shots, "failed.png"), fullPage: true });
    console.error(error, [...new Set(problems)]);
    process.exitCode = 1;
  } finally {
    await browser.close();
  }
})();
