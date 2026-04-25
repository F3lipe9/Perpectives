import { useState, useEffect } from 'react'
import { getStory, getArticles, getSummary, generateSummary } from '../api/client'
import { useToast } from '../components/Toast'

const POLL_INTERVAL_MS = 3000
const MAX_RETRIES = 5

export function useStory(storyId) {
  const [story, setStory] = useState(null)
  const [storyStatus, setStoryStatus] = useState('idle')

  const [articles, setArticles] = useState([])
  const [articlesStatus, setArticlesStatus] = useState('idle')

  const [summary, setSummary] = useState(null)
  const [summaryStatus, setSummaryStatus] = useState('idle')
  const { error: pushError } = useToast()

  // Step 1: story metadata
  useEffect(() => {
    if (!storyId) return
    let cancelled = false
    setStoryStatus('loading')

    getStory(storyId)
      .then((data) => {
        if (cancelled) return
        setStory(data)
        setStoryStatus('ready')
      })
      .catch(() => {
        if (!cancelled) {
          setStoryStatus('error')
          pushError('Failed to load story details.')
        }
      })

    return () => { cancelled = true }
  }, [storyId])

  // Step 2: articles — starts once story is ready
  useEffect(() => {
    if (storyStatus !== 'ready') return
    let cancelled = false
    setArticlesStatus('loading')

    getArticles(storyId)
      .then((data) => {
        if (cancelled) return
        setArticles(data)
        setArticlesStatus('ready')
      })
      .catch(() => {
        if (!cancelled) {
          setArticlesStatus('error')
          pushError('Failed to load related articles.')
        }
      })

    return () => { cancelled = true }
  }, [storyStatus, storyId])

  // Step 3: summary — starts once articles are ready
  useEffect(() => {
    if (articlesStatus !== 'ready') return
    let cancelled = false
    let pollTimer = null
    let retries = 0
    setSummaryStatus('loading')

    function startPolling() {
      pollTimer = setInterval(async () => {
        if (cancelled) return
        try {
          const data = await getSummary(storyId)
          clearInterval(pollTimer)
          if (!cancelled) {
            setSummary(data)
            setSummaryStatus('ready')
          }
        } catch (err) {
          retries++
          if (err.status !== 404 || retries >= MAX_RETRIES) {
            clearInterval(pollTimer)
            if (!cancelled) setSummaryStatus('error')
          }
        }
      }, POLL_INTERVAL_MS)
    }

    async function fetchSummary() {
      try {
        const data = await getSummary(storyId)
        if (!cancelled) {
          setSummary(data)
          setSummaryStatus('ready')
        }
      } catch (err) {
        if (cancelled) return
        if (err.status === 404) {
          // Trigger generation, then poll until ready
          try { await generateSummary(storyId) } catch { /* ignore */ }
          if (!cancelled) startPolling()
        } else {
          setSummaryStatus('error')
          pushError('Failed to load the synthesized summary.')
        }
      }
    }

    fetchSummary()

    return () => {
      cancelled = true
      if (pollTimer) clearInterval(pollTimer)
    }
  }, [articlesStatus, storyId])

  return {
    story, storyStatus,
    articles, articlesStatus,
    summary, summaryStatus,
  }
}
