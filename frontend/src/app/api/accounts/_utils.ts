import { NextRequest, NextResponse } from "next/server"

export const ACCOUNTS_API_BASE_URL = process.env.NEXT_PUBLIC_ACCOUNTS_API_URL ?? "http://localhost:8000"

export function extractAccessToken(request: NextRequest): string | null {
  return request.cookies.get("cognito_access_token")?.value ?? null
}

export function unauthorizedResponse(): NextResponse {
  return NextResponse.json({ error: "Unauthorized" }, { status: 401 })
}

export async function proxyResponse(backendResponse: Response): Promise<NextResponse> {
  const contentType = backendResponse.headers.get("content-type") ?? ""

  if (backendResponse.status === 204) {
    return new NextResponse(null, { status: backendResponse.status })
  }

  if (contentType.includes("application/json")) {
    const data = await backendResponse.json()
    return NextResponse.json(data, { status: backendResponse.status })
  }

  const text = await backendResponse.text()
  const headers = contentType ? { "Content-Type": contentType } : undefined
  return new NextResponse(text, { status: backendResponse.status, headers })
}

export function handleProxyError(error: unknown): NextResponse {
  console.error("Accounts proxy error:", error)
  return NextResponse.json({ error: "Accounts service unavailable" }, { status: 502 })
}
