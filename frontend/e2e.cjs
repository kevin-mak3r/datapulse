const { chromium, expect } = require("@playwright/test");
const fs = require("node:fs");
async function run() {
  const browser = await chromium.launch({ channel: "msedge", headless: true });
  try {
    const p = await browser.newPage({
      viewport: { width: 1440, height: 1000 },
    });
    p.on("pageerror", (e) => console.log(e.message));
    await p.goto("http://localhost:3066");
    await p.getByText("Iniciar sesión", { exact: true }).click();
    await p.locator("[name=email]").fill("demo@datapulse.pe");
    await p
      .locator("[name=password]")
      .fill(fs.readFileSync("../.env", "utf8").match(/DEMO_PASSWORD=(\w+)/)[1]);
    await p.getByText("Entrar", { exact: true }).click();
    await expect(p.getByText("Resumen comercial")).toBeVisible({
      timeout: 15000,
    });
    await expect(p.locator(".recharts-area-curve")).toBeVisible();
    console.log(await p.locator(".stats").innerText());
    await p.locator(".filters select").first().selectOption({ index: 1 });
    await p.waitForTimeout(900);
    await p.getByText("Importar ventas", { exact: true }).click();
    await p
      .locator("input[type=file]")
      .setInputFiles("../database/samples/errores.xlsx");
    await expect(p.getByText("Validar archivo")).toBeVisible();
    await p.getByText("Validar archivo").click();
    await expect(p.getByText("Confirmar", { exact: true }).first()).toBeVisible(
      { timeout: 20000 },
    );
    await p.getByText("Cancelar", { exact: true }).first().click();
    await p.waitForTimeout(600);
    await p.getByText("Resumen", { exact: true }).click();
    await p.setViewportSize({ width: 390, height: 844 });
    await p.waitForTimeout(800);
    console.log(
      "Ancho móvil",
      await p.evaluate(() => document.body.scrollWidth),
    );
    await expect(p.getByText("Resumen comercial")).toBeVisible();
  } finally {
    await browser.close();
  }
}
run().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
