import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import { Label } from "@/components/ui/label"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Input } from "@/components/ui/input"
import { Button } from "@/components/ui/button"
import { cn } from "@/lib/utils"
import {
  ACCOUNT_STATUSES,
  ACCOUNT_TYPES,
  SUPPORTED_CURRENCIES,
  type AccountStatus,
  type AccountType,
  type Client,
} from "@/lib/mock-data/accounts"
import type { AccountFormState } from "@/components/accounts/account-utils"

interface CreateAccountDialogProps {
  open: boolean
  clients: Client[]
  form: AccountFormState
  saving: boolean
  onOpenChange: (open: boolean) => void
  onFieldChange: (field: keyof AccountFormState, value: string) => void
  onSubmit: () => Promise<void>
}

export function CreateAccountDialog({
  open,
  clients,
  form,
  saving,
  onOpenChange,
  onFieldChange,
  onSubmit,
}: CreateAccountDialogProps) {
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl">
        <DialogHeader>
          <DialogTitle>Create New Account</DialogTitle>
          <DialogDescription>Select a client and configure the account details.</DialogDescription>
        </DialogHeader>
        <div className="space-y-4 py-2">
          <div className="space-y-2">
            <Label htmlFor="clientId">Client *</Label>
            <Select value={form.clientId} onValueChange={(value) => onFieldChange("clientId", value)}>
              <SelectTrigger id="clientId">
                <SelectValue placeholder="Select client" />
              </SelectTrigger>
              <SelectContent>
                {clients.map((client) => (
                  <SelectItem key={client.clientId} value={client.clientId}>
                    {client.firstName} {client.lastName}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          <div className="grid gap-4 md:grid-cols-2">
            <div className="space-y-2">
              <Label htmlFor="accountType">Account Type *</Label>
              <Select value={form.accountType} onValueChange={(value) => onFieldChange("accountType", value)}>
                <SelectTrigger id="accountType">
                  <SelectValue placeholder="Select type" />
                </SelectTrigger>
                <SelectContent>
                  {ACCOUNT_TYPES.map((type: AccountType) => (
                    <SelectItem key={type} value={type}>
                      {type}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-2">
              <Label htmlFor="accountStatus">Status</Label>
              <Select value={form.accountStatus} onValueChange={(value) => onFieldChange("accountStatus", value)}>
                <SelectTrigger id="accountStatus">
                  <SelectValue placeholder="Select status" />
                </SelectTrigger>
                <SelectContent>
                  {ACCOUNT_STATUSES.map((status: AccountStatus) => (
                    <SelectItem key={status} value={status}>
                      {status}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>

          <div className="grid gap-4 md:grid-cols-2">
            <div className="space-y-2">
              <Label htmlFor="openingDate">Opening Date</Label>
              <Input
                id="openingDate"
                type="date"
                value={form.openingDate}
                onChange={(event) => onFieldChange("openingDate", event.target.value)}
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="branchId">Branch ID *</Label>
              <Input
                id="branchId"
                value={form.branchId}
                onChange={(event) => onFieldChange("branchId", event.target.value)}
              />
            </div>
          </div>

          <div className="grid gap-4 md:grid-cols-2">
            <div className="space-y-2">
              <Label htmlFor="initialDeposit">Initial Deposit (min 0.01) *</Label>
              <Input
                id="initialDeposit"
                type="number"
                step="0.01"
                min="0.01"
                value={form.initialDeposit}
                onChange={(event) => onFieldChange("initialDeposit", event.target.value)}
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="currency">Currency</Label>
              <Select value={form.currency} onValueChange={(value) => onFieldChange("currency", value)}>
                <SelectTrigger id="currency">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {SUPPORTED_CURRENCIES.map((currency) => (
                    <SelectItem key={currency} value={currency}>
                      {currency}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={() => onOpenChange(false)} disabled={saving}>
            Cancel
          </Button>
          <Button onClick={onSubmit} disabled={saving} className={cn("cursor-pointer", saving && "opacity-80")}>
            {saving ? "Saving..." : "Create Account"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
