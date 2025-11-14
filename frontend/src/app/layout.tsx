import type React from "react"
import type { Metadata } from "next"
import { Inter } from "next/font/google"
import "./globals.css"
import { AuthProvider } from "@/components/auth/auth-provider"
import { ChatbotWidget } from "@/components/chatbot/chatbot-widget"

const inter = Inter({ subsets: ["latin"] })

export const metadata: Metadata = {
  title: "Scrooge Global Bank - CRM System",
  description: "Customer Relationship Management System for Scrooge Global Bank",
    generator: 'v0.app'
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en">
      <head>
        <script
          dangerouslySetInnerHTML={{
            __html: `
              // Fix for stuck pointer-events: none on body in Next.js 14
              if (typeof window !== 'undefined') {
                function fixPointerEvents() {
                  const body = document.body;
                  if (!body) return;
                  
                  // Check if any dialogs or dropdowns are actually open
                  const openDialogs = document.querySelectorAll('[data-radix-dialog-content][data-state="open"]');
                  const openDropdowns = document.querySelectorAll('[data-radix-dropdown-menu-content][data-state="open"]');
                  
                  // If body has pointer-events: none but no components are open, fix it
                  if (body.style.pointerEvents === 'none' && openDialogs.length === 0 && openDropdowns.length === 0) {
                    body.style.pointerEvents = 'auto';
                    body.removeAttribute('data-scroll-locked');
                  }
                }
                
                const observer = new MutationObserver(fixPointerEvents);
                
                // Start observing when DOM is ready
                if (document.body) {
                  observer.observe(document.body, {
                    attributes: true,
                    attributeFilter: ['style', 'data-scroll-locked']
                  });
                  // Initial check
                  fixPointerEvents();
                } else {
                  document.addEventListener('DOMContentLoaded', () => {
                    observer.observe(document.body, {
                      attributes: true,
                      attributeFilter: ['style', 'data-scroll-locked']
                    });
                    fixPointerEvents();
                  });
                }
                
                // Also check periodically as a fallback
                setInterval(fixPointerEvents, 100);
              }
            `,
          }}
        />
      </head>
      <body className={inter.className}>
        <AuthProvider>
          {children}
          <ChatbotWidget />
        </AuthProvider>
      </body>
    </html>
  )
}
