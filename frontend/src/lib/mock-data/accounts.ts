export type AccountType = "Savings" | "Checking" | "Business"
export type AccountStatus = "Active" | "Inactive" | "Pending"

export interface Account {
  accountId: string
  agentUsername: string
  clientId: string
  accountType: AccountType
  accountStatus?: AccountStatus
  openingDate: string
  initialDeposit: number
  currency: string
  branchId: string
}

export interface Client {
  clientId: string
  firstName: string
  lastName: string
  dateOfBirth: string
  gender: "Male" | "Female" | "Non-binary" | "Prefer not to say"
  email: string
  phoneNumber: string
  address: string
  city: string
  state: string
  country: string
  postalCode: string
  agentId: string
  verificationStatus: "Pending" | "Verified" | "Rejected"
  createdAt: string
  updatedAt: string
  isActive: boolean
}

export interface CreateAccountInput {
  agentUsername: string
  clientId: string
  accountType: AccountType
  accountStatus?: AccountStatus
  openingDate?: string
  initialDeposit: number
  currency?: string
  branchId: string
}

export interface UpdateAccountInput {
  accountType?: AccountType
  accountStatus?: AccountStatus
  openingDate?: string
  initialDeposit?: number
  currency?: string
  branchId?: string
}

export const ACCOUNT_TYPES: AccountType[] = ["Savings", "Checking", "Business"]
export const ACCOUNT_STATUSES: AccountStatus[] = ["Active", "Inactive", "Pending"]
export const SUPPORTED_CURRENCIES = ["SGD", "USD", "EUR", "GBP"]

const mockClients: Client[] = [
  {
    clientId: "C001",
    firstName: "Aisha",
    lastName: "Tan",
    dateOfBirth: "1989-03-12",
    gender: "Female",
    email: "aisha.tan@example.com",
    phoneNumber: "6598765432",
    address: "123 Orchard Road",
    city: "Singapore",
    state: "Central",
    country: "Singapore",
    postalCode: "238888",
    agentId: "fayaz",
    verificationStatus: "Verified",
    createdAt: "2024-05-05T10:45:00Z",
    updatedAt: "2025-01-12T14:10:00Z",
    isActive: true,
  },
  {
    clientId: "C002",
    firstName: "Rahul",
    lastName: "Menon",
    dateOfBirth: "1984-11-02",
    gender: "Male",
    email: "rahul.menon@example.com",
    phoneNumber: "6587654321",
    address: "88 Holland Avenue",
    city: "Singapore",
    state: "Central",
    country: "Singapore",
    postalCode: "278123",
    agentId: "agentuser",
    verificationStatus: "Pending",
    createdAt: "2024-07-18T09:20:00Z",
    updatedAt: "2024-12-01T08:30:00Z",
    isActive: true,
  },
  {
    clientId: "C003",
    firstName: "Mei",
    lastName: "Liu",
    dateOfBirth: "1992-07-21",
    gender: "Female",
    email: "mei.liu@example.com",
    phoneNumber: "6512345678",
    address: "45 Tampines Street",
    city: "Singapore",
    state: "East",
    country: "Singapore",
    postalCode: "520045",
    agentId: "agentuser",
    verificationStatus: "Verified",
    createdAt: "2023-03-03T12:05:00Z",
    updatedAt: "2024-11-29T16:45:00Z",
    isActive: true,
  },
  {
    clientId: "C004",
    firstName: "Daniel",
    lastName: "Khoo",
    dateOfBirth: "1978-01-09",
    gender: "Male",
    email: "daniel.khoo@example.com",
    phoneNumber: "6576543210",
    address: "12 Bukit Timah Road",
    city: "Singapore",
    state: "Central",
    country: "Singapore",
    postalCode: "589624",
    agentId: "morgan.admin",
    verificationStatus: "Rejected",
    createdAt: "2022-08-15T07:30:00Z",
    updatedAt: "2024-06-18T11:55:00Z",
    isActive: false,
  },
]

