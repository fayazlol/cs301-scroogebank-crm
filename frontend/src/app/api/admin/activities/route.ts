import { NextResponse } from "next/server"

// Mock activity data - replace with actual database queries
const MOCK_ACTIVITIES = [
  {
    id: "1",
    agentId: "2",
    agentName: "John Agent",
    clientId: "C001",
    action: "Create" as const,
    attribute: "Client Profile",
    beforeValue: "",
    afterValue: "New Client",
    dateTime: new Date(Date.now() - 1000 * 60 * 30).toISOString(),
  },
  {
    id: "2",
    agentId: "2",
    agentName: "John Agent",
    clientId: "C001",
    action: "Update" as const,
    attribute: "Address",
    beforeValue: "123 Old St",
    afterValue: "456 New Ave",
    dateTime: new Date(Date.now() - 1000 * 60 * 60).toISOString(),
  },
  {
    id: "3",
    agentId: "3",
    agentName: "Jane Smith",
    clientId: "C002",
    action: "Create" as const,
    attribute: "Account",
    beforeValue: "",
    afterValue: "Savings Account",
    dateTime: new Date(Date.now() - 1000 * 60 * 120).toISOString(),
  },
]

export async function GET() {
  return NextResponse.json(MOCK_ACTIVITIES)
}
