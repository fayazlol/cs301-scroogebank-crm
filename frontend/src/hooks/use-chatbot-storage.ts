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
  
  const storageKey = userId ? `${STORAGE_KEY}-${userId}` : STORAGE_KEY
  const openKey = userId ? `${CHAT_OPEN_KEY}-${userId}` : CHAT_OPEN_KEY

  const [messages, setMessages] = useState<Message[]>(getDefaultMessages)
  const [isOpen, setIsOpen] = useState(false)

  // Load messages when userId becomes available or changes
  useEffect(() => {
    if (!userId) return

    if (previousUserId.current === userId) return

    previousUserId.current = userId

    if (typeof window === "undefined") return
    
    try {
      const stored = localStorage.getItem(storageKey)
      
      if (stored) {
        const parsed = JSON.parse(stored)
        const loadedMessages = parsed.map((msg: any) => ({
          ...msg,
          timestamp: new Date(msg.timestamp),
        }))
        setMessages(loadedMessages)
      } else {
        setMessages(getDefaultMessages())
      }
      setIsOpen(false)
    } catch (error) {
      console.error("Failed to load chat messages:", error)
      setMessages(getDefaultMessages())
    }
  }, [userId, storageKey])

  // Persist messages to localStorage whenever they change
  useEffect(() => {
    if (!userId || messages.length === 0 || typeof window === "undefined") {
      return
    }

    localStorage.setItem(storageKey, JSON.stringify(messages))
  }, [messages, storageKey, userId])

  // Close chat on navigation (when component unmounts/remounts)
  useEffect(() => {
    setIsOpen(false)
  }, [])

  // Clear messages when user logs out
  useEffect(() => {
    if (!userId && previousUserId.current && typeof window !== "undefined") {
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