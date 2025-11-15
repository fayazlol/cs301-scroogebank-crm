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
import { Label } from "@/components/ui/label"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { useState } from "react"
import type { Account } from "@/lib/mock-data/accounts"

interface UpdateStatusDialogProps {
  target: Account | null
  saving: boolean
  onCancel: () => void
  onConfirm: (accountId: string, newStatus: string) => void
}

export function UpdateStatusDialog({ target, saving, onCancel, onConfirm }: UpdateStatusDialogProps) {
  const [newStatus, setNewStatus] = useState<string>(target?.accountStatus ?? "Active")

  const handleConfirm = () => {
    if (target && newStatus) {
      onConfirm(target.accountId, newStatus)
    }
  }

  // Reset status when dialog opens with a new target
  if (target && target.accountStatus && newStatus !== target.accountStatus && !saving) {
    setNewStatus(target.accountStatus)
  }

  return (
    <Dialog open={!!target} onOpenChange={(open) => !open && !saving && onCancel()}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Update Account Status</DialogTitle>
          <DialogDescription>
            Change the status for account <span className="font-mono font-semibold">{target?.accountId}</span>
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4 py-4">
          <div className="space-y-2">
            <Label htmlFor="status">New Status</Label>
            <Select value={newStatus} onValueChange={setNewStatus} disabled={saving}>
              <SelectTrigger id="status">
                <SelectValue placeholder="Select status" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="Active">Active</SelectItem>
                <SelectItem value="Pending">Pending</SelectItem>
                <SelectItem value="Inactive">Inactive</SelectItem>
              </SelectContent>
            </Select>
          </div>

          <div className="rounded-md border border-amber-200 bg-amber-50 p-3 text-sm text-amber-800 dark:border-amber-800 dark:bg-amber-950 dark:text-amber-200">
            <p className="font-medium">Current Status: {target?.accountStatus}</p>
            {target?.accountStatus === "Pending" && newStatus === "Active" && (
              <p className="mt-1 text-xs">
                Activating this account will allow the client to use it for transactions.
              </p>
            )}
          </div>
        </div>

        <DialogFooter>
          <Button variant="outline" onClick={onCancel} disabled={saving}>
            Cancel
          </Button>
          <Button
            onClick={handleConfirm}
            disabled={saving || newStatus === target?.accountStatus}
          >
            {saving ? "Updating..." : "Update Status"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
