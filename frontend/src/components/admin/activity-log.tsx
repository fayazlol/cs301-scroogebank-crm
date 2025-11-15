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
import { useEffect, useState } from "react"

/**
 * Helper function to format the activity into a system-level message for admins.
 * Admins see WHO did WHAT at a system level - simplified view.
 */
function formatAdminActivityMessage(activity: UserActivity): string {
  const { activity_type, user_name, attributes_changed, event_type } = activity

  // For user management actions
  if (event_type === "user_management_action") {
    const targetDisplay = activity.target_username || activity.target_user_id || "a user"
    switch (activity_type) {
      case "CREATE":
        return `${user_name} created ${targetDisplay}`
      case "UPDATE":
        return `${user_name} updated ${targetDisplay}`
      case "DELETE":
        return `${user_name} deleted ${targetDisplay}`
      case "READ":
        return `${user_name} accessed ${targetDisplay}`
      default:
        return `${user_name} performed user management action on ${targetDisplay}`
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
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  // Pagination state - separate for each tab
  const [currentPage, setCurrentPage] = useState(1)
  const [totalPages, setTotalPages] = useState(1)
  // Store tokens per tab: { "all": Map(), "agent-activities": Map(), "user-management": Map() }
  const [tabPageTokens, setTabPageTokens] = useState<Record<string, Map<number, string>>>({
    "all": new Map(),
    "agent-activities": new Map(),
    "user-management": new Map()
  })
  const itemsPerPage = 10

  // Filters
  const [activeTab, setActiveTab] = useState<string>("all")
  const [actionFilter, setActionFilter] = useState<string>("all")
  const [searchQuery, setSearchQuery] = useState("")

  // Get current tab's page tokens
  const pageTokens = tabPageTokens[activeTab] || new Map()

  // Reset action filter when tab changes
  const handleTabChange = (value: string) => {
    setActiveTab(value)
    setActionFilter("all") // Reset filter when changing tabs
  }

  // Reset to page 1 when filters change or search query changes
  useEffect(() => {
    setCurrentPage(1)
    setTotalPages(1)
    // Clear page tokens for current tab when filters change
    setTabPageTokens(prev => ({
      ...prev,
      [activeTab]: new Map()
    }))
    fetchActivities(1)
  }, [activeTab, actionFilter, searchQuery])

  const fetchActivities = async (page: number) => {
    try {
      setLoading(true)
      setError(null)

      // Determine event_type filter based on active tab
      let eventType: string | undefined
      if (activeTab === "agent-activities") {
        eventType = "client_profile_action"
      } else if (activeTab === "user-management") {
        eventType = "user_management_action"
      }

      // Get token for the requested page (undefined for page 1)
      const nextToken = page > 1 ? pageTokens.get(page) : undefined

      // Fetch activities with pagination
      const response = await activityService.getAllActivities(
        itemsPerPage,
        eventType,
        actionFilter !== "all" ? actionFilter : undefined,
        nextToken
      )

      console.log('Admin activity fetch result:', response)

      const newActivities = response?.activities || []
      console.log('Admin activities to display:', newActivities.length, newActivities)
      console.log('Next token received:', response?.next_token)
      console.log('Current page:', page, 'Page tokens map:', Array.from(pageTokens.entries()))

      // Sort activities by timestamp descending (client-side)
      const sortedActivities = [...newActivities].sort((a, b) => {
        const timeA = a.timestamp || 0
        const timeB = b.timestamp || 0
        return timeB - timeA // Descending order (newest first)
      })

      setActivities(sortedActivities)

      // Handle empty results on page > 1 (backend gave us a bad token)
      if (newActivities.length === 0 && page > 1) {
        console.log('Empty page detected on page', page, '- going back to previous page')
        // This page is empty, so the previous page was actually the last page
        setTotalPages(page - 1)
        setCurrentPage(page - 1)
        // Clear tokens for this page and beyond
        const currentTabTokens = new Map(pageTokens)
        currentTabTokens.forEach((_, p) => {
          if (p >= page) currentTabTokens.delete(p)
        })
        setTabPageTokens(prev => ({
          ...prev,
          [activeTab]: currentTabTokens
        }))
        // Fetch the previous page's data
        if (page > 1) {
          fetchActivities(page - 1)
        }
        return
      }

      // Store token ONLY if backend signals more data exists AND we got data
      // Backend only sends next_token when there's truly more data
      if (response?.next_token && newActivities.length > 0) {
        // Update tokens for current tab only
        const currentTabTokens = new Map(pageTokens)
        currentTabTokens.set(page + 1, response.next_token)
        setTabPageTokens(prev => ({
          ...prev,
          [activeTab]: currentTabTokens
        }))
        console.log('Storing token for page', page + 1, ':', response.next_token)
        // Allow at least one more page
        setTotalPages(Math.max(totalPages, page + 1))
      } else {
        // No token = this is the last page
        console.log('Last page - no next_token from backend or no activities')
        setTotalPages(page)
        // Clear any tokens for pages beyond current for this tab
        const currentTabTokens = new Map(pageTokens)
        currentTabTokens.forEach((_, p) => {
          if (p > page) currentTabTokens.delete(p)
        })
        setTabPageTokens(prev => ({
          ...prev,
          [activeTab]: currentTabTokens
        }))
      }
    } catch (err) {
      console.error("Failed to fetch activities:", err)
      setError("Failed to load activities")
    } finally {
      setLoading(false)
    }
  }

  const goToPage = (page: number) => {
    if (page < 1 || page > totalPages || page === currentPage) return
    setCurrentPage(page)
    fetchActivities(page)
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

  // Filter activities based on search query only (action filter handled by backend)
  const filteredActivities = activities.filter(activity => {
    // Search filter
    if (searchQuery) {
      const searchLower = searchQuery.toLowerCase()
      const message = formatAdminActivityMessage(activity).toLowerCase()
      const userName = activity.user_name.toLowerCase()
      const clientId = activity.client_id?.toLowerCase() || ""
      const targetUserId = activity.target_user_id?.toLowerCase() || ""
      const targetUsername = activity.target_username?.toLowerCase() || ""

      if (!message.includes(searchLower) && !userName.includes(searchLower) && !clientId.includes(searchLower) && !targetUserId.includes(searchLower) && !targetUsername.includes(searchLower)) {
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
                  <div className="text-xs text-muted-foreground space-y-1">
                    {activity.event_type === "client_profile_action" && activity.client_id && (
                      <p>Client ID: {activity.client_id}</p>
                    )}
                    {activity.event_type === "account_action" && activity.account_id && (
                      <p>Account ID: {activity.account_id}</p>
                    )}
                    {activity.event_type === "user_management_action" && activeTab === "user-management" && (
                      <div className="space-y-1 mt-2">
                        {(activity.target_username || activity.target_user_id) && (
                          <p className="font-medium">
                            Target User: {activity.target_username || activity.target_user_id}
                            {activity.target_username && activity.target_user_id && (
                              <span className="text-muted-foreground ml-2">(ID: {activity.target_user_id})</span>
                            )}
                          </p>
                        )}
                        {activity.attributes_changed && Object.keys(activity.attributes_changed).length > 0 && (
                          <div className="mt-2 pl-2 border-l-2 border-muted">
                            <p className="font-medium mb-1">Changes:</p>
                            {Object.entries(activity.attributes_changed).map(([field, change]) => (
                              <p key={field} className="text-xs">
                                <span className="font-medium">{field.replace(/_/g, ' ')}:</span>{' '}
                                <span className="text-red-600">({change.before})</span> → <span className="text-green-600">({change.after})</span>
                              </p>
                            ))}
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                </div>

                {/* Timestamp */}
                <p className="text-xs text-muted-foreground whitespace-nowrap">
                  {formatDistanceToNow(new Date(timestamp), { addSuffix: true })}
                </p>
              </div>
            )
          })}
        </div>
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
        <Tabs value={activeTab} onValueChange={handleTabChange} className="w-full">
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
                onClick={() => fetchActivities(currentPage)}
                disabled={loading}
              >
                <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
              </Button>
            </div>
          </div>

          {/* Activity Lists */}
          <TabsContent value="all" className="m-0 flex flex-col" style={{ height: '650px' }}>
            <ScrollArea className="flex-1 p-4 sm:p-6">
              {renderActivityList()}
            </ScrollArea>
            {/* Sticky Pagination - Hidden when searching */}
            {!loading && !error && filteredActivities.length > 0 && !searchQuery && (
              <div className="flex items-center justify-center gap-2 py-3 px-4 border-t bg-background">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => goToPage(currentPage - 1)}
                  disabled={currentPage === 1 || loading}
                >
                  Previous
                </Button>

                <div className="flex items-center gap-1">
                  {Array.from({ length: Math.min(totalPages, 5) }, (_, i) => {
                    let pageNum: number
                    if (totalPages <= 5) {
                      pageNum = i + 1
                    } else if (currentPage <= 3) {
                      pageNum = i + 1
                    } else if (currentPage >= totalPages - 2) {
                      pageNum = totalPages - 4 + i
                    } else {
                      pageNum = currentPage - 2 + i
                    }

                    return (
                      <Button
                        key={pageNum}
                        variant={currentPage === pageNum ? "default" : "outline"}
                        size="sm"
                        onClick={() => goToPage(pageNum)}
                        disabled={loading}
                        className="min-w-[2.5rem]"
                      >
                        {pageNum}
                      </Button>
                    )
                  })}
                </div>

                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => goToPage(currentPage + 1)}
                  disabled={currentPage === totalPages || loading}
                >
                  Next
                </Button>

                <span className="text-sm text-muted-foreground ml-2">
                  Page {currentPage} of {totalPages}
                </span>
              </div>
            )}
            {/* Search active note */}
            {!loading && !error && searchQuery && filteredActivities.length > 0 && (
              <div className="py-2 px-4 border-t bg-muted/30 text-center">
                <span className="text-xs text-muted-foreground">Showing {filteredActivities.length} search result(s) from current page. Clear search to browse all pages.</span>
              </div>
            )}
          </TabsContent>

          <TabsContent value="agent-activities" className="m-0 flex flex-col" style={{ height: '650px' }}>
            <ScrollArea className="flex-1 p-4 sm:p-6">
              {renderActivityList()}
            </ScrollArea>
            {/* Sticky Pagination - Hidden when searching */}
            {!loading && !error && filteredActivities.length > 0 && !searchQuery && (
              <div className="flex items-center justify-center gap-2 py-3 px-4 border-t bg-background">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => goToPage(currentPage - 1)}
                  disabled={currentPage === 1 || loading}
                >
                  Previous
                </Button>

                <div className="flex items-center gap-1">
                  {Array.from({ length: Math.min(totalPages, 5) }, (_, i) => {
                    let pageNum: number
                    if (totalPages <= 5) {
                      pageNum = i + 1
                    } else if (currentPage <= 3) {
                      pageNum = i + 1
                    } else if (currentPage >= totalPages - 2) {
                      pageNum = totalPages - 4 + i
                    } else {
                      pageNum = currentPage - 2 + i
                    }

                    return (
                      <Button
                        key={pageNum}
                        variant={currentPage === pageNum ? "default" : "outline"}
                        size="sm"
                        onClick={() => goToPage(pageNum)}
                        disabled={loading}
                        className="min-w-[2.5rem]"
                      >
                        {pageNum}
                      </Button>
                    )
                  })}
                </div>

                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => goToPage(currentPage + 1)}
                  disabled={currentPage === totalPages || loading}
                >
                  Next
                </Button>

                <span className="text-sm text-muted-foreground ml-2">
                  Page {currentPage} of {totalPages}
                </span>
              </div>
            )}
            {/* Search active note */}
            {!loading && !error && searchQuery && filteredActivities.length > 0 && (
              <div className="py-2 px-4 border-t bg-muted/30 text-center">
                <span className="text-xs text-muted-foreground">Showing {filteredActivities.length} search result(s) from current page. Clear search to browse all pages.</span>
              </div>
            )}
          </TabsContent>

          <TabsContent value="user-management" className="m-0 flex flex-col" style={{ height: '650px' }}>
            <ScrollArea className="flex-1 p-4 sm:p-6">
              {renderActivityList()}
            </ScrollArea>
            {/* Sticky Pagination - Hidden when searching */}
            {!loading && !error && filteredActivities.length > 0 && !searchQuery && (
              <div className="flex items-center justify-center gap-2 py-3 px-4 border-t bg-background">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => goToPage(currentPage - 1)}
                  disabled={currentPage === 1 || loading}
                >
                  Previous
                </Button>

                <div className="flex items-center gap-1">
                  {Array.from({ length: Math.min(totalPages, 5) }, (_, i) => {
                    let pageNum: number
                    if (totalPages <= 5) {
                      pageNum = i + 1
                    } else if (currentPage <= 3) {
                      pageNum = i + 1
                    } else if (currentPage >= totalPages - 2) {
                      pageNum = totalPages - 4 + i
                    } else {
                      pageNum = currentPage - 2 + i
                    }

                    return (
                      <Button
                        key={pageNum}
                        variant={currentPage === pageNum ? "default" : "outline"}
                        size="sm"
                        onClick={() => goToPage(pageNum)}
                        disabled={loading}
                        className="min-w-[2.5rem]"
                      >
                        {pageNum}
                      </Button>
                    )
                  })}
                </div>

                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => goToPage(currentPage + 1)}
                  disabled={currentPage === totalPages || loading}
                >
                  Next
                </Button>

                <span className="text-sm text-muted-foreground ml-2">
                  Page {currentPage} of {totalPages}
                </span>
              </div>
            )}
            {/* Search active note */}
            {!loading && !error && searchQuery && filteredActivities.length > 0 && (
              <div className="py-2 px-4 border-t bg-muted/30 text-center">
                <span className="text-xs text-muted-foreground">Showing {filteredActivities.length} search result(s) from current page. Clear search to browse all pages.</span>
              </div>
            )}
          </TabsContent>
        </Tabs>
      </CardContent>
    </Card>
  )
}
