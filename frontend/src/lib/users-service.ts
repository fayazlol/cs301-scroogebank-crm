import { apiClient } from './api-client'

export interface User {
    id?: string
    username: string
    given_name: string
    family_name: string
    email: string
    role: string
    enabled?: boolean
}

/**
 * Fetch all users from the backend
 */
export async function fetchAllUsers(): Promise<User[]> {
    try {
        const response = await apiClient.get<User[]>("/api/users")

        if (response.error) {
            console.error('Error fetching users:', response.error)
            return []
        }

        return response.data || []
    } catch (error) {
        console.error('Failed to fetch users:', error)
        return []
    }
}

/**
 * Fetch all agents (users with role 'agent')
 */
export async function fetchAllAgents(): Promise<User[]> {
    const users = await fetchAllUsers()
    return users.filter(user => user.role?.toLowerCase() === 'agent')
}

/**
 * Fetch a specific user by username
 */
export async function fetchUserByUsername(username: string): Promise<User | null> {
    try {
        const response = await apiClient.get<User>(`/api/users/${username}`)

        if (response.error) {
            console.error('Error fetching user:', response.error)
            return null
        }

        return response.data || null
    } catch (error) {
        console.error('Failed to fetch user:', error)
        return null
    }
}
