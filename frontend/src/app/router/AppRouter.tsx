import { AIJobsPage } from '../../features/admin/AIJobsPage'
import { ReleasedReportsPage } from '../../features/reports/ReleasedReportsPage'
import { ReportDetailPage } from '../../features/reports/ReportDetailPage'
import { StudySetupPage } from '../../features/studies/StudySetupPage'
import { DashboardPage } from '../../features/dashboard/DashboardPage'
import { AdminDashboard, UsersPage, AccessPage, AuditPage } from '../../features/admin/AdminPages'
import { lazy, Suspense } from 'react'
const ViewerPage = lazy(() => import('../../features/imaging/ViewerPage'))
import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { Alert } from '@mui/material'
import { StatusPage } from '../../pages/StatusPage'
import { LoginPage } from '../../features/auth/LoginPage'
import { Workspace } from '../../components/layout/Workspace'
import { PatientsPage } from '../../features/patients/PatientsPage'
import { PatientDetailPage } from '../../features/patients/PatientDetailPage'
import { StudyListPage } from '../../features/studies/StudyListPage'
import { NewStudyPage } from '../../features/studies/NewStudyPage'
import { StudyDetailPage } from '../../features/studies/StudyDetailPage'
import { AdmissionPage, BillingPage, DiagnosticQueuePage, PatientTodayPage, PatientVisitsPage, PharmacyPage, QueuePage, ReceptionPage } from '../../features/hospital/HospitalPages'
import { DoctorEncounterPage } from '../../features/hospital/DoctorEncounterPage'
import { ChangePasswordPage } from '../../features/auth/ChangePasswordPage'
import { HospitalAdminPage } from '../../features/hospital/HospitalAdminPage'
import { QueueDisplayPage } from '../../features/hospital/QueueDisplayPage'
import { PublicHomePage } from '../../features/public/PublicHomePage'
import { PublicPostPage } from '../../features/public/PublicPostPage'
import { PublicContentAdminPage } from '../../features/public/PublicContentAdminPage'
import { ReceptionPatientLookupPage } from '../../features/hospital/ReceptionPatientLookupPage'

export const AppRouter = () => <BrowserRouter><Routes>
  <Route path="/dev/status" element={<StatusPage />} />
  <Route path="/login" element={<LoginPage />} />
  <Route path="/queue-display/:roomId" element={<QueueDisplayPage />} />
  <Route path="/" element={<PublicHomePage />} />
  <Route path="/news/:slug" element={<PublicPostPage />} />
  <Route element={<Workspace />}>
    <Route path="/change-password" element={<ChangePasswordPage />} />
    <Route path="/admin/dashboard" element={<AdminDashboard />} />
    <Route path="/admin/hospital" element={<HospitalAdminPage />} />
    <Route path="/admin/public-content" element={<PublicContentAdminPage />} />
    <Route path="/admin/users" element={<UsersPage />} />
    <Route path="/admin/roles" element={<AccessPage />} />
    <Route path="/admin/permissions" element={<AccessPage permissions />} />
    <Route path="/admin/ai-jobs" element={<AIJobsPage />} />
    <Route path="/admin/audit" element={<AuditPage />} />
    <Route path="/reception/dashboard" element={<ReceptionPage />} />
    <Route path="/reception/patients" element={<ReceptionPatientLookupPage />} />
    <Route path="/reception/queue" element={<QueuePage />} />
    <Route path="/doctor/queue" element={<QueuePage doctor />} />
    <Route path="/doctor/encounters/:id" element={<DoctorEncounterPage />} />
    <Route path="/lab/queue" element={<DiagnosticQueuePage category="LAB" />} />
    <Route path="/imaging/queue" element={<DiagnosticQueuePage category="IMAGING" />} />
    <Route path="/cashier/queue" element={<BillingPage />} />
    <Route path="/pharmacy/queue" element={<PharmacyPage />} />
    <Route path="/inpatient/admissions" element={<AdmissionPage />} />
    <Route path="/patient/today" element={<PatientTodayPage />} />
    <Route path="/patient/visits" element={<PatientVisitsPage />} />
    <Route path="/staff/dashboard" element={<DashboardPage />} />
    <Route path="/doctor/dashboard" element={<DashboardPage />} />
    <Route path="/staff/patients" element={<PatientsPage />} />
    <Route path="/staff/patients/:id" element={<PatientDetailPage />} />
    <Route path="/staff/studies/:id/setup" element={<StudySetupPage />} />
    <Route path="/staff/studies/new" element={<NewStudyPage />} />
    <Route path="/staff/studies" element={<StudyListPage />} />
    <Route path="/doctor/worklist" element={<StudyListPage worklist />} />
    <Route path="/patient/dashboard" element={<DashboardPage />} />
    <Route path="/patient/reports" element={<ReleasedReportsPage />} />
    <Route path="/patient/reports/:id" element={<ReportDetailPage />} />
    <Route path="/patient/studies" element={<StudyListPage />} />
    {['staff','doctor','patient'].map(role => <Route key={role} path={'/' + role + '/studies/:id'} element={<StudyDetailPage />} />)}
    {['staff','doctor'].map(role => <Route key={role + '-viewer'} path={'/' + role + '/studies/:id/viewer'} element={<Suspense fallback={<div>Loading viewer…</div>}><ViewerPage /></Suspense>} />)}
    <Route path="*" element={<Alert severity="info">This page is not available.</Alert>} />
  </Route>
</Routes></BrowserRouter>
