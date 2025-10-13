import { type NextRequest, NextResponse } from "next/server"

const TRANSACTIONS = [
  {
    id: "T001",
    clientId: "C001",
    accountId: "A001",
    type: "Deposit" as const,
    amount: 5000,
    date: "2024-01-15",
    status: "Completed" as const,
  },
  {
    id: "T002",
    clientId: "C001",
    accountId: "A001",
    type: "Withdrawal" as const,
    amount: 1000,
    date: "2024-01-20",
    status: "Completed" as const,
  },
  {
    id: "T003",
    clientId: "C001",
    accountId: "A001",
    type: "Deposit" as const,
    amount: 2500,
    date: "2024-02-05",
    status: "Completed" as const,
  },
  {
    id: "T004",
    clientId: "C001",
    accountId: "A001",
    type: "Withdrawal" as const,
    amount: 500,
    date: "2024-02-10",
    status: "Completed" as const,
  },
  {
    id: "T005",
    clientId: "C001",
    accountId: "A001",
    type: "Deposit" as const,
    amount: 3000,
    date: "2024-02-15",
    status: "Pending" as const,
  },
  {
    id: "T006",
    clientId: "C001",
    accountId: "A002",
    type: "Deposit" as const,
    amount: 2000,
    date: "2024-02-20",
    status: "Completed" as const,
  },
  {
    id: "T007",
    clientId: "C001",
    accountId: "A002",
    type: "Withdrawal" as const,
    amount: 300,
    date: "2024-02-25",
    status: "Completed" as const,
  },
  {
    id: "T008",
    clientId: "C001",
    accountId: "A001",
    type: "Deposit" as const,
    amount: 7500,
    date: "2024-03-01",
    status: "Completed" as const,
  },
  {
    id: "T009",
    clientId: "C001",
    accountId: "A001",
    type: "Withdrawal" as const,
    amount: 2000,
    date: "2024-03-05",
    status: "Completed" as const,
  },
  {
    id: "T010",
    clientId: "C001",
    accountId: "A002",
    type: "Deposit" as const,
    amount: 1500,
    date: "2024-03-10",
    status: "Completed" as const,
  },
  {
    id: "T011",
    clientId: "C001",
    accountId: "A001",
    type: "Withdrawal" as const,
    amount: 800,
    date: "2024-03-15",
    status: "Failed" as const,
  },
  {
    id: "T012",
    clientId: "C001",
    accountId: "A002",
    type: "Deposit" as const,
    amount: 4200,
    date: "2024-03-20",
    status: "Completed" as const,
  },
  {
    id: "T013",
    clientId: "C001",
    accountId: "A001",
    type: "Withdrawal" as const,
    amount: 1200,
    date: "2024-03-25",
    status: "Completed" as const,
  },
]

export async function GET(request: NextRequest) {
  const searchParams = request.nextUrl.searchParams
  const accountId = searchParams.get("accountId")
  const clientId = searchParams.get("clientId")

  let filteredTransactions = TRANSACTIONS

  if (accountId) {
    filteredTransactions = filteredTransactions.filter((t) => t.accountId === accountId)
  }

  if (clientId) {
    filteredTransactions = filteredTransactions.filter((t) => t.clientId === clientId)
  }

  // Sort by date descending
  filteredTransactions.sort((a, b) => new Date(b.date).getTime() - new Date(a.date).getTime())

  return NextResponse.json(filteredTransactions)
}
