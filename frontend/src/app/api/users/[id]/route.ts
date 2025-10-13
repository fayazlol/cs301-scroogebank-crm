import { type NextRequest, NextResponse } from "next/server"

// Mock user storage - in production, use a database
let USERS = [
  {
    id: "1",
    email: "admin@scroogebank.com",
    password: "admin123",
    firstName: "Admin",
    lastName: "User",
    role: "admin",
    disabled: false,
  },
  {
    id: "2",
    email: "agent@scroogebank.com",
    password: "agent123",
    firstName: "John",
    lastName: "Agent",
    role: "agent",
    disabled: false,
  },
]

export async function DELETE(request: NextRequest, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params

  // Prevent deleting root admin
  if (id === "1") {
    return NextResponse.json({ error: "Cannot delete root administrator" }, { status: 403 })
  }

  USERS = USERS.filter((u) => u.id !== id)
  return NextResponse.json({ success: true })
}

export async function PATCH(request: NextRequest, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params
  const { disabled } = await request.json()

  const userIndex = USERS.findIndex((u) => u.id === id)
  if (userIndex === -1) {
    return NextResponse.json({ error: "User not found" }, { status: 404 })
  }

  USERS[userIndex].disabled = disabled
  const { password: _, ...userWithoutPassword } = USERS[userIndex]
  return NextResponse.json(userWithoutPassword)
}
