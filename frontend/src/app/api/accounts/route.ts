import { type NextRequest, NextResponse } from "next/server"

// Mock account storage
const ACCOUNTS = [
  {
    id: "A001",
    clientId: "C001",
    accountType: "Savings",
    accountStatus: "Active",
    openingDate: "2024-01-15",
    initialDeposit: 5000,
    currency: "SGD",
    branchId: "SG-001",
  },
  {
    id: "A002",
    clientId: "C001",
    accountType: "Checking",
    accountStatus: "Active",
    openingDate: "2024-02-20",
    initialDeposit: 2000,
    currency: "SGD",
    branchId: "SG-001",
  },
]

export async function GET(request: NextRequest) {
  const searchParams = request.nextUrl.searchParams
  const clientId = searchParams.get("clientId")

  const filteredAccounts = clientId ? ACCOUNTS.filter((a) => a.clientId === clientId) : ACCOUNTS

  return NextResponse.json(filteredAccounts)
}

export async function POST(request: NextRequest) {
  try {
    const data = await request.json()

    const accountId = `A${String(ACCOUNTS.length + 1).padStart(3, "0")}`

    const newAccount = {
      id: accountId,
      ...data,
      openingDate: new Date().toISOString().split("T")[0],
    }

    ACCOUNTS.push(newAccount)

    return NextResponse.json(newAccount, { status: 201 })
  } catch (error) {
    console.error("Create account error:", error)
    return NextResponse.json({ error: "Internal server error" }, { status: 500 })
  }
}
