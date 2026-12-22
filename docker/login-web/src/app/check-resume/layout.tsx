import type { Metadata } from "next";

export const metadata: Metadata = { title: "Check your Resume | Sigi" };

export default function Layout({ children }: { children: React.ReactNode }) {
  return children;
}
