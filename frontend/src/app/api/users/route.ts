import { type NextRequest, NextResponse } from "next/server"

// Mock user storage - replace with actual database
const USERS = [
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

export async function GET() {
  const usersWithoutPasswords = USERS.map(({ password, ...user }) => user)
  return NextResponse.json(usersWithoutPasswords)
}

export async function POST(request: NextRequest) {
  try {
    const { firstName, lastName, email, role, password } = await request.json()

    // Validate input
    if (!firstName || !lastName || !email || !role || !password) {
      return NextResponse.json({ error: "All fields are required" }, { status: 400 })
    }

    // Check if email already exists
    if (USERS.find((u) => u.email === email)) {
      return NextResponse.json({ error: "Email already exists" }, { status: 400 })
    }

    // Create new user
    const newUser = {
      id: String(USERS.length + 1),
      firstName,
      lastName,
      email,
      role,
      password,
      disabled: false,
    }

    USERS.push(newUser)

    const { password: _, ...userWithoutPassword } = newUser
    return NextResponse.json(userWithoutPassword, { status: 201 })
  } catch (error) {
    console.error("Create user error:", error)
    return NextResponse.json({ error: "Internal server error" }, { status: 500 })
  }
}
