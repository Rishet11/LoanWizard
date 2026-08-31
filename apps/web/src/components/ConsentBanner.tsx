'use client';
import { useState } from 'react';
import { X } from 'lucide-react';

export function ConsentBanner() {
  const [open, setOpen] = useState(true);
  const [expanded, setExpanded] = useState(false);
  if (!open) return null;
  return (
    <div className="bg-(--color-brand) text-(--color-brand-fg) text-sm px-4 py-3">
      <div className="flex items-start justify-between gap-4">
        <div>
          <strong>Prototype data notice:</strong> The public demo uses scripted inputs. Local mode
          may process video, audio, document images, device signals, and optional location.{' '}
          <button
            type="button"
            onClick={() => setExpanded((v) => !v)}
            className="underline font-medium"
            aria-expanded={expanded}
          >
            {expanded ? 'Show less' : 'Learn more'}
          </button>
        </div>
        <button onClick={() => setOpen(false)} className="flex-shrink-0" aria-label="Dismiss notice">
          <X size={16} />
        </button>
      </div>
      {expanded && (
        <ul className="mt-2 list-disc pl-5 space-y-1 text-(--color-brand-fg)/90 max-w-3xl">
          <li>Purpose: demonstrate a video interview, perception signals, and a prototype credit decision.</li>
          <li>Public demo: scripted perception and an illustrative offer. No identity verification is performed.</li>
          <li>Local mode: may store interview and decision records in the database you configure.</li>
          <li>Retention: controlled by that local deployment. This prototype does not enforce a statutory retention schedule.</li>
          <li>Deletion: the consent screen can remove a session and its linked records from the configured database.</li>
          <li>Use test data only. This project is not a lender or a certified KYC system.</li>
        </ul>
      )}
    </div>
  );
}
