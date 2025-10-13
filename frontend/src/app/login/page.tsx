import { LoginForm } from "@/components/auth/login-form"

export default function LoginPage() {
  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-slate-50 to-slate-100">
      <div className="w-full max-w-md">
        <div className="text-center mb-8">
          <h1 className="text-3xl font-bold text-foreground mb-2">Scrooge Global Bank</h1>
          <p className="text-muted-foreground">Customer Relationship Management System</p>
        </div>
        <LoginForm />
      </div>
    </div>
  )
}
