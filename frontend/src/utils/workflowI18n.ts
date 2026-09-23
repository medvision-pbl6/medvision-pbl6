import { useTranslation } from 'react-i18next'

export function useWorkflowI18n() {
  const { t } = useTranslation('common')
  const value = (group: string, code: string) => code ? t(`${group}.${code}`, { defaultValue: code.replaceAll('_', ' ') }) : ''
  return {
    status: (code: string) => value('status', code),
    error: (code: string) => value('integrationErrors', code),
    action: (code: string) => value('workflowActions', code),
    reason: (code: string) => value('timelineReasons', code),
    auditAction: (code: string) => value('auditActions', code),
    auditResource: (code: string) => value('auditResources', code),
  }
}
