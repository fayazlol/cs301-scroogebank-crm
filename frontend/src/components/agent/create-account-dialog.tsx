"use client"

import type React from "react"

import { useState } from "react"
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { AlertCircle } from "lucide-react"
import { useAuth } from "@/components/auth/auth-provider"
import { createAccount as createAccountApi } from "@/lib/accounts-service"

interface CreateAccountDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  clientId: string
  onSuccess?: () => void
}

export function CreateAccountDialog({ open, onOpenChange, clientId, onSuccess }: CreateAccountDialogProps) {
  const [formData, setFormData] = useState({
    accountType: "",
    accountStatus: "Active",
    initialDeposit: "",
    currency: "SGD",
    branchId: "",
  })
  const [error, setError] = useState("")
  const [loading, setLoading] = useState(false)
  const { token } = useAuth()

  const handleChange = (field: string, value: string) => {
    setFormData((prev) => ({ ...prev, [field]: value }))
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError("")
    setLoading(true)

    try {
      if (!token) {
        throw new Error("You must be signed in to create accounts.")
      }

      if (!formData.accountType) {
        throw new Error("Please select an account type.")
      }

      if (!formData.branchId.trim()) {
        throw new Error("Branch ID is required.")
      }

      const initialDeposit = Number.parseFloat(formData.initialDeposit)
      if (Number.isNaN(initialDeposit) || initialDeposit <= 0) {
        throw new Error("Initial deposit must be a positive amount.")
      }

      await createAccountApi(
        {
          clientId,
          accountType: formData.accountType,
          accountStatus: formData.accountStatus,
          initialDeposit,
          currency: formData.currency,
          branchId: formData.branchId,
        },
        token,
      )

      // Reset form
      setFormData({
        accountType: "",
        accountStatus: "Active",
        initialDeposit: "",
        currency: "SGD",
        branchId: "",
      })

      onOpenChange(false)
      if (onSuccess) onSuccess()
    } catch (err) {
      setError(err instanceof Error ? err.message : "An error occurred")
    } finally {
      setLoading(false)
    }
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Create Account</DialogTitle>
          <DialogDescription>Create a new bank account for this client</DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit} className="space-y-4">
          {error && (
            <Alert variant="destructive">
              <AlertCircle className="h-4 w-4" />
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          )}

          <div className="space-y-2">
            <Label htmlFor="accountType">Account Type *</Label>
            <Select value={formData.accountType} onValueChange={(value) => handleChange("accountType", value)} required>
              <SelectTrigger>
                <SelectValue placeholder="Select account type" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="Savings">Savings</SelectItem>
                <SelectItem value="Checking">Checking</SelectItem>
                <SelectItem value="Business">Business</SelectItem>
              </SelectContent>
            </Select>
          </div>

          <div className="space-y-2">
            <Label htmlFor="accountStatus">Account Status *</Label>
            <Select
              value={formData.accountStatus}
              onValueChange={(value) => handleChange("accountStatus", value)}
              required
            >
              <SelectTrigger>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="Active">Active</SelectItem>
                <SelectItem value="Inactive">Inactive</SelectItem>
                <SelectItem value="Pending">Pending</SelectItem>
              </SelectContent>
            </Select>
          </div>

          <div className="space-y-2">
            <Label htmlFor="initialDeposit">Initial Deposit *</Label>
            <Input
              id="initialDeposit"
              type="number"
              step="0.01"
              value={formData.initialDeposit}
              onChange={(e) => handleChange("initialDeposit", e.target.value)}
              required
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="currency">Currency *</Label>
            <Select value={formData.currency} onValueChange={(value) => handleChange("currency", value)} required>
              <SelectTrigger>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="SGD">SGD - Singapore Dollar</SelectItem>
                <SelectItem value="USD">USD - US Dollar</SelectItem>
                <SelectItem value="EUR">EUR - Euro</SelectItem>
              </SelectContent>
            </Select>
          </div>

          <div className="space-y-2">
            <Label htmlFor="branchId">Branch ID *</Label>
            <Input
              id="branchId"
              value={formData.branchId}
              onChange={(e) => handleChange("branchId", e.target.value)}
              placeholder="e.g., SG-001"
              required
            />
          </div>

          <div className="flex gap-2 justify-end">
            <Button type="button" variant="outline" onClick={() => onOpenChange(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={loading}>
              {loading ? "Creating..." : "Create Account"}
            </Button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  )
}
