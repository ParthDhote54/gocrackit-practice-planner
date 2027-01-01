import { expect, test, type Page } from "@playwright/test"

async function selectInterview(page: Page, id: number) {
  await page.getByRole("combobox", { name: "Interview session" }).click()
  await page.getByRole("option", { name: `Mock interview ${id}` }).click()
}

test("shows three differentiated plans, verifies both sources, and persists per-session completion", async ({ page }, testInfo) => {
  await page.goto("/")
  await expect(page.getByRole("heading", { name: "Record a PM answer, then make it sharper" })).toBeVisible()
  await page.screenshot({ path: testInfo.outputPath("desktop.png"), fullPage: true })
  await page.getByRole("button", { name: "See evidence" }).click()
  await expect(page.getByText("Feedback · I3", { exact: true })).toBeVisible()
  await expect(page.getByText("Fictionalised Transcript · B2 · line 188", { exact: true })).toBeVisible()
  await page.getByRole("button", { name: "Start practice" }).click()
  await expect(page.getByRole("heading", { name: "How to practice" })).toBeFocused()
  await page.getByRole("button", { name: "Mark complete", exact: true }).click()
  await expect(page.getByText("Practice completed", { exact: true })).toBeVisible()

  await selectInterview(page, 2)
  await expect(page.getByRole("heading", { name: "Solve a product case from the user’s perspective" })).toBeVisible()
  await expect(page.getByRole("button", { name: "Mark complete", exact: true })).toBeVisible()
  await page.getByRole("button", { name: "Written mentor feedback" }).click()
  await expect(page.getByText("Feedback · I4", { exact: true })).toBeVisible()

  await selectInterview(page, 3)
  await expect(page.getByRole("heading", { name: "Rehearse one failure story using STAR" })).toBeVisible()
  await page.getByRole("button", { name: "Interview transcript" }).click()
  await expect(page.getByText("Fictionalised Transcript · B4 · line 1225", { exact: true })).toBeVisible()
  await expect(page.getByText("Excellent", { exact: true })).toHaveCount(4)

  await page.reload()
  await expect(page.getByText("Practice completed", { exact: true })).toBeVisible()
  const events = await page.evaluate(() => JSON.parse(localStorage.getItem("gocrackit.practice-events.v1") ?? "[]"))
  expect(events.filter((event: { interviewId: string }) => event.interviewId === "1")
    .map((event: { type: string }) => event.type)).toEqual(["exercise_shown", "practice_started", "practice_completed"])
  await page.getByRole("button", { name: "Undo completion" }).click()
  await page.reload()
  await expect(page.getByRole("button", { name: "Mark complete", exact: true })).toBeVisible()
})

test("keeps practice and evidence usable on a narrow screen", async ({ page }, testInfo) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto("/")
  await selectInterview(page, 3)
  await expect(page.getByRole("heading", { name: "Rehearse one failure story using STAR" })).toBeVisible()
  await page.getByRole("button", { name: "See evidence" }).click()
  await expect(page.getByRole("heading", { name: "Source evidence" })).toBeFocused()
  await expect(page.getByText("Feedback · I2", { exact: true })).toBeVisible()
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390)
  await page.screenshot({ path: testInfo.outputPath("mobile.png"), fullPage: true })
})

test("recovers from an API error and displays insufficient evidence without an exercise", async ({ page }) => {
  let unavailable = true
  await page.route("**/api/sessions", async (route) => {
    if (unavailable) {
      await route.fulfill({ status: 503, json: { detail: "Practice plans are unavailable." } })
    } else {
      await route.continue()
    }
  })
  await page.route("**/api/sessions/1", async (route) => {
    await route.fulfill({ json: {
      id: "1", label: "Mock interview 1", summary: null, practice: null,
      competencies: [{ label: "Communication", rating: null, cell: null }],
      notices: ["Written mentor actions are unavailable."],
    } })
  })
  await page.goto("/")
  await expect(page.getByRole("alert")).toContainText("Practice plans are unavailable.")
  unavailable = false
  await page.getByRole("button", { name: "Try again" }).click()
  await expect(page.getByRole("heading", { name: "No practice exercise yet" })).toBeVisible()
  await expect(page.getByText("Unrated", { exact: true })).toBeVisible()
  await expect(page.getByRole("button", { name: "Mark complete", exact: true })).toHaveCount(0)
})

test("shows a loading state before an empty catalog", async ({ page }) => {
  let release!: () => void
  const ready = new Promise<void>((resolve) => { release = resolve })
  await page.route("**/api/sessions", async (route) => {
    await ready
    await route.fulfill({ json: [] })
  })
  await page.goto("/")
  await expect(page.getByRole("status", { name: "Loading practice plan" })).toBeVisible()
  release()
  await expect(page.getByRole("heading", { name: "No mock interviews available" })).toBeVisible()
  await expect(page.getByRole("combobox")).toHaveCount(0)
})
