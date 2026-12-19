const fs = require("node:fs");
const path = require("node:path");
const { neon, neonConfig } = require("@neondatabase/serverless");

const sample = fs.readFileSync(path.join(__dirname, "..", "ventas.csv"));
const connectionString = process.env.DATABASE_URL?.replace(/^postgresql\+psycopg:/, "postgresql:");
let nextImport = 0;
let importing = false;

function reply(context, status, body) {
  context.res = { status, headers: { "Content-Type": "application/json; charset=utf-8" }, body };
}

function salesFromSample() {
  return sample.toString("utf8").trim().split(/\r?\n/).slice(1).map((line) => {
    const [reference, day, , , , , , units, price] = line.split(",");
    return { reference, day, units, price };
  });
}

module.exports = async function (context, request) {
  const route = new URL(request.url).pathname;
  if (!connectionString || process.env.PORTFOLIO_DEMO !== "1") {
    return reply(context, 503, { detail: "La demo no está disponible." });
  }
  const host = new URL(connectionString).hostname;
  if (!host.endsWith(".neon.tech")) {
    return reply(context, 503, { detail: "La demo no está disponible." });
  }
  neonConfig.fetchEndpoint = () => `https://${host}/sql`;
  const sql = neon(connectionString, { fetchOptions: { signal: AbortSignal.timeout(12000), redirect: "error" } });

  if (route === "/api/health" && request.method === "GET") {
    try {
      await sql`select 1`;
      return reply(context, 200, { postgres: true });
    } catch {
      return reply(context, 503, { detail: "La base de demostración no está disponible." });
    }
  }
  if (route !== "/api/demo/import" || request.method !== "POST") {
    return reply(context, 404, { detail: "Ruta no encontrada." });
  }
  if (request.headers["content-type"] !== "text/csv") {
    return reply(context, 415, { detail: "Selecciona el CSV de ejemplo." });
  }

  const body = Buffer.isBuffer(request.body) ? request.body : Buffer.from(request.rawBody ?? "", "utf8");
  if (body.length > sample.length) {
    return reply(context, 413, { detail: "El archivo excede el tamaño de la muestra." });
  }
  if (!body.equals(sample)) {
    return reply(context, 400, { detail: "La demo pública solo procesa el archivo de ejemplo." });
  }
  if (importing || Date.now() < nextImport) {
    return reply(context, 429, { detail: "Espera unos segundos entre importaciones." });
  }

  importing = true;
  nextImport = Date.now() + 3000;
  try {
    const [, , rows] = await sql.transaction([
      sql`create temporary table demo_sales (
        reference text primary key, day date not null, units integer not null, price numeric(14, 2) not null
      ) on commit drop`,
      sql`insert into demo_sales (reference, day, units, price)
        select reference, day, units, price
        from jsonb_to_recordset(${JSON.stringify(salesFromSample())}::jsonb)
        as row(reference text, day date, units integer, price numeric)`,
      sql`select to_char(day, 'YYYY-MM') as month, count(*)::int as sales,
        sum(units * price)::text as income, sum(sum(units * price)) over ()::text as total
        from demo_sales group by 1 order by 1`,
    ]);
    const report = ["Mes,Ingresos PEN", ...rows.map((row) => `${row.month},${row.income}`)].join("\r\n") + "\r\n";
    return reply(context, 200, {
      sales: rows.reduce((count, row) => count + row.sales, 0),
      total: rows[0].total,
      report,
    });
  } catch {
    context.log.error("DataPulse portfolio import failed");
    return reply(context, 503, { detail: "No se pudo generar el reporte. Intenta otra vez." });
  } finally {
    importing = false;
  }
};
