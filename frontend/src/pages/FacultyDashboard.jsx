import { useCallback, useEffect, useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  Search,
  Sparkles,
  Users,
} from 'lucide-react';
import { InterventionReviewModal } from '../components/interventions/InterventionReviewModal';
import {
  Badge,
  Button,
  Card,
  EmptyState,
  Input,
  Select,
  Skeleton,
  StatCard,
  Table,
  Tabs,
  Toast,
} from '../components/ui';
import api from '../lib/api';

export function FacultyDashboard() {
  const [subjects, setSubjects] = useState([]);
  const [selectedSubject, setSelectedSubject] = useState('');
  const [students, setStudents] = useState([]);
  const [atRisk, setAtRisk] = useState([]);
  const [pending, setPending] = useState([]);
  const [tab, setTab] = useState('class');
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [scanning, setScanning] = useState(false);
  const [draftingId, setDraftingId] = useState(null);
  const [reviewItem, setReviewItem] = useState(null);
  const [toast, setToast] = useState({ message: '', type: 'info' });

  const loadSubjectsAndPending = useCallback(async () => {
    setLoading(true);
    try {
      const [subRes, pendRes] = await Promise.all([
        api.get('/subjects'),
        api.get('/interventions?status=PENDING_APPROVAL'),
      ]);
      const subs = subRes.data || [];
      setSubjects(subs);
      setPending(pendRes.data || []);
      if (subs.length > 0) {
        setSelectedSubject((prev) => prev || subs[0].id);
      }
    } catch (err) {
      setToast({ message: err?.message || 'Failed to load data', type: 'error' });
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadSubjectsAndPending();
  }, [loadSubjectsAndPending]);

  const loadSubjectDetails = useCallback(async (subId) => {
    if (!subId) return;
    try {
      const [stuRes, riskRes] = await Promise.all([
        api.get(`/subjects/${subId}/students?limit=200`),
        api.get(`/subjects/${subId}/at-risk?limit=200`),
      ]);
      setStudents(stuRes.data || []);
      setAtRisk(riskRes.data || []);
    } catch (err) {
      setToast({ message: err?.message || 'Failed to load subject', type: 'error' });
    }
  }, []);

  useEffect(() => {
    if (selectedSubject) loadSubjectDetails(selectedSubject);
  }, [selectedSubject, loadSubjectDetails]);

  const handleScan = async () => {
    setScanning(true);
    try {
      const { data } = await api.post('/interventions/scan');
      setToast({
        message: `Created ${data.length} intervention draft(s).`,
        type: 'success',
      });
      const pendRes = await api.get('/interventions?status=PENDING_APPROVAL');
      setPending(pendRes.data || []);
    } catch (err) {
      setToast({ message: err?.message || 'Scan failed', type: 'error' });
    } finally {
      setScanning(false);
    }
  };

  const handleDraftSingle = async (studentId) => {
    setDraftingId(studentId);
    try {
      await api.post(`/interventions/draft/${studentId}`);
      setToast({ message: 'Draft intervention created.', type: 'success' });
      const pendRes = await api.get('/interventions?status=PENDING_APPROVAL');
      setPending(pendRes.data || []);
    } catch (err) {
      setToast({ message: err?.message || 'Failed to draft plan', type: 'error' });
    } finally {
      setDraftingId(null);
    }
  };

  const handleSaveEdit = async (id, plan) => {
    try {
      const { data } = await api.patch(`/interventions/${id}`, { plan });
      setPending((prev) => prev.map((p) => (p.id === id ? data : p)));
      setReviewItem(data);
      setToast({ message: 'Intervention plan updated.', type: 'success' });
    } catch (err) {
      setToast({ message: err?.message || 'Failed to save edits', type: 'error' });
    }
  };

  const handleApprove = async (id) => {
    try {
      await api.post(`/interventions/${id}/approve`);
      setPending((prev) => prev.filter((p) => p.id !== id));
      setReviewItem(null);
      setToast({ message: 'Intervention approved.', type: 'success' });
    } catch (err) {
      setToast({ message: err?.message || 'Failed to approve', type: 'error' });
    }
  };

  const handleReject = async (id, reason) => {
    try {
      await api.post(`/interventions/${id}/reject`, { reason });
      setPending((prev) => prev.filter((p) => p.id !== id));
      setReviewItem(null);
      setToast({ message: 'Intervention rejected.', type: 'info' });
    } catch (err) {
      setToast({ message: err?.message || 'Failed to reject', type: 'error' });
    }
  };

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

  const avgAtt =
    students.length > 0
      ? (
          students.reduce((acc, s) => acc + s.attendance_percentage, 0) /
          students.length
        ).toFixed(1)
      : '0.0';

  const filteredStudents = students.filter(
    (s) =>
      s.roll_number.toLowerCase().includes(search.toLowerCase()) ||
      s.full_name.toLowerCase().includes(search.toLowerCase())
  );

  const classColumns = [
    { key: 'roll_number', label: 'Roll No' },
    { key: 'full_name', label: 'Name' },
    {
      key: 'attendance_percentage',
      label: 'Attendance %',
      render: (r) => (
        <span className={r.attendance_percentage < 75 ? 'font-semibold text-danger' : ''}>
          {r.attendance_percentage}%
        </span>
      ),
    },
    {
      key: 'marks_percentage',
      label: 'Marks %',
      render: (r) => (
        <span className={r.marks_percentage < 40 ? 'font-semibold text-danger' : ''}>
          {r.marks_percentage}%
        </span>
      ),
    },
    {
      key: 'flags',
      label: 'Status',
      render: (r) =>
        r.attendance_percentage < 75 || r.marks_percentage < 40 ? (
          <Badge variant="danger">At Risk</Badge>
        ) : (
          <Badge variant="success">On Track</Badge>
        ),
    },
  ];

  const atRiskColumns = [
    { key: 'roll_number', label: 'Roll No' },
    {
      key: 'flags',
      label: 'Flags',
      render: (r) => (
        <div className="flex flex-wrap gap-1.5">
          {r.flags.map((f, i) => (
            <Badge
              key={i}
              variant={f.severity === 'CRITICAL' ? 'danger' : 'warning'}
            >
              {f.type === 'LOW_ATTENDANCE' ? 'Low Attendance' : 'Low Marks'}: {f.value}%
            </Badge>
          ))}
        </div>
      ),
    },
    {
      key: 'action',
      label: 'Action',
      render: (r) => (
        <Button
          size="sm"
          variant="secondary"
          loading={draftingId === r.student_id}
          onClick={() => handleDraftSingle(r.student_id)}
        >
          Draft Plan
        </Button>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
        <div>
          <h1 className="text-2xl font-semibold text-navy-900">Faculty Dashboard</h1>
          <p className="mt-1 text-sm text-muted">
            Monitor class attendance, internal marks, and approve support plans.
          </p>
        </div>

        <div className="flex flex-wrap items-end gap-3">
          <div className="w-56">
            <Select
              label="Subject"
              value={selectedSubject}
              onChange={(e) => setSelectedSubject(e.target.value)}
            >
              {subjects.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.code} — {s.name}
                </option>
              ))}
            </Select>
          </div>
          <Button variant="primary" loading={scanning} onClick={handleScan}>
            Scan At-Risk Students
          </Button>
        </div>
      </div>

      <div className="grid gap-4 md:grid-cols-3">
        <StatCard label="Class Size" value={students.length} icon={Users} />
        <StatCard label="Average Attendance" value={`${avgAtt}%`} icon={CheckCircle2} />
        <StatCard label="At-Risk Students" value={atRisk.length} icon={AlertTriangle} />
      </div>

      <Tabs
        tabs={[
          { id: 'class', label: 'Class' },
          { id: 'at-risk', label: `At-Risk (${atRisk.length})` },
          { id: 'pending', label: `Pending Approvals (${pending.length})` },
        ]}
        activeTab={tab}
        onChange={setTab}
      />

      {tab === 'class' && (
        <div className="space-y-4">
          <div className="max-w-xs">
            <Input
              icon={Search}
              placeholder="Search roll no or name..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          {filteredStudents.length === 0 ? (
            <EmptyState title="No students found" description="Try another search." />
          ) : (
            <Table columns={classColumns} data={filteredStudents} keyField="student_id" />
          )}
        </div>
      )}

      {tab === 'at-risk' && (
        <div>
          {atRisk.length === 0 ? (
            <EmptyState
              title="No at-risk students"
              description="All students in this subject meet attendance and marks thresholds."
            />
          ) : (
            <Table columns={atRiskColumns} data={atRisk} keyField="student_id" />
          )}
        </div>
      )}

      {tab === 'pending' && (
        <div className="space-y-3">
          {pending.length === 0 ? (
            <EmptyState
              title="No pending approvals"
              description="Run a scan or draft a plan from the At-Risk tab."
            />
          ) : (
            pending.map((item) => (
              <Card key={item.id} className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <Badge variant="warning">Pending Approval</Badge>
                    <span className="text-xs text-muted">
                      {new Date(item.created_at).toLocaleString()}
                    </span>
                  </div>
                  <p className="text-sm font-medium text-navy-900">{item.risk_reason}</p>
                </div>
                <Button variant="secondary" onClick={() => setReviewItem(item)}>
                  Review
                </Button>
              </Card>
            ))
          )}
        </div>
      )}

      <InterventionReviewModal
        intervention={reviewItem}
        onClose={() => setReviewItem(null)}
        onSave={handleSaveEdit}
        onApprove={handleApprove}
        onReject={handleReject}
      />

      <Toast
        message={toast.message}
        type={toast.type}
        onClose={() => setToast({ message: '', type: 'info' })}
      />
    </div>
  );
}
