import { type NextRequest, NextResponse } from "next/server"

// Mock client storage
const CLIENTS = [
  {
    id: "C001",
    agentId: "2",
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
]

export async function POST(request: NextRequest, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params
  const { status } = await request.json()

  const client = CLIENTS.find((c) => c.id === id)
  if (!client) {
    return NextResponse.json({ error: "Client not found" }, { status: 404 })
  }

  client.verificationStatus = status
  return NextResponse.json(client)
}
