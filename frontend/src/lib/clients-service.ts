// Use a client-visible env var when available so the frontend can talk directly
// to the backend in development (when Next API routes are disabled). Fall
// back to the Next API proxy path for default behavior.
const CLIENTS_API_BASE_URL = (process.env.NEXT_PUBLIC_CLIENTS_API_URL as string) ?? '/api/clients'

export interface ClientApiModel {
  client_id: string
  agent_id: string
  first_name: string
  last_name: string
  date_of_birth: string
  gender: string
  email: string
  phone: string
  address: string
  city: string
  state: string
  country: string
  postal_code: string
  verification_status: 'Pending' | 'Verified' | 'Rejected'
  account_count?: number
  created_at?: string
  updated_at?: string | null
}

export interface ClientModel {
  id: string
  agentId: string
  firstName: string
  lastName: string
  email: string
  phoneNumber: string
  verificationStatus: 'Pending' | 'Verified' | 'Rejected'
  accountCount: number
}

export interface CreateClientRequest {
  first_name: string
  last_name: string
  date_of_birth: string
  gender: string
  email: string
  phone: string
  address: string
  city: string
  state: string
  country: string
  postal_code: string
}

function normalizeClient(apiModel: ClientApiModel): ClientModel {
  return {
    id: apiModel.client_id,
    agentId: apiModel.agent_id,
    firstName: apiModel.first_name,
    lastName: apiModel.last_name,
    email: apiModel.email,
    phoneNumber: apiModel.phone,
    verificationStatus: apiModel.verification_status,
    accountCount: apiModel.account_count || 0,
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${CLIENTS_API_BASE_URL}${path}`, {
    ...init,
    // Ensure cookies (HttpOnly auth cookies) are sent with requests
    credentials: 'include',
    headers: {
      'Content-Type': 'application/json',
      ...(init?.headers ?? {}),
    },
    cache: 'no-store',
  })

  if (!response.ok) {
    const contentType = (response.headers.get('content-type') || '').toLowerCase()
    // If the server returned HTML (Next dev 404 page, etc.) give a clearer error
    if (contentType.includes('text/html')) {
      const html = await response.text()
      // Keep message short but helpful — include first chunk of HTML for debugging
      throw new Error(
        `Unexpected HTML response from clients API (status ${response.status}). ` +
        `This often means the API route is missing or CLIENTS_API_BASE_URL is wrong. ` +
        `Preview: ${html.slice(0, 240)}`,
      )
    }

    const errorText = await response.text()
    let errorMessage = errorText || `Clients service request failed with status ${response.status}`

    // Try to parse as JSON for structured error messages
    try {
      const errorJson = JSON.parse(errorText)
      errorMessage = errorJson.error || errorJson.message || errorMessage
    } catch {
      // Not JSON, use text as-is
    }

    throw new Error(errorMessage)
  }

  if (response.status === 204) {
    // @ts-expect-error - caller should ignore value when expecting void
    return undefined
  }

  return response.json() as Promise<T>
}

export async function fetchClientsForAgent(): Promise<ClientModel[]> {
  const data = await request<ClientApiModel[]>('/agent')
  const clients = data.map(normalizeClient)

  // Fetch account counts for each client in parallel
  const accountsModule = await import('./accounts-service')
  const allAccounts = await accountsModule.fetchAccountsForAgent()

  // Count accounts per client
  const accountCountMap = new Map<string, number>()
  allAccounts.forEach(account => {
    const currentCount = accountCountMap.get(account.clientId) || 0
    accountCountMap.set(account.clientId, currentCount + 1)
  })

  // Update account counts
  return clients.map(client => ({
    ...client,
    accountCount: accountCountMap.get(client.id) || 0
  }))
}

export async function fetchClientById(clientId: string): Promise<ClientModel> {
  const data = await request<ClientApiModel>(`/${clientId}`)
  return normalizeClient(data)
}

export async function createClient(payload: CreateClientRequest): Promise<ClientModel> {
  const data = await request<ClientApiModel>('/', {
    method: 'POST',
    body: JSON.stringify(payload),
  })

  return normalizeClient(data)
}

export async function updateClient(clientId: string, payload: Partial<CreateClientRequest>): Promise<ClientModel> {
  const data = await request<ClientApiModel>(`/${clientId}`, {
    method: 'PUT',
    body: JSON.stringify(payload),
  })

  return normalizeClient(data)
}

export async function deleteClient(clientId: string): Promise<void> {
  await request<void>(`/${clientId}`, { method: 'DELETE' })
}

export function getClientsApiBaseUrl(): string {
  return CLIENTS_API_BASE_URL
}

