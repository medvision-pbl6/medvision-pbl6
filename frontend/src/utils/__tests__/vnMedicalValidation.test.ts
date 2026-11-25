import { describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import { createElement } from 'react'
import { QueryState } from '../../components/common/QueryState'
import { ApiError, api, currentUser } from '../../services/api/client'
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
