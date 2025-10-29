import { NextRequest, NextResponse } from "next/server"
import {
  ACCOUNTS_API_BASE_URL,
  extractAccessToken,
  handleProxyError,
  proxyResponse,
  unauthorizedResponse,
} from "./_utils"

export async function GET(request: NextRequest) {
  const token = extractAccessToken(request)
  if (!token) {
    return unauthorizedResponse()
  }

  try {
    const backendUrl = `${ACCOUNTS_API_BASE_URL}/api/accounts${request.nextUrl.search}`
    const backendResponse = await fetch(backendUrl, {
      method: "GET",
      headers: {
        Authorization: `Bearer ${token}`,
      },
      cache: "no-store",
    })

    return await proxyResponse(backendResponse)
  } catch (error) {
    return handleProxyError(error)
  }
}

export async function POST(request: NextRequest) {
  const token = extractAccessToken(request)
  if (!token) {
    return unauthorizedResponse()
  }

  try {
    const payload = await request.json()
    const backendResponse = await fetch(`${ACCOUNTS_API_BASE_URL}/api/accounts/`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify(payload),
      cache: "no-store",
    })

    return await proxyResponse(backendResponse)
  } catch (error) {
    return handleProxyError(error)
  }
}
