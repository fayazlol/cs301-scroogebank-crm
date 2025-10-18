from abc import ABC, abstractmethod
from typing import Dict, List, Optional
from .models import Transaction
import os


class TransactionRepository(ABC):
    """Persistence adapter interface."""

    @abstractmethod
    def save(self, transaction: Transaction) -> Transaction:
        ...

    @abstractmethod
    def get(self, transaction_id: str) -> Optional[Transaction]:
        ...

    @abstractmethod
    def list(self, limit: Optional[int] = None) -> List[Transaction]:
        ...

    @abstractmethod
    def update(self, transaction: Transaction) -> Transaction:
        ...

    @abstractmethod
    def delete(self, transaction_id: str) -> None:
        ...


class InMemoryTransactionRepository(TransactionRepository):
    """Simple in-memory repo for local dev / tests."""
    def __init__(self):
        self.store: Dict[str, Transaction] = {}

    def save(self, transaction: Transaction) -> Transaction:
        self.store[transaction.id] = transaction
        return transaction

    def get(self, transaction_id: str) -> Optional[Transaction]:
        return self.store.get(transaction_id)

    def list(self, limit: Optional[int] = None) -> List[Transaction]:
        items = list(self.store.values())
        return items[:limit] if limit else items

    def update(self, transaction: Transaction) -> Transaction:
        if transaction.id in self.store:
            self.store[transaction.id] = transaction
            return transaction
        else:
            raise KeyError("transaction not found")

    def delete(self, transaction_id: str) -> None:
        if transaction_id in self.store:
            self.store.pop(transaction_id)
        else:
            raise KeyError("transaction not found")

# -------------------------
# Option A: psycopg2 (Postgres) implementation
# Use when Lambda/app runs in same VPC and can open DB connections.
# Requires psycopg2-binary in your deployment package.
# env: DATABASE_URL (postgres://user:pass@host:port/dbname)
# -------------------------
# try:
#     import psycopg2
#     from psycopg2.extras import execute_values, RealDictCursor
#     from psycopg2 import pool
#     HAS_PSYCOPG2 = True
# except Exception:
#     HAS_PSYCOPG2 = False

# if HAS_PSYCOPG2:
#     class PostgresTransactionRepository(TransactionRepository):
#         def __init__(self, dsn: Optional[str] = None, minconn: int = 1, maxconn: int = 5):
#             self.dsn = dsn or os.getenv("DATABASE_URL")
#             if not self.dsn:
#                 raise ValueError("DATABASE_URL not set")
#             self.pool = pool.SimpleConnectionPool(minconn, maxconn, dsn=self.dsn)

#         def _row_to_tx(self, row: dict) -> Transaction:
#             return Transaction(
#                 id=row["id"],
#                 account_id=row["account_id"],
#                 client_id=row.get("client_id"),
#                 transaction_type=row["transaction_type"],
#                 amount=float(row["amount"]),
#                 currency=row["currency"],
#                 transaction_date=row["transaction_date"],
#                 status=row.get("status"),
#                 reference=row.get("reference"),
#             )

#         def save(self, transaction: Transaction) -> Transaction:
#             sql = """
#             INSERT INTO transactions (id, account_id, client_id, transaction_type, amount, currency, transaction_date, status, reference)
#             VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
#             ON CONFLICT (id) DO UPDATE SET
#               account_id = EXCLUDED.account_id,
#               client_id = EXCLUDED.client_id,
#               transaction_type = EXCLUDED.transaction_type,
#               amount = EXCLUDED.amount,
#               currency = EXCLUDED.currency,
#               transaction_date = EXCLUDED.transaction_date,
#               status = EXCLUDED.status,
#               reference = EXCLUDED.reference
#             """
#             conn = self.pool.getconn()
#             try:
#                 with conn:
#                     with conn.cursor() as cur:
#                         cur.execute(sql, (
#                             transaction.id,
#                             transaction.account_id,
#                             transaction.client_id,
#                             transaction.transaction_type.value if hasattr(transaction.transaction_type, "value") else str(transaction.transaction_type),
#                             transaction.amount,
#                             transaction.currency,
#                             transaction.transaction_date,
#                             transaction.status.value if hasattr(transaction.status, "value") else str(transaction.status),
#                             transaction.reference
#                         ))
#                 return transaction
#             finally:
#                 self.pool.putconn(conn)

