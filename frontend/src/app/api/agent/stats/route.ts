import { type NextRequest, NextResponse } from "next/server"

export async function GET(request: NextRequest) {
  const searchParams = request.nextUrl.searchParams
  const agentId = searchParams.get("agentId")

  // Mock data - replace with actual database queries
  const stats = {
    totalClients: 5,
    totalAccounts: 8,
    pendingVerifications: 2,
    recentActivities: 12,
  }

  return NextResponse.json(stats)
}
