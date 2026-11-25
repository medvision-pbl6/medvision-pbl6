import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';

import commonVi from './locales/vi/common.json';
import commonEn from './locales/en/common.json';
import authVi from './locales/vi/auth.json';
import authEn from './locales/en/auth.json';
import patientVi from './locales/vi/patient.json';
import patientEn from './locales/en/patient.json';
import studyVi from './locales/vi/study.json';
import studyEn from './locales/en/study.json';
import adminVi from './locales/vi/admin.json';
import adminEn from './locales/en/admin.json';
import dashboardVi from './locales/vi/dashboard.json';
import dashboardEn from './locales/en/dashboard.json';
import reportVi from './locales/vi/report.json';
import reportEn from './locales/en/report.json';

const resources = {
  en: {
    common: commonEn,
    auth: authEn,
    patient: patientEn,
    study: studyEn,
    admin: adminEn,
    dashboard: dashboardEn,
    report: reportEn,
  },
  vi: {
    common: commonVi,
    auth: authVi,
    patient: patientVi,
    study: studyVi,
    admin: adminVi,
    dashboard: dashboardVi,
    report: reportVi,
  },
};

const getStoredLanguage = () => {
  const stored = localStorage.getItem('medvision.language');
  if (stored === 'en' || stored === 'vi') {
    return stored;
  }
  return 'vi'; // Default to Vietnamese
};

i18n
  .use(initReactI18next)
  .init({
    resources,
    lng: getStoredLanguage(),
    fallbackLng: 'vi',
    ns: ['common'],
    defaultNS: 'common',
    interpolation: {
      escapeValue: false, // React already escapes values
    },
  });

const syncDocumentLang = (lng: string) => {
  if (typeof document !== 'undefined') {
    document.documentElement.lang = lng.startsWith('en') ? 'en' : 'vi';
  }
};

syncDocumentLang(i18n.language || getStoredLanguage());

// Automatically save language preference and sync <html lang> on change
i18n.on('languageChanged', (lng) => {
  localStorage.setItem('medvision.language', lng);
  syncDocumentLang(lng);
});

export default i18n;
