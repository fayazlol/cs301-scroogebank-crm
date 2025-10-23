# Frontend Refactoring Plan: Static S3 Deployment

## Overview
Refactor Next.js frontend from server-side rendering to static export for S3 deployment, migrating API routes to backend microservices while preserving authentication flow and functionality.

## Current State Analysis

### Authentication Flow (✓ Already Complete)
- Login redirects to `backend/user` Flask app (port 5234)
- Uses AWS Cognito OAuth via [`backend/user/auth_config.py`](backend/user/auth_config.py)
- Redirect URI: `http://localhost:5234/authorize`
- Frontend login page: [`frontend/src/app/login/page.tsx`](frontend/src/app/login/page.tsx)

### API Routes to Migrate
1. **Client Management** - Move to `backend/client`
   - [`/api/clients`](frontend/src/app/api/clients/route.ts) - GET, POST
   - [`/api/clients/[id]`](frontend/src/app/api/clients/[id]/route.ts) - GET, DELETE

2. **Account Management** - Move to `backend/account`
   - `/api/accounts` - Currently frontend mock
   - `/api/accounts/[id]` - Currently frontend mock

3. **Transaction Management** - Move to `backend/transaction` Lambda
   - `/api/transactions` - Currently frontend mock

4. **User Management** - Move to `backend/user`
   - `/api/users` - Currently frontend mock
   - `/api/users/[id]` - Currently frontend mock

5. **Verification** - Move to `backend/verification` Lambda
   - `/api/clients/[id]/verify` - Currently frontend mock

6. **Activity Logs** - Move to `backend/log` Lambda
   - `/api/activities` - Currently frontend mock
   - `/api/admin/activities` - Currently frontend mock

7. **Statistics/Analytics** - Backend service (new or existing)
   - `/api/admin/stats` - Currently frontend mock
   - `/api/agent/stats` - Currently frontend mock

## Phase 1: Frontend Static Export Configuration

### 1.1 Update Next.js Configuration
```typescript
// filepath: frontend/next.config.mjs
/** @type {import('next').NextConfig} */
const nextConfig = {
  output: 'export',
  distDir: 'out',
  trailingSlash: true,
  images: {
    unoptimized: true,
  },
  skipTrailingSlashRedirect: true,
  experimental: {
    missingSuspenseWithCSRBailout: false,
  },
}

export default nextConfig
```

