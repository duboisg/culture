import type { Metadata } from "next";
import "./styles.css";

export const metadata: Metadata = {
  title: "Culture Montreal",
  description: "Des evenements montrealais, directement depuis leurs sources officielles.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="fr">
      <body>{children}</body>
    </html>
  );
}

