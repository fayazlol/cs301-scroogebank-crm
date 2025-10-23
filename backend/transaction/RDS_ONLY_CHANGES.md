# Lambda Transaction Workflow - RDS-Only Mode Changes

## Summary
The Lambda transaction workflow has been modified to **ONLY save to RDS** and no longer supports in-memory storage.

---

## Files Modified

### 1. `repository.py` - Complete RDS-Only Refactor

#### Changes Made:
- **Removed in-memory storage option** - No fallback to dict/local storage
- **Made RDS configuration required** - Throws `ValueError` if DB credentials missing
- **Added strict validation** - Checks all required environment variables on startup
- **Enhanced logging** - Detailed logging for database initialization and schema creation
- **Fixed SQL syntax** - Added semicolons to all CREATE statements
- **Removed dual-mode logic** - All methods now only use RDS

#### Key Method Changes:
- `__init__()` - Now requires all DB environment variables, no fallback
- `_init_rds()` - Enhanced logging, raises `DatabaseError` on failure (no fallback)
- `_init_schema()` - Detailed step-by-step logging with ✓/✗ indicators
- `save()`, `find_by_id()`, `find_all()`, `find_by_client_id()`, `delete()`, `count()` - All simplified to RDS-only

#### Required Environment Variables:
```bash
DB_ENDPOINT       # RDS cluster endpoint (REQUIRED)
DB_NAME           # Database name (REQUIRED)
DB_USERNAME       # Database username (REQUIRED)
DB_PASSWORD       # Database password (REQUIRED)
DB_PORT           # Database port (default: 5432)
```

### 2. `processor.py` - Enhanced Save Logging

#### Changes Made:
- Enhanced `_save_transactions()` method with better logging
- Added progress indicators (emoji) for easier log reading
- Added detailed error logging with stack traces
- Added transaction count progress (1/10, 2/10, etc.)

---

## Why Database Might Not Be Initializing

### Possible Causes:

#### 1. **Missing Environment Variables**
The Lambda might not have all required environment variables set:
```bash
DB_ENDPOINT       # Must be set
DB_NAME           # Must be set
DB_USERNAME       # Must be set
DB_PASSWORD       # Must be set
```

**Solution:** Check `terraform/modules/lambda/main.tf` to ensure all variables are passed to Lambda.

#### 2. **Lambda Not in VPC**
The Lambda must be in the same VPC as the RDS database to connect.

**Solution:** Verify Lambda has `vpc_config` in Terraform with:
- Private subnets
- Security group that allows outbound to RDS
- RDS security group allows inbound from Lambda security group

#### 3. **Database Not Yet Created**
The RDS database module might be commented out in `terraform/main.tf`.

**Solution:** Check if the database module is uncommented and deployed.

#### 4. **Incorrect Database Endpoint**
Lambda might be using `DB_READER` instead of `DB_ENDPOINT`.

**Solution:** Repository now uses `DB_ENDPOINT` environment variable (not `DB_READER`).

#### 5. **Network Connectivity Issues**
Lambda can't reach RDS due to:
- Security group rules blocking traffic
- No NAT gateway for outbound internet (if pulling from Secrets Manager)
- Network ACLs blocking traffic

**Solution:** Verify security groups and network configuration.

---

## How to Debug Database Initialization

### Step 1: Check Lambda Logs
Look for these log messages in CloudWatch:
```
✓ Initializing RDS repository: <user>@<host>:<port>/<db>
✓ Creating database connection pool...
✓ Connection pool created successfully
✓ Initializing database schema...
✓ Creating transactions table if not exists...
✓ Transactions table created/verified
✓ Index idx_client_id created/verified
✓ Index idx_date created/verified
✓ Index idx_status created/verified
✅ Database schema initialization completed successfully
```

### Step 2: If You See Error Messages
**"Missing required database configuration"**
- Environment variables not set in Lambda
- Check Terraform Lambda module environment block

**"psycopg2 not available"**
- `psycopg2-binary` not in deployment package
- Check `requirements.txt` includes `psycopg2-binary>=2.9.0`

**"Failed to initialize RDS connection"**
- Can't connect to database
- Check VPC, security groups, database endpoint
- Verify database is running and accessible

**"Schema initialization failed"**
- Connected but can't create tables
- Check database permissions for user
- Verify user has CREATE TABLE and CREATE INDEX privileges

### Step 3: Test Database Connection
You can add a test invocation to verify:
```json
{
  "detail-type": "Test Database Connection",
  "source": "manual",
  "detail": {
    "action": "test_connection"
  }
}
```

The Lambda will fail fast if database is not accessible.

---

## Expected Workflow

### 1. Lambda Starts
- Reads DB environment variables
- Validates all required variables are present
- Creates `TransactionRepository()` instance

### 2. Repository Initializes
- Creates PostgreSQL connection pool (1-5 connections)
- Calls `_init_schema()` to create tables/indexes
- Logs each step with detailed messages

### 3. Transaction Processing
- Downloads files from SFTP
- Parses JSON transactions
- Saves each transaction to RDS via `repository.save()`
- Logs progress: "Saved X/Y transactions to RDS"

### 4. Database Schema
```sql
CREATE TABLE transactions (
    id VARCHAR(255) PRIMARY KEY,
    client_id VARCHAR(255) NOT NULL,
    transaction VARCHAR(50) NOT NULL,
    amount DECIMAL(15, 2) NOT NULL,
    date VARCHAR(50) NOT NULL,
    status VARCHAR(50) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for performance
CREATE INDEX idx_client_id ON transactions(client_id);
CREATE INDEX idx_date ON transactions(date);
CREATE INDEX idx_status ON transactions(status);
```

---

## What Changed vs Previous Version

| Aspect | Before | After |
|--------|--------|-------|
| Storage | In-memory + RDS (dual mode) | **RDS only** |
| Fallback | Falls back to in-memory if RDS fails | **No fallback - fails fast** |
| Validation | Optional DB config | **Required DB config** |
| Error handling | Silent fallback | **Explicit errors** |
| Logging | Minimal | **Detailed with indicators** |
| Methods | `_save_rds()`, `_save_memory()` | **`save()` only** |

---

## Testing Checklist

- [ ] All DB environment variables set in Lambda
- [ ] Lambda deployed in same VPC as RDS
- [ ] Security groups allow Lambda → RDS traffic (port 5432)
- [ ] RDS database exists and is running
- [ ] Database user has CREATE TABLE/INDEX permissions
- [ ] Lambda execution role has VPC permissions (if in VPC)
- [ ] `psycopg2-binary` included in deployment package
- [ ] CloudWatch logs show "✅ Database schema initialization completed successfully"
- [ ] Test transaction successfully saved to RDS

---

## Next Steps

1. **Verify Terraform Configuration**
   - Check `terraform/modules/lambda/main.tf` for environment variables
   - Ensure `vpc_config` is set with correct subnets/security groups
   - Verify database module is uncommented in `terraform/main.tf`

2. **Deploy Infrastructure**
   ```bash
   cd terraform
   terraform plan
   terraform apply
   ```

3. **Test Lambda**
   - Invoke with test event
   - Check CloudWatch logs for initialization messages
   - Verify transactions appear in RDS

4. **Monitor**
   - Watch for errors in CloudWatch
   - Check RDS for transaction records
   - Verify indexes are created

