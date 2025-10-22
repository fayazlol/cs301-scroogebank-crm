"use client"

import { useEffect, useState } from "react"
import { useParams, useRouter } from "next/navigation"
import { useForm } from "react-hook-form"
import { zodResolver } from "@hookform/resolvers/zod"
import * as z from "zod"
import { Header } from "@/components/layout/header"
import { Sidebar } from "@/components/layout/sidebar"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { useToast } from "@/hooks/use-toast"
import { Loader2 } from "lucide-react"
import { RoleGuard } from "@/components/auth/role-guard"

// Client schema with validation
const clientSchema = z.object({
  id: z.string(),
  firstName: z.string().min(2, "First name must be at least 2 characters"),
  lastName: z.string().min(2, "Last name must be at least 2 characters"),
  dateOfBirth: z.string().min(1, "Date of birth is required"),
  gender: z.enum(["Male", "Female", "Other", "Prefer not to say"]),
  email: z.string().email("Invalid email address"),
  phone: z.string().min(10, "Phone number must be at least 10 characters"),
  address: z.string().min(5, "Address must be at least 5 characters"),
  city: z.string().min(2, "City must be at least 2 characters"),
  state: z.string().min(2, "State must be at least 2 characters"),
  country: z.string().min(2, "Country must be at least 2 characters"),
  postalCode: z.string().min(3, "Postal code must be at least 3 characters"),
})

type ClientFormData = z.infer<typeof clientSchema>

