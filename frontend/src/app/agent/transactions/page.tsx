import { TransactionManagementShell } from "@/components/transactions/transaction-management"

export default function AgentTransactionsPage() {
  return (
    <TransactionManagementShell
      requiredRole="agent"
      title="Client Transactions"
      description="Monitor your clients' transactions"
    />
  )
}