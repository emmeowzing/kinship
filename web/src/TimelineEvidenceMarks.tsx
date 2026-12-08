import { BookOpen, CircleAlert, CircleHelp, ClipboardCheck, FileBadge, FileCheck, FileSearch,
  FileText, Hourglass, ListChecks, MessageCircle, NotebookPen, Route, ScanLine, UserRound } from 'lucide-react';
import type { LucideIcon } from 'lucide-react';
import './timeline-evidence-marks.css';

export type TimelineRecordKind = 'Lifespan register' | 'Travel record' | 'Profile summary' | 'Timeline record';

const recordIcons: Record<TimelineRecordKind, LucideIcon> = {
  'Lifespan register': Hourglass,
  'Travel record': Route,
  'Profile summary': UserRound,
  'Timeline record': FileText,
};

const evidenceIcons: Record<string, LucideIcon> = {
  recorded: FileCheck,
  documented: ClipboardCheck,
  register: BookOpen,
  inferred: FileSearch,
  approximate: ScanLine,
  matched: ListChecks,
  'record-named': FileBadge,
  'family-reported': MessageCircle,
  disputed: CircleAlert,
  candidate: NotebookPen,
  unresolved: CircleHelp,
};

function EvidenceMark({ label, icon: Icon }: { label: string; icon: LucideIcon }) {
  return <span className="timeline-evidence-mark" role="img" aria-label={label} title={label}>
    <Icon size={15} aria-hidden="true" />
  </span>;
}

/** Keep record provenance and confidence separate from the primary event type. */
export function TimelineEvidenceMarks({ status, kind }: { status: string; kind: TimelineRecordKind }) {
  return <div className="history-status">
    <EvidenceMark label={`Evidence: ${status.replaceAll('-', ' ')}`} icon={evidenceIcons[status] ?? CircleHelp} />
    <EvidenceMark label={`Record type: ${kind}`} icon={recordIcons[kind]} />
  </div>;
}
