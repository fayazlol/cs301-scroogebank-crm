import { type NextRequest, NextResponse } from "next/server"

// Mock user storage - in production, use a database
const mockUsers = [
  {
    id: 1,
    name: "Sarah Johnson",
    email: "sarah.johnson@company.com",
    role: "Admin",
    status: "Active",
  },
  {
    id: 2,
    name: "Michael Chen",
    email: "michael.chen@company.com",
    role: "Agent",
    status: "Active",
  },
  {
    id: 3,
    name: "Emily Rodriguez",
    email: "emily.rodriguez@company.com",
    role: "Agent",
    status: "Disabled",
  },
  {
    id: 4,
    name: "David Thompson",
    email: "david.thompson@company.com",
    role: "Admin",
    status: "Active",
  },
  {
    id: 5,
    name: "Jessica Williams",
    email: "jessica.williams@company.com",
    role: "Agent",
    status: "Active",
  },
  {
    id: 6,
    name: "Robert Martinez",
    email: "robert.martinez@company.com",
    role: "Agent",
    status: "Disabled",
  },
  {
    id: 7,
    name: "Amanda Foster",
    email: "amanda.foster@company.com",
    role: "Admin",
    status: "Active",
  },
  {
    id: 8,
    name: "Christopher Lee",
    email: "christopher.lee@company.com",
    role: "Agent",
    status: "Active",
  },
]

export async function GET(request: NextRequest, { params }: { params: Promise<{ id: string }> }) {
  // Simulate network delay
  await new Promise((resolve) => setTimeout(resolve, 500))

  const { id } = await params
  const user = mockUsers.find((u) => String(u.id) === id)

  if (!user) {
    return NextResponse.json({ error: "User not found" }, { status: 404 })
  }

  return NextResponse.json(user)
}

export async function DELETE(request: NextRequest, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params

  // Prevent deleting root admin
  if (id === "1") {
    return NextResponse.json({ error: "Cannot delete root administrator" }, { status: 403 })
  }

  const user = mockUsers.filter((u) => String(u.id) !== id)
  return NextResponse.json({ success: true })
}

export async function PATCH(request: NextRequest, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params
  const { disabled } = await request.json()

  const userIndex = mockUsers.findIndex((u) => String(u.id) === id)
  if (userIndex === -1) {
    return NextResponse.json({ error: "User not found" }, { status: 404 })
  }

  mockUsers[userIndex].status = disabled
  return NextResponse.json({ success: true })
}