import { AdminDashboard, UsersPage, RolesPage, AuditPage } from '../../features/admin/AdminPages'
import { lazy, Suspense } from 'react'
const ViewerPage = lazy(() => import('../../features/imaging/ViewerPage'))
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { Alert } from '@mui/material'
import { StatusPage } from '../../pages/StatusPage'
import { LoginPage } from '../../features/auth/LoginPage'
import { Workspace } from '../../components/layout/Workspace'
import { PatientsPage } from '../../features/patients/PatientsPage'
import { PatientDetailPage } from '../../features/patients/PatientDetailPage'
import { StudyListPage } from '../../features/studies/StudyListPage'
import { NewStudyPage } from '../../features/studies/NewStudyPage'
import { StudyDetailPage } from '../../features/studies/StudyDetailPage'

export const AppRouter = () => <BrowserRouter><Routes>
  <Route path="/dev/status" element={<StatusPage />} />
  <Route path="/login" element={<LoginPage />} />
  <Route path="/" element={<Navigate to="/login" replace />} />
  <Route element={<Workspace />}>
    <Route path="/admin/dashboard" element={<AdminDashboard />} />
    <Route path="/admin/users" element={<UsersPage />} />
    <Route path="/admin/roles" element={<RolesPage />} />
    <Route path="/admin/audit" element={<AuditPage />} />
    <Route path="/staff/patients" element={<PatientsPage />} />
    <Route path="/staff/patients/:id" element={<PatientDetailPage />} />
    <Route path="/staff/studies/new" element={<NewStudyPage />} />
    <Route path="/staff/studies" element={<StudyListPage />} />
    <Route path="/doctor/worklist" element={<StudyListPage worklist />} />
    <Route path="/patient/dashboard" element={<StudyListPage />} />
    <Route path="/patient/studies" element={<StudyListPage />} />
    {['staff','doctor','patient'].map(role => <Route key={role} path={'/' + role + '/studies/:id'} element={<StudyDetailPage />} />)}
    {['staff','doctor'].map(role => <Route key={role + '-viewer'} path={'/' + role + '/studies/:id/viewer'} element={<Suspense fallback={<div>Loading viewer…</div>}><ViewerPage /></Suspense>} />)}
    <Route path="*" element={<Alert severity="info">This page is not available.</Alert>} />
  </Route>
</Routes></BrowserRouter>
