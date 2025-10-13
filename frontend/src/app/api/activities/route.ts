import { type NextRequest, NextResponse } from "next/server"

// Mock activity data
const ACTIVITIES = [
  {
    id: "1",
    agentId: "2",
    agentName: "John Agent",
    clientId: "C001",
    action: "Create" as const,
    attribute: "Client Profile",
    beforeValue: "",
    afterValue: "Alice Johnson",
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
    afterValue: "123 Orchard Road",
    dateTime: new Date(Date.now() - 1000 * 60 * 60).toISOString(),
  },
  {
    id: "3",
    agentId: "2",
    agentName: "John Agent",
    clientId: "C001",
    action: "Create" as const,
    attribute: "Account",
    beforeValue: "",
    afterValue: "Savings Account",
    dateTime: new Date(Date.now() - 1000 * 60 * 120).toISOString(),
  },
  {
    id: "4",
    agentId: "2",
    agentName: "John Agent",
    clientId: "C001",
    action: "Read" as const,
    attribute: "Client Profile",
    beforeValue: "",
    afterValue: "",
    dateTime: new Date(Date.now() - 1000 * 60 * 180).toISOString(),
  },
]

export async function GET(request: NextRequest) {
  const searchParams = request.nextUrl.searchParams
  const agentId = searchParams.get("agentId")

  let filteredActivities = ACTIVITIES

  if (agentId) {
    filteredActivities = filteredActivities.filter((a) => a.agentId === agentId)
  }

  // Sort by date descending
  filteredActivities.sort((a, b) => new Date(b.dateTime).getTime() - new Date(a.dateTime).getTime())

  return NextResponse.json(filteredActivities)
}
