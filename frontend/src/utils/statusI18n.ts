import { useTranslation } from 'react-i18next';

export function useStatusI18n() {
  const { t } = useTranslation('common');

  return (status: string) => {
    if (!status) return '';
    return t(`status.${status}`, { defaultValue: status });
  };
}
