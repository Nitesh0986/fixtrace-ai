import path from "node:path";
import { fileURLToPath } from "node:url";
import { expect, test } from "@playwright/test";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const DEMO_IMG_DIR = path.resolve(__dirname, "../../demo/sample-data/images");

test.describe("FIXTRACE Complete Production & E2E Verification", () => {
  test("verifies clean empty-DB production experience when DEMO_MODE=false and runs complete 12-step operational workflow", async ({
    page,
  }) => {
    const health = await (await page.request.get("/api/health")).json();

    // Verify Empty Production DB Experience if fresh DEMO_MODE=false install
    if (health.demo_mode === false && health.needs_bootstrap === true) {
      await page.goto("/app/dashboard");
      await expect(page.getByText(/Production Database Initialized — Zero Records Logged Yet/i)).toBeVisible();
      await expect(page.getByText(/Operational Ready/i)).toBeVisible();
      await expect(page.getByText(/Demo Dataset Active/i)).toHaveCount(0);
    }

    // 1. Login or Bootstrap Initial Authority Officer cleanly (no demo credentials in Production UI)
    await page.goto("/login");
    if (health.demo_mode === false) {
      await expect(page.getByText(/Production Security Mode/i)).toBeVisible();
      await expect(page.getByText(/Evaluation Account Directory/i)).toHaveCount(0);
    }

    if (health.needs_bootstrap) {
      await page.getByRole("button", { name: "Create Account" }).click();
      await page.locator("#auth-fullname").fill("E2E Chief Engineer");
      await page.locator("#auth-email").fill(`e2e.${Date.now()}@pwd.gov.in`);
      await page.locator("#auth-password").fill("FixtraceProd!2027");
      await page.locator("#auth-role").selectOption("authority");
      await page.getByRole("button", { name: "Register Account" }).click();
    } else {
      await page.locator("#auth-email").fill("authority@fixtrace.gov.in");
      await page.locator("#auth-password").fill("Fixtrace@2027");
      await page.getByRole("button", { name: /Sign In to Mission Control/i }).click();
    }
    await page.waitForURL("**/app/dashboard");
    await expect(page.getByRole("heading", { name: "Intelligence Overview" })).toBeVisible();

    // 2. Register standalone Road Location on Map Page
    const locName = `SH-110 E2E Junction ${Date.now()}`;
    await page.goto("/app/map");
    await page.getByRole("button", { name: /Register Road Location/i }).click();
    await page.locator("#loc-name").fill(locName);
    await page.getByRole("button", { name: /Save Road Location/i }).click();
    await expect(page.getByText(new RegExp(`Road location "${locName}" registered`, "i"))).toBeVisible();

    // 3. Create Intervention
    const uniqueTitle = `E2E Speed Sign Audit ${Date.now()}`;
    await page.goto("/app/interventions");
    await page.getByRole("button", { name: /Register Intervention/i }).click();
    await page.locator('input[name="title"]').fill(uniqueTitle);
    await page.locator('input[name="identified_hazard"]').fill("Missing 40 km/h sign near rural school gate");
    await page.locator('input[name="expected_outcome"]').fill("Install IRC-67 40 km/h speed limit sign");
    await page.locator('input[name="location_name"]').fill("NH-32 E2E Test Approach KM-9");
    await page.locator('input[name="road_type"]').fill("4-Lane Divided");
    await page.getByRole("button", { name: /Create Intervention/i }).click();

    await expect(page.getByText(uniqueTitle)).toBeVisible();

    const row = page.locator("tr", { hasText: uniqueTitle });
    const createdCode = (await row.locator("td").first().innerText()).split("\n")[0].trim();
    await row.getByRole("button", { name: new RegExp(`View details for ${createdCode}`) }).click();
    await expect(page.getByText(/8-Stage Intervention Accountability Lifecycle/i)).toBeVisible();
    await page.getByRole("link", { name: /Open AI Verification/i }).click();
    await page.waitForURL("**/app/verification?interventionId=*");
    await expect(page.getByRole("heading", { name: "AI Verification Center" })).toBeVisible();

    // 4 & 5. Upload BEFORE and AFTER evidence + Submit AI Verification
    await page.getByRole("button", { name: "Before Photo" }).click();
    await expect(page.getByText(/Select BEFORE JPG \/ PNG/i)).toBeVisible();
    await page
      .locator('input[type="file"][aria-label="Upload evidence photograph"]')
      .setInputFiles(path.join(DEMO_IMG_DIR, "INT-001_before.jpg"));
    await expect(page.getByText(/Before-intervention photograph uploaded/i)).toBeVisible({ timeout: 15_000 });

    await page.getByRole("button", { name: /After Photo \(Run AI\)/i }).click();
    await expect(page.getByText(/Select AFTER JPG \/ PNG/i)).toBeVisible();
    await page
      .locator('input[type="file"][aria-label="Upload evidence photograph"]')
      .setInputFiles(path.join(DEMO_IMG_DIR, "INT-001_after.jpg"));
    await expect(page.getByText(/AI verification completed/i)).toBeVisible({ timeout: 20_000 });

    // 6. Inspect Epistemic Guardrails & Review Verification
    await expect(page.getByText(/Not Established by Photo Alone/i)).toBeVisible();
    await page.locator("#human-review-notes").fill("E2E authority verified 40 km/h sign visibility.");
    await page.getByRole("button", { name: /Save Human Review Decision/i }).click();
    await expect(page.getByText(/Human verification review saved to audit trail/i)).toBeVisible();

    // 7 & 8. Create Damaged Inspection -> Auto-generates Maintenance Alert
    await page.goto("/app/inspections");
    const inspSelect = page.locator("form select").first();
    const optionVal = await inspSelect.locator("option", { hasText: createdCode }).getAttribute("value");
    expect(optionVal).toBeTruthy();
    await inspSelect.selectOption(optionVal!);
    await page.locator("form select").nth(1).selectOption("damaged");
    await page
      .getByPlaceholder(/Describe sign legibility/i)
      .fill("E2E monsoon wind bent signpost during follow-up inspection.");
    await page.getByRole("button", { name: /Save Inspection Record/i }).click();
    await expect(page.getByText(/maintenance alert generated automatically/i)).toBeVisible();

    // 9. Assign Maintenance Alert
    await page.goto("/app/alerts");
    const alertCard = page.locator("div.rounded-xl", { hasText: createdCode }).first();
    await expect(alertCard).toBeVisible();
    await alertCard.getByRole("button", { name: /Assign Crew/i }).click();
    await expect(page.getByText(/Alert status updated/i)).toBeVisible();

    // 10. Record Measured Speed Observation & Open Analytics
    await page.goto("/app/analytics");
    await page.getByRole("button", { name: /Log Speed \/ Safety Observation/i }).click();
    const effIntOpt = await page.locator("#eff-int option", { hasText: createdCode }).getAttribute("value");
    await page.locator("#eff-int").selectOption(effIntOpt!);
    await page.locator("#eff-source").selectOption("measured");
    await page.locator("#eff-avg").fill("42.5");
    await page.locator("#eff-med").fill("41.0");
    await page.locator("#eff-p85").fill("49.0");
    await page.locator("#eff-viol").fill("14.0");
    await page.locator("#eff-vc").fill("360");
    await page.getByRole("button", { name: /Save Measurement/i }).click();
    await expect(page.getByText(/Effectiveness observation recorded/i)).toBeVisible();
    await expect(page.getByText(createdCode)).toBeVisible();

    // 11. Export PDF Report
    await page.goto("/app/reports");
    const repSelect = page.locator("select").first();
    const repVal = await repSelect.locator("option", { hasText: createdCode }).getAttribute("value");
    await repSelect.selectOption(repVal!);
    await expect(page.getByRole("heading", { name: uniqueTitle })).toBeVisible();

    const pdfResp = await page.request.get(`/api/reports/export/${repVal}`);
    expect(pdfResp.status()).toBe(200);
    expect(pdfResp.headers()["content-type"]).toContain("application/pdf");

    // Cleanup test intervention via ConfirmDialog
    await page.goto("/app/interventions");
    const cleanupRow = page.locator("tr", { hasText: createdCode });
    await cleanupRow.getByRole("button", { name: new RegExp(`Delete ${createdCode}`) }).click();
    await page.getByRole("button", { name: /Confirm Delete/i }).click();
    await expect(page.getByText(/Intervention deleted/i)).toBeVisible();
  });

  test("checks all required desktop, tablet, and mobile viewports without horizontal overflow", async ({
    page,
  }) => {
    for (const vp of [
      { width: 1440, height: 900 },
      { width: 1280, height: 800 },
      { width: 1024, height: 768 },
      { width: 768, height: 1024 },
      { width: 390, height: 844 },
    ]) {
      await page.setViewportSize(vp);
      for (const route of ["/", "/app/dashboard", "/app/map", "/app/verification", "/app/analytics", "/app/copilot"]) {
        await page.goto(route);
        await page.waitForTimeout(350);
        const overflow = await page.evaluate(
          () => document.documentElement.scrollWidth - window.innerWidth
        );
        expect(overflow, `Overflow on ${route} at ${vp.width}x${vp.height}`).toBeLessThanOrEqual(2);
      }
    }
  });
});
