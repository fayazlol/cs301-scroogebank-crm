"use client"

import { RoleGuard } from "@/components/auth/role-guard"
import { Header } from "@/components/layout/header"
import { Sidebar } from "@/components/layout/sidebar"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { AlertCircle } from "lucide-react"
import { useToast } from "@/hooks/use-toast"
import { apiClient } from "@/lib/api-client"
import { Loader2 } from "lucide-react"
import { useRouter, useSearchParams } from "next/navigation"
import { Suspense, useEffect, useState } from "react"

type ClientFormData = {
    id: string
    agentId: string
    firstName: string
    lastName: string
    dateOfBirth: string
    gender: string
    email: string
    areaCode: string
    phoneNumber: string
    address: string
    city: string
    state: string
    country: string
    postalCode: string
}

// Dummy client data removed - now using real backend API

function EditClientForm() {
    const router = useRouter()
    const searchParams = useSearchParams()
    const { toast } = useToast()
    const [isLoading, setIsLoading] = useState(true)
    const [isSaving, setIsSaving] = useState(false)
    const [error, setError] = useState("")
    const [formData, setFormData] = useState<ClientFormData>({
        id: "",
        agentId: "",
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
    const [originalData, setOriginalData] = useState<ClientFormData | null>(null)

    const clientId = searchParams.get('id')

    const handleChange = (field: keyof ClientFormData, value: string) => {
        if (field === "dateOfBirth") {
            console.log("🟡 [handleChange] dateOfBirth changed:", {
                oldValue: formData.dateOfBirth,
                newValue: value,
                field,
            })
        }
        setFormData((prev) => {
            const updated = { ...prev, [field]: value }
            if (field === "dateOfBirth") {
                console.log("🟡 [handleChange] Updated formData.dateOfBirth:", updated.dateOfBirth)
            }
            return updated
        })
    }

    // Debug: Log formData.dateOfBirth changes
    useEffect(() => {
        console.log("⚪ [useEffect] formData.dateOfBirth changed:", formData.dateOfBirth, "Type:", typeof formData.dateOfBirth)
    }, [formData.dateOfBirth])

    useEffect(() => {
        if (!clientId) {
            toast({
                title: "Error",
                description: "No client ID provided",
                variant: "destructive",
            })
            router.push("/agent/clients")
            return
        }

        // Helper function to map backend response to frontend interface
        const mapBackendClientToFrontend = (backendClient: any): ClientFormData => {
            console.log("🔵 [mapBackendClientToFrontend] Raw backend response:", backendClient)
            console.log("🔵 [mapBackendClientToFrontend] date_of_birth from backend:", backendClient.date_of_birth, "Type:", typeof backendClient.date_of_birth)
            
            // Backend returns date_of_birth as YYYY-MM-DD string (from Pydantic json_encoders)
            // HTML date input needs YYYY-MM-DD format, so use it directly
            let formattedDateOfBirth = ""
            if (backendClient.date_of_birth) {
                try {
                    // Backend returns YYYY-MM-DD format (Pydantic json_encoders)
                    const dateStr = String(backendClient.date_of_birth)
                    console.log("🔵 [mapBackendClientToFrontend] dateStr after String():", dateStr)
                    
                    // Extract just the date part if it includes time (YYYY-MM-DDTHH:mm:ss)
                    const datePart = dateStr.split("T")[0]
                    console.log("🔵 [mapBackendClientToFrontend] datePart after split('T')[0]:", datePart)
                    
                    // Validate it's in YYYY-MM-DD format
                    if (datePart.match(/^\d{4}-\d{2}-\d{2}$/)) {
                        formattedDateOfBirth = datePart
                        console.log("🔵 [mapBackendClientToFrontend] ✅ Matched YYYY-MM-DD format, using:", formattedDateOfBirth)
                    } else {
                        console.log("🔵 [mapBackendClientToFrontend] ⚠️ Did not match YYYY-MM-DD format, trying Date parse")
                        // Try to parse and reformat if needed
                        const date = new Date(dateStr)
                        if (!isNaN(date.getTime())) {
                            formattedDateOfBirth = date.toISOString().split("T")[0]
                            console.log("🔵 [mapBackendClientToFrontend] ✅ Parsed with Date(), formatted to:", formattedDateOfBirth)
                        } else {
                            console.log("🔵 [mapBackendClientToFrontend] ❌ Date parse failed, dateOfBirth will be empty")
                        }
                    }
                } catch (e) {
                    console.error("🔵 [mapBackendClientToFrontend] ❌ Error parsing date_of_birth:", e, backendClient.date_of_birth)
                }
            } else {
                console.log("🔵 [mapBackendClientToFrontend] ⚠️ date_of_birth is falsy/empty")
            }
            
            console.log("🔵 [mapBackendClientToFrontend] Final formattedDateOfBirth:", formattedDateOfBirth)
            
            // Parse phone number to extract area code and phone number
            // Phone numbers are stored in format: +XX YYYYYYYY (with space)
            const parsePhoneNumber = (phone: string): { areaCode: string; phoneNumber: string } => {
                if (!phone) {
                    return { areaCode: "+65", phoneNumber: "" }
                }

                // Phone is stored as "+XX YYYYYYYY" with space
                if (phone.includes(" ")) {
                    const parts = phone.split(" ", 2)
                    if (parts.length === 2) {
                        const areaCode = parts[0].trim() // Should be "+XX"
                        const phoneNumber = parts[1].trim().replace(/\D/g, "") // Remove any non-digits
                        return { areaCode, phoneNumber }
                    }
                }
                
                // Fallback: if no space, try to parse (for backward compatibility with old data)
                // This handles old data that might not have spaces
                if (phone.startsWith("+")) {
                    const digits = phone.substring(1).replace(/\D/g, "")
                    // Try common patterns
                    if (digits.length >= 10) {
                        // Try 2-digit area code (most common for Singapore)
                        if (digits.length >= 10 && digits.length <= 11) {
                            return { areaCode: `+${digits.substring(0, 2)}`, phoneNumber: digits.substring(2) }
                        }
                        // Try 3-digit area code
                        if (digits.length >= 10) {
                            const area3 = digits.substring(0, 3)
                            const number3 = digits.substring(3)
                            if (number3.length >= 7 && number3.length <= 12) {
                                return { areaCode: `+${area3}`, phoneNumber: number3 }
                            }
                        }
                        // Try 1-digit area code
                        if (digits.length >= 8) {
                            const area1 = digits.substring(0, 1)
                            const number1 = digits.substring(1)
                            if (number1.length >= 7 && number1.length <= 14) {
                                return { areaCode: `+${area1}`, phoneNumber: number1 }
                            }
                        }
                    }
                }
                
                // Last resort: return default
                return { areaCode: "+65", phoneNumber: phone.replace(/\D/g, "") }
            }
            
            const { areaCode, phoneNumber } = parsePhoneNumber(backendClient.phone || "")
            
            return {
                id: backendClient.client_id,
                agentId: backendClient.agent_id,
                firstName: backendClient.first_name,
                lastName: backendClient.last_name,
                dateOfBirth: formattedDateOfBirth,
                gender: backendClient.gender,
                email: backendClient.email,
                areaCode: areaCode,
                phoneNumber: phoneNumber,
                address: backendClient.address,
                city: backendClient.city,
                state: backendClient.state,
                country: backendClient.country,
                postalCode: backendClient.postal_code,
            }
        }

        const fetchClient = async () => {
            try {
                setIsLoading(true)
                const response = await apiClient.get(`/api/clients/${clientId}`)

                if (response.error) {
                    if (response.error.includes('404') || response.error.includes('not found')) {
                        throw new Error("Client not found")
                    } else if (response.error.includes('403') || response.error.includes('unauthorized')) {
                        throw new Error("You are not authorized to edit this client")
                    }
                    throw new Error(response.error)
                }

                if (!response.data) {
                    throw new Error("Client not found")
                }

                // Map backend response to frontend interface
                console.log("🟢 [fetchClient] Raw API response.data:", response.data)
                const mappedClient = mapBackendClientToFrontend(response.data)
                console.log("🟢 [fetchClient] Mapped client data:", mappedClient)
                console.log("🟢 [fetchClient] Mapped dateOfBirth:", mappedClient.dateOfBirth, "Type:", typeof mappedClient.dateOfBirth)
                
                setFormData(mappedClient)
                console.log("🟢 [fetchClient] formData set, dateOfBirth should be:", mappedClient.dateOfBirth)
                
                const originalCopy = JSON.parse(JSON.stringify(mappedClient))
                setOriginalData(originalCopy) // Deep copy for change tracking
                console.log("🟢 [fetchClient] originalData set, dateOfBirth:", originalCopy.dateOfBirth)
            } catch (error: any) {
                let errorMessage = "Failed to load client data. Please try again."

                if (error?.message?.includes("not found")) {
                    errorMessage = "Client not found."
                } else if (error?.message?.includes("unauthorized") || error?.message?.includes("authorized")) {
                    errorMessage = "You are not authorized to edit this client."
                } else if (error?.message) {
                    errorMessage = error.message
                }

                toast({
                    title: "Error",
                    description: errorMessage,
                    variant: "destructive",
                })

                // Wait 2 seconds before redirecting so user can see the error
                setTimeout(() => {
                    router.push("/agent/clients")
                }, 2000)
            } finally {
                setIsLoading(false)
            }
        }

        fetchClient()
    }, [clientId, toast, router])

    // Frontend validation function (same as create page)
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
        // Validate date format (should be YYYY-MM-DD from HTML date input)
        if (!/^\d{4}-\d{2}-\d{2}$/.test(formData.dateOfBirth)) {
            return "Date of birth must be in YYYY-MM-DD format"
        }
        const birthDate = new Date(formData.dateOfBirth + "T00:00:00") // Add time to avoid timezone issues
        if (isNaN(birthDate.getTime())) {
            return "Invalid date of birth"
        }
        const today = new Date()
        today.setHours(0, 0, 0, 0) // Reset time to midnight for accurate comparison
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
    // Only includes fields that have changed from the original data
    const mapFrontendClientToBackend = (frontendData: ClientFormData, original: ClientFormData | null) => {
        if (!original) {
            // If no original data, send all fields (shouldn't happen, but fallback)
            const areaCode = frontendData.areaCode.replace(/^\+/, "")
            const phoneNumber = frontendData.phoneNumber.replace(/\D/g, "")
            const phone = `+${areaCode} ${phoneNumber}`
            const dateOfBirth = frontendData.dateOfBirth ? String(frontendData.dateOfBirth).split("T")[0] : ""
            
            return {
                first_name: frontendData.firstName,
                last_name: frontendData.lastName,
                date_of_birth: dateOfBirth,
                gender: frontendData.gender,
                email: frontendData.email,
                phone: phone,
                address: frontendData.address,
                city: frontendData.city,
                state: frontendData.state,
                country: frontendData.country,
                postal_code: frontendData.postalCode,
            }
        }
        
        const updateData: Record<string, any> = {}
        
        // Compare each field and only include if changed
        if (frontendData.firstName !== original.firstName) {
            updateData.first_name = frontendData.firstName
        }
        
        if (frontendData.lastName !== original.lastName) {
            updateData.last_name = frontendData.lastName
        }
        
        // Compare date_of_birth (normalize both to YYYY-MM-DD for comparison)
        // Only include if date actually changed and is not empty
        const currentDate = frontendData.dateOfBirth ? String(frontendData.dateOfBirth).split("T")[0].trim() : ""
        const originalDate = original.dateOfBirth ? String(original.dateOfBirth).split("T")[0].trim() : ""
        
        console.log("🟠 [mapFrontendClientToBackend] Date comparison:", {
            frontendData_dateOfBirth: frontendData.dateOfBirth,
            original_dateOfBirth: original.dateOfBirth,
            currentDate,
            originalDate,
            areEqual: currentDate === originalDate,
            currentIsEmpty: currentDate === "",
        })
        
        // Only send date if:
        // 1. Date changed from original
        // 2. New date is not empty (don't clear existing dates)
        if (currentDate !== originalDate && currentDate !== "") {
            updateData.date_of_birth = currentDate
            console.log("🟠 [mapFrontendClientToBackend] ✅ Including date_of_birth in update:", currentDate)
        } else {
            console.log("🟠 [mapFrontendClientToBackend] ⏭️ Skipping date_of_birth (no change or empty)")
        }
        // If both are empty or same, don't include in update (no change)
        
        if (frontendData.gender !== original.gender) {
            updateData.gender = frontendData.gender
        }
        
        if (frontendData.email !== original.email) {
            updateData.email = frontendData.email
        }
        
        // Compare phone (combine area code and number for comparison)
        const currentAreaCode = frontendData.areaCode.replace(/^\+/, "")
        const currentPhoneNumber = frontendData.phoneNumber.replace(/\D/g, "")
        const currentPhone = `+${currentAreaCode} ${currentPhoneNumber}`
        
        const originalAreaCode = original.areaCode.replace(/^\+/, "")
        const originalPhoneNumber = original.phoneNumber.replace(/\D/g, "")
        const originalPhone = `+${originalAreaCode} ${originalPhoneNumber}`
        
        if (currentPhone !== originalPhone) {
            updateData.phone = currentPhone
        }
        
        if (frontendData.address !== original.address) {
            updateData.address = frontendData.address
        }
        
        if (frontendData.city !== original.city) {
            updateData.city = frontendData.city
        }
        
        if (frontendData.state !== original.state) {
            updateData.state = frontendData.state
        }
        
        if (frontendData.country !== original.country) {
            updateData.country = frontendData.country
        }
        
        if (frontendData.postalCode !== original.postalCode) {
            updateData.postal_code = frontendData.postalCode
        }
        
        return updateData
    }

    const onSubmit = async (e: React.FormEvent) => {
        e.preventDefault()
        if (!clientId) return

        setError("")
        setIsSaving(true)

        try {
            // Frontend validation
            const validationError = validateForm()
            if (validationError) {
                setError(validationError)
                setIsSaving(false)
                return
            }

            console.log("🟣 [onSubmit] Before mapping - formData.dateOfBirth:", formData.dateOfBirth)
            console.log("🟣 [onSubmit] Before mapping - originalData.dateOfBirth:", originalData?.dateOfBirth)
            
            // Map frontend data to backend format (only changed fields)
            const backendData = mapFrontendClientToBackend(formData, originalData)
            
            console.log("🟣 [onSubmit] Backend data to send:", backendData)
            console.log("🟣 [onSubmit] Includes date_of_birth?", 'date_of_birth' in backendData, backendData.date_of_birth)
            
            // If no fields changed, show message and return
            if (Object.keys(backendData).length === 0) {
                console.log("🟣 [onSubmit] ⏭️ No changes detected, returning early")
                toast({
                    title: "No changes",
                    description: "No fields were modified.",
                })
                setIsSaving(false)
                return
            }
            
            const response = await apiClient.put(`/api/clients/${clientId}`, backendData)

            if (response.error) {
                // Extract error message from response (same pattern as create page)
                let errorMessage = response.error
                
                // Handle specific error cases
                if (errorMessage.includes('403') || errorMessage.includes('unauthorized')) {
                    errorMessage = "You are not authorized to edit this client"
                } else if (errorMessage.includes('404') || errorMessage.includes('not found')) {
                    errorMessage = "Client not found"
                }
                
                // Convert backend field names to display-friendly format (same as create page)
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
                setIsSaving(false)
                return
            }

            toast({
                title: "Success",
                description: "Client profile updated successfully.",
            })

            router.push(`/agent/clients`)
        } catch (error: any) {
            // Handle unexpected errors (network errors, etc.)
            let errorMessage = error instanceof Error ? error.message : "An error occurred while updating the client"
            
            // Convert backend field names to display-friendly format (same as create page)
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
            setIsSaving(false)
        }
    }

    if (isLoading) {
        return (
            <RoleGuard requiredRole="agent">
                <div className="flex items-center justify-center min-h-screen">
                    <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
                </div>
            </RoleGuard>
        )
    }

    if (!formData.id) {
        return (
            <RoleGuard requiredRole="agent">
                <div className="flex items-center justify-center min-h-screen">
                    <p className="text-muted-foreground">Client not found</p>
                </div>
            </RoleGuard>
        )
    }

    return (
        <div className="min-h-screen bg-background">
            <Header />
            <div className="flex">
                <Sidebar />
                <div className="container max-w-4xl mx-auto py-8 px-4">
                    <div className="mb-6">
                        <h1 className="text-3xl font-bold">Edit Client Profile</h1>
                        <p className="text-muted-foreground mt-2">
                            Update core personal and contact information for {formData.firstName} {formData.lastName}.
                        </p>
                    </div>

                    <Card>
                        <CardHeader>
                            <CardTitle>Client Information</CardTitle>
                            <CardDescription>Update the client&apos;s personal details, contact information, and address.</CardDescription>
                        </CardHeader>
                        <CardContent>
                            <form onSubmit={onSubmit} className="space-y-6">
                                {error && (
                                    <Alert variant="destructive">
                                        <AlertCircle className="h-4 w-4" />
                                        <AlertDescription>{error}</AlertDescription>
                                    </Alert>
                                )}

                                <div>
                                    <Label htmlFor="id">Client ID</Label>
                                    <Input id="id" value={formData.id} disabled className="bg-muted" />
                                </div>

                                <div className="space-y-4">
                                    <h3 className="text-lg font-semibold">Personal Details</h3>
                                    <div className="grid gap-4 md:grid-cols-2">
                                        <div>
                                            <Label htmlFor="firstName">
                                                First Name <span className="text-destructive">*</span>
                                            </Label>
                                            <Input 
                                                id="firstName" 
                                                value={formData.firstName}
                                                onChange={(e) => handleChange("firstName", e.target.value)}
                                                placeholder="Enter first name" 
                                            />
                                        </div>

                                        <div>
                                            <Label htmlFor="lastName">
                                                Last Name <span className="text-destructive">*</span>
                                            </Label>
                                            <Input 
                                                id="lastName" 
                                                value={formData.lastName}
                                                onChange={(e) => handleChange("lastName", e.target.value)}
                                                placeholder="Enter last name" 
                                            />
                                        </div>

                                        <div>
                                            <Label htmlFor="dateOfBirth">
                                                Date of Birth <span className="text-destructive">*</span>
                                            </Label>
                                            <Input 
                                                id="dateOfBirth" 
                                                type="date" 
                                                value={formData.dateOfBirth || ""}
                                                onChange={(e) => {
                                                    console.log("🔴 [dateOfBirth Input] onChange triggered:", {
                                                        currentValue: formData.dateOfBirth,
                                                        newValue: e.target.value,
                                                        inputValue: e.target.value,
                                                    })
                                                    handleChange("dateOfBirth", e.target.value)
                                                }}
                                                onFocus={(e) => {
                                                    console.log("🔴 [dateOfBirth Input] onFocus:", {
                                                        currentValue: formData.dateOfBirth,
                                                        inputValue: e.target.value,
                                                    })
                                                }}
                                            />
                                            {/* Debug display */}
                                            {process.env.NODE_ENV === 'development' && (
                                                <div className="text-xs text-gray-500 mt-1">
                                                    Debug: formData.dateOfBirth = "{formData.dateOfBirth}" (type: {typeof formData.dateOfBirth})
                                                </div>
                                            )}
                                        </div>

                                        <div>
                                            <Label htmlFor="gender">
                                                Gender <span className="text-destructive">*</span>
                                            </Label>
                                            <Select value={formData.gender} onValueChange={(value) => handleChange("gender", value)}>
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
                                </div>

                                <div className="space-y-4">
                                    <h3 className="text-lg font-semibold">Contact Information</h3>
                                    <div className="grid gap-4 md:grid-cols-2">
                                        <div>
                                            <Label htmlFor="email">
                                                Email <span className="text-destructive">*</span>
                                            </Label>
                                            <Input 
                                                id="email" 
                                                type="email" 
                                                value={formData.email}
                                                onChange={(e) => handleChange("email", e.target.value)}
                                                placeholder="email@example.com" 
                                            />
                                        </div>

                                        <div>
                                            <Label htmlFor="phone">
                                                Phone Number <span className="text-destructive">*</span>
                                            </Label>
                                            <div className="flex gap-2">
                                                <div className="w-24">
                                                    <Input
                                                        id="areaCode"
                                                        type="tel"
                                                        placeholder="+65"
                                                        value={formData.areaCode}
                                                        onChange={(e) => {
                                                            let value = e.target.value
                                                            if (!value.startsWith("+")) {
                                                                value = "+" + value.replace(/\+/g, "")
                                                            }
                                                            value = value.replace(/[^\d+]/g, "")
                                                            handleChange("areaCode", value)
                                                        }}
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
                                                            const value = e.target.value.replace(/\D/g, "")
                                                            handleChange("phoneNumber", value)
                                                        }}
                                                    />
                                                </div>
                                            </div>
                                            <p className="text-xs text-muted-foreground mt-1">
                                                Format: +{formData.areaCode.replace(/^\+/, "")} {formData.phoneNumber || "XXXXXXXX"}
                                            </p>
                                        </div>
                                    </div>
                                </div>

                                <div className="space-y-4">
                                    <h3 className="text-lg font-semibold">Address</h3>
                                    <div className="grid gap-4">
                                        <div>
                                            <Label htmlFor="address">
                                                Street Address <span className="text-destructive">*</span>
                                            </Label>
                                            <Input 
                                                id="address" 
                                                value={formData.address}
                                                onChange={(e) => handleChange("address", e.target.value)}
                                                placeholder="123 Main Street" 
                                            />
                                        </div>

                                        <div className="grid gap-4 md:grid-cols-2">
                                            <div>
                                                <Label htmlFor="city">
                                                    City <span className="text-destructive">*</span>
                                                </Label>
                                                <Input 
                                                    id="city" 
                                                    value={formData.city}
                                                    onChange={(e) => handleChange("city", e.target.value)}
                                                    placeholder="New York" 
                                                />
                                            </div>

                                            <div>
                                                <Label htmlFor="state">
                                                    State <span className="text-destructive">*</span>
                                                </Label>
                                                <Input 
                                                    id="state" 
                                                    value={formData.state}
                                                    onChange={(e) => handleChange("state", e.target.value)}
                                                    placeholder="NY" 
                                                />
                                            </div>

                                            <div>
                                                <Label htmlFor="country">
                                                    Country <span className="text-destructive">*</span>
                                                </Label>
                                                <Input 
                                                    id="country" 
                                                    value={formData.country}
                                                    onChange={(e) => handleChange("country", e.target.value)}
                                                    placeholder="United States" 
                                                />
                                            </div>

                                            <div>
                                                <Label htmlFor="postalCode">
                                                    Postal Code <span className="text-destructive">*</span>
                                                </Label>
                                                <Input 
                                                    id="postalCode" 
                                                    value={formData.postalCode}
                                                    onChange={(e) => handleChange("postalCode", e.target.value)}
                                                    placeholder="10001" 
                                                />
                                            </div>
                                        </div>
                                    </div>
                                </div>

                                <div className="flex gap-4 pt-4">
                                    <Button type="submit" className="cursor-pointer" disabled={isSaving}>
                                        {isSaving && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                                        Save Changes
                                    </Button>
                                    <Button type="button" variant="outline" className="cursor-pointer" onClick={() => router.back()} disabled={isSaving}>
                                        Cancel
                                    </Button>
                                </div>
                            </form>
                        </CardContent>
                    </Card>
                </div>
            </div>
        </div>
    )
}

export default function EditClientPage() {
    return (
        <RoleGuard requiredRole="agent">
            <Suspense fallback={
                <div className="flex items-center justify-center min-h-screen">
                    <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
                </div>
            }>
                <EditClientForm />
            </Suspense>
        </RoleGuard>
    )
}
