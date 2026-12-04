import { Card } from '../components/ui';

export function Login() {
  return (
    <div className="mx-auto max-w-md py-12">
      <Card>
        <h1 className="text-xl font-semibold text-navy-900">Sign in to RRR AI</h1>
        <p className="mt-1 text-sm text-muted">Login page placeholder.</p>
      </Card>
    </div>
  );
}

export function StudentDashboard() {
  return (
    <Card>
      <h1 className="text-xl font-semibold text-navy-900">Student Dashboard</h1>
      <p className="mt-1 text-sm text-muted">Student dashboard placeholder.</p>
    </Card>
  );
}

export function FacultyDashboard() {
  return (
    <Card>
      <h1 className="text-xl font-semibold text-navy-900">Faculty Dashboard</h1>
      <p className="mt-1 text-sm text-muted">Faculty dashboard placeholder.</p>
    </Card>
  );
}

export function HodDashboard() {
  return (
    <Card>
      <h1 className="text-xl font-semibold text-navy-900">HOD Dashboard</h1>
      <p className="mt-1 text-sm text-muted">HOD dashboard placeholder.</p>
    </Card>
  );
}

export function Chat() {
  return (
    <Card>
      <h1 className="text-xl font-semibold text-navy-900">Academic Assistant</h1>
      <p className="mt-1 text-sm text-muted">Chat page placeholder.</p>
    </Card>
  );
}

export function NotFound() {
  return (
    <Card>
      <h1 className="text-xl font-semibold text-navy-900">404 — Page Not Found</h1>
      <p className="mt-1 text-sm text-muted">The requested page does not exist.</p>
    </Card>
  );
}
