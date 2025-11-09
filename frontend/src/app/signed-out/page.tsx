import Link from 'next/link'
import React from 'react'

export const metadata = {
  title: 'Signed out',
}

export default function SignedOutPage() {
  return (
    <main style={{ display: 'flex', justifyContent: 'center', padding: '3rem' }}>
      <div style={{ maxWidth: 760, width: '100%' }}>
        <div style={{ background: '#fff', border: '1px solid #e6e6e6', borderRadius: 8, padding: '1.5rem', boxShadow: '0 1px 2px rgba(16,24,40,0.03)' }}>
          <h1 style={{ marginTop: 0 }}>You're signed out</h1>
          <p>You've successfully signed out of the application. To sign in again, click the button below.</p>
          <p>
            <Link href="/login" style={{ textDecoration: 'none' }}>
              <span style={{ display: 'inline-block', padding: '0.6rem 1rem', background: '#0b69ff', color: '#fff', borderRadius: 6 }}>Sign in</span>
            </Link>
          </p>
          <footer style={{ marginTop: '1.25rem', fontSize: '0.95rem', color: '#666' }}>
            If you still see your account after signing out, please close your browser and try again, or clear cookies for this site.
          </footer>
        </div>
      </div>
    </main>
  )
}
