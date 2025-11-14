"use client"

import type React from "react"
import { useMemo, useState } from "react"
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { AlertCircle, Loader2 } from "lucide-react"
import { apiClient } from "@/lib/api-client"
import { getUser } from "@/lib/auth"

export interface EditableUser {
  id?: string
  username: string
  given_name: string
  family_name: string
  email: string
  role: "admin" | "agent" | string
  enabled?: boolean
}

interface UserEditDialogProps {
  open: boolean
  user: EditableUser | null
  onOpenChange: (open: boolean) => void
  onSaved?: () => void
  onDisabled?: () => void
}

export function UserEditDialog({ open, user, onOpenChange, onSaved, onDisabled }: UserEditDialogProps) {
  const [givenName, setGivenName] = useState("")
  const [familyName, setFamilyName] = useState("")
  const [email, setEmail] = useState("")
  const [role, setRole] = useState<"admin" | "agent">("agent")
  const [error, setError] = useState("")
  const [saving, setSaving] = useState(false)
  const [disabling, setDisabling] = useState(false)

  const currentUser = typeof window !== "undefined" ? getUser() : null
  const isRootAdmin = currentUser?.username === "RootAdmin"

  const username = user?.username ?? ""
  const isDisabled = user?.enabled === false
  const isTargetUserAdmin = user?.role?.toLowerCase() === "admin"
  const canEditAdmin = isRootAdmin || !isTargetUserAdmin

  useMemo(() => {
    if (user) {
      setGivenName(user.given_name || "")
      setFamilyName(user.family_name || "")
      setEmail(user.email || "")
      setRole((user.role as "admin" | "agent") || "agent")
    }
  }, [user])

  const isValidEmail = (value: string) => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value)

  const validateForm = (): string | null => {
    if (!username) return "Missing username"
    if (!givenName.trim()) return "First name is required"
    if (!familyName.trim()) return "Last name is required"
    if (!email.trim()) return "Email is required"
    if (!isValidEmail(email.trim())) return "Enter a valid email address"
    if (role !== "agent" && role !== "admin") return "Role must be Agent or Administrator"
    if (role === "admin" && !isRootAdmin) return "Only RootAdmin can assign Administrator role"
    return null
  }

  const buildUpdatePayload = () => {
    const payload: Record<string, string> = {}
    if (user) {
      // Trim all string fields before comparing and sending to prevent trailing/leading spaces
      const trimmedGivenName = givenName.trim()
      const trimmedFamilyName = familyName.trim()
      const trimmedEmail = email.trim()
      
      if (trimmedGivenName !== user.given_name) payload.given_name = trimmedGivenName
      if (trimmedFamilyName !== user.family_name) payload.family_name = trimmedFamilyName
      if (trimmedEmail !== user.email) payload.email = trimmedEmail
      if (role !== user.role) payload.role = role
    }
    return payload
  }

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault()
    setError("")
    const validation = validateForm()
    if (validation) {
      setError(validation)
      return
    }
    const update = buildUpdatePayload()
    if (Object.keys(update).length === 0) {
      onOpenChange(false)
      return
    }
    try {
      setSaving(true)
      const response = await apiClient.put(`/api/users/${encodeURIComponent(username)}`, update)
      if (response.error) throw new Error(response.error)
      if (onSaved) onSaved()
      onOpenChange(false)
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update user")
    } finally {
      setSaving(false)
    }
  }

  const handleDisable = async () => {
    if (!username) return
    setError("")
    try {
      setDisabling(true)
      const response = await apiClient.delete(`/api/users/${encodeURIComponent(username)}`)
      if (response.error) throw new Error(response.error)
      if (onDisabled) onDisabled()
      onOpenChange(false)
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to disable user")
    } finally {
      setDisabling(false)
    }
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-3xl max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Edit User</DialogTitle>
          <DialogDescription>Update user details or take administrative actions.</DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSave} className="space-y-4">
          {error && (
            <Alert variant="destructive">
              <AlertCircle className="h-4 w-4" />
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          )}

          <div className="space-y-2">
            <Label htmlFor="username">Username</Label>
            <Input id="username" value={username} disabled className="bg-muted" />
          </div>

           {isDisabled && (
             <Alert variant="destructive">
               <AlertCircle className="h-4 w-4" />
               <AlertDescription>
                 This user account is disabled and cannot be modified.
               </AlertDescription>
             </Alert>
           )}
           {isTargetUserAdmin && !isRootAdmin && (
             <Alert variant="destructive">
               <AlertCircle className="h-4 w-4" />
               <AlertDescription>
                 Only RootAdmin can edit or disable administrator users.
               </AlertDescription>
             </Alert>
           )}

           <div className="grid grid-cols-2 gap-4">
             <div className="space-y-2">
               <Label htmlFor="givenName">First Name</Label>
               <Input 
                 id="givenName" 
                 value={givenName} 
                 onChange={(e) => setGivenName(e.target.value)} 
                 required 
                 disabled={username === "RootAdmin" || isDisabled || !canEditAdmin}
                 className={(username === "RootAdmin" || isDisabled || !canEditAdmin) ? "bg-muted" : ""}
               />
             </div>
             <div className="space-y-2">
               <Label htmlFor="familyName">Last Name</Label>
               <Input 
                 id="familyName" 
                 value={familyName} 
                 onChange={(e) => setFamilyName(e.target.value)} 
                 required 
                 disabled={username === "RootAdmin" || isDisabled || !canEditAdmin}
                 className={(username === "RootAdmin" || isDisabled || !canEditAdmin) ? "bg-muted" : ""}
               />
             </div>
           </div>

           <div className="space-y-2">
             <Label htmlFor="email">Email</Label>
             <Input 
               id="email" 
               type="email" 
               value={email} 
               onChange={(e) => setEmail(e.target.value)} 
               required 
               disabled={username === "RootAdmin" || isDisabled}
               className={(username === "RootAdmin" || isDisabled) ? "bg-muted" : ""}
             />
             {username === "RootAdmin" && (
               <Alert variant="destructive" className="mt-2">
                 <AlertCircle className="h-4 w-4" />
                 <AlertDescription>
                   RootAdmin account cannot be modified for security reasons.
                 </AlertDescription>
               </Alert>
             )}
           </div>

           <div className="space-y-2">
             <Label htmlFor="role">Role</Label>
             <Select 
               value={role} 
               onValueChange={(value: "admin" | "agent") => setRole(value)}
               disabled={username === "RootAdmin" || isDisabled || !canEditAdmin}
             >
               <SelectTrigger className={(username === "RootAdmin" || isDisabled || !canEditAdmin) ? "bg-muted" : ""}>
                 <SelectValue />
               </SelectTrigger>
               <SelectContent>
                 <SelectItem value="agent">Agent</SelectItem>
                 {isRootAdmin && <SelectItem value="admin">Administrator</SelectItem>}
               </SelectContent>
             </Select>
           </div>

           <div className="flex gap-3 pt-2">
             <Button 
               type="submit" 
               disabled={saving || username === "RootAdmin" || isDisabled || !canEditAdmin} 
               className="cursor-pointer"
             >
               {saving && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
               Save
             </Button>
             <Button type="button" variant="outline" onClick={() => onOpenChange(false)} className="cursor-pointer">
               Cancel
             </Button>
             {username !== "RootAdmin" && canEditAdmin && (
               <Button 
                 type="button" 
                 variant="destructive" 
                 onClick={handleDisable} 
                 disabled={disabling || isDisabled} 
                 className="cursor-pointer ml-auto"
               >
                 {disabling && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                 {isDisabled ? "Disabled" : "Disable"}
               </Button>
             )}
           </div>
        </form>
      </DialogContent>
    </Dialog>
  )
}


