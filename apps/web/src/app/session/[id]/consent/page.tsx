'use client';
import { useEffect, useState } from 'react';
import { Download, Trash2, CheckCircle2, Clock } from 'lucide-react';
import { Card, CardBody, CardHeader } from '../../../../components/ui/Card';
import { Button } from '../../../../components/ui/Button';
import { Badge } from '../../../../components/ui/Badge';
import { Dialog, DialogContent, DialogTitle, DialogDescription } from '../../../../components/ui/Dialog';

interface Consent { id: string; consentType: string; verbalText: string; timestamp: string; audioRef: string | null; }

export default function ConsentPage({ params }: { params: { id: string } }) {
  const [consents, setConsents] = useState<Consent[]>([]);
  const [showForget, setShowForget] = useState(false);
  const [forgotten, setForgotten] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [deleteError, setDeleteError] = useState('');

  useEffect(() => {
    fetch(`/api/consent/${params.id}`)
      .then((r) => r.ok ? r.json() : null)
      .then((d) => { if (d?.consent_records) setConsents(d.consent_records); });
  }, [params.id]);

  function downloadData() {
    const blob = new Blob([JSON.stringify({ session_id: params.id, consents }, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a'); a.href = url; a.download = `consents-${params.id}.json`; a.click();
    URL.revokeObjectURL(url);
  }

  async function requestForget() {
    setDeleting(true);
    setDeleteError('');
    try {
      const response = await fetch(`/api/consent/${params.id}/forget`, { method: 'POST' });
      if (!response.ok) throw new Error('delete failed');
      setForgotten(true);
      setShowForget(false);
    } catch {
      setDeleteError('The configured database could not delete this session.');
    } finally {
      setDeleting(false);
    }
  }

  if (forgotten) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-center">
          <CheckCircle2 size={48} className="text-(--color-success) mx-auto mb-4" />
          <h1 className="text-xl font-bold text-(--color-fg) mb-2">Session data deleted</h1>
          <p className="text-(--color-muted)">The session and its linked records were removed from the configured database.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-2xl mx-auto px-6 py-10">
      <h1 className="text-2xl font-bold text-(--color-fg) mb-2">Consent & Privacy</h1>
      <p className="text-(--color-muted) mb-6 text-sm">Session: <span className="font-mono">{params.id}</span></p>

      <div className="flex gap-3 mb-8">
        <Button variant="secondary" size="sm" onClick={downloadData}>
          <Download size={14} /> Download consent records
        </Button>
        <Button variant="danger" size="sm" onClick={() => setShowForget(true)}>
          <Trash2 size={14} /> Delete session data
        </Button>
      </div>

      <h2 className="text-base font-semibold text-(--color-fg) mb-4">Captured consents</h2>

      {consents.length === 0 && (
        <p className="text-(--color-muted) text-sm">No consents recorded yet.</p>
      )}

      <div className="flex flex-col gap-3">
        {consents.map((c) => (
          <Card key={c.id}>
            <CardBody>
              <div className="flex items-start justify-between gap-4">
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-1">
                    <Badge variant="default">{c.consentType.replace(/_/g, ' ')}</Badge>
                    <span className="flex items-center gap-1 text-xs text-(--color-muted)">
                      <Clock size={10} /> {new Date(c.timestamp).toLocaleString()}
                    </span>
                  </div>
                  <p className="text-sm text-(--color-muted) italic">"{c.verbalText}"</p>
                  <p className="text-xs text-(--color-muted) mt-1 font-mono">
                    Record reference: {btoa(c.id + c.timestamp).slice(0, 16)}...
                  </p>
                </div>
              </div>
            </CardBody>
          </Card>
        ))}
      </div>

      <Dialog open={showForget} onOpenChange={(o) => !o && setShowForget(false)}>
        <DialogContent>
          <DialogTitle>Delete session data</DialogTitle>
          <DialogDescription>
            This permanently removes the session, consent records, transcripts, video references, perception signals, and decision records from the configured database.
          </DialogDescription>
          {deleteError && <p className="text-sm text-(--color-danger) mt-3">{deleteError}</p>}
          <div className="flex gap-3 mt-4">
            <Button variant="danger" className="flex-1" onClick={requestForget} disabled={deleting}>
              {deleting ? 'Deleting...' : 'Delete session data'}
            </Button>
            <Button variant="secondary" className="flex-1" onClick={() => setShowForget(false)}>Cancel</Button>
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
}
