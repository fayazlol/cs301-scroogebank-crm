import { useEffect, useState } from "react"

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
  // Create user-specific storage keys
  const storageKey = userId ? `${STORAGE_KEY}-${userId}` : STORAGE_KEY
  const openKey = userId ? `${CHAT_OPEN_KEY}-${userId}` : CHAT_OPEN_KEY

  console.log("useChatbotStorage - userId:", userId)
  console.log("Storage keys:", { storageKey, openKey })

  // Load messages from localStorage
  const [messages, setMessages] = useState<Message[]>(() => {
    console.log("Initializing messages state...")
    if (typeof window === "undefined") {
      console.log("Window is undefined (SSR)")
      return getDefaultMessages()
    }
    
    try {
      const stored = localStorage.getItem(storageKey)
      console.log("Loading from localStorage:", storageKey)
      console.log("Raw stored data:", stored)
      
      if (stored) {
        const parsed = JSON.parse(stored)
        console.log("Parsed messages:", parsed.length, "messages")
        // Convert timestamp strings back to Date objects
        return parsed.map((msg: any) => ({
          ...msg,
          timestamp: new Date(msg.timestamp),
        }))
      } else {
        console.log("No stored messages found, using defaults")
      }
    } catch (error) {
      console.error("Failed to load chat messages:", error)
    }
    
    return getDefaultMessages()
  })

  // Load chat open state
  const [isOpen, setIsOpen] = useState(() => {
    if (typeof window === "undefined") return false
    const stored = localStorage.getItem(openKey)
    console.log("Loading isOpen state:", stored)
    return stored === "true"
  })

  // Log when messages change
  useEffect(() => {
    console.log("Messages state changed:", messages.length, "messages")
    console.log("Current messages:", messages)
  }, [messages])

  // Persist messages to localStorage whenever they change
  useEffect(() => {
    if (messages.length > 0 && typeof window !== "undefined") {
      console.log("Saving to localStorage:", storageKey)
      console.log("Saving", messages.length, "messages")
      localStorage.setItem(storageKey, JSON.stringify(messages))
      
      // Verify it was saved
      const verification = localStorage.getItem(storageKey)
      console.log("✔️ Verification - Data in localStorage:", verification ? "exists" : "missing")
    }
  }, [messages, storageKey])

  // Persist chat open state
  useEffect(() => {
    if (typeof window !== "undefined") {
      console.log("Saving isOpen state:", isOpen)
      localStorage.setItem(openKey, isOpen.toString())
    }
  }, [isOpen, openKey])

  // Clear messages when user logs out
  useEffect(() => {
    if (!userId && typeof window !== "undefined") {
      console.log("Clearing localStorage (no userId)")
      localStorage.removeItem(storageKey)
      localStorage.removeItem(openKey)
      setMessages(getDefaultMessages())
      setIsOpen(false)
    }
  }, [userId, storageKey, openKey])

  const clearMessages = () => {
    console.log("Manual clear messages")
    setMessages(getDefaultMessages())
    if (typeof window !== "undefined") {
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