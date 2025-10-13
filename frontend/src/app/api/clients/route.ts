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

export async function GET(request: NextRequest) {
  const searchParams = request.nextUrl.searchParams
  const agentId = searchParams.get("agentId")

  // Filter by agent if provided
  const filteredClients = agentId ? CLIENTS.filter((c) => c.agentId === agentId) : CLIENTS

  return NextResponse.json(filteredClients)
}

export async function POST(request: NextRequest) {
  try {
    const data = await request.json()

    // Generate client ID
    const clientId = `C${String(CLIENTS.length + 1).padStart(3, "0")}`

    const newClient = {
      id: clientId,
      ...data,
      verificationStatus: "Pending" as const,
      accountCount: 0,
    }

    CLIENTS.push(newClient)

    return NextResponse.json(newClient, { status: 201 })
  } catch (error) {
    console.error("Create client error:", error)
    return NextResponse.json({ error: "Internal server error" }, { status: 500 })
  }
}
