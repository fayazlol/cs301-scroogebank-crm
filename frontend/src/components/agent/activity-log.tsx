"use client"

import { Badge } from "@/components/ui/badge"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { ScrollArea } from "@/components/ui/scroll-area"
import { activityService, UserActivity } from "@/lib/activity-service"
import { getUser } from "@/lib/auth"
import { fetchClientsForAgent } from "@/lib/clients-service"
import { formatDistanceToNow } from "date-fns"
import { Loader2 } from "lucide-react"
import { useEffect, useState } from "react"

/**
 * Helper function to format the activity into a concise, human-readable sentence
 * focused on client-level CRUD actions from agent's perspective.
 */
function formatActivityMessage(activity: UserActivity, clientName?: string): string {
  const { activity_type, client_id, attributes_changed } = activity
  const clientDisplay = clientName || client_id

  switch (activity_type) {
    case "CREATE":
      return `Created profile for ${clientDisplay}`
    case "UPDATE":
      if (attributes_changed) {
        const changedFields = Object.keys(attributes_changed)
          .map(field => field.replace(/_/g, ' '))
          .join(', ')
        return `Updated ${changedFields} for ${clientDisplay}`
      }
      return `Updated profile for ${clientDisplay}`
    case "DELETE":
      return `Deleted profile for ${clientDisplay}`
    case "READ":
      return `Viewed profile for ${clientDisplay}`
    default:
      return `Performed action on ${clientDisplay}`
  }
}

/**
 * Get detailed attribute changes for tooltip or expansion
 */
function getDetailedChanges(attributes_changed?: Record<string, { before: string; after: string }>): string[] {
  if (!attributes_changed) return []

  return Object.entries(attributes_changed).map(([field, change]) => {
    const fieldName = field.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())
    return `${fieldName}: "${change.before}" → "${change.after}"`
  })
}

export function ActivityLog() {
  const [activities, setActivities] = useState<UserActivity[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [clientNames, setClientNames] = useState<Map<string, string>>(new Map())

  useEffect(() => {
    fetchActivities()
  }, [])

  const fetchActivities = async () => {
    try {
      setLoading(true)
      setError(null)

      // Get current user
      const user = getUser()
      if (!user) {
        setError("User not authenticated")
        setLoading(false)
        return
      }

      // Fetch activities and clients in parallel
      const [activityResponse, clients] = await Promise.all([
        activityService.getActivitiesForUser(user.id, 50),
        fetchClientsForAgent()
      ])

      // Build client name map
      const nameMap = new Map<string, string>()
      clients.forEach(client => {
        nameMap.set(client.id, `${client.firstName} ${client.lastName}`)
      })
      setClientNames(nameMap)
      setActivities(activityResponse.activities)
    } catch (err) {
      console.error("Failed to fetch activities:", err)
      setError("Failed to load activities")
    } finally {
      setLoading(false)
    }
  }

  const getActionColor = (action: string) => {
    switch (action) {
      case "CREATE":
        return "bg-green-500/10 text-green-700 dark:text-green-400 border border-green-500/20"
      case "UPDATE":
        return "bg-blue-500/10 text-blue-700 dark:text-blue-400 border border-blue-500/20"
      case "DELETE":
        return "bg-red-500/10 text-red-700 dark:text-red-400 border border-red-500/20"
      case "READ":
        return "bg-purple-500/10 text-purple-700 dark:text-purple-400 border border-purple-500/20"
      default:
        return "bg-gray-500/10 text-gray-700 dark:text-gray-400 border border-gray-500/20"
    }
  }

  return (
    <Card className="shadow-lg">
      <CardHeader>
        <CardTitle className="text-xl font-semibold">Recent Activity</CardTitle>
        <CardDescription>A log of your recent actions across all client profiles.</CardDescription>
      </CardHeader>
      <CardContent className="p-0">
        <ScrollArea className="h-[400px] p-4 sm:p-6">
          {loading ? (
            <div className="flex items-center justify-center py-8">
              <Loader2 className="h-6 w-6 animate-spin text-primary" />
              <span className="ml-2 text-muted-foreground">Loading activities...</span>
            </div>
          ) : error ? (
            <div className="text-center text-red-500 py-8">{error}</div>
          ) : activities.length === 0 ? (
            <div className="text-center text-muted-foreground py-8">No activities recorded yet.</div>
          ) : (
            <div className="space-y-6">
              {activities.map((activity) => {
                const detailedChanges = getDetailedChanges(activity.attributes_changed)
                const timestamp = activity.date_time || new Date(activity.timestamp * 1000).toISOString()
                const clientName = clientNames.get(activity.client_id)

                return (
                  <div key={activity.activity_id} className="flex items-start gap-4">
                    {/* Action Badge */}
                    <Badge
                      variant="outline"
                      className={`min-w-[80px] justify-center pt-1 pb-1.5 font-medium ${getActionColor(activity.activity_type)}`}
                    >
                      {activity.activity_type}
                    </Badge>

                    <div className="flex-1 space-y-1">
                      {/* Formatted Message */}
                      <p className="text-sm font-medium leading-relaxed">
                        {formatActivityMessage(activity, clientName)}
                      </p>

                      {/* Detailed changes for UPDATE actions */}
                      {detailedChanges.length > 0 && (
                        <div className="text-xs text-muted-foreground space-y-0.5 mt-1">
                          {detailedChanges.map((change, idx) => (
                            <div key={idx} className="pl-2 border-l-2 border-blue-200 dark:border-blue-800">
                              {change}
                            </div>
                          ))}
                        </div>
                      )}
                    </div>

                    {/* Timestamp */}
                    <p className="text-xs text-muted-foreground whitespace-nowrap">
                      {formatDistanceToNow(new Date(timestamp), { addSuffix: true })}
                    </p>
                  </div>
                )
              })}
            </div>
          )}
        </ScrollArea>
      </CardContent>
    </Card>
  )
}
