import { lazy, Suspense } from 'react'
import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { Alert, Box, Skeleton, Stack } from '@mui/material'
import { Workspace } from '../../components/layout/Workspace'
import { LoginPage } from '../../features/auth/LoginPage'

const StatusPage = lazy(() => import('../../pages/StatusPage').then((m) => ({ default: m.StatusPage })))
const PublicHomePage = lazy(() => import('../../features/public/PublicHomePage').then((m) => ({ default: m.PublicHomePage })))
const PublicPostPage = lazy(() => import('../../features/public/PublicPostPage').then((m) => ({ default: m.PublicPostPage })))
const PublicContentAdminPage = lazy(() =>
  import('../../features/public/PublicContentAdminPage').then((m) => ({ default: m.PublicContentAdminPage })),
)
const QueueDisplayPage = lazy(() =>
  import('../../features/hospital/QueueDisplayPage').then((m) => ({ default: m.QueueDisplayPage })),
)
const ChangePasswordPage = lazy(() =>
  import('../../features/auth/ChangePasswordPage').then((m) => ({ default: m.ChangePasswordPage })),
)

// Admin pages
const AdminDashboard = lazy(() => import('../../features/admin/AdminDashboard').then((m) => ({ default: m.AdminDashboard })))
const UsersPage = lazy(() => import('../../features/admin/UsersPage').then((m) => ({ default: m.UsersPage })))
const AccessPage = lazy(() => import('../../features/admin/AccessPages').then((m) => ({ default: m.AccessPage })))
const AuditPage = lazy(() => import('../../features/admin/AuditPage').then((m) => ({ default: m.AuditPage })))
const AIJobsPage = lazy(() => import('../../features/admin/AIJobsPage').then((m) => ({ default: m.AIJobsPage })))
const HospitalAdminPage = lazy(() =>
  import('../../features/hospital/HospitalAdminPage').then((m) => ({ default: m.HospitalAdminPage })),
)

// Hospital role workspaces (split into independent chunks)
const ReceptionPage = lazy(() => import('../../features/hospital/ReceptionWizard').then((m) => ({ default: m.ReceptionWizard })))
const ReceptionPatientLookupPage = lazy(() =>
  import('../../features/hospital/ReceptionPatientLookupPage').then((m) => ({ default: m.ReceptionPatientLookupPage })),
)
const QueuePage = lazy(() => import('../../features/hospital/QueuePage').then((m) => ({ default: m.QueuePage })))
const DoctorEncounterPage = lazy(() =>
  import('../../features/hospital/DoctorEncounterPage').then((m) => ({ default: m.DoctorEncounterPage })),
)
const DiagnosticQueuePage = lazy(() =>
  import('../../features/hospital/DiagnosticQueuePage').then((m) => ({ default: m.DiagnosticQueuePage })),
)
const BillingPage = lazy(() => import('../../features/hospital/BillingPage').then((m) => ({ default: m.BillingPage })))
const PharmacyPage = lazy(() => import('../../features/hospital/PharmacyPage').then((m) => ({ default: m.PharmacyPage })))
const AdmissionPage = lazy(() => import('../../features/hospital/AdmissionPage').then((m) => ({ default: m.AdmissionPage })))
const PatientTodayPage = lazy(() =>
  import('../../features/hospital/PatientTodayPage').then((m) => ({ default: m.PatientTodayPage })),
)
const PatientVisitsPage = lazy(() =>
  import('../../features/hospital/PatientVisitsPage').then((m) => ({ default: m.PatientVisitsPage })),
)

// Clinical & Imaging pages
const DashboardPage = lazy(() => import('../../features/dashboard/DashboardPage').then((m) => ({ default: m.DashboardPage })))
const PatientsPage = lazy(() => import('../../features/patients/PatientsPage').then((m) => ({ default: m.PatientsPage })))
const PatientDetailPage = lazy(() =>
  import('../../features/patients/PatientDetailPage').then((m) => ({ default: m.PatientDetailPage })),
)
const StudyListPage = lazy(() => import('../../features/studies/StudyListPage').then((m) => ({ default: m.StudyListPage })))
const NewStudyPage = lazy(() => import('../../features/studies/NewStudyPage').then((m) => ({ default: m.NewStudyPage })))
const StudySetupPage = lazy(() => import('../../features/studies/StudySetupPage').then((m) => ({ default: m.StudySetupPage })))
const StudyDetailPage = lazy(() => import('../../features/studies/StudyDetailPage').then((m) => ({ default: m.StudyDetailPage })))
const ReleasedReportsPage = lazy(() =>
  import('../../features/reports/ReleasedReportsPage').then((m) => ({ default: m.ReleasedReportsPage })),
)
const ReportDetailPage = lazy(() =>
  import('../../features/reports/ReportDetailPage').then((m) => ({ default: m.ReportDetailPage })),
)
const ViewerPage = lazy(() => import('../../features/imaging/ViewerPage'))

function PageFallback() {
  return (
    <Box sx={{ p: { xs: 2, md: 3 } }} aria-busy="true" aria-label="Đang tải trang…">
      <Stack spacing={2}>
        <Skeleton variant="text" width={260} height={40} />
        <Skeleton variant="text" width={380} height={22} />
        <Skeleton variant="rounded" height={200} sx={{ borderRadius: 3 }} />
      </Stack>
    </Box>
  )
}

export const AppRouter = () => (
  <BrowserRouter>
    <Suspense fallback={<PageFallback />}>
      <Routes>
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
          {['staff', 'doctor', 'patient'].map((role) => (
            <Route key={role} path={'/' + role + '/studies/:id'} element={<StudyDetailPage />} />
          ))}
          {['staff', 'doctor'].map((role) => (
            <Route
              key={role + '-viewer'}
              path={'/' + role + '/studies/:id/viewer'}
              element={
                <Suspense fallback={<PageFallback />}>
                  <ViewerPage />
                </Suspense>
              }
            />
          ))}
          <Route path="*" element={<Alert severity="info">Trang bạn yêu cầu không tồn tại hoặc chưa khả dụng.</Alert>} />
        </Route>
      </Routes>
    </Suspense>
  </BrowserRouter>
)
