import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import Page from "../app/page";

const demo = {
  name: "Equipo de prueba", email: "qa@datapulse.pe", org: 1, role: "admin",
  organizations: [{ id: 1, name: "Equipo de prueba" }], maximum: 500,
  catalog: { products: [], branches: [{ id: 2, name: "Lima" }], categories: [], salespersons: [], customers: [] },
  fields: ["referencia", "fecha"],
};
let status: number;
let role: string;
let jobs: Array<Record<string, unknown>>;
let reports: Array<Record<string, unknown>>;
let mockFetch: ReturnType<typeof vi.fn>;

beforeEach(() => {
  status = 200;
  role = "admin";
  jobs = [];
  reports = [];
  vi.stubGlobal("scrollTo", vi.fn());
  mockFetch = vi.fn(async (url: string, request: RequestInit) => {
    const { pathname, searchParams } = new URL(url);
    const path = pathname.slice(4);
    if (path === "/me")
      return status === 200 ? Response.json({ ...demo, role }) : new Response("error", { status });
    if (path === "/login") return Response.json({ detail: "Credenciales incorrectas" }, { status: 401 });
    if (path === "/register") return Response.json({ detail: "Correo ya registrado" }, { status: 409 });
    if (path === "/metrics") return Response.json({ total: "0.00", tickets: 0, average: "0.00", issues: 0, imports: 0, month: [], year: [], branches: [], products: [], salespersons: [], categories: [], customers: [] });
    if (path === "/sales") return Response.json([]);
    if (path === "/jobs") return Response.json(jobs);
    if (path === "/upload") {
      jobs = [{ id: 7, name: "ventas.csv", status: "DRAFT", progress: 0, valid: 0 }];
      return Response.json({ id: 7, columns: ["referencia", "fecha"], preview: [["EX-1", "2026-01-01"]] });
    }
    if (path.startsWith("/jobs/7/")) {
      const state = { validate: "READY", confirm: "COMPLETED", cancel: "CANCELLED" }[path.split("/").at(-1)!];
      jobs = [{ ...jobs[0], status: state, progress: 1, valid: 1 }];
      return Response.json(true);
    }
    if (path === "/errors/7") return Response.json([{ line: 3, reason: "Fecha inválida" }]);
    if (path === "/reports") return Response.json(reports);
    if (path === "/report") {
      reports = [{ id: 8, status: "COMPLETED", data: { by: searchParams.get("by"), format: searchParams.get("format") } }];
      return Response.json(8);
    }
    if (path === "/team" && request.method === "GET") return Response.json({ members: [], audit: [] });
    if (path === "/forecast") return Response.json({ detail: "Historial insuficiente" }, { status: 400 });
    return Response.json(true);
  });
  vi.stubGlobal("fetch", mockFetch);
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

async function go(name: string) {
  const panel = await screen.findByLabelText("Navegación principal");
  fireEvent.click(within(panel).getByRole("button", { name }));
}

describe("portada y sesión", () => {
  test("una visita anónima no muestra una alerta de sesión", async () => {
    status = 401;
    render(<Page />);
    await screen.findByRole("heading", { name: "Cada venta cuenta." });
    expect(screen.queryByRole("alert")).toBeNull();
  });
  test("un fallo del servidor sí muestra un aviso", async () => {
    status = 503;
    render(<Page />);
    expect((await screen.findByRole("alert")).textContent).toMatch(/Intenta más tarde/);
  });
  test.each([["Iniciar sesión", "Entrar", "Credenciales incorrectas"], ["Registrarme", "Crear cuenta", "Correo ya registrado"]])(
    "muestra errores reales en %s",
    async (entry, submit, message) => {
      status = 401;
      render(<Page />);
      fireEvent.click(await screen.findByRole("button", { name: entry }));
      if (entry === "Registrarme") fireEvent.change(screen.getByLabelText("Empresa"), { target: { value: "Mi equipo" } });
      fireEvent.change(screen.getByLabelText("Correo electrónico"), { target: { value: "invalid@example.org" } });
      fireEvent.change(screen.getByLabelText("Contraseña"), { target: { value: "contraseña-demo" } });
      fireEvent.click(screen.getByRole("button", { name: submit }));
      await screen.findByText(message);
    },
  );
});

test.each(["Ventas", "Importaciones", "Reportes", "Pronósticos", "Productos", "Categorías", "Sucursales", "Vendedores", "Clientes", "Usuarios y roles", "Configuración", "Mi perfil"])(
  "navega a %s", async (name) => {
    render(<Page />);
    await go(name);
    expect(await screen.findByRole("heading", { name, level: 1 })).toBeTruthy();
  },
);

test("sube, valida, consulta incidencias y confirma el CSV", async () => {
  render(<Page />);
  await go("Importaciones");
  const file = new File(["referencia,fecha\nEX-1,2026-01-01"], "ventas.csv", { type: "text/csv" });
  fireEvent.change(screen.getByLabelText("Archivo de ventas"), { target: { files: [file] } });
  await screen.findByText("EX-1");
  fireEvent.click(screen.getByRole("button", { name: "Validar archivo" }));
  await screen.findByText("READY");
  fireEvent.click(screen.getByRole("button", { name: "Errores" }));
  await screen.findByText("Fecha inválida");
  expect(screen.getByRole("link", { name: "Descargar CSV completo" }).getAttribute("href")).toContain("/errors/7");
  fireEvent.click(screen.getByRole("button", { name: "Confirmar" }));
  await screen.findByText("COMPLETED");
});

test("genera un reporte XLSX y presenta su descarga", async () => {
  render(<Page />);
  await go("Reportes");
  fireEvent.change(screen.getByLabelText("Formato del reporte"), { target: { value: "xlsx" } });
  fireEvent.change(screen.getByLabelText("Agrupar reporte por"), { target: { value: "branches" } });
  fireEvent.click(screen.getByRole("button", { name: "Generar reporte" }));
  await waitFor(() => expect(screen.getByRole("link", { name: "Descargar" }).getAttribute("href")).toContain("/reports/8"));
  expect(mockFetch).toHaveBeenCalledWith(expect.stringContaining("by=branches&format=xlsx"), expect.objectContaining({ method: "POST" }));
});

test("lector no puede cargar archivos ni administrar la organización", async () => {
  role = "lector";
  render(<Page />);
  const panel = await screen.findByLabelText("Navegación principal");
  expect(within(panel).queryByRole("button", { name: "Usuarios y roles" })).toBeNull();
  await go("Importaciones");
  expect(screen.queryByLabelText("Archivo de ventas")).toBeNull();
});

test("el menú móvil cierra con Escape y devuelve el foco", async () => {
  render(<Page />);
  const menu = await screen.findByRole("button", { name: "Menú" });
  fireEvent.click(menu);
  expect(menu.getAttribute("aria-expanded")).toBe("true");
  fireEvent.keyDown(window, { key: "Escape" });
  expect(menu.getAttribute("aria-expanded")).toBe("false");
  expect(document.activeElement).toBe(menu);
});

test("filtra métricas por fecha y sucursal y restablece la selección", async () => {
  render(<Page />);
  await screen.findByRole("heading", { name: "Resumen comercial" });
  fireEvent.change(screen.getByLabelText("Desde"), { target: { value: "2026-01-01" } });
  fireEvent.change(screen.getByLabelText("Sucursales"), { target: { value: "2" } });
  await waitFor(() => expect(mockFetch).toHaveBeenCalledWith(expect.stringContaining("start=2026-01-01&branches=2"), expect.anything()));
  fireEvent.click(screen.getByLabelText("Restablecer filtros"));
  expect((screen.getByLabelText("Desde") as HTMLInputElement).value).toBe("");
});

test("agrega, edita y elimina una sucursal", async () => {
  vi.stubGlobal("confirm", () => true);
  render(<Page />);
  await go("Sucursales");
  const input = screen.getByRole("textbox", { name: "Nombre" });
  fireEvent.change(input, { target: { value: "Arequipa" } });
  fireEvent.click(screen.getByRole("button", { name: "Agregar" }));
  await waitFor(() => expect(mockFetch).toHaveBeenCalledWith(expect.stringContaining("/catalog/branches?id=0"), expect.objectContaining({ body: expect.stringContaining("Arequipa") })));
  fireEvent.click(screen.getByRole("button", { name: "Editar" }));
  expect((input as HTMLInputElement).value).toBe("Lima");
  fireEvent.click(screen.getByRole("button", { name: "Guardar" }));
  await waitFor(() => expect(mockFetch).toHaveBeenCalledWith(expect.stringContaining("/catalog/branches?id=2"), expect.anything()));
  fireEvent.click(screen.getByRole("button", { name: "Eliminar" }));
  await waitFor(() => expect(mockFetch).toHaveBeenCalledWith(expect.stringContaining("/catalog/branches/2"), expect.objectContaining({ method: "DELETE" })));
});

test("envía cambios de configuración", async () => {
  render(<Page />);
  await go("Configuración");
  fireEvent.change(screen.getByLabelText("Máximo de unidades por venta"), { target: { value: "5000" } });
  fireEvent.click(screen.getByRole("button", { name: "Guardar regla" }));
  await screen.findByText("Regla guardada");
  expect(mockFetch).toHaveBeenCalledWith(expect.stringContaining("/settings?maximum=5000"), expect.objectContaining({ method: "POST" }));
});

test("envía una asignación de rol", async () => {
  render(<Page />);
  await go("Usuarios y roles");
  fireEvent.change(await screen.findByLabelText("Correo registrado"), { target: { value: "editor@datapulse.pe" } });
  fireEvent.change(screen.getByLabelText("Rol de la cuenta"), { target: { value: "editor" } });
  fireEvent.click(screen.getByRole("button", { name: "Asignar rol" }));
  await waitFor(() => expect(mockFetch).toHaveBeenCalledWith(expect.stringContaining("/team?email=editor%40datapulse.pe&role=editor"), expect.objectContaining({ method: "POST" })));
});

test("presenta un error real al calcular el pronóstico", async () => {
  render(<Page />);
  await go("Pronósticos");
  fireEvent.click(await screen.findByRole("button", { name: "Calcular pronóstico" }));
  expect((await screen.findByRole("alert")).textContent).toContain("Historial insuficiente");
});
