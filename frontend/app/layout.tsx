import type { Metadata } from "next";
import "./globals.css";
import MetaPixelConsent from "./MetaPixelConsent";

export const metadata: Metadata = {
  title: "KPS POINT AI Studio",
  description: "Your all-in-one AI Studio for chat, image, video and music generation.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>
        {children}
        <MetaPixelConsent />
      </body>
    </html>
  );
}
