import { apiClient } from './api-client'

export interface AttributeChange {
    before: string
    after: string
}

export interface UserActivity {
    activity_id: string
    timestamp: number
    user_id: string
    activity_type: 'CREATE' | 'UPDATE' | 'READ' | 'DELETE'
    event_type: string
    client_id?: string
    account_id?: string
    target_user_id?: string // For user_management_action events
    target_username?: string // Username of target user (for user_management_action)
    user_name: string
    date_time: string
    attributes_changed?: Record<string, AttributeChange>
}

export interface ActivityResponse {
    activities: UserActivity[]
    count: number
    user_id?: string
    next_token?: string // Pagination token for fetching more results
}

class ActivityService {
    /**
     * Get activities for a specific user (agent view)
     * @param userId - The user ID to filter activities
     * @param limit - Maximum number of activities to return (default: 50)
     * @param eventType - Filter by event type (optional)
     * @param activityType - Filter by activity type: CREATE, UPDATE, DELETE, READ (optional)
     * @param nextToken - Pagination token from previous request (optional)
     */
    async getActivitiesForUser(
        userId: string,
        limit: number = 50,
        eventType?: string,
        activityType?: string,
        nextToken?: string
    ): Promise<ActivityResponse> {
        try {
            let url = `/api/logs?user_id=${userId}&limit=${limit}`
            if (eventType) {
                url += `&event_type=${eventType}`
            }
            if (activityType) {
                url += `&activity_type=${activityType}`
            }
            if (nextToken) {
                url += `&next_token=${encodeURIComponent(nextToken)}`
            }

            const response = await apiClient.get<ActivityResponse>(url)
            console.log('Agent activity response:', response.data)

            if (!response.data) {
                return { activities: [], count: 0, user_id: userId }
            }

            // Handle both old and new response formats
            // Old format might have activities directly in response.data
            // New format has activities in response.data.activities
            if (Array.isArray(response.data)) {
                // Old format: response.data is the activities array
                return {
                    activities: response.data as any,
                    count: response.data.length,
                    user_id: userId
                }
            }

            return response.data
        } catch (error) {
            console.error('Failed to fetch user activities:', error)
            throw error
        }
    }

    /**
     * Get all activities (admin view)
     * @param limit - Maximum number of activities to return (default: 50)
     * @param eventType - Filter by event type (optional)
     * @param activityType - Filter by activity type: CREATE, UPDATE, DELETE, READ (optional)
     * @param nextToken - Pagination token from previous request (optional)
     */
    async getAllActivities(
        limit: number = 50,
        eventType?: string,
        activityType?: string,
        nextToken?: string
    ): Promise<ActivityResponse> {
        try {
            let url = `/api/logs?limit=${limit}`
            if (eventType) {
                url += `&event_type=${eventType}`
            }
            if (activityType) {
                url += `&activity_type=${activityType}`
            }
            if (nextToken) {
                url += `&next_token=${encodeURIComponent(nextToken)}`
            }

            const response = await apiClient.get<ActivityResponse>(url)
            console.log('Admin activity response:', response.data)

            if (!response.data) {
                return { activities: [], count: 0 }
            }

            // Handle both old and new response formats
            // Old format might have activities directly in response.data
            // New format has activities in response.data.activities
            if (Array.isArray(response.data)) {
                // Old format: response.data is the activities array
                return {
                    activities: response.data as any,
                    count: response.data.length
                }
            }

            return response.data
        } catch (error) {
            console.error('Failed to fetch all activities:', error)
            throw error
        }
    }

    /**
     * Format activity message for display
     */
    formatActivityMessage(activity: UserActivity): string {
        const { activity_type, user_name, client_id, attributes_changed } = activity

        switch (activity_type) {
            case 'CREATE':
                return `${user_name} created profile for client ${client_id}`
            case 'UPDATE':
                if (attributes_changed) {
                    const changedFields = Object.keys(attributes_changed).join(', ')
                    return `${user_name} updated ${changedFields} for client ${client_id}`
                }
                return `${user_name} updated profile for client ${client_id}`
            case 'DELETE':
                return `${user_name} deleted profile for client ${client_id}`
            case 'READ':
                return `${user_name} viewed profile for client ${client_id}`
            default:
                return `${user_name} performed action on client ${client_id}`
        }
    }

    /**
     * Format activity message for admin (system-level view)
     */
    formatAdminActivityMessage(activity: UserActivity): string {
        const { activity_type, user_name, attributes_changed } = activity

        switch (activity_type) {
            case 'CREATE':
                return `${user_name} created a new client profile`
            case 'UPDATE':
                if (attributes_changed) {
                    const changedFields = Object.keys(attributes_changed).join(', ')
                    return `${user_name} updated client information (${changedFields})`
                }
                return `${user_name} updated client information`
            case 'DELETE':
                return `${user_name} deleted a client profile`
            case 'READ':
                return `${user_name} accessed client information`
            default:
                return `${user_name} performed a system action`
        }
    }

    /**
     * Get detailed changes from attributes_changed
     */
    getDetailedChanges(attributes_changed?: Record<string, AttributeChange>): string[] {
        if (!attributes_changed) return []

        return Object.entries(attributes_changed).map(([field, change]) => {
            const fieldName = field.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())
            return `${fieldName}: "${change.before}" → "${change.after}"`
        })
    }
}

export const activityService = new ActivityService()