#         def get(self, transaction_id: str) -> Optional[Transaction]:
#             sql = "SELECT * FROM transactions WHERE id = %s"
#             conn = self.pool.getconn()
#             try:
#                 with conn.cursor(cursor_factory=RealDictCursor) as cur:
#                     cur.execute(sql, (transaction_id,))
#                     row = cur.fetchone()
#                     return self._row_to_tx(row) if row else None
#             finally:
#                 self.pool.putconn(conn)

#         def list(self, limit: Optional[int] = None) -> List[Transaction]:
#             sql = "SELECT * FROM transactions ORDER BY transaction_date DESC"
#             if limit:
#                 sql += " LIMIT %s"
#             conn = self.pool.getconn()
#             try:
#                 with conn.cursor(cursor_factory=RealDictCursor) as cur:
#                     cur.execute(sql, (limit,) if limit else None)
#                     rows = cur.fetchall()
#                     return [self._row_to_tx(r) for r in rows]
#             finally:
#                 self.pool.putconn(conn)

#         def update(self, transaction: Transaction) -> Transaction:
#             # reuse save which does upsert
#             return self.save(transaction)

#         def delete(self, transaction_id: str) -> None:
#             sql = "DELETE FROM transactions WHERE id = %s"
#             conn = self.pool.getconn()
#             try:
#                 with conn:
#                     with conn.cursor() as cur:
#                         cur.execute(sql, (transaction_id,))
#             finally:
#                 self.pool.putconn(conn)

# # -------------------------
# # Option B: RDS Data API (recommended for Aurora Serverless)
# # Use when Aurora Serverless + Data API. No DB driver needed.
# # Requires IAM role with rds-data and secretsmanager permissions.
# # env: RDS_CLUSTER_ARN, RDS_SECRET_ARN, RDS_DB_NAME, AWS_REGION
# # -------------------------
# import boto3
# import json
# from datetime import datetime

# class RDSDataAPITransactionRepository(TransactionRepository):
#     def __init__(self, resource_arn: Optional[str] = None, secret_arn: Optional[str] = None, database: Optional[str] = None, region: Optional[str] = None):
#         self.resource_arn = resource_arn or os.getenv("RDS_CLUSTER_ARN")
#         self.secret_arn = secret_arn or os.getenv("RDS_SECRET_ARN")
#         self.database = database or os.getenv("RDS_DB_NAME")
#         self.client = boto3.client("rds-data", region_name=region or os.getenv("AWS_REGION"))

#         if not all([self.resource_arn, self.secret_arn, self.database]):
#             raise ValueError("RDS_CLUSTER_ARN, RDS_SECRET_ARN and RDS_DB_NAME must be set for Data API repository")

#     def _to_param(self, name: str, value):
#         # helper to convert python values into rds-data parameters
#         if value is None:
#             return {"name": name, "value": {"isNull": True}}
#         if isinstance(value, (int, float)):
#             return {"name": name, "value": {"doubleValue": float(value)}}
#         if isinstance(value, str):
#             return {"name": name, "value": {"stringValue": value}}
#         if isinstance(value, datetime):
#             return {"name": name, "value": {"stringValue": value.isoformat()}}
#         # fallback
#         return {"name": name, "value": {"stringValue": str(value)}}

