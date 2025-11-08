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
import { createClient } from "@/lib/clients-service"

interface CreateClientDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  onSuccess?: () => void
}

export function CreateClientDialog({ open, onOpenChange, onSuccess }: CreateClientDialogProps) {
  const [formData, setFormData] = useState({
    firstName: "",
    lastName: "",
    dateOfBirth: "",
    gender: "",
    email: "",
    areaCode: "+65",
    phoneNumber: "",
    address: "",
    city: "",
    state: "",
    country: "Singapore",
    postalCode: "",
  })
  const [error, setError] = useState("")
  const [loading, setLoading] = useState(false)

  const handleChange = (field: string, value: string) => {
    setFormData((prev) => ({ ...prev, [field]: value }))
  }

  // Helper function to map frontend data to backend request format
  const mapFrontendClientToBackend = (frontendData: typeof formData) => {
    // Combine area code and phone number in the correct format: +areacode+phonenumber
    // Remove any existing + from area code and add it at the start
    const areaCode = frontendData.areaCode.replace(/^\+/, "") // Remove leading + if present
    const phoneNumber = frontendData.phoneNumber.replace(/\D/g, "") // Remove any non-digits
    const phone = `+${areaCode}${phoneNumber}` // Format: +areacode+phonenumber
    
    return {
      first_name: frontendData.firstName,
      last_name: frontendData.lastName,
      date_of_birth: frontendData.dateOfBirth,
      gender: frontendData.gender,
      email: frontendData.email,
      phone: phone, // Combined format: +areacode+phonenumber
      address: frontendData.address,
      city: frontendData.city,
      state: frontendData.state,
      country: frontendData.country,
      postal_code: frontendData.postalCode,
    }
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError("")
    setLoading(true)

    try {
      // Validate area code is not empty (should have at least + and one digit)
      if (!formData.areaCode || formData.areaCode.length < 2 || formData.areaCode === "+") {
        setError("Area code is required")
        setLoading(false)
        return
      }

      // Validate phone number is not empty
      if (!formData.phoneNumber || formData.phoneNumber.length === 0) {
        setError("Phone number is required")
        setLoading(false)
        return
      }

      // Map frontend data to backend format
      const backendData = mapFrontendClientToBackend(formData)
      
      // Note: agent_id is automatically extracted from the authenticated token by the backend
      await createClient(backendData)

      // Reset form
      setFormData({
        firstName: "",
        lastName: "",
        dateOfBirth: "",
        gender: "",
        email: "",
        areaCode: "+65",
        phoneNumber: "",
        address: "",
        city: "",
        state: "",
        country: "Singapore",
        postalCode: "",
      })

      onOpenChange(false)
      if (onSuccess) onSuccess()
    } catch (err) {
      let errorMessage = err instanceof Error ? err.message : "An error occurred while creating the client"
      
      // Convert backend field names to display-friendly format
      // e.g., "first_name" -> "First name", "last_name" -> "Last name"
      errorMessage = errorMessage.replace(/first_name/g, "First name")
      errorMessage = errorMessage.replace(/last_name/g, "Last name")
      errorMessage = errorMessage.replace(/date_of_birth/g, "Date of birth")
      errorMessage = errorMessage.replace(/postal_code/g, "Postal code")
      errorMessage = errorMessage.replace(/phone/g, "Phone number")
      errorMessage = errorMessage.replace(/email/g, "Email")
      errorMessage = errorMessage.replace(/address/g, "Address")
      errorMessage = errorMessage.replace(/city/g, "City")
      errorMessage = errorMessage.replace(/state/g, "State")
      errorMessage = errorMessage.replace(/country/g, "Country")
      
      setError(errorMessage)
    } finally {
      setLoading(false)
    }
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Create Client Profile</DialogTitle>
          <DialogDescription>Enter the client's information to create a new profile</DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit} className="space-y-4">
          {error && (
            <Alert variant="destructive">
              <AlertCircle className="h-4 w-4" />
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          )}

          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label htmlFor="firstName">First Name *</Label>
              <Input
                id="firstName"
                value={formData.firstName}
                onChange={(e) => handleChange("firstName", e.target.value)}
                required
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="lastName">Last Name *</Label>
              <Input
                id="lastName"
                value={formData.lastName}
                onChange={(e) => handleChange("lastName", e.target.value)}
                required
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label htmlFor="dateOfBirth">Date of Birth *</Label>
              <Input
                id="dateOfBirth"
                type="date"
                value={formData.dateOfBirth}
                onChange={(e) => handleChange("dateOfBirth", e.target.value)}
                required
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="gender">Gender *</Label>
              <Select value={formData.gender} onValueChange={(value) => handleChange("gender", value)} required>
                <SelectTrigger>
                  <SelectValue placeholder="Select gender" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="Male">Male</SelectItem>
                  <SelectItem value="Female">Female</SelectItem>
                  <SelectItem value="Non-binary">Non-binary</SelectItem>
                  <SelectItem value="Prefer not to say">Prefer not to say</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label htmlFor="email">Email *</Label>
              <Input
                id="email"
                type="email"
                value={formData.email}
                onChange={(e) => handleChange("email", e.target.value)}
                required
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="phone">Phone Number *</Label>
              <div className="flex gap-2">
                <div className="w-24">
                  <Input
                    id="areaCode"
                    type="tel"
                    placeholder="+65"
                    value={formData.areaCode}
                    onChange={(e) => {
                      // Ensure it starts with + and only contains + and digits
                      let value = e.target.value
                      if (!value.startsWith("+")) {
                        value = "+" + value.replace(/\+/g, "")
                      }
                      value = value.replace(/[^\d+]/g, "")
                      handleChange("areaCode", value)
                    }}
                    required
                    className="text-sm"
                  />
                </div>
                <div className="flex-1">
                  <Input
                    id="phoneNumber"
                    type="tel"
                    placeholder="87422551"
                    value={formData.phoneNumber}
                    onChange={(e) => {
                      // Only allow digits
                      const value = e.target.value.replace(/\D/g, "")
                      handleChange("phoneNumber", value)
                    }}
                    required
                  />
                </div>
              </div>
              <p className="text-xs text-muted-foreground">
                Format: +{formData.areaCode.replace(/^\+/, "")}{formData.phoneNumber || "XXXXXXXX"}
              </p>
            </div>
          </div>

          <div className="space-y-2">
            <Label htmlFor="address">Address *</Label>
            <Input
              id="address"
              value={formData.address}
              onChange={(e) => handleChange("address", e.target.value)}
              required
            />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label htmlFor="city">City *</Label>
              <Input id="city" value={formData.city} onChange={(e) => handleChange("city", e.target.value)} required />
            </div>

            <div className="space-y-2">
              <Label htmlFor="state">State *</Label>
              <Input
                id="state"
                value={formData.state}
                onChange={(e) => handleChange("state", e.target.value)}
                required
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label htmlFor="country">Country *</Label>
              <Input
                id="country"
                value={formData.country}
                onChange={(e) => handleChange("country", e.target.value)}
                required
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="postalCode">Postal Code *</Label>
              <Input
                id="postalCode"
                value={formData.postalCode}
                onChange={(e) => handleChange("postalCode", e.target.value)}
                required
              />
            </div>
          </div>

          <div className="flex gap-2 justify-end">
            <Button type="button" variant="outline" onClick={() => onOpenChange(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={loading}>
              {loading ? "Creating..." : "Create Client"}
            </Button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  )
}
