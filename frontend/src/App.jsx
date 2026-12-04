import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { ProtectedRoute } from './components/auth/ProtectedRoute';
import { AppShell } from './components/layout/AppShell';
import { AuthProvider } from './context/AuthContext';
import { Chat } from './pages/Chat';
import { FacultyDashboard } from './pages/FacultyDashboard';
import { HodDashboard } from './pages/HodDashboard';
import { Login } from './pages/Login';
import { StudentDashboard } from './pages/StudentDashboard';
import { NotFound } from './pages/Placeholders';

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Navigate to="/login" replace />} />
          <Route path="/login" element={<Login />} />
          <Route
            path="/student"
            element={
              <AppShell>
                <ProtectedRoute roles={['STUDENT']}>
                  <StudentDashboard />
                </ProtectedRoute>
              </AppShell>
            }
          />
          <Route
            path="/faculty"
            element={
              <AppShell>
                <ProtectedRoute roles={['FACULTY']}>
                  <FacultyDashboard />
                </ProtectedRoute>
              </AppShell>
            }
          />
          <Route
            path="/hod"
            element={
              <AppShell>
                <ProtectedRoute roles={['HOD']}>
                  <HodDashboard />
                </ProtectedRoute>
              </AppShell>
            }
          />
          <Route
            path="/chat"
            element={
              <AppShell>
                <ProtectedRoute roles={['STUDENT', 'FACULTY', 'HOD']}>
                  <Chat />
                </ProtectedRoute>
              </AppShell>
            }
          />
          <Route
            path="*"
            element={
              <AppShell>
                <NotFound />
              </AppShell>
            }
          />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
