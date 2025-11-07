// Use a client-visible env var when available so the frontend can talk directly
// to the backend in development (when Next API routes are disabled). Fall

import { fetchAccountsForAgent } from "./accounts-service"

const TRANSACTION_API_BASE_URL = (process.env.NEXT_PUBLIC_TRANSACTION_API_URL as string) ?? '/api/transactions'

export interface TransactionApiModel {
  id: string
  account_id: string
  receiver: string
  transaction: string
  amount: number
  date: string
  status: string
}

export interface TransactionModel {
  id: string
  accountId: string
  receiver: string
  transactionType: string
  transactionAmount: number
  transactionDate: string
  transactionStatus: string
}

export interface TransactionListResponse {
  transactions: TransactionApiModel[]
  count: number
}

export interface TransactionsByAccountResponse {
  account_ids: string[]
  transactions: TransactionApiModel[]
  count: number
}

function normalizeTransaction(apiModel: TransactionApiModel): TransactionModel {
  return {
    id: apiModel.id,
    accountId: apiModel.account_id,
    receiver: apiModel.receiver,
    transactionType: apiModel.transaction,
    transactionAmount: apiModel.amount,
    transactionDate: apiModel.date,
    transactionStatus: apiModel.status,
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${TRANSACTION_API_BASE_URL}${path}`, {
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
        `Unexpected HTML response from transactions API (status ${response.status}). ` +
          `This often means the API route is missing or TRANSACTION_API_BASE_URL is wrong. ` +
          `Preview: ${html.slice(0, 240)}`,
      )
    }

    const message = await response.text()
    throw new Error(message || `Transactions service request failed with status ${response.status}`)
  }

  if (response.status === 204) {
    // @ts-expect-error - caller should ignore value when expecting void
    return undefined
  }

  return response.json() as Promise<T>
}

export async function fetchAllTransactions(): Promise<TransactionModel[]> {
    const data = await request<TransactionListResponse>('', {
        method: 'GET',
    })

    return data.transactions.map(normalizeTransaction)
}

export async function fetchTransactionsForAgent(): Promise<TransactionModel[]> {
    const accounts = await fetchAccountsForAgent()
    const accountIds = accounts.map(account => account.accountId)

    if (accountIds.length === 0) {
        return []
    }

    const data = await request<TransactionsByAccountResponse>('', {
        method: 'POST',
        body: JSON.stringify({ account_ids: accountIds }),
    })

    return data.transactions.map(normalizeTransaction)
}

export function getTransactionsApiBaseUrl(): string {
  return TRANSACTION_API_BASE_URL
}
