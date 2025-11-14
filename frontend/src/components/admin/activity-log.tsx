"use client"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { ScrollArea } from "@/components/ui/scroll-area"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { activityService, UserActivity } from "@/lib/activity-service"
import { formatDistanceToNow } from "date-fns"
import { Filter, Loader2, RefreshCw, Search } from "lucide-react"
import { useEffect, useRef, useState } from "react"

/**
 * Helper function to format the activity into a system-level message for admins.
 * Admins see WHO did WHAT at a system level - simplified view.
 */
function formatAdminActivityMessage(activity: UserActivity): string {
  const { activity_type, user_name, attributes_changed, event_type } = activity

  // For user management actions
  if (event_type === "user_management_action") {
    switch (activity_type) {
      case "CREATE":
        return `${user_name} created a new agent account`
      case "UPDATE":
        return `${user_name} updated agent information`
      case "DELETE":
        return `${user_name} deleted an agent account`
      default:
        return `${user_name} performed user management action`
    }
  }

  // For account actions
  if (event_type === "account_action") {
    switch (activity_type) {
      case "CREATE":
        return `${user_name} created a new account`
      case "UPDATE":
        if (attributes_changed) {
          const changedFields = Object.keys(attributes_changed)
            .map(field => field.replace(/_/g, ' '))
            .join(', ')
          return `${user_name} updated account (${changedFields})`
        }
        return `${user_name} updated an account`
      case "DELETE":
        return `${user_name} deleted an account`
      default:
        return `${user_name} performed account action`
    }
  }

  // For client profile actions (default)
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
  const [loadingMore, setLoadingMore] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [nextToken, setNextToken] = useState<string | undefined>()
  const [hasMore, setHasMore] = useState(true)

  // Filters
  const [activeTab, setActiveTab] = useState<string>("all")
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
  }, [activeTab, actionFilter])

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

      // Determine event_type filter based on active tab
      let eventType: string | undefined
      if (activeTab === "agent-activities") {
        eventType = "client_profile_action"
      } else if (activeTab === "user-management") {
        eventType = "user_management_action"
      }
      // "all" tab means no event_type filter

      // Fetch activities with pagination
      const response = await activityService.getAllActivities(
        50, // Fetch 50 at a time
        eventType,
        actionFilter !== "all" ? actionFilter : undefined, // Pass activity_type filter
        reset ? undefined : nextToken
      )

      console.log('Admin activity fetch result:', response)

      // Ensure activities array exists
      const newActivities = response?.activities || []
      console.log('Admin activities to display:', newActivities.length, newActivities)

      if (reset) {
        setActivities(newActivities)
      } else {
        setActivities(prev => [...prev, ...newActivities])
      }

      setNextToken(response?.next_token)
      setHasMore(!!response?.next_token)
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
      const message = formatAdminActivityMessage(activity).toLowerCase()
      const userName = activity.user_name.toLowerCase()
      const clientId = activity.client_id?.toLowerCase() || ""

      if (!message.includes(searchLower) && !userName.includes(searchLower) && !clientId.includes(searchLower)) {
        return false
      }
    }

    return true
  })

  const renderActivityList = () => {
    if (loading) {
      return (
        <div className="flex items-center justify-center py-8">
          <Loader2 className="h-6 w-6 animate-spin text-primary" />
          <span className="ml-2 text-muted-foreground">Loading activities...</span>
        </div>
      )
    }

    if (error) {
      return <div className="text-center text-red-500 py-8">{error}</div>
    }

    if (filteredActivities.length === 0) {
      return <div className="text-center text-muted-foreground py-8">No activities yet</div>
    }

    return (
      <>
        <div className="space-y-6">
          {filteredActivities.map((activity) => {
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

                  {/* Additional context */}
                  <p className="text-xs text-muted-foreground">
                    {activity.event_type === "client_profile_action" && activity.client_id && (
                      <>Client ID: {activity.client_id}</>
                    )}
                    {activity.event_type === "account_action" && activity.account_id && (
                      <>Account ID: {activity.account_id}</>
                    )}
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
    )
  }

  return (
    <Card className="shadow-lg">
      <CardHeader>
        <CardTitle className="text-xl font-semibold">System Activity</CardTitle>
        <CardDescription>Monitor all system activities with filters and search</CardDescription>
      </CardHeader>
      <CardContent className="p-0">
        {/* Tabs */}
        <Tabs value={activeTab} onValueChange={setActiveTab} className="w-full">
          <div className="border-b px-4 sm:px-6">
            <TabsList className="h-auto p-0 bg-transparent">
              <TabsTrigger
                value="all"
                className="rounded-none border-b-2 border-transparent data-[state=active]:border-primary data-[state=active]:bg-transparent"
              >
                All Activities
              </TabsTrigger>
              <TabsTrigger
                value="agent-activities"
                className="rounded-none border-b-2 border-transparent data-[state=active]:border-primary data-[state=active]:bg-transparent"
              >
                Agent Activities
              </TabsTrigger>
              <TabsTrigger
                value="user-management"
                className="rounded-none border-b-2 border-transparent data-[state=active]:border-primary data-[state=active]:bg-transparent"
              >
                User Management
              </TabsTrigger>
            </TabsList>
          </div>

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

          {/* Activity Lists */}
          <TabsContent value="all" className="m-0">
            <ScrollArea className="h-[500px] p-4 sm:p-6" ref={scrollRef}>
              {renderActivityList()}
            </ScrollArea>
          </TabsContent>

          <TabsContent value="agent-activities" className="m-0">
            <ScrollArea className="h-[500px] p-4 sm:p-6" ref={scrollRef}>
              {renderActivityList()}
            </ScrollArea>
          </TabsContent>

          <TabsContent value="user-management" className="m-0">
            <ScrollArea className="h-[500px] p-4 sm:p-6" ref={scrollRef}>
              {renderActivityList()}
            </ScrollArea>
          </TabsContent>
        </Tabs>
      </CardContent>
    </Card>
  )
}
