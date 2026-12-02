import { describe, expect, it } from 'vitest'
import i18n from '../../i18n'
import { localizeApiErrorMessage } from '../errorMessages'

describe('localizeApiErrorMessage', () => {
  it('translates known backend DomainError codes to Vietnamese when language is vi', async () => {
    await i18n.changeLanguage('vi')
    expect(localizeApiErrorMessage('PAYMENT_NOT_STARTED', 'Call and start payment before confirming')).toContain(
      'Bắt đầu tiếp nhận thanh toán',
    )
    expect(localizeApiErrorMessage('MEDICATIONS_NOT_CONFIRMED', 'Confirm every medication before dispensing')).toContain(
      'xác nhận đủ tất cả các thuốc',
    )
    expect(localizeApiErrorMessage('BED_UNAVAILABLE', 'Selected bed is not available')).toContain('không còn trống')
  })

  it('preserves original English backend message when language is en or code is unknown', async () => {
    await i18n.changeLanguage('en')
    expect(localizeApiErrorMessage('PAYMENT_NOT_STARTED', 'Call and start payment before confirming')).toBe(
      'Call and start payment before confirming',
    )
    await i18n.changeLanguage('vi')
    expect(localizeApiErrorMessage('UNKNOWN_CODE_XYZ', 'Fallback message')).toBe('Fallback message')
  })
})
