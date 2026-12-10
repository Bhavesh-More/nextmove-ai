import type { Metadata } from "next";
import { Bricolage_Grotesque, Inter, Roboto_Mono } from "next/font/google";
import { AuthProvider } from "@/lib/auth/provider";
import "./globals.css";

// Display type is for headlines >= 40px only (see DESIGN.md).
const display = Bricolage_Grotesque({ variable: "--nm-font-display", subsets: ["latin"], weight: "800" });
const body = Inter({ variable: "--nm-font-body", subsets: ["latin"] });
const mono = Roboto_Mono({ variable: "--nm-font-mono", subsets: ["latin"], weight: "400" });

export const metadata: Metadata = {
  title: "NextMove AI",
  description: "An AI career companion that finds, explains and helps you apply to the jobs that fit you.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${display.variable} ${body.variable} ${mono.variable} h-full antialiased`}>
      <body className="min-h-full flex flex-col">
        <AuthProvider>{children}</AuthProvider>
      </body>
    </html>
  );
}
