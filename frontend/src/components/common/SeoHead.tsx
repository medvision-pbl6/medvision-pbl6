import { useEffect } from 'react'

interface SeoHeadProps {
  title: string
  description?: string
  canonicalPath?: string
  noindex?: boolean
  jsonLd?: Record<string, unknown> | Array<Record<string, unknown>>
}

function upsertMeta(selector: string, attrs: Record<string, string>) {
  let el = document.head.querySelector<HTMLMetaElement>(selector)
  if (!el) {
    el = document.createElement('meta')
    document.head.appendChild(el)
  }
  for (const [k, v] of Object.entries(attrs)) {
    el.setAttribute(k, v)
  }
}

export function SeoHead({ title, description, canonicalPath, noindex = false, jsonLd }: SeoHeadProps) {
  useEffect(() => {
    document.title = title

    if (description) {
      upsertMeta('meta[name="description"]', { name: 'description', content: description })
      upsertMeta('meta[property="og:title"]', { property: 'og:title', content: title })
      upsertMeta('meta[property="og:description"]', { property: 'og:description', content: description })
    }

    upsertMeta('meta[name="robots"]', {
      name: 'robots',
      content: noindex ? 'noindex, nofollow' : 'index, follow',
    })

    if (canonicalPath && typeof window !== 'undefined') {
      let link = document.head.querySelector<HTMLLinkElement>('link[rel="canonical"]')
      if (!link) {
        link = document.createElement('link')
        link.rel = 'canonical'
        document.head.appendChild(link)
      }
      link.href = `${window.location.origin}${canonicalPath}`
    }

    const scriptId = 'medvision-jsonld'
    const existingScript = document.getElementById(scriptId)
    if (jsonLd) {
      const script = existingScript || document.createElement('script')
      script.id = scriptId
      script.setAttribute('type', 'application/ld+json')
      script.textContent = JSON.stringify(jsonLd)
      if (!existingScript) {
        document.head.appendChild(script)
      }
    } else if (existingScript) {
      existingScript.remove()
    }
  }, [title, description, canonicalPath, noindex, jsonLd])

  return null
}
