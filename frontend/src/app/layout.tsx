import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Chiron Wealth Advisory",
  description: "Relationship manager workbench powered by live backend data",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="h-full antialiased">
      <body className="min-h-full flex flex-col">{children}</body>
    </html>
  );
}
