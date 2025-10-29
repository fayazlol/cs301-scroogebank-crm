import { NextRequest, NextResponse } from "next/server"
import {
  ACCOUNTS_API_BASE_URL,
  extractAccessToken,
  handleProxyError,
  proxyResponse,
  unauthorizedResponse,
} from "../_utils"

async function forwardToBackend(
  request: NextRequest,
  id: string,
  init: RequestInit,
): Promise<NextResponse> {
  const token = extractAccessToken(request)
  if (!token) {
    return unauthorizedResponse()
  }

  try {
    const backendResponse = await fetch(`${ACCOUNTS_API_BASE_URL}/api/accounts/${id}`, {
      ...init,
      headers: {
        Authorization: `Bearer ${token}`,
        ...(init.headers ?? {}),
      },
      cache: "no-store",
    })

    return await proxyResponse(backendResponse)
  } catch (error) {
    return handleProxyError(error)
  }
}

export async function GET(request: NextRequest, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params
  return forwardToBackend(request, id, { method: "GET" })
}

export async function PUT(request: NextRequest, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params
  try {
    const payload = await request.json()
    return forwardToBackend(request, id, {
      method: "PUT",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
    })
  } catch (error) {
    return handleProxyError(error)
  }
}

export async function DELETE(request: NextRequest, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params
  return forwardToBackend(request, id, { method: "DELETE" })
}
