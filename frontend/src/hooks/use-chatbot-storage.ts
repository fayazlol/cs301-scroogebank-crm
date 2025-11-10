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
  // DEBUG
  useEffect(() => {
    console.log("useChatbotStorage - userId:", userId)
  }, [userId])

  // Create user-specific storage keys (always include userId if available)
  const storageKey = userId ? `${STORAGE_KEY}-${userId}` : STORAGE_KEY
  const openKey = userId ? `${CHAT_OPEN_KEY}-${userId}` : CHAT_OPEN_KEY

  // DEBUG
  console.log("Storage keys:", { storageKey, openKey })

  // Load messages from localStorage
  const [messages, setMessages] = useState<Message[]>(() => {
    if (typeof window === "undefined") return getDefaultMessages()
    
    try {
      const stored = localStorage.getItem(storageKey)
      console.log("Loading from localStorage:", storageKey, stored) // DEBUG
      
      if (stored) {
        const parsed = JSON.parse(stored)
        // Convert timestamp strings back to Date objects
        return parsed.map((msg: any) => ({
          ...msg,
          timestamp: new Date(msg.timestamp),
        }))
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
    return stored === "true"
  })

  // Persist messages to localStorage whenever they change
  useEffect(() => {
    if (messages.length > 0 && typeof window !== "undefined") {
      console.log("Saving to localStorage:", storageKey, messages.length, "messages") // DEBUG
      localStorage.setItem(storageKey, JSON.stringify(messages))
    }
  }, [messages, storageKey])

  // Persist chat open state
  useEffect(() => {
    if (typeof window !== "undefined") {
      localStorage.setItem(openKey, isOpen.toString())
    }
  }, [isOpen, openKey])

  // Clear messages when user logs out
  useEffect(() => {
    if (!userId && typeof window !== "undefined") {
      console.log("Clearing localStorage (no userId)") // DEBUG
      localStorage.removeItem(storageKey)
      localStorage.removeItem(openKey)
      setMessages(getDefaultMessages())
      setIsOpen(false)
    }
  }, [userId, storageKey, openKey])

  const clearMessages = () => {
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