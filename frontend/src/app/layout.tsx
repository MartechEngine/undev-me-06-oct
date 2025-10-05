import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import "./globals.css";
import { Providers } from "@/components/providers";
import { Toaster } from "@/components/ui/toaster";
import AuthGate from "@/components/auth/AuthGate";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

const defaultUrl = process.env.VERCEL_URL
  ? `https://${process.env.VERCEL_URL}`
  : 'http://localhost:3000'

export const metadata: Metadata = {
  metadataBase: new URL(defaultUrl),
  title: 'SEO Toolkit - Advanced SEO Management Platform',
  description: 'Comprehensive SEO toolkit for keyword research, content optimization, technical SEO audits, and performance monitoring.',
  keywords: ['SEO', 'keyword research', 'content optimization', 'technical SEO', 'rank tracking', 'competitor analysis'],
  authors: [{ name: 'SEO Toolkit Team' }],
  creator: 'SEO Toolkit',
  publisher: 'SEO Toolkit',
  formatDetection: {
    email: false,
    address: false,
    telephone: false,
  },
  robots: {
    index: false,
    follow: false,
    googleBot: {
      index: false,
      follow: false,
      'max-video-preview': -1,
      'max-image-preview': 'large',
      'max-snippet': -1,
    },
  },
  openGraph: {
    type: 'website',
    locale: 'en_US',
    url: defaultUrl,
    title: 'SEO Toolkit - Advanced SEO Management Platform',
    description: 'Comprehensive SEO toolkit for keyword research, content optimization, technical SEO audits, and performance monitoring.',
    siteName: 'SEO Toolkit',
  },
  twitter: {
    card: 'summary_large_image',
    title: 'SEO Toolkit - Advanced SEO Management Platform',
    description: 'Comprehensive SEO toolkit for keyword research, content optimization, technical SEO audits, and performance monitoring.',
    creator: '@seotoolkit',
  },
  icons: {
    icon: '/favicon.ico',
    shortcut: '/favicon-16x16.png',
    apple: '/apple-touch-icon.png',
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={`${geistSans.variable} ${geistMono.variable}`} suppressHydrationWarning>
      <body className="bg-background text-foreground antialiased" suppressHydrationWarning>
        <Providers>
          <AuthGate>
            {children}
          </AuthGate>
        </Providers>
        <Toaster />
      </body>
    </html>
  );
}
