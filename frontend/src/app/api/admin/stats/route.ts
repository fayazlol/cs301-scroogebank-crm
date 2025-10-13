import { NextResponse } from "next/server"

// Mock data - replace with actual database queries
export async function GET() {
  // Simulate database query
  const stats = {
    totalUsers: 12,
    totalAgents: 9,
    totalAdmins: 3,
    recentActivities: 47,
  }

  return NextResponse.json(stats)
}
