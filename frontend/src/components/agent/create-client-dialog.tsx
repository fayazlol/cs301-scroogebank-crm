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

  // Frontend validation function
  const validateForm = (): string | null => {
    // First Name validation
    if (!formData.firstName || formData.firstName.trim().length === 0) {
      return "First name is required"
    }
    if (formData.firstName.trim().length < 2) {
      return "First name should have at least 2 characters"
    }
    if (formData.firstName.length > 50) {
      return "First name should have at most 50 characters"
    }
    if (!/^[A-Za-z\s]+$/.test(formData.firstName)) {
      return "First name must contain only alphabetic characters and spaces"
    }

    // Last Name validation
    if (!formData.lastName || formData.lastName.trim().length === 0) {
      return "Last name is required"
    }
    if (formData.lastName.trim().length < 2) {
      return "Last name should have at least 2 characters"
    }
    if (formData.lastName.length > 50) {
      return "Last name should have at most 50 characters"
    }
    if (!/^[A-Za-z\s]+$/.test(formData.lastName)) {
      return "Last name must contain only alphabetic characters and spaces"
    }

    // Date of Birth validation
    if (!formData.dateOfBirth) {
      return "Date of birth is required"
    }
    const birthDate = new Date(formData.dateOfBirth)
    const today = new Date()
    if (birthDate >= today) {
      return "Date of birth must be in the past"
    }
    const age = today.getFullYear() - birthDate.getFullYear() - 
                (today.getMonth() < birthDate.getMonth() || 
                 (today.getMonth() === birthDate.getMonth() && today.getDate() < birthDate.getDate()) ? 1 : 0)
    if (age < 18) {
      return "Age must be at least 18 years"
    }
    if (age > 100) {
      return "Age must be at most 100 years"
    }

    // Gender validation
    if (!formData.gender) {
      return "Gender is required"
    }

    // Email validation
    if (!formData.email || formData.email.trim().length === 0) {
      return "Email is required"
    }
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
    if (!emailRegex.test(formData.email)) {
      return "Email must be a valid email address"
    }

    // Area Code validation
    if (!formData.areaCode || formData.areaCode.length < 2 || formData.areaCode === "+") {
      return "Area code is required"
    }

    // Phone Number validation
    if (!formData.phoneNumber || formData.phoneNumber.length === 0) {
      return "Phone number is required"
    }
    // Validate phone number format (ignore spaces during validation)
    const areaCodeDigits = formData.areaCode.replace(/^\+/, "").replace(/\D/g, "")
    const phoneNumberDigits = formData.phoneNumber.replace(/\D/g, "")
    const combinedPhone = `+${areaCodeDigits}${phoneNumberDigits}`
    if (!/^\+\d{10,15}$/.test(combinedPhone)) {
      return "Phone number must be in format +1234567890 with 10-15 digits after +"
    }

    // Address validation
    if (!formData.address || formData.address.trim().length === 0) {
      return "Address is required"
    }
    if (formData.address.trim().length < 5) {
      return "Address should have at least 5 characters"
    }
    if (formData.address.length > 100) {
      return "Address should have at most 100 characters"
    }

    // City validation
    if (!formData.city || formData.city.trim().length === 0) {
      return "City is required"
    }
    if (formData.city.trim().length < 2) {
      return "City should have at least 2 characters"
    }
    if (formData.city.length > 50) {
      return "City should have at most 50 characters"
    }

    // State validation
    if (!formData.state || formData.state.trim().length === 0) {
      return "State is required"
    }
    if (formData.state.trim().length < 2) {
      return "State should have at least 2 characters"
    }
    if (formData.state.length > 50) {
      return "State should have at most 50 characters"
    }

    // Country validation
    if (!formData.country || formData.country.trim().length === 0) {
      return "Country is required"
    }
    if (formData.country.trim().length < 2) {
      return "Country should have at least 2 characters"
    }
    if (formData.country.length > 50) {
      return "Country should have at most 50 characters"
    }

    // Postal Code validation
    if (!formData.postalCode || formData.postalCode.trim().length === 0) {
      return "Postal code is required"
    }
    if (formData.postalCode.length < 4) {
      return "Postal code should have at least 4 characters"
    }
    if (formData.postalCode.length > 10) {
      return "Postal code should have at most 10 characters"
    }

    return null // No validation errors
  }

  // Helper function to map frontend data to backend request format
  const mapFrontendClientToBackend = (frontendData: typeof formData) => {
    // Combine area code and phone number in the correct format: +XX YYYYYYYY (with space)
    // Remove any existing + from area code and add it at the start
    const areaCode = frontendData.areaCode.replace(/^\+/, "") // Remove leading + if present
    const phoneNumber = frontendData.phoneNumber.replace(/\D/g, "") // Remove any non-digits
    const phone = `+${areaCode} ${phoneNumber}` // Format: +XX YYYYYYYY with space
    
    return {
      first_name: frontendData.firstName,
      last_name: frontendData.lastName,
      date_of_birth: frontendData.dateOfBirth,
      gender: frontendData.gender,
      email: frontendData.email,
      phone: phone, // Combined format: +XX YYYYYYYY with space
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
      // Frontend validation
      const validationError = validateForm()
      if (validationError) {
        setError(validationError)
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
                Format: +{formData.areaCode.replace(/^\+/, "")} {formData.phoneNumber || "XXXXXXXX"}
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
