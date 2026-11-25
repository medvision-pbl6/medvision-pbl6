import { describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import { createElement } from 'react'
import { QueryState } from '../../components/common/QueryState'
import { ApiError, api, currentUser } from '../../services/api/client'
import viCommon from '../../i18n/locales/vi/common.json'
import enCommon from '../../i18n/locales/en/common.json'
import viStudy from '../../i18n/locales/vi/study.json'
import enStudy from '../../i18n/locales/en/study.json'
import { theme } from '../../app/theme/theme'
import {
  defaultRouteForRoles,
  normalizeVnPhone,
  validateInsuranceDateRange,
  validateVnBirthDate,
  validateVnCitizenId,
  validateVnInsuranceNumber,
  validateVnPhone,
} from '../vnMedicalValidation'

describe('Vietnamese Medical Boundary Validators', () => {
  it('normalizes and validates Vietnamese phone numbers (+84 and 0 prefixes)', () => {
    expect(normalizeVnPhone('+84 905 123 456')).toBe('0905123456')
    expect(validateVnPhone('0905123456')).toBe('')
    expect(validateVnPhone('+84912345678')).toBe('')
    expect(validateVnPhone('')).toBe('')
    expect(validateVnPhone('', true)).toContain('Vui lòng nhập')
    expect(validateVnPhone('0000000000')).toContain('không hợp lệ')
    expect(validateVnPhone('12345')).toContain('không hợp lệ')
    expect(validateVnPhone('abcdefghij')).toContain('không hợp lệ')
  })

  it('validates 12-digit CCCD and 9-digit CMND identifiers', () => {
    expect(validateVnCitizenId('048091000111')).toBe('')
    expect(validateVnCitizenId('201555666')).toBe('')
    expect(validateVnCitizenId('')).toBe('')
    expect(validateVnCitizenId('', true)).toContain('Vui lòng nhập')
    expect(validateVnCitizenId('04809100011')).toContain('12 chữ số')
    expect(validateVnCitizenId('0480910001119')).toContain('12 chữ số')
    expect(validateVnCitizenId('04809100011A')).toContain('12 chữ số')
  })

  it('validates 15-character BHYT and 10-digit BHXH codes', () => {
    expect(validateVnInsuranceNumber('DN4480910001112')).toBe('')
    expect(validateVnInsuranceNumber('dn 4480 91000 1112')).toBe('')
    expect(validateVnInsuranceNumber('4809100011')).toBe('')
    expect(validateVnInsuranceNumber('XX123')).toContain('15 ký tự')
    expect(validateVnInsuranceNumber('INVALID_BHYT')).toContain('15 ký tự')
  })

  it('rejects impossible pre-1900 and future birth dates and inverted BHYT dates', () => {
    expect(validateVnBirthDate('1990-05-15')).toBe('')
    expect(validateVnBirthDate('1850-01-01')).toContain('01/01/1900')
    expect(validateVnBirthDate('2099-12-31')).toContain('hiện tại')
    expect(validateInsuranceDateRange('2026-01-01', '2026-12-31')).toBe('')
    expect(validateInsuranceDateRange('2026-12-31', '2026-01-01')).toContain('không được nhỏ hơn')
  })

  it('routes authenticated users to their exact role workspace', () => {
    expect(defaultRouteForRoles(['ADMIN'])).toBe('/admin/dashboard')
    expect(defaultRouteForRoles(['DOCTOR'])).toBe('/doctor/queue')
    expect(defaultRouteForRoles(['CASHIER'])).toBe('/cashier/queue')
    expect(defaultRouteForRoles(['PHARMACIST'])).toBe('/pharmacy/queue')
    expect(defaultRouteForRoles(['PATIENT'])).toBe('/patient/today')
  })
})

describe('QueryState async Loading and Error UI contract', () => {
  it('renders accessible error alert with retry button on API failure', () => {
    render(
      createElement(QueryState, {
        pending: false,
        error: new Error('Mất kết nối máy chủ xét nghiệm'),
        retry: () => undefined,
      })
    )
    expect(screen.getByText(/Mất kết nối máy chủ xét nghiệm/i)).toBeInTheDocument()
    expect(screen.getByRole('button')).toBeInTheDocument()
  })
})

describe('API Client Timeout and Unauthenticated Refresh Guard', () => {
  it('skips /auth/refresh network call when no prior session hint exists', async () => {
    localStorage.removeItem('medvision.has-session')
    sessionStorage.removeItem('medvision.tab-user-id')
    const fetchSpy = vi.spyOn(globalThis, 'fetch')
    await expect(currentUser()).rejects.toBeInstanceOf(ApiError)
    expect(fetchSpy).not.toHaveBeenCalled()
    fetchSpy.mockRestore()
  })

  it('converts AbortSignal TimeoutError into REQUEST_TIMEOUT ApiError', async () => {
    const fetchSpy = vi
      .spyOn(globalThis, 'fetch')
      .mockRejectedValueOnce(new DOMException('The operation was aborted due to timeout', 'TimeoutError'))
    await expect(api('/health', {}, false)).rejects.toMatchObject({
      status: 0,
      code: 'REQUEST_TIMEOUT',
    })
    fetchSpy.mockRestore()
  })
})

describe('Round 2 PR #8 Hermes & Emergency Priority i18n Contract Parity', () => {
  it('defines all Hermes integration errors, SKIPPED/EMERGENCY statuses, and timeline reasons in both VI and EN', () => {
    const commonStatusVi = viCommon.status as Record<string, string>
    const commonStatusEn = enCommon.status as Record<string, string>
    expect(commonStatusVi.SKIPPED).toBeTruthy()
    expect(commonStatusEn.SKIPPED).toBeTruthy()
    expect(commonStatusVi.EMERGENCY).toBeTruthy()
    expect(commonStatusEn.EMERGENCY).toBeTruthy()

    const errorsVi = viCommon.integrationErrors as Record<string, string>
    const errorsEn = enCommon.integrationErrors as Record<string, string>
    expect(errorsVi.HERMES_CLINICAL_PROVIDER_NOT_APPROVED).toBeTruthy()
    expect(errorsEn.HERMES_CLINICAL_PROVIDER_NOT_APPROVED).toBeTruthy()
    expect(errorsVi.HERMES_UNAVAILABLE_OR_INVALID_OUTPUT).toBeTruthy()
    expect(errorsEn.HERMES_UNAVAILABLE_OR_INVALID_OUTPUT).toBeTruthy()

    const reasonsVi = viCommon.timelineReasons as Record<string, string>
    const reasonsEn = enCommon.timelineReasons as Record<string, string>
    expect(reasonsVi['Clinical Hermes provider and evidence binding are not approved']).toBeTruthy()
    expect(reasonsEn['Clinical Hermes provider and evidence binding are not approved']).toBeTruthy()
    expect(reasonsVi['Created from imaging order']).toBeTruthy()
    expect(reasonsEn['Created from imaging order']).toBeTruthy()

    const studyNewVi = viStudy.new as Record<string, string>
    const studyNewEn = enStudy.new as Record<string, string>
    expect(studyNewVi.emergency).toBeTruthy()
    expect(studyNewEn.emergency).toBeTruthy()
  })

  it('enforces WCAG 2.2 AA >= 4.5:1 contrast on all clinical palette main colors against white text', () => {
    const hexLuminance = (hex: string) => {
      const n = parseInt(hex.replace('#', ''), 16)
      const channels = [(n >> 16) & 255, (n >> 8) & 255, n & 255].map((c) => {
        const s = c / 255
        return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4)
      })
      return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]
    }
    const whiteLum = 1.0
    for (const key of ['primary', 'secondary', 'info', 'success', 'warning', 'error'] as const) {
      const bgLum = hexLuminance(theme.palette[key].main)
      const ratio = (whiteLum + 0.05) / (bgLum + 0.05)
      expect(ratio, `${key}.main (${theme.palette[key].main}) contrast`).toBeGreaterThanOrEqual(4.5)
    }
  })
})