export default function EditClientPage() {
  const params = useParams()
  const router = useRouter()
  const { toast } = useToast()
  const [isLoading, setIsLoading] = useState(true)
  const [isSaving, setIsSaving] = useState(false)
  const [client, setClient] = useState<ClientFormData | null>(null)

  const {
    register,
    handleSubmit,
    setValue,
    watch,
    formState: { errors },
  } = useForm<ClientFormData>({
    resolver: zodResolver(clientSchema),
  })

  const clientId = params.id as string
  const selectedGender = watch("gender")

  // Fetch client data on mount
  useEffect(() => {
    const fetchClient = async () => {
      try {
        setIsLoading(true)
        const response = await fetch(`/api/clients/${clientId}`)

        if (!response.ok) {
          throw new Error("Client not found")
        }

        const data = await response.json()
        setClient(data)

        // Pre-fill form with fetched data
        Object.keys(data).forEach((key) => {
          setValue(key as keyof ClientFormData, data[key])
        })
      } catch (error) {
        toast({
          title: "Error",
          description: "Failed to load client data. Please try again.",
          variant: "destructive",
        })
        router.push("/agent/clients")
      } finally {
        setIsLoading(false)
      }
    }

    fetchClient()
  }, [clientId, setValue, toast, router])

  const onSubmit = async (data: ClientFormData) => {
    try {
      setIsSaving(true)
      const response = await fetch(`/api/clients/${clientId}`, {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(data),
      })

      if (!response.ok) {
        throw new Error("Failed to update client")
      }

      toast({
        title: "Success",
        description: "Client profile updated successfully.",
      })

      router.push(`/agent/clients/${clientId}`)
    } catch (error) {
      toast({
        title: "Error",
        description: "Failed to update client profile. Please try again.",
        variant: "destructive",
      })
    } finally {
      setIsSaving(false)
    }
  }

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
      </div>
    )
  }

  if (!client) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <p className="text-muted-foreground">Client not found</p>
      </div>
    )
  }

  return (
    <RoleGuard requiredRole="agent">
      <div className="min-h-screen bg-background">
      <Header />
      <div className="flex">
          <Sidebar />
          <div className="container max-w-4xl mx-auto py-8 px-4">
            <div className="mb-6">
              <h1 className="text-3xl font-bold">Edit Client Profile</h1>
              <p className="text-muted-foreground mt-2">
                Update core personal and contact information for {client.firstName} {client.lastName}.
              </p>
            </div>

          <Card>
            <CardHeader>
              <CardTitle>Client Information</CardTitle>
              <CardDescription>Update the client's personal details, contact information, and address.</CardDescription>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
                {/* Client ID (Read-only) */}
                <div>
                  <Label htmlFor="id">Client ID</Label>
                  <Input id="id" {...register("id")} disabled className="bg-muted" />
                </div>

                {/* Personal Details Section */}
                <div className="space-y-4">
                  <h3 className="text-lg font-semibold">Personal Details</h3>
                  <div className="grid gap-4 md:grid-cols-2">
                    <div>
                      <Label htmlFor="firstName">
                        First Name <span className="text-destructive">*</span>
                      </Label>
                      <Input id="firstName" {...register("firstName")} placeholder="Enter first name" />
                      {errors.firstName && <p className="text-sm text-destructive mt-1">{errors.firstName.message}</p>}
                    </div>

                    <div>
                      <Label htmlFor="lastName">
                        Last Name <span className="text-destructive">*</span>
                      </Label>
                      <Input id="lastName" {...register("lastName")} placeholder="Enter last name" />
                      {errors.lastName && <p className="text-sm text-destructive mt-1">{errors.lastName.message}</p>}
                    </div>

                    <div>
                      <Label htmlFor="dateOfBirth">
                        Date of Birth <span className="text-destructive">*</span>
                      </Label>
                      <Input id="dateOfBirth" type="date" {...register("dateOfBirth")} />
                      {errors.dateOfBirth && <p className="text-sm text-destructive mt-1">{errors.dateOfBirth.message}</p>}
                    </div>

                    <div>
                      <Label htmlFor="gender">
                        Gender <span className="text-destructive">*</span>
                      </Label>
                      <Select value={selectedGender} onValueChange={(value) => setValue("gender", value as any)}>
                        <SelectTrigger>
                          <SelectValue placeholder="Select gender" />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="Male">Male</SelectItem>
                          <SelectItem value="Female">Female</SelectItem>
                          <SelectItem value="Other">Other</SelectItem>
                          <SelectItem value="Prefer not to say">Prefer not to say</SelectItem>
                        </SelectContent>
                      </Select>
                      {errors.gender && <p className="text-sm text-destructive mt-1">{errors.gender.message}</p>}
                    </div>
                  </div>
                </div>

                {/* Contact Section */}
                <div className="space-y-4">
                  <h3 className="text-lg font-semibold">Contact Information</h3>
                  <div className="grid gap-4 md:grid-cols-2">
                    <div>
                      <Label htmlFor="email">
                        Email <span className="text-destructive">*</span>
                      </Label>
                      <Input id="email" type="email" {...register("email")} placeholder="email@example.com" />
                      {errors.email && <p className="text-sm text-destructive mt-1">{errors.email.message}</p>}
                    </div>

                    <div>
                      <Label htmlFor="phone">
                        Phone Number <span className="text-destructive">*</span>
                      </Label>
                      <Input id="phone" type="tel" {...register("phone")} placeholder="+1 (555) 000-0000" />
                      {errors.phone && <p className="text-sm text-destructive mt-1">{errors.phone.message}</p>}
                    </div>
                  </div>
                </div>

                {/* Address Section */}
                <div className="space-y-4">
                  <h3 className="text-lg font-semibold">Address</h3>
                  <div className="grid gap-4">
                    <div>
                      <Label htmlFor="address">
                        Street Address <span className="text-destructive">*</span>
                      </Label>
                      <Input id="address" {...register("address")} placeholder="123 Main Street" />
                      {errors.address && <p className="text-sm text-destructive mt-1">{errors.address.message}</p>}
                    </div>

                    <div className="grid gap-4 md:grid-cols-2">
                      <div>
                        <Label htmlFor="city">
                          City <span className="text-destructive">*</span>
                        </Label>
                        <Input id="city" {...register("city")} placeholder="New York" />
                        {errors.city && <p className="text-sm text-destructive mt-1">{errors.city.message}</p>}
                      </div>

                      <div>
                        <Label htmlFor="state">
                          State <span className="text-destructive">*</span>
                        </Label>
                        <Input id="state" {...register("state")} placeholder="NY" />
                        {errors.state && <p className="text-sm text-destructive mt-1">{errors.state.message}</p>}
                      </div>

                      <div>
                        <Label htmlFor="country">
                          Country <span className="text-destructive">*</span>
                        </Label>
                        <Input id="country" {...register("country")} placeholder="United States" />
                        {errors.country && <p className="text-sm text-destructive mt-1">{errors.country.message}</p>}
                      </div>

                      <div>
                        <Label htmlFor="postalCode">
                          Postal Code <span className="text-destructive">*</span>
                        </Label>
                        <Input id="postalCode" {...register("postalCode")} placeholder="10001" />
                        {errors.postalCode && <p className="text-sm text-destructive mt-1">{errors.postalCode.message}</p>}
                      </div>
                    </div>
                  </div>
                </div>

                {/* Action Buttons */}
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
    </RoleGuard>
  )
}
