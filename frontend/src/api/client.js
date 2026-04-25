const BASE = '/api'

async function request(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, options)
  if (!res.ok) {
    const err = new Error(`HTTP ${res.status}`)
    err.status = res.status
    throw err
  }
  return res.json()
}

/**
 * GET /stories
 * @param {{ category?: string, limit?: number }} params
 */
export function getStories({ category, limit } = {}) {
  const qs = new URLSearchParams()
  if (category) qs.set('category', category)
  if (limit != null) qs.set('limit', String(limit))
  const query = qs.toString()
  return request(`/stories${query ? `?${query}` : ''}`)
}

/**
 * GET /stories/:storyId
 */
export function getStory(storyId) {
  return request(`/stories/${storyId}`)
}

/**
 * GET /stories/:storyId/articles
 */
export function getArticles(storyId) {
  return request(`/stories/${storyId}/articles`)
}

/**
 * GET /stories/:storyId/summary
 * Throws with err.status === 404 if not yet generated.
 */
export function getSummary(storyId) {
  return request(`/stories/${storyId}/summary`)
}

/**
 * POST /stories/:storyId/summary
 * Pass force=true to bypass the cache and regenerate.
 */
export function generateSummary(storyId, { force = false } = {}) {
  const qs = force ? '?force=true' : ''
  return request(`/stories/${storyId}/summary${qs}`, { method: 'POST' })
}
