"use client";
import { useEffect, useRef, useState, FormEvent } from "react";
import {
  QueryClient,
  QueryClientProvider,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { z } from "zod";
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
  PieChart,
  Pie,
  Cell,
} from "recharts";
import {
  Activity,
  LayoutDashboard,
  Receipt,
  Package,
  Layers,
  Store,
  Users,
  Contact,
  UploadCloud,
  ChartNoAxesCombined,
  FileChartColumn,
  Settings,
  LogOut,
  ArrowUpRight,
  Wallet,
  ShoppingBag,
  Ticket,
  ShieldCheck,
  Menu,
  X,
  Trash2,
  Pencil,
  ArrowRight,
  RefreshCw,
  ChevronRight,
  UserRound,
} from "lucide-react";
const api = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8066/api";

type Row = Record<string, any>;
const names: Record<string, string> = {
  home: "Resumen",
  sales: "Ventas",
  imports: "Importaciones",
  reports: "Reportes",
  forecast: "Pronósticos",
  products: "Productos",
  categories: "Categorías",
  branches: "Sucursales",
  salespersons: "Vendedores",
  customers: "Clientes",
  team: "Usuarios y roles",
  settings: "Configuración",
  profile: "Mi perfil",
  month: "Mensual",
  year: "Anual",
};
const icons = [
  LayoutDashboard,
  Receipt,
  UploadCloud,
  FileChartColumn,
  ChartNoAxesCombined,
  Package,
  Layers,
  Store,
  Users,
  Contact,
  Users,
  Settings,
  UserRound,
];
const colors = [
  "#57e5bb",
  "#818cf8",
  "#54b9ff",
  "#ffbc74",
  "#f287bc",
  "#c2ec73",
  "#b288f9",
];
const money = (v: number) =>
  new Intl.NumberFormat("es-PE", { style: "currency", currency: "PEN" }).format(
    v,
  );
class ApiError extends Error {
  constructor(readonly status: number, message: string) {
    super(message);
  }
}

