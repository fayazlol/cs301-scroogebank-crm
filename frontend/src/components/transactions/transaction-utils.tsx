import { ArrowDownLeft, ArrowUpRight } from "lucide-react"

export function formatDate(date: string) {
  if (!date) return "-"
  const parsed = new Date(date)
  if (Number.isNaN(parsed.getTime())) return date
  return new Intl.DateTimeFormat("en-SG", { dateStyle: "medium" }).format(parsed)
}

export function getStatusVariant(status: string) {
  const normalized = status.toLowerCase()
  switch (normalized) {
    case "completed":
    case "success":
      return "default"
    case "pending":
      return "secondary"
    case "failed":
    case "error":
      return "destructive"
    default:
      return "outline"
  }
}

export function getTransactionIcon(type: string) {
  const normalized = type.toLowerCase()
  if (normalized === "deposit" || normalized === "credit") {
    return <ArrowDownLeft className="h-4 w-4 text-green-600" />
  }
  return <ArrowUpRight className="h-4 w-4 text-red-600" />
}

export function formatAmount(amount: number, type: string) {
  const isNegative = type.toLowerCase() === "withdrawal" || type.toLowerCase() === "debit"
  const sign = isNegative ? "-" : "+"
  const formatted = amount.toLocaleString("en-US", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })
  return `${sign}$${formatted}`
}

export function getAmountClassName(type: string) {
  const isNegative = type.toLowerCase() === "withdrawal" || type.toLowerCase() === "debit"
  return isNegative ? "text-red-600 font-medium" : "text-green-600 font-medium"
}