#     def save(self, transaction: Transaction) -> Transaction:
#         sql = """
#         INSERT INTO transactions (id, account_id, client_id, transaction_type, amount, currency, transaction_date, status, reference)
#         VALUES (:id,:account_id,:client_id,:transaction_type,:amount,:currency,:transaction_date,:status,:reference)
#         ON CONFLICT (id) DO UPDATE SET
#           account_id = EXCLUDED.account_id,
#           client_id = EXCLUDED.client_id,
#           transaction_type = EXCLUDED.transaction_type,
#           amount = EXCLUDED.amount,
#           currency = EXCLUDED.currency,
#           transaction_date = EXCLUDED.transaction_date,
#           status = EXCLUDED.status,
#           reference = EXCLUDED.reference
#         """
#         params = [
#             self._to_param("id", transaction.id),
#             self._to_param("account_id", transaction.account_id),
#             self._to_param("client_id", transaction.client_id),
#             self._to_param("transaction_type", transaction.transaction_type.value if hasattr(transaction.transaction_type, "value") else str(transaction.transaction_type)),
#             self._to_param("amount", transaction.amount),
#             self._to_param("currency", transaction.currency),
#             self._to_param("transaction_date", transaction.transaction_date),
#             self._to_param("status", transaction.status.value if hasattr(transaction.status, "value") else str(transaction.status)),
#             self._to_param("reference", transaction.reference),
#         ]
#         self.client.execute_statement(
#             resourceArn=self.resource_arn,
#             secretArn=self.secret_arn,
#             database=self.database,
#             sql=sql,
#             parameters=params
#         )
#         return transaction

#     def _row_to_tx(self, record: List[dict]) -> Transaction:
#         # record is list of field dictionaries in same order as SELECT
#         # simple helper assuming columns: id, account_id, client_id, transaction_type, amount, currency, transaction_date, status, reference
#         def v(i):
#             val = record[i]
#             # record field has single key like 'stringValue' or 'doubleValue'
#             if not val:
#                 return None
#             for k in ("stringValue", "doubleValue", "longValue", "booleanValue"):
#                 if k in val:
#                     return val[k]
#             return None

#         tx = Transaction(
#             id=v(0),
#             account_id=v(1),
#             client_id=v(2),
#             transaction_type=v(3),
#             amount=float(v(4)) if v(4) is not None else 0.0,
#             currency=v(5),
#             transaction_date=datetime.fromisoformat(v(6)) if v(6) else datetime.utcnow(),
#             status=v(7),
#             reference=v(8)
#         )
#         return tx

#     def get(self, transaction_id: str) -> Optional[Transaction]:
#         sql = "SELECT id, account_id, client_id, transaction_type, amount, currency, transaction_date, status, reference FROM transactions WHERE id = :id"
#         resp = self.client.execute_statement(
#             resourceArn=self.resource_arn,
#             secretArn=self.secret_arn,
#             database=self.database,
#             sql=sql,
#             parameters=[self._to_param("id", transaction_id)]
#         )
#         records = resp.get("records", [])
#         if not records:
#             return None
#         return self._row_to_tx(records[0])

#     def list(self, limit: Optional[int] = None) -> List[Transaction]:
#         sql = "SELECT id, account_id, client_id, transaction_type, amount, currency, transaction_date, status, reference FROM transactions ORDER BY transaction_date DESC"
#         if limit:
#             sql += f" LIMIT {int(limit)}"
#         resp = self.client.execute_statement(
#             resourceArn=self.resource_arn,
#             secretArn=self.secret_arn,
#             database=self.database,
#             sql=sql
#         )
#         return [self._row_to_tx(r) for r in resp.get("records", [])]

#     def update(self, transaction: Transaction) -> Transaction:
#         return self.save(transaction)

#     def delete(self, transaction_id: str) -> None:
#         sql = "DELETE FROM transactions WHERE id = :id"
#         self.client.execute_statement(
#             resourceArn=self.resource_arn,
#             secretArn=self.secret_arn,
#             database=self.database,
#             sql=sql,
#             parameters=[self._to_param("id", transaction_id)]
#         )