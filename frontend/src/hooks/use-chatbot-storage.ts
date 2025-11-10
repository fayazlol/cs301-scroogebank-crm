import { useEffect, useState, useRef } from "react"

interface Message {
  id: string
  role: "user" | "assistant"
  content: string
  timestamp: Date
}

const STORAGE_KEY = "chatbot-messages"
const CHAT_OPEN_KEY = "chatbot-is-open"

const getDefaultMessages = (): Message[] => [
  {
    id: "1",
    role: "assistant",
    content: "Hi! I'm your Scrooge CRM assistant. How can I help you today?",
    timestamp: new Date(),
  },
]

export function useChatbotStorage(userId: string | undefined) {
  const previousUserId = useRef<string | undefined>(undefined)
  
  // Create user-specific storage keys
  const storageKey = userId ? `${STORAGE_KEY}-${userId}` : STORAGE_KEY
  const openKey = userId ? `${CHAT_OPEN_KEY}-${userId}` : CHAT_OPEN_KEY

  console.log("useChatbotStorage - userId:", userId)
  console.log("Storage keys:", { storageKey, openKey })

  // Load messages from localStorage
  const [messages, setMessages] = useState<Message[]>(getDefaultMessages)
  const [isOpen, setIsOpen] = useState(false)

  // Load messages when userId becomes available or changes
  useEffect(() => {
    if (!userId) {
      console.log("No userId yet, waiting...")
      return
    }

    // Only reload if userId actually changed
    if (previousUserId.current === userId) {
      console.log("UserId unchanged, skipping reload")
      return
    }

    console.log("UserId changed from", previousUserId.current, "to", userId)
    previousUserId.current = userId

    if (typeof window === "undefined") {
      console.log("Window is undefined (SSR)")
      return
    }
    
    try {
      const stored = localStorage.getItem(storageKey)
      console.log("Loading from localStorage:", storageKey)
      console.log("Raw stored data:", stored)
      
      if (stored) {
        const parsed = JSON.parse(stored)
        console.log("Parsed messages:", parsed.length, "messages")
        // Convert timestamp strings back to Date objects
        const loadedMessages = parsed.map((msg: any) => ({
          ...msg,
          timestamp: new Date(msg.timestamp),
        }))
        setMessages(loadedMessages)
      } else {
        console.log("No stored messages found, using defaults")
        setMessages(getDefaultMessages())
      }

      // Load open state
      const storedOpen = localStorage.getItem(openKey)
      console.log("Loading isOpen state:", storedOpen)
      setIsOpen(storedOpen === "true")
    } catch (error) {
      console.error("Failed to load chat messages:", error)
      setMessages(getDefaultMessages())
    }
  }, [userId, storageKey, openKey])

  // Persist messages to localStorage whenever they change
  useEffect(() => {
    if (!userId || messages.length === 0 || typeof window === "undefined") {
      return
    }

    console.log("Saving to localStorage:", storageKey)
    console.log("Saving", messages.length, "messages")
    localStorage.setItem(storageKey, JSON.stringify(messages))
    
    // Verify it was saved
    const verification = localStorage.getItem(storageKey)
    console.log("✔️ Verification - Data in localStorage:", verification ? "exists" : "missing")
  }, [messages, storageKey, userId])

  // Persist chat open state
  useEffect(() => {
    if (!userId || typeof window === "undefined") {
      return
    }

    console.log("Saving isOpen state:", isOpen)
    localStorage.setItem(openKey, isOpen.toString())
  }, [isOpen, openKey, userId])

  // Clear messages when user logs out
  useEffect(() => {
    if (!userId && previousUserId.current && typeof window !== "undefined") {
      console.log("User logged out, clearing localStorage")
      const oldStorageKey = `${STORAGE_KEY}-${previousUserId.current}`
      const oldOpenKey = `${CHAT_OPEN_KEY}-${previousUserId.current}`
      localStorage.removeItem(oldStorageKey)
      localStorage.removeItem(oldOpenKey)
      setMessages(getDefaultMessages())
      setIsOpen(false)
      previousUserId.current = undefined
    }
  }, [userId])

  const clearMessages = () => {
    console.log("Manual clear messages")
    setMessages(getDefaultMessages())
    if (typeof window !== "undefined" && userId) {
      localStorage.removeItem(storageKey)
    }
  }

  return {
    messages,
    setMessages,
    isOpen,
    setIsOpen,
    clearMessages,
  }
}