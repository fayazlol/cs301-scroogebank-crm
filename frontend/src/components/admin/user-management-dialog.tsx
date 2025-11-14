"use client"

import type React from "react"

import { useState } from "react"
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { AlertCircle, CheckCircle2 } from "lucide-react"
import { apiClient } from "@/lib/api-client"
import { getUser } from "@/lib/auth"

interface UserManagementDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  onSuccess?: () => void
}

export function UserManagementDialog({ open, onOpenChange, onSuccess }: UserManagementDialogProps) {
  // Backend expects: username, given_name, family_name, email, role
  const [username, setUsername] = useState("")
  const [givenName, setGivenName] = useState("")
  const [familyName, setFamilyName] = useState("")
  const [email, setEmail] = useState("")
  const [role, setRole] = useState<"admin" | "agent">("agent")
  const [error, setError] = useState("")
  const [success, setSuccess] = useState(false)
  const [loading, setLoading] = useState(false)

  // NOTE; THis is to prevent non-root admin having option to create admin user (dont wait for backend to show failure)
  // even if this is somehow compromised, the backend validation will still prevent it.
  const currentUser = typeof window !== "undefined" ? getUser() : null
  const isRootAdmin = currentUser?.username === "RootAdmin"

  const isValidEmail = (value: string) => {
    // simple, fast email check
    return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value)
  }

  const validateForm = (): string | null => {
    if (!username.trim()) return "Username is required"
    // Cognito username rules: 1–128 chars; allowed A–Z a–z 0–9 _ + = , . @ -
    if (!/^[A-Za-z0-9_+=,.@-]{1,128}$/.test(username.trim())) {
      return "Username must be 1–128 chars and only letters, numbers, _ + = , . @ - (no spaces)."
    }
    if (!givenName.trim()) return "First name is required"
    if (!familyName.trim()) return "Last name is required"
    if (!email.trim()) return "Email is required"
    if (!isValidEmail(email.trim())) return "Enter a valid email address"
    if (role !== "agent" && role !== "admin") return "Role must be Agent or Administrator"
    if (role === "admin" && !isRootAdmin) return "Only RootAdmin can create Administrator users"
    return null
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError("")
    setLoading(true)

    try {
      // Client-side validation to save network calls
      const validationError = validateForm()
      if (validationError) {
        setError(validationError)
        return
      }

      // Align payload to backend User model - trim all string fields to prevent trailing/leading spaces
      const response = await apiClient.post("/api/users", {
        username: username.trim(),
        given_name: givenName.trim(),
        family_name: familyName.trim(),
        email: email.trim(),
        role,
      })

      if (response.error) {
        throw new Error(response.error)
      }

      // Show success message
      setSuccess(true)
      
      // Reset form
      setUsername("")
      setGivenName("")
      setFamilyName("")
      setEmail("")
      setRole("agent")

      // Close dialog after showing success message
      setTimeout(() => {
        if (onSuccess) onSuccess()
        onOpenChange(false)
        setSuccess(false)
      }, 3000)
    } catch (err) {
      setError(err instanceof Error ? err.message : "An error occurred")
    } finally {
      setLoading(false)
    }
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-3xl max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Create New User</DialogTitle>
          <DialogDescription>
            Enter the required details. The user will receive an invite email with a temporary password.
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit} className="space-y-4">
          {success && (
            <Alert className="bg-green-50 border-green-200">
              <CheckCircle2 className="h-4 w-4 text-green-600" />
              <AlertDescription className="text-green-800">
                User created successfully! An invite email with a temporary password has been sent.
                The user must change their password on first login.
              </AlertDescription>
            </Alert>
          )}
          {error && (
            <Alert variant="destructive">
              <AlertCircle className="h-4 w-4" />
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          )}

          <div className="space-y-2">
            <Label htmlFor="username">Username</Label>
            <Input id="username" value={username} onChange={(e) => setUsername(e.target.value)} required />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label htmlFor="givenName">First Name</Label>
              <Input id="givenName" value={givenName} onChange={(e) => setGivenName(e.target.value)} required />
            </div>

            <div className="space-y-2">
              <Label htmlFor="familyName">Last Name</Label>
              <Input id="familyName" value={familyName} onChange={(e) => setFamilyName(e.target.value)} required />
            </div>
          </div>

          <div className="space-y-2">
            <Label htmlFor="email">Email</Label>
            <Input id="email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          </div>

          <div className="space-y-2">
            <Label htmlFor="role">Role</Label>
            <Select value={role} onValueChange={(value: "admin" | "agent") => setRole(value)}>
              <SelectTrigger>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="agent">Agent</SelectItem>
                {isRootAdmin && <SelectItem value="admin">Administrator</SelectItem>}
              </SelectContent>
            </Select>
          </div>

          <Button type="submit" className="w-full" disabled={loading}>
            {loading ? "Creating..." : "Create User"}
          </Button>
        </form>
      </DialogContent>
    </Dialog>
  )
}
