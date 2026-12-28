import "./globals.css";

export const metadata = { title: "ITU Compass" };

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
