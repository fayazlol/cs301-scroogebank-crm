import { type NextRequest, NextResponse } from "next/server"

// Mock client storage
let CLIENTS = [
  {
    id: "C001",
    agentId: "1",
    firstName: "Alice",
    lastName: "Johnson",
    dateOfBirth: "1990-05-15",
    gender: "Female",
    email: "alice.johnson@email.com",
    phoneNumber: "+6591234567",
    address: "123 Orchard Road",
    city: "Singapore",
    state: "Central",
    country: "Singapore",
    postalCode: "238858",
    verificationStatus: "Verified" as const,
    accountCount: 2,
  },
  {
    id: "C002",
    agentId: "2",
    firstName: "Bob",
    lastName: "James",
    dateOfBirth: "1998-02-16",
    gender: "Male",
    email: "bob.james@email.com",
    phoneNumber: "+6591234567",
    address: "123 Orchard Road",
    city: "Singapore",
    state: "Central",
    country: "Singapore",
    postalCode: "238858",
    verificationStatus: "Pending" as const,
    accountCount: 2,
  },
]

export async function GET(request: NextRequest, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params
  const client = CLIENTS.find((c) => c.id === id)

  if (!client) {
    return NextResponse.json({ error: "Client not found" }, { status: 404 })
  }

  return NextResponse.json(client)
}

export async function DELETE(request: NextRequest, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params
  CLIENTS = CLIENTS.filter((c) => c.id !== id)
  return NextResponse.json({ success: true })
}
