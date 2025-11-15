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
import { AlertCircle } from "lucide-react"

interface SessionTimeoutModalProps {
  open: boolean
  onLogout: () => void
}

export function SessionTimeoutModal({ open, onLogout }: SessionTimeoutModalProps) {
  return (
    <Dialog open={open} onOpenChange={() => {}} modal={true}>
      <DialogContent className="sm:max-w-md" onPointerDownOutside={(e) => e.preventDefault()} onEscapeKeyDown={(e) => e.preventDefault()}>
        <DialogHeader>
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-full bg-red-100 dark:bg-red-900">
              <AlertCircle className="h-6 w-6 text-red-600 dark:text-red-400" />
            </div>
            <DialogTitle>Session Expired</DialogTitle>
          </div>
          <DialogDescription className="pt-2">
            Your session has expired after 55 minutes of inactivity. Please log in again to continue.
          </DialogDescription>
        </DialogHeader>

        <div className="rounded-md border border-amber-200 bg-amber-50 p-3 text-sm text-amber-800 dark:border-amber-800 dark:bg-amber-950 dark:text-amber-200">
          <p className="font-medium">For your security:</p>
          <p className="mt-1 text-xs">
            Sessions automatically expire to protect your account. You will be redirected to the login page.
          </p>
        </div>

        <DialogFooter>
          <Button onClick={onLogout} className="w-full">
            Return to Login
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
