import { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  AlertTriangle,
  Award,
  BookOpen,
  CalendarCheck,
  MessageSquare,
  RefreshCw,
} from 'lucide-react';
import {
  Badge,
  Button,
  Card,
  EmptyState,
  ProgressBar,
  Skeleton,
  StatCard,
  Table,
} from '../components/ui';
import { useAuth } from '../context/AuthContext';
import api from '../lib/api';

export function StudentDashboard() {
  const { user } = useAuth();
  const navigate = useNavigate();

  const [profile, setProfile] = useState(null);
  const [attendance, setAttendance] = useState(null);
  const [marks, setMarks] = useState(null);
  const [interventions, setInterventions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadData = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const { data: me } = await api.get('/students/me');
      setProfile(me);
      const [attRes, marksRes, intRes] = await Promise.all([
        api.get(`/students/${me.id}/attendance`),
        api.get(`/students/${me.id}/marks`),
        api.get('/students/me/interventions'),
      ]);
      setAttendance(attRes.data);
      setMarks(marksRes.data);
      setInterventions(intRes.data || []);
    } catch (err) {
      setError(err?.message || 'Failed to load student dashboard.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const firstName = (user?.full_name || 'Student').split(' ')[0];

  if (loading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-10 w-64" />
        <div className="grid gap-4 md:grid-cols-3">
          <Skeleton className="h-28" />
          <Skeleton className="h-28" />
          <Skeleton className="h-28" />
        </div>
        <Skeleton className="h-64" />
      </div>
    );
  }

  if (error) {
    return (
      <Card className="flex flex-col items-center justify-center gap-4 py-12 text-center">
        <p className="text-sm font-medium text-danger">{error}</p>
        <Button variant="secondary" onClick={loadData}>
          <RefreshCw className="h-4 w-4" />
          Retry
        </Button>
      </Card>
    );
  }

  const overallAtt = attendance?.overall_percentage ?? 0;
  const overallMarks = marks?.overall_average ?? 0;
  const attSubjects = attendance?.subjects || [];
  const marksSubjects = marks?.subjects || [];
  const atRiskCount = new Set([
    ...attSubjects.filter((s) => s.percentage < 75).map((s) => s.subject_code),
    ...marksSubjects.filter((s) => s.percentage < 40).map((s) => s.subject_code),
  ]).size;

  const marksColumns = [
    {
      key: 'subject_code',
      label: 'Subject',
      render: (r) => (
        <span className="font-medium text-navy-900">
          {r.subject_code} — {r.name}
        </span>
      ),
    },
    { key: 'assessments', label: 'Assessments' },
    { key: 'obtained', label: 'Obtained' },
    { key: 'max', label: 'Max' },
    {
      key: 'percentage',
      label: 'Percentage',
      render: (r) => (
        <div className="flex items-center gap-2">
          <span className={r.percentage < 40 ? 'font-semibold text-danger' : ''}>
            {r.percentage}%
          </span>
          {r.percentage < 40 && <Badge variant="danger">Below 40%</Badge>}
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-8">
      {/* Greeting */}
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-semibold text-navy-900">
            Welcome, {firstName}
          </h1>
          {profile && (
            <p className="mt-1 text-sm text-muted">
              {profile.roll_number} · {profile.department} · Semester{' '}
              {profile.semester} · Section {profile.section}
            </p>
          )}
        </div>
        <Button variant="secondary" onClick={() => navigate('/chat')}>
          <MessageSquare className="h-4 w-4" />
          Ask AI Assistant
        </Button>
      </div>

      {/* Stat Cards */}
      <div className="grid gap-4 md:grid-cols-3">
        <Card padding="p-5" className="space-y-3">
          <StatCard
            label="Overall Attendance"
            value={`${overallAtt}%`}
            hint="Minimum 75% required"
            icon={CalendarCheck}
          />
          <ProgressBar
            value={overallAtt}
            color={overallAtt >= 75 ? 'bg-success' : overallAtt >= 65 ? 'bg-warning' : 'bg-danger'}
          />
        </Card>

        <Card padding="p-5" className="space-y-3">
          <StatCard
            label="Internal Marks Average"
            value={`${overallMarks}%`}
            hint="Minimum 40% required"
            icon={Award}
          />
          <ProgressBar
            value={overallMarks}
            color={overallMarks >= 40 ? 'bg-primary' : 'bg-danger'}
          />
        </Card>

        <StatCard
          label="Subjects At Risk"
          value={atRiskCount}
          hint={atRiskCount === 0 ? 'All subjects on track' : 'Needs attention'}
          icon={AlertTriangle}
        />
      </div>

      {/* Attendance Section */}
      <Card className="space-y-4">
        <h2 className="text-lg font-semibold text-navy-900">Subject Attendance</h2>
        <div className="space-y-4">
          {attSubjects.map((sub) => {
            const below = sub.percentage < 75;
            return (
              <div key={sub.subject_code} className="space-y-1.5">
                <div className="flex flex-wrap items-center justify-between gap-2 text-sm">
                  <div className="flex items-center gap-2">
                    <span className="font-medium text-navy-900">
                      {sub.subject_code} — {sub.name}
                    </span>
                    {below && <Badge variant="danger">Below 75%</Badge>}
                  </div>
                  <span className="text-muted">
                    {sub.present}/{sub.total} ({sub.percentage}%)
                  </span>
                </div>
                <div className="relative">
                  <ProgressBar
                    value={sub.percentage}
                    color={below ? 'bg-danger' : 'bg-primary'}
                  />
                  <div
                    className="absolute top-0 h-2 w-0.5 bg-navy-900/60"
                    style={{ left: '75%' }}
                    title="75% threshold"
                  />
                </div>
              </div>
            );
          })}
        </div>
      </Card>

      {/* Internal Marks Section */}
      <Card className="space-y-4">
        <h2 className="text-lg font-semibold text-navy-900">Internal Marks</h2>
        <Table columns={marksColumns} data={marksSubjects} keyField="subject_code" />
      </Card>

      {/* My Support Plan */}
      <div className="space-y-4">
        <h2 className="text-lg font-semibold text-navy-900">My Support Plan</h2>
        {interventions.length === 0 ? (
          <EmptyState
            icon={BookOpen}
            title="No active support plan"
            description="Your attendance and internal marks are currently being monitored. Approved recovery plans will appear here."
          />
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {interventions.map((item) => (
              <Card key={item.id} className="space-y-3">
                <div className="flex items-center justify-between">
                  <Badge variant="success">Approved</Badge>
                  {item.reviewed_at && (
                    <span className="text-xs text-muted">
                      {new Date(item.reviewed_at).toLocaleDateString()}
                    </span>
                  )}
                </div>
                <p className="text-sm font-medium text-navy-900">
                  {item.plan_json?.summary}
                </p>
                <div className="flex flex-wrap gap-1.5">
                  {(item.plan_json?.risk_factors || []).map((rf, i) => (
                    <Badge key={i} variant="warning">
                      {rf}
                    </Badge>
                  ))}
                </div>
                <ol className="list-inside list-decimal space-y-1 text-sm text-ink">
                  {(item.plan_json?.weekly_actions || []).map((act, i) => (
                    <li key={i}>{act}</li>
                  ))}
                </ol>
                <p className="text-xs text-muted">
                  Targets: {item.plan_json?.target_attendance}% attendance ·{' '}
                  {item.plan_json?.target_marks}% marks
                </p>
              </Card>
            ))}
          </div>
        )}
      </div>

      {/* Floating chat launcher */}
      <button
        type="button"
        onClick={() => navigate('/chat')}
        aria-label="Open AI Assistant"
        className="fixed bottom-6 right-6 z-30 flex h-12 w-12 items-center justify-center rounded-full bg-primary text-white shadow-button transition-transform hover:scale-105 hover:bg-primary-hover"
      >
        <MessageSquare className="h-5 w-5" />
      </button>
    </div>
  );
}
