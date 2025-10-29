import type { FrontendUser } from './auth'

const ACCOUNTS_API_BASE_URL = process.env.NEXT_PUBLIC_ACCOUNTS_API_URL ?? 'http://localhost:8000'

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

export interface UpdateAccountRequest {
  accountType?: string
  accountStatus?: string
  branchId?: string
}

function requireToken(token: string | null | undefined): asserts token is string {
  if (!token) {
    throw new Error('Missing authentication token for account service call')
  }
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

async function request<T>(path: string, token: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${ACCOUNTS_API_BASE_URL}${path}`, {
    ...init,
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
      ...(init?.headers ?? {}),
    },
  })

  if (!response.ok) {
    const message = await response.text()
    throw new Error(message || `Accounts service request failed with status ${response.status}`)
  }

  if (response.status === 204) {
    // @ts-expect-error - caller should ignore value when expecting void
    return undefined
  }

  return response.json() as Promise<T>
}

export async function fetchAccountsForAgent(token: string): Promise<AccountModel[]> {
  requireToken(token)
  const data = await request<AccountApiModel[]>('/api/accounts/agent/my-accounts', token)
  return data.map(normalizeAccount)
}

export async function fetchAccountsForClient(clientId: string, token: string): Promise<AccountModel[]> {
  requireToken(token)
  // Currently the backend exposes a "get by client" endpoint that returns a single record.
  // Until the API supports returning a list, fetch all agent accounts and filter client side.
  const accounts = await fetchAccountsForAgent(token)
  return accounts.filter((account) => account.clientId === clientId)
}

export async function deleteAccountById(accountId: string, token: string): Promise<void> {
  requireToken(token)
  await request<void>(`/api/accounts/${accountId}`, token, { method: 'DELETE' })
}

export async function createAccount(payload: CreateAccountRequest, token: string): Promise<AccountModel> {
  requireToken(token)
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

  const data = await request<AccountApiModel>('/api/accounts/', token, {
    method: 'POST',
    body: JSON.stringify(body),
  })

  return normalizeAccount(data)
}

export async function updateAccount(accountId: string, payload: UpdateAccountRequest, token: string): Promise<AccountModel> {
  requireToken(token)
  const body: Record<string, unknown> = {}

  if (payload.accountType) {
    body.account_type = payload.accountType
  }
  if (payload.accountStatus) {
    body.account_status = payload.accountStatus
  }
  if (payload.branchId) {
    body.branch_id = payload.branchId
  }

  const data = await request<AccountApiModel>(`/api/accounts/${accountId}`, token, {
    method: 'PUT',
    body: JSON.stringify(body),
  })

  return normalizeAccount(data)
}

export function getAccountsApiBaseUrl(): string {
  return ACCOUNTS_API_BASE_URL
}
