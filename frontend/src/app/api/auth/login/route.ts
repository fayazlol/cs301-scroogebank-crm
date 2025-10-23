//legacy not in use

import { type NextRequest, NextResponse } from "next/server"

// Mock user database - replace with actual database
const MOCK_USERS = [
  {
    id: "1",
    email: "admin@scroogebank.com",
    password: "admin123",
    firstName: "Admin",
    lastName: "User",
    role: "admin",
  },
  {
    id: "2",
    email: "agent@scroogebank.com",
    password: "agent123",
    firstName: "John",
    lastName: "Agent",
    role: "agent",
  },
]

export async function POST(request: NextRequest) {
  try {
    const { email, password } = await request.json()

    // Validate input
    if (!email || !password) {
      return NextResponse.json({ error: "Email and password are required" }, { status: 400 })
    }

    // Find user
    const user = MOCK_USERS.find((u) => u.email === email && u.password === password)

    if (!user) {
      return NextResponse.json({ error: "Invalid email or password" }, { status: 401 })
    }

    // Generate mock token (in production, use JWT)
    const token = `mock-token-${user.id}-${Date.now()}`

    // Return user data without password
    const { password: _, ...userWithoutPassword } = user

    return NextResponse.json({
      user: userWithoutPassword,
      token,
    })
  } catch (error) {
    console.error("Login error:", error)
    return NextResponse.json({ error: "Internal server error" }, { status: 500 })
  }
}
