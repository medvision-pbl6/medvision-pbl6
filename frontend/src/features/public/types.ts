export type HospitalProfile = {
  id: string
  name_vi: string
  name_en: string
  summary_vi: string
  summary_en: string
  address: string
  phone: string
  email: string
  opening_hours_vi: string
  opening_hours_en: string
  updated_at: string
}

export type PublicPost = {
  id: string
  slug: string
  kind: 'NEWS' | 'ANNOUNCEMENT'
  title_vi: string
  title_en: string
  summary_vi: string
  summary_en: string
  body_vi: string
  body_en: string
  status: 'DRAFT' | 'PUBLISHED' | 'ARCHIVED'
  priority: 'NORMAL' | 'IMPORTANT' | 'URGENT'
  published_at?: string | null
  expires_at?: string | null
  updated_at: string
}

export type PublicContent = {
  profile: HospitalProfile | null
  posts: PublicPost[]
  departments: Array<{ name_vi: string; name_en: string }>
  refreshed_at: string
}
