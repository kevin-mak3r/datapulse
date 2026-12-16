const { chromium, expect } = require("@playwright/test");
const { randomUUID } = require("node:crypto");
async function run() {
  const browser = await chromium.launch({ channel: "msedge" });
  try {
    const p = await browser.newPage();
    await p.goto("http://localhost:3066");
    const click = (text) => p.getByText(text, { exact: true }).first().click();
    await click("Registrarme");
    await p.locator("[name=name]").fill("Prueba de aceptación");
    await p.locator("[name=email]").fill(randomUUID() + "@datapulse.pe");
    await p.locator("[name=password]").fill(randomUUID());
    await click("Crear cuenta");
    await click("Importar ventas");
    await p
      .locator("input[type=file]")
      .setInputFiles("../database/samples/ventas.csv");
    await click("Validar archivo");
    await click("Confirmar");
    await expect(p.getByText("COMPLETED", { exact: true })).toBeVisible({
      timeout: 30000,
    });
    await click("Resumen");
    await expect(p.locator(".stats")).toContainText("350.90");
    console.log("CSV confirmado", await p.locator(".stats").innerText());
    await p.locator("input[type=date]").last().fill("2026-12-01");
    await expect(p.locator(".stats")).toContainText("251.00");
    await click("Reportes");
    await click("Generar reporte");
    await expect(p.getByText("Descargar", { exact: true })).toBeVisible({
      timeout: 20000,
    });
    console.log("Filtro 251.00 y reporte listos");
  } finally {
    await browser.close();
  }
}
run().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
