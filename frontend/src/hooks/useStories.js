import { useState, useEffect } from 'react'
import { getStories } from '../api/client'
import { useToast } from '../components/Toast'

export function useStories({ category, limit, refreshKey = 0 } = {}) {
  const [status, setStatus] = useState('idle')
  const [stories, setStories] = useState([])
  const [error, setError] = useState(null)
  const { error: pushError } = useToast()

  useEffect(() => {
    let cancelled = false
    setStatus('loading')
    setError(null)

    getStories({ category, limit })
      .then((data) => {
        if (cancelled) return
        setStories(data)
        setStatus('ready')
      })
      .catch((err) => {
        if (cancelled) return
        setError(err)
        setStatus('error')
        pushError('Failed to load the story feed.')
      })

    return () => { cancelled = true }
  }, [category, limit, refreshKey])

  return { status, stories, error }
}
