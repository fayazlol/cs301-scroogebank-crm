"use client"

import { useEffect, useState } from "react"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { ScrollArea } from "@/components/ui/scroll-area"
import { formatDistanceToNow, parseISO } from "date-fns"
import { Loader2 } from "lucide-react"

interface Activity {
  id: string
  clientId: string
  clientName: string
  action: "Create" | "Update" | "Delete"
  dateTime: string
}

// Placeholder Data for demonstration (Simplified attributes for profile-level actions)
const DUMMY_ACTIVITIES: Activity[] = [
  {
    id: "a1",
    clientId: "1001",
    clientName: "John Doe", 
    action: "Create",
    dateTime: new Date(Date.now() - 1000 * 60 * 5).toISOString(), 
  },
  {
    id: "a2",
    clientId: "1001",
    clientName: "John Doe",
    action: "Update",
    dateTime: new Date(Date.now() - 1000 * 60 * 15).toISOString(),
  },
  {
    id: "a3",
    clientId: "9002",
    clientName: "Jane Smith",
    action: "Update",
    dateTime: new Date(Date.now() - 1000 * 60 * 60 * 2).toISOString(),
  },
  {
    id: "a4",
    clientId: "1003",
    clientName: "Alex Green",
    action: "Create",
    dateTime: new Date(Date.now() - 1000 * 60 * 60 * 24).toISOString(),
  },
  {
    id: "a5",
    clientId: "9002",
    clientName: "Jane Smith",
    action: "Delete",
    dateTime: new Date(Date.now() - 1000 * 60 * 60 * 30).toISOString(),
  }
]

/**
 * Helper function to format the activity into a concise, human-readable sentence
 * focused on simple profile-level CRUD actions.
 */
function formatActivityMessage(activity: Activity): string {
  const { action, clientName } = activity

  switch (action) {
    case "Create":
      return `Created profile for client ${clientName}.`
    case "Update":
      return `Updated profile for client ${clientName}.`
    case "Delete":
      return `Deleted profile for client ${clientName}.`
    default:
      return `Performed action on client ${clientName}.`
  }
}

export function ActivityLog() {
  const [activities, setActivities] = useState<Activity[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    // For demonstration, we use DUMMY_ACTIVITIES and a simulated delay
    setTimeout(() => {
        setActivities(DUMMY_ACTIVITIES); 
        setLoading(false);
    }, 1500);

  }, [])

  const getActionColor = (action: string) => {
    switch (action) {
      case "Create":
        return "bg-green-500/10 text-green-700 dark:text-green-400 border border-green-500/20"
      case "Update":
        return "bg-blue-500/10 text-blue-700 dark:text-blue-400 border border-blue-500/20"
      case "Delete":
        return "bg-red-500/10 text-red-700 dark:text-red-400 border border-red-500/20"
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
          ) : activities.length === 0 ? (
            <div className="text-center text-muted-foreground py-8">No activities recorded yet.</div>
          ) : (
            <div className="space-y-6">
              {activities.map((activity) => (
                <div key={activity.id} className="flex items-start gap-4">
                  {/* Action Badge */}
                  <Badge 
                    variant="outline" 
                    className={`min-w-[80px] justify-center pt-1 pb-1.5 font-medium ${getActionColor(activity.action)}`}
                  >
                    {activity.action}
                  </Badge>

                  <div className="flex-1 space-y-1">
                    {/* Formatted Message */}
                    <p className="text-sm font-medium leading-relaxed">
                      {formatActivityMessage(activity)}
                    </p>
                  </div>
                  {/* Timestamp */}
                  <p className="text-xs text-muted-foreground">
                    {formatDistanceToNow(parseISO(activity.dateTime), { addSuffix: true })}
                  </p>
                </div>
              ))}
            </div>
          )}
        </ScrollArea>
      </CardContent>
    </Card>
  )
}
