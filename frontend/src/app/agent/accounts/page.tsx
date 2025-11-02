import { AccountManagementShell } from "@/components/accounts/account-management"

export default function AgentAccountsPage() {
  return (
    <AccountManagementShell
      requiredRole="agent"
      title="Client Accounts"
      description="Monitor your clients' accounts, make updates, and open new accounts when needed."
    />
  )
}