const mockAccounts: Account[] = [
//   {
//     accountId: "ACCT-1001",
//     agentUsername: "fayaz",
//     clientId: "C001",
//     accountType: "Savings",
//     accountStatus: "Active",
//     openingDate: "2023-04-18",
//     initialDeposit: 12500.75,
//     currency: "SGD",
//     branchId: "SG-001",
//   },
//   {
//     accountId: "ACCT-1002",
//     agentUsername: "agentuser",
//     clientId: "C002",
//     accountType: "Checking",
//     accountStatus: "Pending",
//     openingDate: "2024-08-01",
//     initialDeposit: 5000,
//     currency: "SGD",
//     branchId: "SG-002",
//   },
//   {
//     accountId: "ACCT-2001",
//     agentUsername: "morgan.admin",
//     clientId: "C003",
//     accountType: "Business",
//     accountStatus: "Active",
//     openingDate: "2022-12-11",
//     initialDeposit: 45200.5,
//     currency: "SGD",
//     branchId: "SG-003",
//   },
//   {
//     accountId: "ACCT-2002",
//     agentUsername: "morgan.admin",
//     clientId: "C004",
//     accountType: "Savings",
//     accountStatus: "Inactive",
//     openingDate: "2021-05-23",
//     initialDeposit: 9800,
//     currency: "USD",
//     branchId: "NY-104",
//   },
]

let accountSequence = mockAccounts.length

const delay = (ms = 200) => new Promise((resolve) => setTimeout(resolve, ms))

const cloneAccount = (account: Account): Account => ({ ...account })
const cloneClient = (client: Client): Client => ({ ...client })

const normalizeKey = (value: string) => value.trim().toLowerCase()

const generateAccountId = () => {
  accountSequence += 1
  const nextId = 1000 + accountSequence
  return `ACCT-${nextId}`
}

export async function getAccountsForAgent(agentUsername: string): Promise<Account[]> {
  await delay()
  if (!agentUsername) return []
  const normalizedAgent = normalizeKey(agentUsername)
  return mockAccounts
    .filter((account) => normalizeKey(account.agentUsername) === normalizedAgent)
    .map(cloneAccount)
}

export async function getAccountById(accountId: string): Promise<Account | undefined> {
  await delay()
  const account = mockAccounts.find((item) => item.accountId === accountId)
  return account ? cloneAccount(account) : undefined
}

export async function getClientsForAgent(agentUsername: string): Promise<Client[]> {
  await delay()
  if (!agentUsername) return []
  const normalizedAgent = normalizeKey(agentUsername)
  return mockClients
    .filter((client) => normalizeKey(client.agentId) === normalizedAgent)
    .map(cloneClient)
}

export async function createAccount(input: CreateAccountInput): Promise<Account> {
  await delay()

  if (!input.agentUsername) {
    throw new Error("Missing agent username")
  }

  const newAccount: Account = {
    accountId: generateAccountId(),
    agentUsername: input.agentUsername,
    clientId: input.clientId,
    accountType: input.accountType,
    accountStatus: input.accountStatus ?? "Pending",
    openingDate: input.openingDate ?? new Date().toISOString().slice(0, 10),
    initialDeposit: Number(input.initialDeposit),
    currency: input.currency ?? "SGD",
    branchId: input.branchId,
  }

  mockAccounts.push(newAccount)

  return cloneAccount(newAccount)
}

export async function updateAccount(accountId: string, updates: UpdateAccountInput): Promise<Account> {
  await delay()

  const index = mockAccounts.findIndex((account) => account.accountId === accountId)
  if (index === -1) {
    throw new Error("Account not found")
  }

  const existing = mockAccounts[index]
  const updated: Account = {
    ...existing,
    ...updates,
    initialDeposit:
      typeof updates.initialDeposit === "number" ? Number(updates.initialDeposit) : existing.initialDeposit,
  }

  mockAccounts[index] = updated
  return cloneAccount(updated)
}

export async function deleteAccount(accountId: string): Promise<void> {
  await delay()
  const index = mockAccounts.findIndex((account) => account.accountId === accountId)
  if (index === -1) {
    throw new Error("Account not found")
  }
  mockAccounts.splice(index, 1)
}

export async function searchAccounts(agentUsername: string, query: string): Promise<Account[]> {
  await delay()
  const normalizedQuery = query.trim().toLowerCase()
  if (!normalizedQuery) {
    return getAccountsForAgent(agentUsername)
  }

  return mockAccounts
    .filter((account) => account.agentUsername === agentUsername)
    .filter((account) => {
      return (
        account.accountId.toLowerCase().includes(normalizedQuery) ||
        account.clientId.toLowerCase().includes(normalizedQuery) ||
        account.accountType.toLowerCase().includes(normalizedQuery) ||
        (account.accountStatus ?? "").toLowerCase().includes(normalizedQuery) ||
        account.branchId.toLowerCase().includes(normalizedQuery)
      )
    })
    .map(cloneAccount)
}

export function getClientDisplayName(clientId: string): string {
  const client = mockClients.find((item) => item.clientId === clientId)
  if (!client) return clientId
  return `${client.firstName} ${client.lastName}`
}

export function resetMockAccounts() {
  accountSequence = mockAccounts.length
}
