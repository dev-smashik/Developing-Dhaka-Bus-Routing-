import type { Metadata } from 'next';
import './globals.css';

export const metadata: Metadata = {
  title: 'Dhaka City Bus Route & Fare Calculator',
  description: 'Find optimal bus routes and calculate fares in Dhaka City using a modern routing algorithm.',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
