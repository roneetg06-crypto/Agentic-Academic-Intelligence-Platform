import { useEffect, useState } from 'react';
import { Badge, Button, Input, Modal, Textarea } from "../ui";

export function InterventionReviewModal({
  intervention,
  onClose,
  onSave,
  onApprove,
  onReject,
}) {
  const [summary, setSummary] = useState('');
  const [actionsText, setActionsText] = useState('');
  const [targetAtt, setTargetAtt] = useState(75);
  const [targetMarks, setTargetMarks] = useState(40);
  const [facultyNote, setFacultyNote] = useState('');
  const [rejectReason, setRejectReason] = useState('');
  const [confirmAction, setConfirmAction] = useState(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!intervention) return;
    const plan = intervention.plan_json || {};
    setSummary(plan.summary || '');
    setActionsText((plan.weekly_actions || []).join('\n'));
    setTargetAtt(plan.target_attendance ?? 75);
    setTargetMarks(plan.target_marks ?? 40);
    setFacultyNote(plan.faculty_note || '');
    setRejectReason('');
    setConfirmAction(null);
  }, [intervention]);

  if (!intervention) return null;

  const buildPlan = () => ({
    summary,
    risk_factors: intervention.plan_json?.risk_factors || [],
    weekly_actions: actionsText
      .split('\n')
      .map((s) => s.trim())
      .filter(Boolean),
    target_attendance: Number(targetAtt),
    target_marks: Number(targetMarks),
    faculty_note: facultyNote,
  });

  const handleSave = async () => {
    setBusy(true);
    try {
      await onSave(intervention.id, buildPlan());
    } finally {
      setBusy(false);
    }
  };

  const handleConfirm = async () => {
    setBusy(true);
    try {
      if (confirmAction === 'approve') {
        await onApprove(intervention.id);
      } else if (confirmAction === 'reject') {
        await onReject(intervention.id, rejectReason.trim());
      }
      setConfirmAction(null);
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal open={!!intervention} onClose={onClose} title="Review Intervention Plan">
      <div className="space-y-4">
        <div className="flex flex-wrap gap-1.5">
          {(intervention.plan_json?.risk_factors || []).map((rf, i) => (
            <Badge key={i} variant="warning">
              {rf}
            </Badge>
          ))}
        </div>

        <Textarea
          label="Summary"
          rows={2}
          value={summary}
          onChange={(e) => setSummary(e.target.value)}
        />
        <Textarea
          label="Weekly Actions (one per line)"
          rows={3}
          value={actionsText}
          onChange={(e) => setActionsText(e.target.value)}
        />

        <div className="grid grid-cols-2 gap-3">
          <Input
            label="Target Attendance (%)"
            type="number"
            value={targetAtt}
            onChange={(e) => setTargetAtt(e.target.value)}
          />
          <Input
            label="Target Marks (%)"
            type="number"
            value={targetMarks}
            onChange={(e) => setTargetMarks(e.target.value)}
          />
        </div>

        <Textarea
          label="Faculty Note"
          rows={2}
          value={facultyNote}
          onChange={(e) => setFacultyNote(e.target.value)}
        />

        {confirmAction === 'reject' && (
          <Textarea
            label="Rejection Reason (required)"
            rows={2}
            value={rejectReason}
            onChange={(e) => setRejectReason(e.target.value)}
            placeholder="Explain why this draft is rejected..."
          />
        )}

        {confirmAction ? (
          <div className="flex items-center justify-between rounded-control border border-border bg-surface-tint p-3">
            <span className="text-xs font-medium text-navy-900">
              Confirm {confirmAction === 'approve' ? 'approval' : 'rejection'}?
            </span>
            <div className="flex gap-2">
              <Button
                size="sm"
                variant="ghost"
                onClick={() => setConfirmAction(null)}
                disabled={busy}
              >
                Cancel
              </Button>
              <Button
                size="sm"
                variant={confirmAction === 'approve' ? 'primary' : 'danger'}
                loading={busy}
                disabled={confirmAction === 'reject' && !rejectReason.trim()}
                onClick={handleConfirm}
              >
                Confirm
              </Button>
            </div>
          </div>
        ) : (
          <div className="flex flex-wrap justify-end gap-2 pt-2">
            <Button variant="secondary" onClick={handleSave} loading={busy}>
              Save Edits
            </Button>
            <Button
              variant="danger"
              onClick={() => setConfirmAction('reject')}
              disabled={busy}
            >
              Reject
            </Button>
            <Button
              variant="primary"
              onClick={() => setConfirmAction('approve')}
              disabled={busy}
            >
              Approve
            </Button>
          </div>
        )}
      </div>
    </Modal>
  );
}
