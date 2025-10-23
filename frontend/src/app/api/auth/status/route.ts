import { NextRequest, NextResponse } from 'next/server'

export async function GET(request: NextRequest) {
  try {
    const backendUrl = 'http://localhost:5234'
    const response = await fetch(`${backendUrl}/`, {
      method: 'GET',
      headers: {
        'Cookie': request.headers.get('cookie') || '',
        'Content-Type': 'application/json',
      },
    })

    if (!response.ok) {
      return NextResponse.json({ authenticated: false, user: null })
    }

    const html = await response.text()
    const userMatch = html.match(/Welcome, ([^!]+)!/)
    
    if (userMatch) {
      // Extract user data from the HTML response
      const emailMatch = html.match(/<strong>Email:<\/strong> ([^<]+)/)
      const fullNameMatch = html.match(/<strong>Full Name:<\/strong> ([^<]+)/)
      const preferredUsernameMatch = html.match(/<strong>Preferred Username:<\/strong> ([^<]+)/)
      const groupMatch = html.match(/<strong>Group:<\/strong> ([^<]+)/)
      const subMatch = html.match(/<strong>User ID:<\/strong> ([^<]+)/)

      const user = {
        email: emailMatch ? emailMatch[1].trim() : '',
        family_name: fullNameMatch ? fullNameMatch[1].trim().split(' ')[1] : undefined,
        given_name: fullNameMatch ? fullNameMatch[1].trim().split(' ')[0] : undefined,
        sub: subMatch ? subMatch[1].trim() : '',
        preferred_username: preferredUsernameMatch && preferredUsernameMatch[1] !== 'Not set' 
          ? preferredUsernameMatch[1].trim() 
          : undefined,
        group: groupMatch && groupMatch[1] !== 'Not assigned' 
          ? groupMatch[1].trim() 
          : undefined,
      }

      return NextResponse.json({ authenticated: true, user })
    }

    return NextResponse.json({ authenticated: false, user: null })
  } catch (error) {
    console.error('Auth check failed:', error)
    return NextResponse.json({ authenticated: false, user: null })
  }
}
