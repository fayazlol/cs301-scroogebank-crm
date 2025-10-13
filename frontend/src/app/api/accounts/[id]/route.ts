import { type NextRequest, NextResponse } from "next/server"

// Mock account storage
let ACCOUNTS = [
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

export async function GET(request: NextRequest, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params
  const account = ACCOUNTS.find((a) => a.id === id)

  if (!account) {
    return NextResponse.json({ error: "Account not found" }, { status: 404 })
  }

  return NextResponse.json(account)
}

export async function DELETE(request: NextRequest, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params
  ACCOUNTS = ACCOUNTS.filter((a) => a.id !== id)
  return NextResponse.json({ success: true })
}
