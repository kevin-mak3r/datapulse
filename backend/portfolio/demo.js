const form = document.querySelector("form");
const file = document.querySelector("#file");
const button = form.querySelector("button");
const status = document.querySelector("#status");
const result = document.querySelector("#result");
const report = document.querySelector("#report");
const currency = new Intl.NumberFormat("es-PE", { style: "currency", currency: "PEN" });

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  button.disabled = true;
  result.hidden = true;
  if (report.hasAttribute("href")) {
    URL.revokeObjectURL(report.href);
    report.removeAttribute("href");
  }
  status.textContent = "Importando la muestra…";
  try {
    const response = await fetch("/api/demo/import", {
      method: "POST",
      headers: { "Content-Type": "text/csv" },
      body: file.files[0],
    });
    const data = await response.json();
    if (!response.ok) {
      status.textContent = typeof data.detail === "string" ? data.detail : "No se pudo importar la muestra.";
      return;
    }
    document.querySelector("#sales").textContent = data.sales;
    document.querySelector("#total").textContent = currency.format(data.total);
    report.href = URL.createObjectURL(new Blob(["\uFEFF", data.report], { type: "text/csv;charset=utf-8" }));
    result.hidden = false;
    status.textContent = "Importación completada.";
  } catch {
    status.textContent = "No se pudo completar la importación. Intenta otra vez.";
  } finally {
    button.disabled = false;
  }
});
