import { createContext, useContext, useState } from 'react'

const ToastContext = createContext({
  error: () => {},
})

export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([])

  function removeToast(id) {
    setToasts(current => current.filter(toast => toast.id !== id))
  }

  function error(message) {
    const id = `${Date.now()}-${Math.random().toString(36).slice(2)}`
    setToasts(current => [...current, { id, message }])
    window.setTimeout(() => removeToast(id), 3600)
  }

  return (
    <ToastContext.Provider value={{ error }}>
      {children}
      <div className="fixed bottom-4 right-4 z-50 flex w-[calc(100vw-2rem)] max-w-sm flex-col gap-2">
        {toasts.map(toast => (
          <div key={toast.id} className="border border-border rounded bg-surface-lowest px-4 py-3 text-metadata text-on-surface">
            <p className="font-medium text-on-surface">Request failed</p>
            <p className="mt-1 text-on-surface-variant">{toast.message}</p>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  )
}

export function useToast() {
  return useContext(ToastContext)
}