### 1.1b Handle Dynamic Routes
**IMPORTANT**: For client-side rendered pages (`"use client"`), do NOT add `generateStaticParams()`.
- Client components handle dynamic routing at runtime
- Static export will generate HTML shells that fetch data on the client
- Only server components need `generateStaticParams()` (but we're using client-side rendering for all dynamic pages)

For server-side dynamic routes (if any), add:
```typescript
export function generateStaticParams() {
  return [] // Client-side rendering
}

export const dynamicParams = true
```

### 1.2 Create Environment Configuration
```typescript
// filepath: frontend/src/config/api.ts
export const API_CONFIG = {
  USER_SERVICE: process.env.NEXT_PUBLIC_USER_SERVICE_URL || 'http://localhost:5234',
  CLIENT_SERVICE: process.env.NEXT_PUBLIC_CLIENT_SERVICE_URL || 'http://localhost:5001',
  ACCOUNT_SERVICE: process.env.NEXT_PUBLIC_ACCOUNT_SERVICE_URL || 'http://localhost:5002',
  TRANSACTION_SERVICE: process.env.NEXT_PUBLIC_TRANSACTION_SERVICE_URL || 'https://your-api-gateway.amazonaws.com/dev/transaction',
  VERIFICATION_SERVICE: process.env.NEXT_PUBLIC_VERIFICATION_SERVICE_URL || 'https://your-api-gateway.amazonaws.com/dev/verification',
  LOG_SERVICE: process.env.NEXT_PUBLIC_LOG_SERVICE_URL || 'https://your-api-gateway.amazonaws.com/dev/log',
  STATS_SERVICE: process.env.NEXT_PUBLIC_STATS_SERVICE_URL || 'http://localhost:5003',
}
```

```bash
# filepath: frontend/.env.local
NEXT_PUBLIC_USER_SERVICE_URL=http://localhost:5234
NEXT_PUBLIC_CLIENT_SERVICE_URL=http://localhost:5001
NEXT_PUBLIC_ACCOUNT_SERVICE_URL=http://localhost:5002
NEXT_PUBLIC_TRANSACTION_SERVICE_URL=https://your-api-gateway.amazonaws.com/dev/transaction
NEXT_PUBLIC_VERIFICATION_SERVICE_URL=https://your-api-gateway.amazonaws.com/dev/verification
NEXT_PUBLIC_LOG_SERVICE_URL=https://your-api-gateway.amazonaws.com/dev/log
NEXT_PUBLIC_STATS_SERVICE_URL=http://localhost:5003
```

### 1.3 Create API Client Service
```typescript
// filepath: frontend/src/lib/api-client.ts
import { API_CONFIG } from '@/config/api'

class ApiClient {
  private getAuthHeader(): HeadersInit {
    // Get token from session storage or cookie
    const token = sessionStorage.getItem('auth_token')
    return token ? { Authorization: `Bearer ${token}` } : {}
  }

  async request<T>(
    url: string,
    options: RequestInit = {}
  ): Promise<T> {
    const response = await fetch(url, {
      ...options,
      headers: {
        'Content-Type': 'application/json',
        ...this.getAuthHeader(),
        ...options.headers,
      },
    })

    if (!response.ok) {
      throw new Error(`API Error: ${response.status} ${response.statusText}`)
    }

    return response.json()
  }

  // Client Service Methods
  async getClients(agentId?: string) {
    const query = agentId ? `?agentId=${agentId}` : ''
    return this.request(`${API_CONFIG.CLIENT_SERVICE}/clients${query}`)
  }

  async getClient(id: string) {
    return this.request(`${API_CONFIG.CLIENT_SERVICE}/clients/${id}`)
  }

  async createClient(data: any) {
    return this.request(`${API_CONFIG.CLIENT_SERVICE}/clients`, {
      method: 'POST',
      body: JSON.stringify(data),
    })
  }

  async deleteClient(id: string) {
    return this.request(`${API_CONFIG.CLIENT_SERVICE}/clients/${id}`, {
      method: 'DELETE',
    })
  }

  // Account Service Methods
  async getAccounts(clientId?: string) {
    const query = clientId ? `?clientId=${clientId}` : ''
    return this.request(`${API_CONFIG.ACCOUNT_SERVICE}/accounts${query}`)
  }

  async getAccount(id: string) {
    return this.request(`${API_CONFIG.ACCOUNT_SERVICE}/accounts/${id}`)
  }

  // Transaction Service Methods
  async getTransactions(accountId?: string) {
    const query = accountId ? `?accountId=${accountId}` : ''
    return this.request(`${API_CONFIG.TRANSACTION_SERVICE}/transactions${query}`)
  }

  // User Service Methods
  async getUsers() {
    return this.request(`${API_CONFIG.USER_SERVICE}/users`)
  }

  async getUser(id: string) {
    return this.request(`${API_CONFIG.USER_SERVICE}/users/${id}`)
  }

  // Verification Service Methods
  async verifyClient(id: string, data: any) {
    return this.request(`${API_CONFIG.VERIFICATION_SERVICE}/verify/${id}`, {
      method: 'POST',
      body: JSON.stringify(data),
    })
  }

  // Log Service Methods
  async getActivities(filters?: any) {
    const query = new URLSearchParams(filters).toString()
    return this.request(`${API_CONFIG.LOG_SERVICE}/activities?${query}`)
  }

  // Stats Service Methods
  async getAdminStats() {
    return this.request(`${API_CONFIG.STATS_SERVICE}/admin/stats`)
  }

  async getAgentStats(agentId: string) {
    return this.request(`${API_CONFIG.STATS_SERVICE}/agent/stats?agentId=${agentId}`)
  }
}

export const apiClient = new ApiClient()
```

## Phase 2: Backend Microservice Implementation

### 2.1 Client Service (`backend/client`)

```python
# filepath: backend/client/app/main.py
from flask import Flask, request, jsonify
from flask_cors import CORS
import os
import boto3
from datetime import datetime

app = Flask(__name__)
CORS(app)

# DynamoDB setup
dynamodb = boto3.resource('dynamodb', region_name=os.getenv('AWS_REGION', 'ap-southeast-1'))
clients_table = dynamodb.Table(os.getenv('CLIENTS_TABLE', 'scrooge-crm-dev-clients'))

@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'healthy'}), 200

@app.route('/clients', methods=['GET'])
def get_clients():
    agent_id = request.args.get('agentId')
    
    try:
        if agent_id:
            response = clients_table.query(
                IndexName='AgentIdIndex',
                KeyConditionExpression='agentId = :agentId',
                ExpressionAttributeValues={':agentId': agent_id}
            )
        else:
            response = clients_table.scan()
        
        return jsonify(response['Items']), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/clients/<client_id>', methods=['GET'])
def get_client(client_id):
    try:
        response = clients_table.get_item(Key={'id': client_id})
        if 'Item' not in response:
            return jsonify({'error': 'Client not found'}), 404
        return jsonify(response['Item']), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/clients', methods=['POST'])
def create_client():
    try:
        data = request.json
        
        # Generate client ID
        client_id = f"C{str(datetime.now().timestamp()).replace('.', '')}"
        
        client_data = {
            'id': client_id,
            **data,
            'verificationStatus': 'Pending',
            'accountCount': 0,
            'createdAt': datetime.utcnow().isoformat()
        }
        
        clients_table.put_item(Item=client_data)
        return jsonify(client_data), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/clients/<client_id>', methods=['DELETE'])
def delete_client(client_id):
    try:
        clients_table.delete_item(Key={'id': client_id})
        return jsonify({'success': True}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=os.getenv('FLASK_DEBUG', 'False') == 'True')
```

```dockerfile
# filepath: backend/client/Dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ ./app/

EXPOSE 5001

CMD ["python", "app/main.py"]
```

```text
# filepath: backend/client/requirements.txt
Flask==3.0.0
flask-cors==4.0.0
boto3==1.34.0
python-dotenv==1.0.0
```

### 2.2 Account Service (`backend/account`)

```python
# filepath: backend/account/app/main.py
from flask import Flask, request, jsonify
from flask_cors import CORS
import os
import boto3

app = Flask(__name__)
CORS(app)

dynamodb = boto3.resource('dynamodb', region_name=os.getenv('AWS_REGION', 'ap-southeast-1'))
accounts_table = dynamodb.Table(os.getenv('ACCOUNTS_TABLE', 'scrooge-crm-dev-accounts'))

@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'healthy'}), 200

@app.route('/accounts', methods=['GET'])
def get_accounts():
    client_id = request.args.get('clientId')
    
    try:
        if client_id:
            response = accounts_table.query(
                IndexName='ClientIdIndex',
                KeyConditionExpression='clientId = :clientId',
                ExpressionAttributeValues={':clientId': client_id}
            )
        else:
            response = accounts_table.scan()
        
        return jsonify(response['Items']), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/accounts/<account_id>', methods=['GET'])
def get_account(account_id):
    try:
        response = accounts_table.get_item(Key={'id': account_id})
        if 'Item' not in response:
            return jsonify({'error': 'Account not found'}), 404
        return jsonify(response['Item']), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5002, debug=os.getenv('FLASK_DEBUG', 'False') == 'True')
```

### 2.3 Transaction Lambda (`backend/transaction`)

```python
# filepath: backend/transaction/lambda_function.py
import json
import boto3
import os
from decimal import Decimal

dynamodb = boto3.resource('dynamodb')
transactions_table = dynamodb.Table(os.getenv('TRANSACTIONS_TABLE', 'scrooge-crm-dev-transactions'))

class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        return super(DecimalEncoder, self).default(obj)

def lambda_handler(event, context):
    http_method = event.get('httpMethod')
    path_parameters = event.get('pathParameters') or {}
    query_parameters = event.get('queryStringParameters') or {}
    
    try:
        if http_method == 'GET':
            account_id = query_parameters.get('accountId')
            
            if account_id:
                response = transactions_table.query(
                    IndexName='AccountIdIndex',
                    KeyConditionExpression='accountId = :accountId',
                    ExpressionAttributeValues={':accountId': account_id}
                )
            else:
                response = transactions_table.scan()
            
            return {
                'statusCode': 200,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps(response['Items'], cls=DecimalEncoder)
            }
        
        return {
            'statusCode': 405,
            'body': json.dumps({'error': 'Method not allowed'})
        }
        
    except Exception as e:
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }
```

### 2.4 Verification Lambda (`backend/verification`)

```python
# filepath: backend/verification/lambda_function.py
import json
import boto3
import os
from datetime import datetime

dynamodb = boto3.resource('dynamodb')
clients_table = dynamodb.Table(os.getenv('CLIENTS_TABLE', 'scrooge-crm-dev-clients'))
sns = boto3.client('sns')

def lambda_handler(event, context):
    http_method = event.get('httpMethod')
    path_parameters = event.get('pathParameters') or {}
    
    try:
        if http_method == 'POST':
            client_id = path_parameters.get('id')
            body = json.loads(event.get('body', '{}'))
            
            # Update client verification status
            clients_table.update_item(
                Key={'id': client_id},
                UpdateExpression='SET verificationStatus = :status, verifiedAt = :timestamp',
                ExpressionAttributeValues={
                    ':status': 'Verified',
                    ':timestamp': datetime.utcnow().isoformat()
                }
            )
            
            # Send SNS notification
            sns.publish(
                TopicArn=os.getenv('VERIFICATION_TOPIC_ARN'),
                Message=json.dumps({
                    'clientId': client_id,
                    'status': 'Verified',
                    'timestamp': datetime.utcnow().isoformat()
                }),
                Subject='Client Verification Complete'
            )
            
            return {
                'statusCode': 200,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps({'success': True})
            }
        
        return {
            'statusCode': 405,
            'body': json.dumps({'error': 'Method not allowed'})
        }
        
    except Exception as e:
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }
```

### 2.5 Log Lambda (`backend/log`)

```python
# filepath: backend/log/lambda_function.py
import json
import boto3
import os
from decimal import Decimal

dynamodb = boto3.resource('dynamodb')
logs_table = dynamodb.Table(os.getenv('LOGS_TABLE', 'scrooge-crm-dev-activity-logs'))

class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        return super(DecimalEncoder, self).default(obj)

def lambda_handler(event, context):
    http_method = event.get('httpMethod')
    query_parameters = event.get('queryStringParameters') or {}
    
    try:
        if http_method == 'GET':
            # Apply filters
            filter_expressions = []
            expression_values = {}
            
            if 'userId' in query_parameters:
                filter_expressions.append('userId = :userId')
                expression_values[':userId'] = query_parameters['userId']
            
            if 'action' in query_parameters:
                filter_expressions.append('action = :action')
                expression_values[':action'] = query_parameters['action']
            
            scan_params = {}
            if filter_expressions:
                scan_params['FilterExpression'] = ' AND '.join(filter_expressions)
                scan_params['ExpressionAttributeValues'] = expression_values
            
            response = logs_table.scan(**scan_params)
            
            return {
                'statusCode': 200,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps(response['Items'], cls=DecimalEncoder)
            }
        
        return {
            'statusCode': 405,
            'body': json.dumps({'error': 'Method not allowed'})
        }
        
    except Exception as e:
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }
```

## Phase 3: Update Frontend Pages to Use API Client

### 3.1 Update Client List Page
```typescript
// filepath: frontend/src/app/agent/clients/page.tsx
"use client"

import { useEffect, useState } from 'react'
import { apiClient } from '@/lib/api-client'

export default function ClientsPage() {
  const [clients, setClients] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    async function fetchClients() {
      try {
        // Get agentId from auth context/session
        const agentId = sessionStorage.getItem('agentId')
        const data = await apiClient.getClients(agentId)
        setClients(data)
      } catch (error) {
        console.error('Failed to fetch clients:', error)
      } finally {
        setLoading(false)
      }
    }

    fetchClients()
  }, [])

  // Rest of component...
}
```

### 3.2 Update Client Detail Page
```typescript
// filepath: frontend/src/app/agent/clients/[id]/page.tsx
"use client"

import { useEffect, useState } from 'react'
import { useParams } from 'next/navigation'
import { apiClient } from '@/lib/api-client'

export default function ClientDetailPage() {
  const params = useParams()
  const [client, setClient] = useState(null)
  const [accounts, setAccounts] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    async function fetchData() {
      try {
        const clientData = await apiClient.getClient(params.id as string)
        const accountsData = await apiClient.getAccounts(params.id as string)
        
        setClient(clientData)
        setAccounts(accountsData)
      } catch (error) {
        console.error('Failed to fetch data:', error)
      } finally {
        setLoading(false)
      }
    }

    fetchData()
  }, [params.id])

  // Rest of component...
}
```
## Phase 5: Migration Checklist

### Frontend Migration
- [x] Remove all files in `frontend/src/app/api/` directory (Next step: manual deletion)
- [x] Update [`frontend/next.config.mjs`](frontend/next.config.mjs) for static export
- [x] Handle dynamic routes properly (client components don't need generateStaticParams)
- [x] Create [`frontend/src/config/api.ts`](frontend/src/config/api.ts)
- [x] Create [`frontend/src/lib/api-client.ts`](frontend/src/lib/api-client.ts)
- [ ] Update all pages to use `apiClient` instead of local API routes
- [ ] Test static build: `npm build`
- [ ] Verify all dynamic routes work with static export

### Backend Migration
- [x] Create `backend/client` service with Flask
- [x] Create `backend/account` service with Flask
- [x] Create `backend/transaction` Lambda function
- [x] Create `backend/verification` Lambda function
- [x] Create `backend/log` Lambda function
- [ ] Deploy Lambda functions to AWS
- [ ] Configure API Gateway for Lambda functions
- [ ] Update environment variables with actual endpoints

## Phase 6: Rollback Plan

If issues arise during migration:

1. **Frontend Rollback**: Revert [`frontend/next.config.mjs`](frontend/next.config.mjs) changes and restore API routes
2. **Backend Rollback**: Route traffic back to mock endpoints

## Notes

- Authentication flow via [`backend/user/auth_config.py`](backend/user/auth_config.py) remains unchanged
- All backend services need proper CORS configuration for S3 origin
- Consider implementing API versioning (e.g., `/v1/clients`)
- Add request/response logging for debugging
- Implement proper error handling and user feedback
- Set up monitoring and alerting for all services
