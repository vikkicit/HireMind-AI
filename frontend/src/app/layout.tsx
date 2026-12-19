import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "HireMind AI – Intelligent Recruitment Agent",
  description:
    "Explainable AI recruitment workspace for resume parsing, job description analysis, and candidate matching.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-slate-50 font-sans text-slate-900 antialiased">
        {children}
      </body>
    </html>
  );
}
