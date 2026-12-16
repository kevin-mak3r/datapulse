import "./globals.css";
export const metadata = {
  title: "DataPulse · Inteligencia comercial",
  description: "Control de ventas, calidad e ingresos",
};
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="es">
      <body>{children}</body>
    </html>
  );
}
