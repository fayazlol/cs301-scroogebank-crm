// Use a client-visible env var when available so the frontend can talk directly
// to the backend in development (when Next API routes are disabled). Fall
// back to the Next API proxy path for default behavior.
const CHATBOT_API_BASE_URL = (process.env.NEXT_PUBLIC_CHATBOT_API_URL as string) ?? '/api/assistant'

export interface ChatbotQueryResponse {
  response: string
  session_id?: string
  authenticated_user?: string
  user_role?: string
}

export interface ChatbotQueryRequest {
  query: string
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${CHATBOT_API_BASE_URL}${path}`, {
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
        `Unexpected HTML response from chatbot API (status ${response.status}). ` +
          `This often means the API route is missing or CHATBOT_API_BASE_URL is wrong. ` +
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

export async function sendQuery(payload: ChatbotQueryRequest): Promise<ChatbotQueryResponse> {
  const body = {
    query: payload.query
  }

  const data = await request<ChatbotQueryResponse>('/query', {
    method: 'POST',
    body: JSON.stringify(body),
  })

  return data
}

export function getChatbotApiBaseUrl(): string {
  return CHATBOT_API_BASE_URL
}
