import type { Metadata } from "next";
import { Inter, Nunito } from "next/font/google";
import "./globals.css";

const sans = Inter({ variable: "--font-sans", subsets: ["latin"] });
// Rounded geometric face for the "Sigi" wordmark.
const brand = Nunito({ variable: "--font-brand", subsets: ["latin"], weight: ["700", "800"] });

export const metadata: Metadata = {
  title: "Sigi | Login",
  description: "Masuk ke Sigi untuk absensi, cuti, gaji, dan rekrutmen.",
  icons: { icon: "/assets/sentra_ats/images/favicon.png" },
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="id">
      <body className={`${sans.variable} ${brand.variable} font-sans antialiased`}>{children}</body>
    </html>
  );
}
