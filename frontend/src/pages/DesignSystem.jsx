import { useState } from 'react';
import { BookOpen, Mail, Users } from 'lucide-react';
import { Logo } from '../components/brand/Logo';
import {
  Badge,
  Button,
  Card,
  EmptyState,
  Input,
  Modal,
  ProgressBar,
  Select,
  Skeleton,
  StatCard,
  Table,
  Tabs,
  Textarea,
  Toast,
} from '../components/ui';

const TOKENS = [
  { name: '--bg', hex: '#EEF4FB' },
  { name: '--surface', hex: '#FFFFFF' },
  { name: '--surface-tint', hex: '#E8EFFA' },
  { name: '--navy-900', hex: '#0F2F5E' },
  { name: '--primary', hex: '#0F4C97' },
  { name: '--primary-hover', hex: '#0B3E7D' },
  { name: '--accent', hex: '#F47B2A' },
  { name: '--text', hex: '#14284B' },
  { name: '--text-muted', hex: '#5B6B8A' },
  { name: '--border', hex: '#C9D8EE' },
  { name: '--success', hex: '#1E8E5A' },
  { name: '--warning', hex: '#D98A1F' },
  { name: '--danger', hex: '#C23B3B' },
];

export function DesignSystem() {
  const [tab, setTab] = useState('overview');
  const [modalOpen, setModalOpen] = useState(false);
  const [toastMsg, setToastMsg] = useState('');

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-navy-900">RRR AI Design System</h1>
        <p className="text-sm text-muted">Temporary /design review route.</p>
      </div>

      <Card>
        <h2 className="mb-4 text-base font-semibold text-navy-900">Brand Lockups</h2>
        <div className="flex flex-wrap items-center gap-8">
          <Logo size={40} variant="full" />
          <Logo size={40} variant="mark" />
          <div className="rounded-control bg-navy-900 px-4 py-2">
            <Logo size={36} variant="light" />
          </div>
        </div>
      </Card>

      <Card>
        <h2 className="mb-4 text-base font-semibold text-navy-900">Color Tokens</h2>
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 md:grid-cols-6">
          {TOKENS.map((t) => (
            <div key={t.name} className="space-y-1.5">
              <div
                className="h-12 w-full rounded-control border border-border"
                style={{ backgroundColor: t.hex }}
              />
              <p className="text-xs font-medium text-navy-900">{t.name}</p>
              <p className="text-xs text-muted">{t.hex}</p>
            </div>
          ))}
        </div>
      </Card>

      <Card className="space-y-4">
        <h2 className="text-base font-semibold text-navy-900">Buttons & Badges</h2>
        <div className="flex flex-wrap gap-3">
          <Button variant="primary">Primary</Button>
          <Button variant="secondary">Secondary</Button>
          <Button variant="ghost">Ghost</Button>
          <Button variant="danger">Danger</Button>
          <Button variant="accent">Accent</Button>
          <Button variant="primary" loading>
            Loading
          </Button>
        </div>
        <div className="flex flex-wrap gap-2">
          <Badge>Default</Badge>
          <Badge variant="success">Approved</Badge>
          <Badge variant="warning">Pending</Badge>
          <Badge variant="danger">Critical</Badge>
          <Badge variant="accent">HOD</Badge>
        </div>
      </Card>

      <div className="grid gap-6 md:grid-cols-2">
        <Card className="space-y-4">
          <h2 className="text-base font-semibold text-navy-900">Form Controls</h2>
          <Input label="Institutional Email" icon={Mail} placeholder="student1@rrr.edu" />
          <Select label="Department">
            <option>Computer Science (CSE)</option>
          </Select>
          <Textarea label="Faculty Note" placeholder="Add weekly check-in note..." />
        </Card>

        <div className="space-y-4">
          <StatCard label="Total Students" value="100" hint="CSE Semester 5" icon={Users} />
          <Card className="space-y-3">
            <p className="text-xs font-semibold uppercase tracking-wide text-muted">
              Attendance Progress
            </p>
            <ProgressBar value={78} />
            <Skeleton className="h-4 w-2/3" />
          </Card>
        </div>
      </div>

      <Card className="space-y-4">
        <Tabs
          tabs={[
            { id: 'overview', label: 'Overview' },
            { id: 'records', label: 'Records' },
          ]}
          activeTab={tab}
          onChange={setTab}
        />
        <Table
          columns={[
            { key: 'code', label: 'Code' },
            { key: 'name', label: 'Subject' },
            { key: 'pct', label: 'Attendance' },
          ]}
          data={[
            { id: 1, code: 'CS301', name: 'DBMS', pct: '88%' },
            { id: 2, code: 'CS302', name: 'OS', pct: '72%' },
          ]}
        />
        <div className="flex gap-3">
          <Button variant="secondary" onClick={() => setModalOpen(true)}>
            Open Modal
          </Button>
          <Button
            variant="secondary"
            onClick={() => setToastMsg('Changes saved successfully.')}
          >
            Show Toast
          </Button>
        </div>
      </Card>

      <EmptyState
        icon={BookOpen}
        title="No pending interventions"
        description="All at-risk students have been reviewed."
      />

      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title="Sample Modal">
        <p className="text-sm text-muted">Institutional modal content.</p>
      </Modal>
      <Toast message={toastMsg} type="success" onClose={() => setToastMsg('')} />
    </div>
  );
}
