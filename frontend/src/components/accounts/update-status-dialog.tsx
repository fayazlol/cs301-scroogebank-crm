"use client"

import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import { Button } from "@/components/ui/button"
import type { Account } from "@/lib/mock-data/accounts"

interface UpdateStatusDialogProps {
  target: Account | null
  saving: boolean
  onCancel: () => void
  onConfirm: (accountId: string, newStatus: string) => void
}

export function UpdateStatusDialog({ target, saving, onCancel, onConfirm }: UpdateStatusDialogProps) {
  const handleConfirm = () => {
    if (target) {
      onConfirm(target.accountId, "Active")
    }
  }

  return (
    <Dialog open={!!target} onOpenChange={(open) => !open && !saving && onCancel()}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Activate Account</DialogTitle>
          <DialogDescription>
            Activate account <span className="font-mono font-semibold">{target?.accountId}</span>
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4 py-4">
          <div className="rounded-md border border-blue-200 bg-blue-50 p-4 text-sm text-blue-900 dark:border-blue-800 dark:bg-blue-950 dark:text-blue-200">
            <p className="font-medium">Current Status: {target?.accountStatus}</p>
            <p className="mt-2">New Status: <span className="font-semibold">Active</span></p>
            <p className="mt-3 text-xs">
              Activating this account will allow the client to use it for transactions.
            </p>
          </div>
        </div>

        <DialogFooter>
          <Button variant="outline" onClick={onCancel} disabled={saving}>
            Cancel
          </Button>
          <Button onClick={handleConfirm} disabled={saving}>
            {saving ? "Updating..." : "Activate Account"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
