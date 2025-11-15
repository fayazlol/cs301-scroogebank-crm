// Use a client-visible env var when available so the frontend can talk directly
// to the backend in development (when Next API routes are disabled). Fall
// back to the Next API proxy path for default behavior.
const ACCOUNTS_API_BASE_URL = (process.env.NEXT_PUBLIC_ACCOUNTS_API_URL as string) ?? '/api/accounts'

export interface AccountApiModel {
  account_id: string
  client_id: string
  preferred_username: string
  account_type: string
  account_status: string
  opening_date: string
  initial_deposit: string | number
  currency: string
  branch_id: string
  is_active?: boolean
  created_at?: string
  updated_at?: string | null
}

export interface AccountModel {
  accountId: string
  clientId: string
  accountType: string
  accountStatus: string
  openingDate: string
  initialDeposit: number
  currency: string
  branchId: string
  preferredUsername: string
}

export interface CreateAccountRequest {
  clientId: string
  accountType: string
  accountStatus?: string
  openingDate?: string
  initialDeposit: number
  currency?: string
  branchId: string
}

function normalizeAccount(apiModel: AccountApiModel): AccountModel {
  return {
    accountId: apiModel.account_id,
    clientId: apiModel.client_id,
    accountType: apiModel.account_type,
    accountStatus: apiModel.account_status,
    openingDate: apiModel.opening_date,
    initialDeposit: typeof apiModel.initial_deposit === 'number'
      ? apiModel.initial_deposit
      : Number(apiModel.initial_deposit),
    currency: apiModel.currency,
    branchId: apiModel.branch_id,
    preferredUsername: apiModel.preferred_username,
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${ACCOUNTS_API_BASE_URL}${path}`, {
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
        `Unexpected HTML response from accounts API (status ${response.status}). ` +
          `This often means the API route is missing or ACCOUNTS_API_BASE_URL is wrong. ` +
          `Preview: ${html.slice(0, 240)}`,
      )
    }

    const message = await response.text()
    throw new Error(message || `Accounts service request failed with status ${response.status}`)
  }

  if (response.status === 204) {
    // @ts-expect-error - caller should ignore value when expecting void
    return undefined
  }

  return response.json() as Promise<T>
}

export async function fetchAccountsForAgent(): Promise<AccountModel[]> {
  const data = await request<AccountApiModel[]>('/agent/my-accounts')
  return data.map(normalizeAccount)
}

export async function fetchAccountsForClient(clientId: string): Promise<AccountModel[]> {
  // Currently the backend exposes a "get by client" endpoint that returns a single record.
  // Until the API supports returning a list, fetch all agent accounts and filter client side.
  const accounts = await fetchAccountsForAgent()
  return accounts.filter((account) => account.clientId === clientId)
}

export async function deleteAccountById(accountId: string): Promise<void> {
  await request<void>(`/${accountId}`, { method: 'DELETE' })
}

export async function updateAccountStatus(accountId: string, status: string): Promise<AccountModel> {
  const body = { status }
  const data = await request<AccountApiModel>(`/${accountId}/status`, {
    method: 'PATCH',
    body: JSON.stringify(body),
  })
  return normalizeAccount(data)
}

export async function createAccount(payload: CreateAccountRequest): Promise<AccountModel> {
  const initialDepositRounded = Math.round(payload.initialDeposit * 100) / 100
  const body = {
    client_id: payload.clientId,
    account_type: payload.accountType,
    account_status: payload.accountStatus ?? 'Pending',
    opening_date: (payload.openingDate ?? new Date().toISOString().slice(0, 10)),
    initial_deposit: initialDepositRounded.toFixed(2),
    currency: (payload.currency ?? 'SGD').toUpperCase(),
    branch_id: payload.branchId,
  }

  const data = await request<AccountApiModel>('/', {
    method: 'POST',
    body: JSON.stringify(body),
  })

  return normalizeAccount(data)
}

export function getAccountsApiBaseUrl(): string {
  return ACCOUNTS_API_BASE_URL
}
