import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog"
import type { Account } from "@/lib/mock-data/accounts"

interface DeleteAccountDialogProps {
  target: Account | null
  saving: boolean
  onCancel: () => void
  onConfirm: () => Promise<void>
}

export function DeleteAccountDialog({ target, saving, onCancel, onConfirm }: DeleteAccountDialogProps) {
  return (
    <AlertDialog open={!!target} onOpenChange={(open) => { if (!open) onCancel() }}>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>Delete account</AlertDialogTitle>
        </AlertDialogHeader>
        <p className="text-sm text-muted-foreground">
          Are you sure you want to delete account {target?.accountId}? This action cannot be undone.
        </p>
        <AlertDialogFooter>
          <AlertDialogCancel disabled={saving} onClick={onCancel}>
            Cancel
          </AlertDialogCancel>
          <AlertDialogAction
            onClick={onConfirm}
            className="text-bold text-black bg-red-500 hover:bg-red-600"
          >
            {saving ? "Deleting..." : "Delete"}
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  )
}
