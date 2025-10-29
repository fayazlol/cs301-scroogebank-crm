import { NextRequest, NextResponse } from "next/server"
import {
  ACCOUNTS_API_BASE_URL,
  extractAccessToken,
  handleProxyError,
  proxyResponse,
  unauthorizedResponse,
} from "../../_utils"

export async function GET(request: NextRequest) {
  const token = extractAccessToken(request)
  if (!token) {
    return unauthorizedResponse()
  }

  try {
    const backendResponse = await fetch(`${ACCOUNTS_API_BASE_URL}/api/accounts/agent/my-accounts`, {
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
