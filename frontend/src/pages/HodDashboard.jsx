import { useCallback, useEffect, useState } from 'react';
import {
  AlertTriangle,
  CalendarCheck,
  Clock,
  FileText,
  Upload,
  Users,
} from 'lucide-react';
import {
  Badge,
  Button,
  Card,
  EmptyState,
  Input,
  ProgressBar,
  Select,
  Skeleton,
  StatCard,
  Table,
  Tabs,
  Toast,
} from '../components/ui';
import api from '../lib/api';

const MAX_PDF_BYTES = 20 * 1024 * 1024;

export function HodDashboard() {
  const [tab, setTab] = useState('overview');
  const [overview, setOverview] = useState(null);
  const [policies, setPolicies] = useState([]);
  const [interventions, setInterventions] = useState([]);
  const [auditLogs, setAuditLogs] = useState([]);
  const [expandedLogId, setExpandedLogId] = useState(null);

  const [actionFilter, setActionFilter] = useState('');
  const [auditOffset, setAuditOffset] = useState(0);
  const [uploading, setUploading] = useState(false);
  const [dragActive, setDragActive] = useState(false);
  const [loading, setLoading] = useState(true);
  const [toast, setToast] = useState({ message: '', type: 'info' });

  const loadInitial = useCallback(async () => {
    setLoading(true);
    try {
      const [ovRes, polRes, intRes] = await Promise.allSettled([
        api.get('/dashboard/hod-overview'),
        api.get('/policies'),
        api.get('/interventions?limit=100'),
      ]);
      if (ovRes.status === 'fulfilled') setOverview(ovRes.value.data);
      if (polRes.status === 'fulfilled') setPolicies(polRes.value.data || []);
      if (intRes.status === 'fulfilled') setInterventions(intRes.value.data || []);

      const failed = [ovRes, polRes, intRes].find((r) => r.status === 'rejected');
      if (failed) {
        setToast({
          message: failed.reason?.message || 'Some HOD data failed to load',
          type: 'error',
        });
      }
    } finally {
      setLoading(false);
    }
  }, []);

  const loadAuditLogs = useCallback(async () => {
    try {
      const params = new URLSearchParams({ limit: '25', offset: String(auditOffset) });
      if (actionFilter) params.set('action', actionFilter);
      const { data } = await api.get(`/audit-logs?${params.toString()}`);
      setAuditLogs(data || []);
    } catch (err) {
      setToast({ message: err?.message || 'Failed to load audit logs', type: 'error' });
    }
  }, [actionFilter, auditOffset]);

  useEffect(() => {
    loadInitial();
  }, [loadInitial]);

  useEffect(() => {
    if (tab === 'audit') loadAuditLogs();
  }, [tab, loadAuditLogs]);

  const handleFileUpload = async (file) => {
    if (!file) return;
    if (file.type !== 'application/pdf' && !file.name.toLowerCase().endsWith('.pdf')) {
      setToast({ message: 'Only PDF files are allowed.', type: 'error' });
      return;
    }
    if (file.size > MAX_PDF_BYTES) {
      setToast({ message: 'PDF exceeds maximum size of 20MB.', type: 'error' });
      return;
    }

    const formData = new FormData();
    formData.append('file', file);
    setUploading(true);
    try {
      const { data } = await api.post('/policies/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setToast({
        message: `Uploaded ${data.document_name} (${data.chunks} chunks).`,
        type: 'success',
      });
      const polRes = await api.get('/policies');
      setPolicies(polRes.data || []);
    } catch (err) {
      setToast({ message: err?.message || 'Upload failed', type: 'error' });
    } finally {
      setUploading(false);
    }
  };

  if (loading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-10 w-64" />
        <div className="grid gap-4 md:grid-cols-4">
          <Skeleton className="h-28" />
          <Skeleton className="h-28" />
          <Skeleton className="h-28" />
          <Skeleton className="h-28" />
        </div>
        <Skeleton className="h-64" />
      </div>
    );
  }

  const subjectAverages = overview?.subject_averages || [];
  const overallAvgAtt =
    subjectAverages.length > 0
      ? (
          subjectAverages.reduce((acc, s) => acc + s.average_attendance, 0) /
          subjectAverages.length
        ).toFixed(1)
      : '0.0';
  const pendingCount = interventions.filter(
    (i) => i.status === 'PENDING_APPROVAL'
  ).length;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-navy-900">HOD Dashboard</h1>
        <p className="mt-1 text-sm text-muted">
          Department-wide academic overview, policy handbooks, and audit trail.
        </p>
      </div>

      <Tabs
        tabs={[
          { id: 'overview', label: 'Overview' },
          { id: 'policies', label: 'Policy Documents' },
          { id: 'audit', label: 'Audit Logs' },
          { id: 'interventions', label: 'Interventions' },
        ]}
        activeTab={tab}
        onChange={setTab}
      />

      {tab === 'overview' && (
        <div className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard
              label="Total Students"
              value={overview?.total_students ?? 0}
              icon={Users}
            />
            <StatCard
              label="At-Risk Students"
              value={overview?.at_risk_count ?? 0}
              icon={AlertTriangle}
            />
            <StatCard
              label="Average Attendance"
              value={`${overallAvgAtt}%`}
              icon={CalendarCheck}
            />
            <StatCard
              label="Pending Approvals"
              value={pendingCount}
              icon={Clock}
            />
          </div>

          <Card className="space-y-4">
            <h2 className="text-lg font-semibold text-navy-900">
              Attendance by Subject
            </h2>
            {subjectAverages.length === 0 ? (
              <EmptyState title="No subjects found" />
            ) : (
              <div className="space-y-4">
                {subjectAverages.map((sub) => (
                  <div key={sub.subject_id} className="space-y-1.5">
                    <div className="flex justify-between text-sm">
                      <span className="font-medium text-navy-900">
                        {sub.subject_code} — {sub.name}
                      </span>
                      <span className="text-muted">{sub.average_attendance}%</span>
                    </div>
                    <div className="relative">
                      <ProgressBar
                        value={sub.average_attendance}
                        color={sub.average_attendance < 75 ? 'bg-danger' : 'bg-primary'}
                      />
                      <div
                        className="absolute top-0 h-2 w-0.5 bg-navy-900/60"
                        style={{ left: '75%' }}
                        title="75% threshold"
                      />
                    </div>
                  </div>
                ))}
              </div>
            )}
          </Card>
        </div>
      )}

      {tab === 'policies' && (
        <div className="space-y-6">
          <Card>
            <div
              onDragOver={(e) => {
                e.preventDefault();
                setDragActive(true);
              }}
              onDragLeave={() => setDragActive(false)}
              onDrop={(e) => {
                e.preventDefault();
                setDragActive(false);
                handleFileUpload(e.dataTransfer.files?.[0]);
              }}
              className={`flex flex-col items-center justify-center rounded-card border-2 border-dashed p-8 text-center transition-colors ${
                dragActive ? 'border-primary bg-surface-tint' : 'border-primary/50'
              }`}
            >
              <Upload className="mb-3 h-8 w-8 text-primary" />
              <p className="text-sm font-medium text-navy-900">
                Drag and drop a policy PDF here, or browse
              </p>
              <p className="mt-1 text-xs text-muted">
                Uploaded handbooks are used to answer rule questions with page citations. (PDF only, max 20MB)
              </p>
              <label className="mt-4 cursor-pointer">
                <input
                  type="file"
                  accept="application/pdf"
                  className="hidden"
                  disabled={uploading}
                  onChange={(e) => handleFileUpload(e.target.files?.[0])}
                />
                <span className="inline-flex h-9 items-center rounded-control bg-primary px-4 text-xs font-medium text-white hover:bg-primary-hover">
                  {uploading ? 'Uploading...' : 'Select PDF'}
                </span>
              </label>
            </div>
          </Card>

          {policies.length === 0 ? (
            <EmptyState
              icon={FileText}
              title="No policy documents"
              description="Upload an academic handbook PDF to enable policy Q&A."
            />
          ) : (
            <Table
              columns={[
                { key: 'document_name', label: 'Document Name' },
                { key: 'chunk_count', label: 'Indexed Chunks' },
              ]}
              data={policies}
              keyField="document_name"
            />
          )}
        </div>
      )}

      {tab === 'audit' && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-end gap-3">
            <div className="w-56">
              <Select
                label="Action"
                value={actionFilter}
                onChange={(e) => {
                  setAuditOffset(0);
                  setActionFilter(e.target.value);
                }}
              >
                <option value="">All Actions</option>
                <option value="LOGIN_SUCCESS">LOGIN_SUCCESS</option>
                <option value="LOGIN_FAILED">LOGIN_FAILED</option>
                <option value="CHAT_REQUEST">CHAT_REQUEST</option>
                <option value="APPROVE_INTERVENTION">APPROVE_INTERVENTION</option>
                <option value="REJECT_INTERVENTION">REJECT_INTERVENTION</option>
                <option value="UPLOAD_POLICY_PDF">UPLOAD_POLICY_PDF</option>
              </Select>
            </div>
            <Button variant="secondary" onClick={loadAuditLogs}>
              Refresh
            </Button>
          </div>

          {auditLogs.length === 0 ? (
            <EmptyState title="No audit logs found" />
          ) : (
            <div className="space-y-2">
              <Table
                columns={[
                  {
                    key: 'created_at',
                    label: 'Time',
                    render: (r) => new Date(r.created_at).toLocaleString(),
                  },
                  { key: 'action', label: 'Action' },
                  { key: 'resource', label: 'Resource' },
                  { key: 'ip_address', label: 'IP' },
                  {
                    key: 'details',
                    label: 'Details',
                    render: (r) => (
                      <button
                        type="button"
                        onClick={() =>
                          setExpandedLogId(expandedLogId === r.id ? null : r.id)
                        }
                        className="text-xs font-medium text-primary hover:underline"
                      >
                        {expandedLogId === r.id ? 'Hide JSON' : 'View JSON'}
                      </button>
                    ),
                  },
                ]}
                data={auditLogs}
              />
              {expandedLogId && (
                <Card padding="p-4">
                  <pre className="overflow-x-auto font-mono text-xs text-ink">
                    {JSON.stringify(
                      auditLogs.find((l) => l.id === expandedLogId)?.details,
                      null,
                      2
                    )}
                  </pre>
                </Card>
              )}
              <div className="flex justify-end gap-2">
                <Button
                  size="sm"
                  variant="secondary"
                  disabled={auditOffset === 0}
                  onClick={() => setAuditOffset((o) => Math.max(0, o - 25))}
                >
                  Previous
                </Button>
                <Button
                  size="sm"
                  variant="secondary"
                  disabled={auditLogs.length < 25}
                  onClick={() => setAuditOffset((o) => o + 25)}
                >
                  Next
                </Button>
              </div>
            </div>
          )}
        </div>
      )}

      {tab === 'interventions' && (
        <div>
          {interventions.length === 0 ? (
            <EmptyState title="No interventions recorded" />
          ) : (
            <Table
              columns={[
                { key: 'risk_reason', label: 'Risk Reason' },
                {
                  key: 'status',
                  label: 'Status',
                  render: (r) => (
                    <Badge
                      variant={
                        r.status === 'APPROVED'
                          ? 'success'
                          : r.status === 'REJECTED'
                          ? 'danger'
                          : 'warning'
                      }
                    >
                      {r.status}
                    </Badge>
                  ),
                },
                {
                  key: 'created_at',
                  label: 'Created',
                  render: (r) => new Date(r.created_at).toLocaleDateString(),
                },
              ]}
              data={interventions}
            />
          )}
        </div>
      )}

      <Toast
        message={toast.message}
        type={toast.type}
        onClose={() => setToast({ message: '', type: 'info' })}
      />
    </div>
  );
}
