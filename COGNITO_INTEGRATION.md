# Cognito Authentication Integration

This integration connects the Next.js frontend with the Flask backend OAuth service using Amazon Cognito.

## How It Works

1. **User visits `http://localhost:3000/`** - The main page checks authentication status
2. **If not authenticated** - Redirects to `/login` which automatically redirects to backend OAuth flow
3. **Backend OAuth flow** - Handles Cognito authentication and redirects back to frontend
4. **Frontend receives user** - Based on user's group (admin/agent), redirects to appropriate dashboard

## Authentication Flow

```
Frontend (localhost:3000) → Backend OAuth (localhost:5234) → Cognito → Backend → Frontend Dashboard
```

## User Group Routing

- **Admin users** (`group: 'admin'`) → `/admin/dashboard`
- **Agent users** (`group: 'agent'`) → `/agent/dashboard`
- **Other/No group** → `/` (main page)

## Setup Instructions

### Backend Setup
1. Install dependencies:
   ```bash
   cd backend/user
   pip install -r requirements.txt
   ```

2. Start the backend OAuth service:
   ```bash
   python app.py
   ```
   Backend runs on `http://localhost:5234`

### Frontend Setup
1. Install dependencies:
   ```bash
   cd frontend
   npm install
   ```

2. Start the frontend development server:
   ```bash
   npm run dev
   ```
   Frontend runs on `http://localhost:3000`

## Testing the Integration

1. **Start both services** (backend on port 5234, frontend on port 3000)
2. **Visit `http://localhost:3000/`**
3. **Expected behavior:**
   - If not logged in: Redirects to Cognito login
   - After login: Redirects to appropriate dashboard based on user group
   - Header shows user info and logout option

## Key Files Modified

### Frontend
- `src/lib/auth-service.ts` - New service to communicate with backend
- `src/lib/auth.ts` - Updated to work with Cognito authentication
- `src/app/page.tsx` - Main page now checks auth and redirects
- `src/app/login/page.tsx` - Redirects to backend OAuth flow
- `src/components/auth/auth-provider.tsx` - Updated auth context
- `src/components/layout/header.tsx` - Added logout functionality
- `src/app/api/auth/status/route.ts` - New API endpoint for auth status

### Backend
- `app.py` - Added CORS support and frontend redirect logic
- `requirements.txt` - Added flask-cors dependency

## Configuration

Make sure your Cognito User Pool is configured with:
- **Callback URLs**: `http://localhost:5234/authorize`
- **Allowed scopes**: `openid email`
- **User groups**: `admin` and `agent` groups assigned to users
