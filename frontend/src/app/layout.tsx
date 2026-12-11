import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "PrepAI — Competency & Employability Intelligence",
  description: "B2B university employability intelligence platform (Data Analyst MVP).",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="min-h-screen antialiased">{children}</body>
    </html>
  );
}
