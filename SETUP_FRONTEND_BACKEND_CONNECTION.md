# Frontend to Backend Connection Setup Guide

## Architecture Flow

```
Frontend (S3/CloudFront) → ALB → Backend Service
```

## Step 1: Backend CORS Configuration

The backend is already configured to handle CORS. Update the environment variable for production:

### For Development (Allow All):
```bash
# No CORS_ALLOWED_ORIGINS needed, defaults to *
```

### For Production (CloudFront + S3):
Set `CORS_ALLOWED_ORIGINS` in your backend environment variables:
```bash
CORS_ALLOWED_ORIGINS=https://your-cloudfront-domain.cloudfront.net,https://your-custom-domain.com
```

**Note:** Replace `your-cloudfront-domain.cloudfront.net` with your actual CloudFront distribution domain.

## Step 2: Frontend Environment Configuration

Since Next.js static export requires environment variables at **build time**, you need to set the ALB URL before building:

### Option A: Environment Variable at Build Time
```bash
# In your CI/CD pipeline or build script
export NEXT_PUBLIC_BACKEND_URL=https://your-alb-dns-name.region.elb.amazonaws.com
npm run build
```

### Option B: Create `.env.production` file (for local builds)
```bash
# frontend/.env.production
NEXT_PUBLIC_BACKEND_URL=https://your-alb-dns-name.region.elb.amazonaws.com
```

**Important:** The `NEXT_PUBLIC_` prefix makes the variable available in the browser. This is required for static exports.

## Step 3: ALB Configuration

### 3.1 Target Group
- Create a target group pointing to your backend service (ECS/Fargate/EC2)
- Health check path: `/health`
- Port: Backend service port (default: 8000)

### 3.2 Listener Rules
- Configure listener to forward traffic to the target group
- If using HTTPS, ensure SSL certificate is configured

### 3.3 Security Groups
- Allow inbound traffic on port 443 (HTTPS) or 80 (HTTP) from CloudFront
- Allow outbound traffic from ALB to backend service port

## Step 4: CloudFront Distribution Configuration

### 4.1 Origin Configuration
- **Origin Domain:** Your S3 bucket website endpoint (or custom domain)
- **Origin Protocol:** HTTP or HTTPS depending on your setup

### 4.2 Behaviors
- **Default behavior:** Cache static assets (JS, CSS, images)
- **Path pattern:** `/_next/static/*` - Cache for 1 year
- **Path pattern:** `/api/*` - **DO NOT CACHE** - Create a custom behavior with:
  - **Origin:** Your ALB (separate origin)
  - **Cache Policy:** CachingDisabled or Minimal
  - **Allowed HTTP Methods:** GET, HEAD, OPTIONS, PUT, POST, PATCH, DELETE

**Alternative:** Keep all API calls going directly to ALB from frontend (recommended for simplicity).

### 4.3 CloudFront CORS Headers (if needed)
If you're routing API calls through CloudFront, add CORS headers via CloudFront Functions or Lambda@Edge:
- `Access-Control-Allow-Origin`
- `Access-Control-Allow-Methods`
- `Access-Control-Allow-Headers`

## Step 5: Authentication Flow

### Option A: ALB with Cognito Authentication (Recommended)
1. Configure ALB to authenticate users with Cognito
2. ALB adds `X-Amzn-Oidc-Data` header to requests
3. Backend extracts and validates token from this header
4. Frontend makes requests directly to ALB (already configured)

### Option B: Frontend Manages Tokens
1. Frontend gets JWT token from Cognito
2. Frontend includes token in `Authorization: Bearer <token>` header
3. Backend validates token (already configured)
4. Update `api-client.ts` to include token if needed

## Step 6: Build and Deploy Frontend

```bash
# Set ALB URL
export NEXT_PUBLIC_BACKEND_URL=https://your-alb-url.amazonaws.com

# Build static site
cd frontend
npm run build

# This creates the 'out' directory with static files
# Upload contents of 'out' directory to S3 bucket
```

## Step 7: Testing

### Test CORS from Browser Console:
```javascript
fetch('https://your-alb-url.amazonaws.com/api/health', {
  method: 'GET',
  headers: {
    'Content-Type': 'application/json'
  }
})
.then(r => r.json())
.then(console.log)
.catch(console.error)
```

### Test from Frontend:
1. Deploy frontend to S3/CloudFront
2. Open browser console
3. Make an API call from the app
4. Check Network tab for:
   - Status 200 OK
   - No CORS errors
   - Correct response data

## Troubleshooting

### CORS Errors
- **Error:** "Access-Control-Allow-Origin" header missing
  - **Fix:** Check `CORS_ALLOWED_ORIGINS` in backend includes your CloudFront domain
  - **Fix:** Ensure backend is returning CORS headers on OPTIONS preflight requests

### API Calls Fail
- **Error:** Network error or timeout
  - **Fix:** Verify ALB target group health checks are passing
  - **Fix:** Check security groups allow traffic from CloudFront to ALB
  - **Fix:** Verify ALB DNS name is correct in `NEXT_PUBLIC_BACKEND_URL`

### 404 Errors
- **Error:** API endpoint not found
  - **Fix:** Verify ALB listener rules are forwarding to correct target group
  - **Fix:** Check backend service is running and healthy

### Authentication Errors
- **Error:** 401 Unauthorized
  - **Fix:** Verify token is being sent in request headers
  - **Fix:** Check Cognito configuration matches between frontend and backend
  - **Fix:** If using ALB auth, verify `X-Amzn-Oidc-Data` header is present

## Example Production Environment Variables

### Backend (.env or ECS Task Definition):
```bash
CORS_ALLOWED_ORIGINS=https://d1234567890.cloudfront.net
COGNITO_REGION=us-east-1
COGNITO_USER_POOL_ID=us-east-1_XXXXXXXXX
COGNITO_CLIENT_ID=xxxxxxxxxxxxxxxxxxxxxxxxxx
DB_HOST=your-rds-endpoint.rds.amazonaws.com
DB_PORT=5432
DB_NAME=scroogebank
DB_USER=db_user
DB_PASSWORD=your-secure-password
```

### Frontend (Build-time):
```bash
NEXT_PUBLIC_BACKEND_URL=https://scrooge-alb-1234567890.us-east-1.elb.amazonaws.com
```

## Security Best Practices

1. **Use HTTPS everywhere** - CloudFront → ALB → Backend
2. **Restrict CORS origins** - Don't use `*` in production
3. **Use ALB with WAF** - Protect against common attacks
4. **Validate tokens server-side** - Never trust client-side validation
5. **Use environment variables** - Never hardcode URLs or secrets
6. **Enable CloudFront logging** - Monitor for suspicious activity

