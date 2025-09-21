import '../styles/globals.css';

export const metadata = {
  title: "Python Web Terminal",
  description: "Terminal UI powered by Flask backend",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="bg-black text-green-400 font-mono">
        {children}
      </body>
    </html>
  );
}
