"use client"

import { Badge } from "@/components/ui/badge"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { ScrollArea } from "@/components/ui/scroll-area"
import { activityService, UserActivity } from "@/lib/activity-service"
import { formatDistanceToNow } from "date-fns"
import { Loader2 } from "lucide-react"
import { useEffect, useState } from "react"

/**
 * Helper function to format the activity into a system-level message for admins.
 * Admins see WHO did WHAT at a system level (agent activities) - simplified view.
 */
function formatAdminActivityMessage(activity: UserActivity): string {
  const { activity_type, user_name, attributes_changed } = activity

  switch (activity_type) {
    case "CREATE":
      return `${user_name} created a new client profile`
    case "UPDATE":
      if (attributes_changed) {
        const changedFields = Object.keys(attributes_changed)
          .map(field => field.replace(/_/g, ' '))
          .join(', ')
        return `${user_name} updated client information (${changedFields})`
      }
      return `${user_name} updated client information`
    case "DELETE":
      return `${user_name} deleted a client profile`
    case "READ":
      return `${user_name} accessed client information`
    default:
      return `${user_name} performed a system action`
  }
}

export function ActivityLog() {
  const [activities, setActivities] = useState<UserActivity[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    fetchActivities()
  }, [])

  const fetchActivities = async () => {
    try {
      setLoading(true)
      setError(null)

      // Fetch more activities (admin view - no user_id filter)
      // Request more to ensure we get all recent activities from DynamoDB scan
      const response = await activityService.getAllActivities(200)
      setActivities(response.activities)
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
        <CardTitle className="text-xl font-semibold">System Activity</CardTitle>
        <CardDescription>All agent activities across the system</CardDescription>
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
            <div className="text-center text-muted-foreground py-8">No activities yet</div>
          ) : (
            <div className="space-y-6">
              {activities.map((activity) => {
                const timestamp = activity.date_time || new Date(activity.timestamp * 1000).toISOString()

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
                        {formatAdminActivityMessage(activity)}
                      </p>

                      {/* Client ID for reference */}
                      <p className="text-xs text-muted-foreground">
                        Client ID: {activity.client_id}
                      </p>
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
