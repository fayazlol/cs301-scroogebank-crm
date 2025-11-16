# Scrooge CRM - Cloud-Native Banking Platform

![AWS](https://img.shields.io/badge/AWS-Cloud-FF9900?logo=amazon-aws)
![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python)
![React](https://img.shields.io/badge/React-TypeScript-61DAFB?logo=react)
![Terraform](https://img.shields.io/badge/IaC-Terraform-7B42BC?logo=terraform)

> A serverless, cloud-native Customer Relationship Management system built on AWS for Scrooge Global Bank, demonstrating enterprise-grade microservices architecture and modern DevOps practices.

**CS301 IT Systems Architecture**

---

## 🎯 Overview

Scrooge CRM is a production-ready banking platform that leverages AWS serverless and containerized microservices to deliver a scalable, secure, and cost-effective solution for client management, account operations, and financial transaction processing.

### Key Features

- **Client Management** - Full CRUD operations with role-based access control
- **Account Services** - Multi-account management with transaction history and balance tracking
- **Transaction Processing** - High-throughput SFTP ingestion with automated validation
- **AI Assistant** - Intelligent chatbot for customer support powered by Google Generative AI
- **Audit Logging** - Comprehensive event-driven audit trails with DynamoDB
- **Email Notifications** - Automated SES integration for client CRUD actions and verification
- **Secure Authentication** - OAuth 2.0 with AWS Cognito and MFA

---

## 🎯 Images

---
<img width="2536" height="1378" alt="image" src="https://github.com/user-attachments/assets/2fca9bff-4eae-4225-9986-f24c0bd4cc3d" />
<img width="2561" height="1531" alt="image2" src="https://github.com/user-attachments/assets/2fb7b908-545f-4065-8a2e-95532b6bb8b9" />
<img width="2536" height="1344" alt="image3" src="https://github.com/user-attachments/assets/b906d7f4-8886-4ecc-b762-e9387e34fd35" />

---

## 🏗️ Architecture

### System Design

The platform follows a **microservices architecture** with a clear separation between containerized services (ECS Fargate) for synchronous operations and serverless functions (AWS Lambda) for event-driven workloads.

```
┌─────────────────────────────────────────────────────────────────┐
│                         CloudFront CDN                          │
│                    (React SPA Distribution)                     │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                  Application Load Balancer                      │
│              (Path-based routing to services)                   │
└─────────────────────────────────────────────────────────────────┘
                        │               │
        ┌───────────────┘               └───────────────┐
        ▼                                               ▼
┌──────────────────┐                          ┌──────────────────┐
│  Client Service  │                          │ Account Service  │
│   (ECS Fargate)  │                          │  (ECS Fargate)   │
│                  │                          │                  │
│ • Client CRUD    │                          │ • Account CRUD   │
│ • Profile Mgmt   │                          │ • Redis Cache    │
│ • Validation     │                          │ • Balance Check  │
└──────────────────┘                          └──────────────────┘
        │                                               │
        └───────────────┐               ┌───────────────┘
                        ▼               ▼
                  ┌─────────────────────────┐
                  │   Aurora PostgreSQL     │
                  │    (Multi-AZ RDS)       │
                  │                         │
                  │ • Clients               │
                  │ • Accounts              │
                  │ • Transactions          │
                  │ • Users                 │
                  └─────────────────────────┘
```

### Frontend Layer

**Technology:** React 18 + TypeScript with Material-UI components

- **Hosting:** AWS S3 with CloudFront CDN for global distribution
- **Authentication:** Integrated with AWS Cognito for OAuth 2.0 flows
- **State Management:** React Context API for lightweight state handling
- **Build Tool:** Vite for fast development and optimized production builds
- **Responsive Design:** Mobile-first approach with Material-UI theming

**Key Pages:**
- Client dashboard with search and filtering
- Account management with transaction history
- User profile and authentication flows
- Admin panel for system monitoring

### Backend Microservices (ECS Fargate)

**Client Service**
- RESTful API for client profile management
- CRUD operations with input validation
- Integration with Aurora PostgreSQL
- Deployed as containerized Flask application

**Account Service**
- Account lifecycle management (create, update, close)
- Transaction history retrieval
- Real-time balance calculations
- ElastiCache Redis integration for performance optimization
- Deployed as containerized Flask application

**Why ECS Fargate?**
- Long-running HTTP services requiring persistent connections
- Predictable traffic patterns with baseline load
- Easier integration with Application Load Balancer
- Container reusability across environments

### Serverless Functions (AWS Lambda)

**Transaction Processor**
- Processes financial transactions from SFTP landing zone (S3)
- Validates transaction format and business rules
- Writes to Aurora PostgreSQL via connection pooling
- Triggers SQS messages for downstream logging
- **Trigger:** S3 event on new file upload

**User Management Service**
- User authentication and authorization workflows
- JWT token generation and validation
- Password reset and email verification
- **Trigger:** API Gateway HTTP requests

**Mailer Service**
- Sends transactional emails via AWS SES
- Template rendering for different email types
- Retry logic with exponential backoff
- **Trigger:** SQS messages from other services

**Log Processor**
- Centralized audit logging for compliance
- Processes log events from SQS queue
- Batch writes to DynamoDB for cost optimization
- Supports multiple log types (user activity, transactions, system events)
- **Trigger:** SQS queue polling

**Assistant Service**
- AI-powered chatbot using Google Generative AI
- Natural language query processing
- Context-aware responses based on user session
- **Trigger:** API Gateway WebSocket connections

**Authentication Service (Cognito Lambda Triggers)**
- Pre-signup validation
- Post-authentication hooks
- Custom claims injection into JWT tokens
- **Trigger:** Cognito user pool events

**Why Lambda?**
- Event-driven workloads with variable traffic
- Cost optimization (pay per invocation)
- Automatic scaling without capacity planning
- Ideal for async processing and integrations

### Data Layer

**Aurora PostgreSQL (Multi-AZ)**
- Primary relational database for transactional data
- Automated backups with point-in-time recovery
- Read replicas for query performance
- Encrypted at rest with AWS KMS

**Tables:**
- `clients` - Client profile information
- `accounts` - Account details and balances
- `transactions` - Financial transaction records
- `users` - System users and authentication data

**ElastiCache (Redis)**
- Session storage for authenticated users
- Caching layer for frequently accessed account data
- Reduces database load for read-heavy operations
- Sub-millisecond response times

**DynamoDB**
- High-throughput audit log storage
- Time-series data with TTL for automatic cleanup
- Flexible schema for different log event types
- Cost-effective for write-heavy workloads

**Tables:**
- `audit_logs` - System-wide audit trail
- `user_activity` - User action tracking
- `transaction_logs` - Transaction processing events

**Amazon S3**
- SFTP landing zone for transaction file uploads
- Frontend static asset hosting
- Document storage for client files
- Versioning enabled for compliance

**Amazon SQS**
- Decouples services for async communication
- Dead Letter Queue (DLQ) for failed message handling
- Ensures at-least-once delivery guarantee
- Buffer for log processing to handle traffic spikes

### Infrastructure as Code

**Terraform Configuration**

All AWS resources are provisioned using Terraform for:
- Reproducible infrastructure across environments
- Version-controlled infrastructure changes
- Automated dependency management
- Easy environment teardown and recreation

**Key Modules:**
- `network.tf` - VPC, subnets, security groups, NAT gateways
- `database.tf` - Aurora cluster, ElastiCache, DynamoDB tables
- `compute.tf` - ECS clusters, task definitions, services
- `lambda.tf` - Lambda functions, IAM roles, event triggers
- `storage.tf` - S3 buckets, SQS queues
- `security.tf` - Cognito user pools, Secrets Manager

### Security Architecture

**Network Security**
- **VPC Isolation:** Private subnets for databases and backend services
- **Security Groups:** Whitelist-based ingress/egress rules
- **NACLs:** Additional network-level access control
- **NAT Gateway:** Secure outbound internet access for private subnets

**Authentication & Authorization**
- **AWS Cognito:** Centralized identity provider
- **OAuth 2.0 / OpenID Connect:** Industry-standard protocols
- **Multi-Factor Authentication:** MFA for enhanced security
- **JWT Tokens:** Stateless authentication with short expiration

**Data Security**
- **Encryption at Rest:** KMS encryption for RDS, S3, DynamoDB
- **Encryption in Transit:** TLS 1.2+ for all communications
- **Secrets Management:** AWS Secrets Manager for credentials
- **IAM Roles:** Principle of least privilege for service permissions

**Compliance**
- Comprehensive audit logging for regulatory requirements
- Automated backup retention policies
- Data residency controls (ap-southeast-1 region)

---

## 💻 Technology Stack

### Cloud & Infrastructure
- **AWS Services:** ECS, Lambda, Aurora RDS, Cognito, S3, CloudFront, ElastiCache, DynamoDB, SQS, SES
- **IaC:** Terraform 1.0+
- **CI/CD:** GitHub Actions
- **Containerization:** Docker

### Backend
- **Language:** Python 3.11
- **Framework:** Flask for REST APIs
- **ORM:** SQLAlchemy
- **AWS SDK:** boto3

### Frontend
- **Framework:** React 18 + TypeScript
- **UI Library:** Material-UI (MUI)
- **Build Tool:** Vite
- **State:** React Context API

---
### Login Credentials
Username: RootAdmin
Password: Password1.

Due to MFA being enabled, do contact Shahul @shahahik on Telegram, or hameedzr.2023@scis.smu.edu.sg via Email for the 2FA Code. You are able to create new accounts for testing via the RootAdmin.

## 🚀 Quick Start

### Prerequisites

- AWS Account with appropriate IAM permissions
- Terraform 1.0+
- Python 3.11+
- Node.js 18+
- Docker Desktop

### Infrastructure Deployment

```bash
# Configure AWS credentials
aws configure

# Initialize Terraform
cd terraform
terraform init

# Review infrastructure plan
terraform plan -var-file=terraform.tfvars

# Deploy infrastructure (takes ~15-20 minutes)
terraform apply -var-file=terraform.tfvars -auto-approve
```

### Backend Deployment

```bash
# Authenticate with ECR
aws ecr get-login-password --region ap-southeast-1 | \
  docker login --username AWS --password-stdin <account-id>.dkr.ecr.ap-southeast-1.amazonaws.com

# Build and push client service
cd backend/client
docker build -t scrooge-crm-client-app-dev .
docker tag scrooge-crm-client-app-dev:latest \
  <account-id>.dkr.ecr.ap-southeast-1.amazonaws.com/scrooge-crm-client-app-dev:latest
docker push <account-id>.dkr.ecr.ap-southeast-1.amazonaws.com/scrooge-crm-client-app-dev:latest

# Lambda functions deploy via GitHub Actions or manual zip upload
```

### Frontend Deployment

```bash
cd frontend
npm install
npm run build
aws s3 sync dist/ s3://scrooge-crm-frontend-bucket
aws cloudfront create-invalidation --distribution-id <id> --paths "/*"
```

### Local Development

```bash
# Backend
cd backend/client
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py

# Frontend
cd frontend
npm install
npm run dev
```

---

## 👥 Team - Group G1-T3

- **Aaron Poh**
- **Andre Leo**   
- **Ashley Chung** 
- **Mohamed Fayaz**
- **Shahul Hameed**
- **Lim Zhi Yang** 

---
