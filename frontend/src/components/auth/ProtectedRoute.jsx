import { Navigate } from 'react-router-dom';
import { Skeleton } from '../ui';
import { useAuth } from '../../context/AuthContext';

const ROLE_DASHBOARD = {
  STUDENT: '/student',
  FACULTY: '/faculty',
  HOD: '/hod',
};

export function ProtectedRoute({ roles, children }) {
  const { user, role, loading } = useAuth();

  if (loading) {
    return (
      <div className="space-y-4 py-8">
        <Skeleton className="h-8 w-48" />
        <Skeleton className="h-32 w-full" />
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  if (roles && !roles.includes(role)) {
    return <Navigate to={ROLE_DASHBOARD[role] || '/login'} replace />;
  }

  return children;
}
