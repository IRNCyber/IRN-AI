import "./globals.css";

export const metadata = {
  title: "IRN-AI",
  description: "Multi-domain AI assistant with RAG + Web Search"
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}

