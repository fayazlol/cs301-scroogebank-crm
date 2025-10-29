import {
	ACCOUNT_STATUSES,
	ACCOUNT_TYPES,
	type Account,
	type AccountStatus,
	type AccountType,
} from "@/lib/mock-data/accounts"
import type { AccountModel } from "@/lib/accounts-service"

export interface AccountFormState {
	clientId: string
	accountType: AccountType | ""
	accountStatus: AccountStatus | ""
	openingDate: string
	initialDeposit: string
	currency: string
	branchId: string
}

export const initialAccountFormState: AccountFormState = {
	clientId: "",
	accountType: "",
	accountStatus: "Pending",
	openingDate: "",
	initialDeposit: "",
	currency: "SGD",
	branchId: "",
}

function normalizeKey(value?: string) {
	return value ? value.trim().toLowerCase() : ""
}

export function getAgentKey(username?: string, email?: string, id?: string) {
	const normalizedUsername = normalizeKey(username)
	if (normalizedUsername) return normalizedUsername

	const normalizedEmail = normalizeKey(email?.split("@")[0] ?? email)
	if (normalizedEmail) return normalizedEmail

	return normalizeKey(id)
}

export function formatCurrency(amount: number, currency: string) {
	return new Intl.NumberFormat("en-SG", {
		style: "currency",
		currency,
		minimumFractionDigits: 2,
		maximumFractionDigits: 2,
	}).format(amount)
}

export function formatDate(date: string) {
	if (!date) return "-"
	const parsed = new Date(date)
	if (Number.isNaN(parsed.getTime())) return date
	return new Intl.DateTimeFormat("en-SG", { dateStyle: "medium" }).format(parsed)
}

export function mapApiAccountToAccount(account: AccountModel): Account {
	const status = ACCOUNT_STATUSES.includes(account.accountStatus as AccountStatus)
		? (account.accountStatus as AccountStatus)
		: "Pending"
	const typeCandidate = account.accountType as AccountType
	const type = ACCOUNT_TYPES.includes(typeCandidate) ? typeCandidate : ACCOUNT_TYPES[0]

	return {
		accountId: account.accountId,
		agentUsername: account.preferredUsername || "",
		clientId: account.clientId,
		accountType: type,
		accountStatus: status,
		openingDate: account.openingDate,
		initialDeposit: account.initialDeposit,
		currency: account.currency,
		branchId: account.branchId,
	}
}

export function getStatusVariant(status: AccountStatus | undefined): "default" | "secondary" | "outline" {
	if (status === "Active") return "default"
	if (status === "Pending") return "outline"
	return "secondary"
}

