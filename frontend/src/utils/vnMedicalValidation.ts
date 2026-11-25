import { useEffect, useState } from 'react'

const PHONE_RE = /^0[1-9]\d{8,9}$/
const CCCD_RE = /^(\d{9}|\d{12})$/
const BHYT_RE = /^([A-Z]{2}\d{13}|\d{10})$/

export function vnTodayIso(): string {
  const formatter = new Intl.DateTimeFormat('en-CA', {
    timeZone: 'Asia/Ho_Chi_Minh',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  })
  return formatter.format(new Date())
}

export function normalizeVnPhone(raw: string): string {
  const trimmed = raw.trim()
  if (!trimmed) return ''
  const compact = trimmed.replace(/[\s.\-()]+/g, '')
  return compact.startsWith('+84') ? '0' + compact.slice(3) : compact
}

export function validateVnPhone(raw: string, required = false): string {
  const normalized = normalizeVnPhone(raw)
  if (!normalized) {
    return required ? 'Vui lòng nhập số điện thoại liên hệ.' : ''
  }
  if (!PHONE_RE.test(normalized)) {
    return 'Số điện thoại không hợp lệ (gồm 10–11 chữ số, bắt đầu bằng 0 hoặc +84).'
  }
  return ''
}

export function validateVnCitizenId(raw: string, required = false): string {
  const cleaned = raw.trim()
  if (!cleaned) {
    return required ? 'Vui lòng nhập số CCCD (12 số) hoặc CMND (9 số).' : ''
  }
  if (!CCCD_RE.test(cleaned)) {
    return 'Số CCCD/CMND phải gồm đúng 12 chữ số (CCCD) hoặc 9 chữ số (CMND).'
  }
  return ''
}

export function validateVnInsuranceNumber(raw: string, required = false): string {
  const cleaned = raw.trim().toUpperCase().replace(/[\s-]+/g, '')
  if (!cleaned) {
    return required ? 'Vui lòng nhập mã thẻ BHYT.' : ''
  }
  if (!BHYT_RE.test(cleaned)) {
    return 'Mã thẻ BHYT phải gồm 15 ký tự (2 chữ cái + 13 số) hoặc mã số BHXH 10 chữ số.'
  }
  return ''
}

export function validateVnBirthDate(raw: string, required = true): string {
  const cleaned = raw.trim()
  if (!cleaned) {
    return required ? 'Vui lòng chọn ngày sinh.' : ''
  }
  if (cleaned < '1900-01-01') {
    return 'Ngày sinh không hợp lệ (không trước ngày 01/01/1900).'
  }
  if (cleaned > vnTodayIso()) {
    return 'Ngày sinh không được vượt quá ngày hiện tại.'
  }
  return ''
}

export function validateInsuranceDateRange(validFrom: string, validTo: string): string {
  if (validFrom && validTo && validTo < validFrom) {
    return 'Ngày hết hạn thẻ BHYT không được nhỏ hơn ngày bắt đầu có hiệu lực.'
  }
  return ''
}

export function defaultRouteForRoles(roles: string[] | undefined): string {
  const list = roles || []
  if (list.includes('ADMIN')) return '/admin/dashboard'
  if (list.includes('DOCTOR')) return '/doctor/queue'
  if (list.includes('RECEPTIONIST')) return '/reception/dashboard'
  if (list.includes('LAB_STAFF')) return '/lab/queue'
  if (list.includes('IMAGING_STAFF')) return '/imaging/queue'
  if (list.includes('CASHIER')) return '/cashier/queue'
  if (list.includes('PHARMACIST')) return '/pharmacy/queue'
  if (list.includes('INPATIENT_STAFF')) return '/inpatient/admissions'
  if (list.includes('STAFF')) return '/staff/dashboard'
  return '/patient/today'
}

export function useDebouncedValue<T>(value: T, delayMs = 300): T {
  const [debounced, setDebounced] = useState<T>(value)
  useEffect(() => {
    const timer = window.setTimeout(() => setDebounced(value), delayMs)
    return () => window.clearTimeout(timer)
  }, [value, delayMs])
  return debounced
}
