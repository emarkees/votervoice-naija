import type { Metadata } from 'next';
import './globals.css';

export const metadata: Metadata = {
  title: 'VoterVoice Naija | Multilingual Civic Information Prototype',
  description:
    'Interactive USSD sandbox simulator and curated voter information prototype in English, Nigerian Pidgin, and Hausa, with PWD assistive guidance.',
  keywords: [
    'AI4Elections',
    'Nigeria Elections',
    'Civic Tech',
    'USSD',
    'Sandbox Demo',
    'English',
    'Hausa',
    'Pidgin',
    'PWD Accessibility',
  ],
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-[#FAFBF9] text-[#0F172A] antialiased">
        {children}
      </body>
    </html>
  );
}