async function request(path: string, data?: unknown, method?: string) {
  const res = await fetch(api + path, {
    method: method || (data !== undefined ? "POST" : "GET"),
    credentials: "include",
    headers:
      data instanceof FormData ? {} : { "Content-Type": "application/json" },
    body: data instanceof FormData ? data : JSON.stringify(data),
  });
  if (!res.ok) {
    const payload = await res.json().catch(() => null);
    throw new ApiError(
      res.status,
      typeof payload?.detail === "string"
        ? payload.detail
        : res.status >= 500
          ? "No pudimos conectar con DataPulse. Intenta más tarde."
          : "Verifica los campos ingresados",
    );
  }
  return res.json();
}
function useData(
  path: string,
  enabled = true,
  interval: number | false = false,
) {
  return useQuery({
    queryKey: [path],
    queryFn: () => request(path),
    enabled,
    refetchInterval: interval,
  });
}
function Brand() {
  return (
    <strong className="brand">
      <Activity />
      DataPulse
    </strong>
  );
}
function Entry({ error }: { error: string }) {
  const client = useQueryClient();
  const [mode, set] = useState(""),
    [msg, notice] = useState("");
  const {
    register,
    handleSubmit,
    formState: { isSubmitting },
  } = useForm<{ email: string; password: string; name?: string }>();
  return (
    <div className="entry">
      <section>
        <Brand />
        <small>INTELIGENCIA COMERCIAL</small>
        <h1>
          {mode === "login"
            ? "Inicia sesión"
            : mode
              ? "Crea tu espacio"
              : "Cada venta cuenta."}
        </h1>
        {!mode ? (
          <>
            <p>
              Convierte tus archivos de ventas en tendencias, comparaciones y
              pronósticos para tu equipo.
            </p>
            <button className="primary" onClick={() => set("login")}>
              Iniciar sesión <ArrowRight />
            </button>{" "}
            <button onClick={() => set("register")}>Registrarme</button>
          </>
        ) : (
          <form
            onSubmit={handleSubmit(async (data) => {
              try {
                z.email().parse(data.email);
                await request("/" + mode, data);
                client.clear();
                location.reload();
              } catch (e) {
                notice((e as Error).message);
              }
            })}
          >
            {mode === "register" && (
              <label>
                Empresa
                <input required minLength={2} {...register("name")} />
              </label>
            )}
            <label>
              Correo electrónico
              <input type="email" required {...register("email")} />
            </label>
            <label>
              Contraseña
              <input
                type="password"
                placeholder="Mínimo 10 caracteres"
                required
                minLength={10}
                {...register("password")}
              />
            </label>
            <button disabled={isSubmitting} className="primary">
              {mode === "login" ? "Entrar" : "Crear cuenta"} <ArrowRight />
            </button>{" "}
            <button type="button" onClick={() => set("")}>
              Volver
            </button>
          </form>
        )}
        {(msg || error) && <p role="alert">{msg || error}</p>}
      </section>
      <div className="art" aria-hidden>
        <svg viewBox="0 0 560 420">
          {Array.from({ length: 24 }, (_, i) => (
            <path
              key={i}
              d={
                "M0 " +
                (295 + i * 5) +
                " C145 " +
                (400 - i * 9) +
                " 155 " +
                (40 + i * 18) +
                " 270 " +
                (190 + i * 6) +
                " S420 " +
                (265 - i * 8) +
                " 560 " +
                (30 + i * 10)
              }
              fill="none"
              stroke={i % 4 === 0 ? "#77f6cf" : "#5780c8"}
              strokeWidth="1.6"
            />
          ))}
        </svg>
      </div>
    </div>
  );
}
function Table({
  heads,
  rows,
}: {
  heads: string[];
  rows: React.ReactNode[][];
}) {
  return (
    <div className="scroll" role="region" aria-label={"Tabla de " + heads[0]} tabIndex={0}>
      <table>
        <thead>
          <tr>
            {heads.map((h) => (
              <th key={h} scope="col">{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i}>
              {r.map((v, j) => (
                <td key={j}>{v}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      {!rows.length && <p>Sin registros para mostrar.</p>}
    </div>
  );
}
function Panel() {
  const me = useData("/me"),
    u = me.data,
    q = useQueryClient();
  const [tab, go] = useState("home"),
    [open, toggle] = useState(false),
    [filters, filter] = useState<Record<string, string>>({}),
    [msg, note] = useState(""),
    [page, paginate] = useState(0),
    [draft, preview] = useState<Row>(),
    [map, assign] = useState<Row>({}),
    [job, inspect] = useState(0),
    [entry, edit] = useState<Row>({}),
    [prediction, predict] = useState<Row>(),
    [busy, wait] = useState(false);
  const menu = useRef<HTMLButtonElement>(null);
  const sidebar = useRef<HTMLElement>(null);

  useEffect(() => {
    if (!open) return;
    sidebar.current?.querySelector("button")?.focus();
    function closeOnEscape(event: KeyboardEvent) {
      if (event.key === "Escape") {
        toggle(false);
        menu.current?.focus();
      }
    }
    window.addEventListener("keydown", closeOnEscape);
    return () => window.removeEventListener("keydown", closeOnEscape);
  }, [open]);
  const query = new URLSearchParams(filters).toString();
  const metrics = useData(
      "/metrics?" + query,
      !!u && ["home", "reports", "forecast"].includes(tab),
    ),
    m = metrics.data;
  const sales = useData(
      "/sales?page=" + page + "&" + query,
      !!u && tab === "sales",
    ),
    jobs = useData("/jobs", !!u && tab === "imports", 2200),
    errors = useData("/errors/" + job, !!job && tab === "imports"),
    team = useData("/team", !!u && tab === "team"),
    reports = useData("/reports", !!u && tab === "reports", 3000);
  function nav(k: string) {
    go(k);
    toggle(false);
    note("");
    edit({});
    q.invalidateQueries();
    window.scrollTo(0, 0);
  }
  async function act(fn: () => Promise<unknown>) {
    wait(true);
    note("");
    try {
      await fn();
      await q.invalidateQueries();
    } catch (e) {
      note((e as Error).message);
    } finally {
      wait(false);
    }
  }
  function apply(k: string, v: string) {
    const f = { ...filters };
    if (v) f[k] = v;
    else delete f[k];
    filter(f);
    paginate(0);
    predict(undefined);
  }
  if (me.isLoading) return <div className="skeleton" />;
  if (!u)
    return (
      <Entry
        error={
          me.error instanceof ApiError && me.error.status === 401
            ? ""
            : me.error?.message || ""
        }
      />
    );
  const cat = u.catalog,
    admin = u.role === "admin",
    write = u.role !== "lector";
  const period = [filters.start, filters.end].filter(Boolean).join(" — ");
  function selectMonth(month: string) {
    const [year, number] = month.split("-").map(Number);
    const end = new Date(Date.UTC(year, number, 0)).toISOString().slice(0, 10);
    filter({ ...filters, start: month + "-01", end });
    paginate(0);
    predict(undefined);
  }
  function selectCatalogItem(key: string, name: string) {
    const item = cat[key]?.find((row: Row) => row.name === name);
    if (item) apply(key, String(item.id));
  }
  const change = (id: number, a: string) =>
    act(async () => {
      await request("/jobs/" + id + "/" + a, a === "validate" ? map : {});
      preview(undefined);
    });
  const opts = (keys: string[]) =>
    keys.map((k) => (
      <option key={k} value={k}>
        {names[k]}
      </option>
    ));
  const submit =
    (fn: (p: URLSearchParams) => Promise<unknown>) =>
    (e: FormEvent<HTMLFormElement>) => {
      e.preventDefault();
      const p = new URLSearchParams(
        new FormData(e.currentTarget) as unknown as Record<string, string>,
      );
      act(() => fn(p));
    };
  const currentError = [metrics, jobs, errors, sales, team, reports].find(
    (x) => x.isError && x.isEnabled,
  )?.error;
  return (
    <div className="shell">
      <aside id="sidebar" ref={sidebar} aria-label="Navegación principal" className={open ? "show" : ""}>
        <Brand />
        {Object.keys(names)
          .slice(0, 13)
          .map((k, i) => {
            const I = icons[i];
            return (
              <div key={k}>
                {[0, 5, 10].includes(i) && (
                  <small>
                    {i === 0 ? "ANÁLISIS" : i === 5 ? "CATÁLOGO" : "CUENTA"}
                  </small>
                )}
                {(admin || !["team", "settings"].includes(k)) && (
                  <button
                    className={tab === k ? "active" : ""} aria-current={tab === k ? "page" : undefined}
                    onClick={() => nav(k)}
                  >
                    <I />
                    {names[k]}
                  </button>
                )}
              </div>
            );
          })}
        <button
          className="mt-auto"
          onClick={() =>
            act(async () => {
              await request("/logout", {});
              location.reload();
            })
          }
        >
          <LogOut />
          Cerrar sesión
        </button>
      </aside>
      <main>
        <header>
          <button
            className="mobile"
            ref={menu}
            aria-label="Menú"
            aria-expanded={open}
            aria-controls="sidebar"
            onClick={() => toggle(!open)}
          >
            {open ? <X /> : <Menu />}
          </button>
          <span>{u.name}</span>
          <ChevronRight />
          {names[tab]}
          <button aria-label={"Perfil de " + u.email} className="avatar" onClick={() => nav("profile")}>
            {u.email.slice(0, 2).toUpperCase()}
          </button>
        </header>
        <article>
          <div className={tab === "home" ? "line dashboard-heading" : "line"}>
            <div>
              {tab === "home" && <p className="dashboard-workspace">{u.name}</p>}
              <h1>{tab === "home" ? "Resumen comercial" : names[tab]}</h1>
              {tab === "home" && <p className="dashboard-period">{period || "Todo el histórico"} · PEN</p>}
            </div>
            {write && tab !== "imports" && (
              <button className="primary" onClick={() => nav("imports")}>
                <UploadCloud />
                Importar ventas
              </button>
            )}
          </div>
          {(msg || currentError) && (
            <p role="alert">{msg || currentError?.message}</p>
          )}
          {["home", "sales", "reports", "forecast"].includes(tab) && (
            <div className="filters">
              {["start", "end"].map((k, i) => (
                <label key={k}>
                  {i ? "Hasta" : "Desde"}
                  <input
                    type="date"
                    value={filters[k] || ""}
                    onChange={(e) => apply(k, e.target.value)}
                  />
                </label>
              ))}
              {["branches", "categories", "products", "salespersons"].map(
                (k) => (
                  <label key={k}>
                    {names[k]}
                    <select
                      value={filters[k] || ""}
                      onChange={(e) => apply(k, e.target.value)}
                    >
                      <option value="">Todos</option>
                      {cat[k].map((r: Row) => (
                        <option value={r.id} key={r.id}>
                          {r.name}
                        </option>
                      ))}
                    </select>
                  </label>
                ),
              )}
              <button
                aria-label="Restablecer filtros"
                onClick={() => {
                  filter({});
                  paginate(0);
                  predict(undefined);
                }}
              >
                <RefreshCw />
              </button>
            </div>
          )}
          {(metrics.isLoading || sales.isLoading || jobs.isLoading) && (
            <div className="skeleton" />
          )}
          {tab === "home" && m && (
            <>
              <div className="stats dashboard-stats" aria-label="Indicadores de ventas">
                {[
                  money(+m.total),
                  m.tickets.toLocaleString("es-PE"),
                  money(+m.average),
                  m.issues,
                ].map((v, i) => {
                  const I = [Wallet, ShoppingBag, Ticket, ShieldCheck][i];
                  return (
                    <section key={i}>
                      <div className="line">
                        <span>
                          {
                            [
                              "Ingresos",
                              "Ventas",
                              "Ticket promedio",
                              "Filas con errores",
                            ][i]
                          }
                        </span>
                        <I style={{ color: colors[i] }} />
                      </div>
                      <b>{v}</b>
                      <span>
                        {
                          [
                            "Ventas brutas · PEN",
                            "Referencias únicas",
                            "Ingreso por venta",
                            "Histórico · " + m.imports + " archivos",
                          ][i]
                        }
                      </span>
                    </section>
                  );
                })}
              </div>
              {!m.tickets ? (
                <section>
                  Sin ventas en este período. Revisa los filtros o importa tu
                  primer archivo.
                </section>
              ) : (
                <>
                  <div className="split dashboard-charts">
                    <section>
                      <div className="line">
                        <h2>Ingresos por mes</h2>
                        <span className="badge">
                          {m.month.at(-1)?.growth == null
                            ? "Sin base previa"
                            : m.month.at(-1).growth + "% vs. mes anterior"}
                        </span>
                      </div>
                      <ResponsiveContainer width="100%" height={265}>
                        <AreaChart
                          data={m.month.map((r: Row) => ({
                            ...r,
                            income: +r.income,
                          }))}
                          onClick={(e) => {
                            if (e.activeLabel) selectMonth(String(e.activeLabel));
                          }}
                        >
                          <defs>
                            <linearGradient
                              id="fill"
                              x1="0"
                              y1="0"
                              x2="0"
                              y2="1"
                            >
                              <stop stopColor="#54e9bf" stopOpacity=".36" />
                              <stop
                                offset="1"
                                stopColor="#54e9bf"
                                stopOpacity="0"
                              />
                            </linearGradient>
                          </defs>
                          <CartesianGrid
                            vertical={false}
                            stroke="#293544"
                            strokeDasharray="4 4"
                          />
                          <XAxis dataKey="name" minTickGap={23} />
                          <YAxis
                            tickFormatter={(v) =>
                              v >= 1000 ? v / 1000 + "k" : v
                            }
                          />
                          <Tooltip
                            contentStyle={{
                              background: "#111c28",
                              border: "1px solid #334155",
                            }}
                            formatter={(v) => money(Number(v))}
                          />
                          <Area
                            name="Ingresos"
                            dataKey="income"
                            stroke="#57e5bb"
                            strokeWidth={3}
                            fill="url(#fill)"
                            type="monotone"
                            dot={m.month.length === 1}
                          />
                        </AreaChart>
                      </ResponsiveContainer>
                      <details className="chart-data">
                        <summary>Ver valores mensuales</summary>
                        <Table
                          heads={["Mes", "Ingresos"]}
                          rows={m.month.map((row: Row) => [
                            <button key={row.name} onClick={() => selectMonth(row.name)}>
                              {row.name}
                            </button>,
                            money(+row.income),
                          ])}
                        />
                      </details>
                    </section>
                    <section>
                      <h2>Ingresos por sucursal</h2>
                      <ResponsiveContainer width="100%" height={176}>
                        <PieChart>
                          <Pie
                            data={m.branches.map((r: Row) => ({
                              ...r,
                              income: +r.income,
                            }))}
                            dataKey="income"
                            innerRadius={54}
                            outerRadius={77}
                            paddingAngle={3}
                            stroke="none"
                            onClick={(row) => selectCatalogItem("branches", row.name)}
                          >
                            {m.branches.map((r: Row, i: number) => (
                              <Cell key={r.name} fill={colors[i % 7]} />
                            ))}
                          </Pie>
                          <Tooltip formatter={(v) => money(Number(v))} />
                        </PieChart>
                      </ResponsiveContainer>
                      {m.branches.map((r: Row, i: number) => (
                        <button
                          className="legend branch-legend"
                          key={r.name}
                          onClick={() => selectCatalogItem("branches", r.name)}
                          aria-label={r.name + ": " + money(+r.income) + ". Filtrar sucursal"}
                        >
                          <i aria-hidden="true" style={{ background: colors[i % 7] }} />
                          <span>{r.name}</span>
                          <strong>{+m.total ? ((+r.income * 100) / +m.total).toFixed(1) : 0}%</strong>
                        </button>
                      ))}
                    </section>
                  </div>
                  <div className="grid2">
                    {["products", "categories", "salespersons", "branches"].map(
                      (k) => (
                        <section key={k}>
                          <h2>
                            {names[k]}{" "}
                            {k === "products"
                              ? "por unidades vendidas"
                              : "por ingresos"}
                          </h2>
                          <Table
                            heads={["Nombre", "Unidades", "Ingresos"]}
                            rows={m[k].map((r: Row) => [
                              <button
                                key={r.name}
                                onClick={() =>
                                  apply(
                                    k,
                                    String(
                                      cat[k].find((x: Row) => x.name === r.name)
                                        .id,
                                    ),
                                  )
                                }
                              >
                                {r.name}
                                <ArrowUpRight />
                              </button>,
                              r.units,
                              money(+r.income),
                            ])}
                          />
                        </section>
                      ),
                    )}
                  </div>
                </>
              )}
            </>
          )}
          {tab === "sales" && sales.data && (
            <section>
              <Table
                heads={[
                  "Referencia",
                  "Fecha",
                  "Producto",
                  "Unidades",
                  "Precio unitario",
                ]}
                rows={sales.data.map((r: Row) => [
                  r.ref,
                  r.day,
                  r.name,
                  r.units,
                  money(+r.price),
                ])}
              />
              <button disabled={!page} onClick={() => paginate(page - 1)}>
                Anterior
              </button>{" "}
              {page + 1}{" "}
              <button
                disabled={sales.data.length < 50}
                onClick={() => paginate(page + 1)}
              >
                Siguiente
              </button>
            </section>
          )}
          {cat[tab] && (
            <section>
              {write && (
                <form
                  className="filters"
                  onSubmit={(e) => {
                    e.preventDefault();
                    act(async () => {
                      await request(
                        "/catalog/" + tab + "?id=" + (entry.id || 0),
                        entry,
                      );
                      edit({});
                    });
                  }}
                >
                  <input
                    aria-label="Nombre" placeholder="Nombre"
                    required
                    value={entry.name || ""}
                    onChange={(e) => edit({ ...entry, name: e.target.value })}
                  />
                  {tab === "products" && (
                    <select
                      required
                      aria-label="Categoría del producto" value={entry.category || ""}
                      onChange={(e) =>
                        edit({ ...entry, category: +e.target.value })
                      }
                    >
                      <option value="">Categoría</option>
                      {cat.categories.map((r: Row) => (
                        <option key={r.id} value={r.id}>
                          {r.name}
                        </option>
                      ))}
                    </select>
                  )}
                  <button className="primary" disabled={busy}>
                    {entry.id ? "Guardar" : "Agregar"}
                  </button>
                </form>
              )}
              <Table
                heads={["Nombre", "Categoría / ID", "Acciones"]}
                rows={cat[tab].map((r: Row) => [
                  r.name,
                  r.category
                    ? cat.categories.find((x: Row) => x.id === r.category)?.name
                    : r.id,
                  <div key={r.id}>
                    {write && (
                      <button aria-label="Editar" onClick={() => edit(r)}>
                        <Pencil />
                      </button>
                    )}
                    {admin && (
                      <button
                        aria-label="Eliminar"
                        onClick={() =>
                          confirm("¿Eliminar " + r.name + "?") &&
                          act(() =>
                            request(
                              "/catalog/" + tab + "/" + r.id,
                              undefined,
                              "DELETE",
                            ),
                          )
                        }
                      >
                        <Trash2 />
                      </button>
                    )}
                  </div>,
                ])}
              />
            </section>
          )}
          {tab === "imports" && (
            <>
              {write && (
                <section>
                  <h2>Cargar ventas</h2>
                  <p>
                    CSV UTF-8 o Excel XLSX · Una referencia única por fila. Solo
                    se guardarán las filas válidas que confirmes.
                  </p>
                  <input
                    type="file" aria-label="Archivo de ventas"
                    accept=".csv,.xlsx"
                    disabled={busy}
                    onChange={(e) => {
                      const file = e.target.files?.[0];
                      if (file)
                        act(async () => {
                          const body = new FormData();
                          body.append("file", file);
                          const d = await request("/upload", body);
                          preview(d);
                          assign(
                            Object.fromEntries(
                              u.fields.map((k: string) => [
                                k,
                                d.columns.includes(k) ? k : "",
                              ]),
                            ),
                          );
                        });
                    }}
                  />
                  {draft && (
                    <>
                      <Table heads={draft.columns} rows={draft.preview} />
                      <div className="filters">
                        {u.fields.map((k: string) => (
                          <label key={k}>
                            {k}
                            <select
                              value={map[k]}
                              onChange={(e) =>
                                assign({ ...map, [k]: e.target.value })
                              }
                            >
                              <option value="">Asignar</option>
                              {draft.columns.map((v: string) => (
                                <option key={v}>{v}</option>
                              ))}
                            </select>
                          </label>
                        ))}
                      </div>
                      <button
                        className="primary"
                        disabled={busy}
                        onClick={() => change(draft.id, "validate")}
                      >
                        Validar archivo
                      </button>
                    </>
                  )}
                </section>
              )}
              <section>
                <h2>Historial</h2>
                <Table
                  heads={[
                    "Archivo",
                    "Estado",
                    "Filas procesadas",
                    "Válidas",
                    "Acciones",
                  ]}
                  rows={(jobs.data || []).map((r: Row) => [
                    r.name,
                    <span key={r.id} className="badge">
                      {r.status} {r.message}
                    </span>,
                    r.progress,
                    r.valid,
                    <div key={r.id}>
                      {write && r.status === "READY" && r.valid > 0 && (
                        <button
                          className="primary"
                          onClick={() => change(r.id, "confirm")}
                        >
                          Confirmar
                        </button>
                      )}
                      <button onClick={() => inspect(r.id)}>Errores</button>
                      {write &&
                        ["PENDING", "VALIDATING", "PROCESSING"].includes(
                          r.status,
                        ) && (
                          <button onClick={() => change(r.id, "resume")}>
                            Reanudar
                          </button>
                        )}
                      {write &&
                        !["COMPLETED", "CANCELLED"].includes(r.status) && (
                          <button onClick={() => change(r.id, "cancel")}>
                            Cancelar
                          </button>
                        )}
                    </div>,
                  ])}
                />
              </section>
              {job > 0 && (
                <section>
                  <h2>Errores · #{job}</h2>
                  <a href={api + "/errors/" + job + "?download=true"}>
                    Descargar CSV completo
                  </a>
                  <Table
                    heads={["Fila", "Motivo"]}
                    rows={(errors.data || []).map((r: Row) => [
                      r.line,
                      r.reason,
                    ])}
                  />
                </section>
              )}
            </>
          )}
          {tab === "reports" && (
            <>
              <section>
                <form
                  className="filters"
                  onSubmit={submit((p) => request("/report?" + p, filters))}
                >
                  <select name="by" aria-label="Agrupar reporte por">
                    {opts([
                      "month",
                      "year",
                      "products",
                      "branches",
                      "categories",
                      "salespersons",
                    ])}
                  </select>
                  <select name="format" aria-label="Formato del reporte">
                    <option>csv</option>
                    <option>xlsx</option>
                    <option>pdf</option>
                  </select>
                  <button className="primary" disabled={busy}>
                    Generar reporte
                  </button>
                </form>
                {reports.data?.map((r: Row) => (
                  <p key={r.id}>
                    #{r.id} · {names[r.data.by]} · {r.data.format} ·{" "}
                    {r.status === "COMPLETED" ? (
                      <a href={api + "/reports/" + r.id}>Descargar</a>
                    ) : (
                      r.status
                    )}
                  </p>
                ))}
              </section>
              <div className="grid2">
                {m &&
                  ["month", "year"].map((k) => (
                    <section key={k}>
                      <h2>Comparación {names[k].toLowerCase()}</h2>
                      <Table
                        heads={["Período", "Ingresos", "Variación"]}
                        rows={m[k].map((r: Row) => [
                          r.name,
                          money(+r.income),
                          r.growth == null ? "—" : r.growth + "%",
                        ])}
                      />
                    </section>
                  ))}
              </div>
            </>
          )}
          {tab === "forecast" && (
            <section>
              <h2>Media móvil de tres meses</h2>
              <p>
                Estimación educativa para el próximo mes. Requiere siete meses
                consecutivos y no garantiza ventas futuras.
              </p>
              <button
                className="primary"
                onClick={() =>
                  act(async () => predict(await request("/forecast", filters)))
                }
              >
                Calcular pronóstico
              </button>
              {prediction && (
                <>
                  <b>
                    {prediction.horizon} · {money(+prediction.estimate)}
                  </b>
                  <p>
                    Error absoluto medio {money(+prediction.mae)} ·{" "}
                    {prediction.months} meses analizados
                  </p>
                  <p>{prediction.limitations}</p>
                </>
              )}
            </section>
          )}
          {tab === "profile" && (
            <section>
              <h2>{u.email}</h2>
              <p>
                {u.role} · {u.name}
              </p>
              <label>
                Organización
                <select
                  value={u.org}
                  onChange={(e) =>
                    act(async () => {
                      await request("/switch?org=" + e.target.value, {});
                      location.reload();
                    })
                  }
                >
                  {u.organizations.map((r: Row) => (
                    <option value={r.id} key={r.id}>
                      {r.name}
                    </option>
                  ))}
                </select>
              </label>
            </section>
          )}
          {tab === "team" && team.data && (
            <section>
              <form
                className="filters"
                onSubmit={submit((p) => request("/team?" + p, {}))}
              >
                <input
                  type="email"
                  aria-label="Correo registrado" placeholder="Correo registrado"
                  name="email"
                  required
                />
                <select name="role" aria-label="Rol de la cuenta">
                  <option>lector</option>
                  <option>editor</option>
                  <option>admin</option>
                </select>
                <button>Asignar rol</button>
              </form>
              <Table
                heads={["Cuenta", "Rol"]}
                rows={team.data.members.map((r: Row) => [r.email, r.role])}
              />
              <h2>Auditoría</h2>
              <Table
                heads={["Fecha", "Usuario", "Acción"]}
                rows={team.data.audit.map((r: Row) => [
                  r.created,
                  r.uid,
                  r.action,
                ])}
              />
            </section>
          )}
          {tab === "settings" && (
            <section>
              <form
                onSubmit={submit(async (p) => {
                  await request("/settings?" + p, {});
                  note("Regla guardada");
                })}
              >
                <label>
                  Máximo de unidades por venta
                  <input
                    type="number"
                    min="1"
                    name="maximum"
                    defaultValue={u.maximum}
                  />
                </label>
                <button>Guardar regla</button>
              </form>
            </section>
          )}
        </article>
      </main>
    </div>
  );
}
export default function Page() {
  const [client] = useState(() => new QueryClient({
    defaultOptions: { queries: { retry: false, refetchOnWindowFocus: false } },
  }));
  return (
    <QueryClientProvider client={client}>
      <Panel />
    </QueryClientProvider>
  );
}
