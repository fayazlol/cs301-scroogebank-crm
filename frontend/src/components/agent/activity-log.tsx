"use client"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { ScrollArea } from "@/components/ui/scroll-area"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { activityService, UserActivity } from "@/lib/activity-service"
import { getUser } from "@/lib/auth"
import { fetchClientsForAgent } from "@/lib/clients-service"
import { formatDistanceToNow } from "date-fns"
import { Filter, Loader2, RefreshCw, Search } from "lucide-react"
import { useEffect, useRef, useState } from "react"

/**
 * Helper function to format the activity into a concise, human-readable sentence
 * focused on client-level CRUD actions from agent's perspective.
 */
function formatActivityMessage(activity: UserActivity, clientName?: string): string {
  const { activity_type, client_id, attributes_changed } = activity
  const clientDisplay = clientName || client_id || "Unknown"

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
  const [loadingMore, setLoadingMore] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [clientNames, setClientNames] = useState<Map<string, string>>(new Map())
  const [nextToken, setNextToken] = useState<string | undefined>()
  const [hasMore, setHasMore] = useState(true)

  // Filters
  const [actionFilter, setActionFilter] = useState<string>("all")
  const [searchQuery, setSearchQuery] = useState("")

  // Ref for infinite scroll
  const scrollRef = useRef<HTMLDivElement>(null)
  const observerRef = useRef<IntersectionObserver | null>(null)
  const loadMoreRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    // Clear activities immediately when filter changes
    setActivities([])
    setNextToken(undefined)
    setHasMore(true)
    fetchActivities(true)
  }, [actionFilter])

  const fetchActivities = async (reset: boolean = false) => {
    try {
      if (reset) {
        setLoading(true)
        setActivities([])
        setNextToken(undefined)
        setHasMore(true)
      } else {
        setLoadingMore(true)
      }
      setError(null)

      // Get current user
      const user = getUser()
      if (!user) {
        setError("User not authenticated")
        setLoading(false)
        setLoadingMore(false)
        return
      }

      // Fetch activities and clients in parallel (only on first load)
      const fetchPromises: [Promise<any>, Promise<any>?] = [
        activityService.getActivitiesForUser(
          user.id,
          50, // Fetch 50 at a time
          undefined, // No event_type filter for agent
          actionFilter !== "all" ? actionFilter : undefined, // Pass activity_type filter
          reset ? undefined : nextToken
        )
      ]

      if (reset) {
        fetchPromises.push(fetchClientsForAgent())
      }

      const results = await Promise.all(fetchPromises)
      const activityResponse = results[0]

      console.log('Agent activity fetch result:', activityResponse)

      // Build client name map on first load
      if (reset && results[1]) {
        const clients = results[1] as any[]
        const nameMap = new Map<string, string>()
        clients.forEach((client: any) => {
          nameMap.set(client.id, `${client.firstName} ${client.lastName}`)
        })
        setClientNames(nameMap)
      }

      // Ensure activities array exists
      const newActivities = activityResponse?.activities || []
      console.log('Agent activities to display:', newActivities.length, newActivities)

      if (reset) {
        setActivities(newActivities)
      } else {
        setActivities(prev => [...prev, ...newActivities])
      }

      setNextToken(activityResponse?.next_token)
      setHasMore(!!activityResponse?.next_token)
    } catch (err) {
      console.error("Failed to fetch activities:", err)
      setError("Failed to load activities")
    } finally {
      setLoading(false)
      setLoadingMore(false)
    }
  }

  // Setup infinite scroll observer
  useEffect(() => {
    if (observerRef.current) {
      observerRef.current.disconnect()
    }

    observerRef.current = new IntersectionObserver(
      entries => {
        const first = entries[0]
        if (first.isIntersecting && hasMore && !loadingMore && !loading) {
          fetchActivities(false)
        }
      },
      { threshold: 0.1 }
    )

    if (loadMoreRef.current) {
      observerRef.current.observe(loadMoreRef.current)
    }

    return () => {
      if (observerRef.current) {
        observerRef.current.disconnect()
      }
    }
  }, [hasMore, loadingMore, loading, nextToken])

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

  // Filter activities based on search query only (action filter handled by backend)
  const filteredActivities = activities.filter(activity => {
    // Search filter
    if (searchQuery) {
      const searchLower = searchQuery.toLowerCase()
      const clientName = clientNames.get(activity.client_id || "")?.toLowerCase() || ""
      const message = formatActivityMessage(activity, clientNames.get(activity.client_id || "")).toLowerCase()
      const clientId = activity.client_id?.toLowerCase() || ""

      if (!message.includes(searchLower) && !clientName.includes(searchLower) && !clientId.includes(searchLower)) {
        return false
      }
    }

    return true
  })

  return (
    <Card className="shadow-lg">
      <CardHeader>
        <CardTitle className="text-xl font-semibold">Recent Activity</CardTitle>
        <CardDescription>A log of your recent actions across all client profiles</CardDescription>
      </CardHeader>
      <CardContent className="p-0">
        {/* Filters */}
        <div className="border-b px-4 sm:px-6 py-4 space-y-3">
          <div className="flex flex-col sm:flex-row gap-3">
            {/* Search */}
            <div className="relative flex-1">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
              <Input
                placeholder="Search activities..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="pl-9"
              />
            </div>

            {/* Action Filter */}
            <Select value={actionFilter} onValueChange={setActionFilter}>
              <SelectTrigger className="w-full sm:w-[180px]">
                <Filter className="h-4 w-4 mr-2" />
                <SelectValue placeholder="Action type" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Actions</SelectItem>
                <SelectItem value="CREATE">Create</SelectItem>
                <SelectItem value="UPDATE">Update</SelectItem>
                <SelectItem value="DELETE">Delete</SelectItem>
                <SelectItem value="READ">Read</SelectItem>
              </SelectContent>
            </Select>

            {/* Refresh */}
            <Button
              variant="outline"
              size="icon"
              onClick={() => fetchActivities(true)}
              disabled={loading}
            >
              <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
            </Button>
          </div>
        </div>

        <ScrollArea className="h-[500px] p-4 sm:p-6" ref={scrollRef}>
          {loading ? (
            <div className="flex items-center justify-center py-8">
              <Loader2 className="h-6 w-6 animate-spin text-primary" />
              <span className="ml-2 text-muted-foreground">Loading activities...</span>
            </div>
          ) : error ? (
            <div className="text-center text-red-500 py-8">{error}</div>
          ) : filteredActivities.length === 0 ? (
            <div className="text-center text-muted-foreground py-8">No activities recorded yet.</div>
          ) : (
            <>
              <div className="space-y-6">
                {filteredActivities.map((activity) => {
                  const detailedChanges = getDetailedChanges(activity.attributes_changed)
                  const timestamp = activity.date_time || new Date(activity.timestamp * 1000).toISOString()
                  const clientName = clientNames.get(activity.client_id || "")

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

              {/* Infinite scroll trigger */}
              {hasMore && (
                <div ref={loadMoreRef} className="py-4 text-center">
                  {loadingMore && (
                    <div className="flex items-center justify-center">
                      <Loader2 className="h-5 w-5 animate-spin text-primary" />
                      <span className="ml-2 text-sm text-muted-foreground">Loading more...</span>
                    </div>
                  )}
                </div>
              )}
            </>
          )}
        </ScrollArea>
      </CardContent>
    </Card>
  )
}
