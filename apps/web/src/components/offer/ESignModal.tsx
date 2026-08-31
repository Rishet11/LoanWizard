'use client';
import { useState, useRef } from 'react';
import { motion } from 'framer-motion';
import { CheckCircle } from 'lucide-react';
import { Dialog, DialogContent, DialogTitle, DialogDescription } from '../ui/Dialog';
import { Button } from '../ui/Button';
import { Spinner } from '../ui/Spinner';

interface ESignModalProps {
  open: boolean;
  onClose: () => void;
  sessionId: string;
  onAccepted: () => void;
}

export function ESignModal({ open, onClose, sessionId, onAccepted }: ESignModalProps) {
  const [code, setCode] = useState(['', '', '', '', '', '']);
  const [state, setState] = useState<'input' | 'loading' | 'success'>('input');
  const refs = Array.from({ length: 6 }, () => useRef<HTMLInputElement>(null));

  function handleDigit(i: number, val: string) {
    const digits = [...code];
    digits[i] = val.replace(/\D/, '').slice(-1);
    setCode(digits);
    if (val && i < 5) refs[i + 1].current?.focus();
  }

  function handleKeyDown(i: number, e: React.KeyboardEvent) {
    if (e.key === 'Backspace' && !code[i] && i > 0) refs[i - 1].current?.focus();
  }

  async function handleSubmit() {
    const demoCode = code.join('');
    if (demoCode.length !== 6) return;
    setState('loading');
    try {
      const response = await fetch(`/api/session/${sessionId}/accept`, {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ code: demoCode }),
      });
      if (!response.ok) throw new Error('prototype acceptance failed');
      setState('success');
      setTimeout(onAccepted, 1500);
    } catch {
      setState('input');
    }
  }

  return (
    <Dialog open={open} onOpenChange={(o) => !o && onClose()}>
      <DialogContent>
        <DialogTitle>Confirm the demo outcome</DialogTitle>
        <DialogDescription>
          Enter any six digits. No OTP is sent, and this does not create a loan agreement.
        </DialogDescription>

        {state === 'input' && (
          <>
            <div className="bg-(--color-muted)/5 rounded-[var(--radius-md)] p-4 text-xs text-(--color-muted) mb-5">
              This records a prototype acceptance event so you can review the final screen. It is not an electronic signature or a lender approval.
            </div>
            <div className="flex gap-2 justify-center mb-5">
              {code.map((d, i) => (
                <input
                  key={i}
                  ref={refs[i]}
                  type="text"
                  inputMode="numeric"
                  maxLength={1}
                  value={d}
                  onChange={(e) => handleDigit(i, e.target.value)}
                  onKeyDown={(e) => handleKeyDown(i, e)}
                  className="w-10 h-12 text-center text-xl font-bold border border-(--color-muted)/30 rounded-[var(--radius-sm)] bg-(--color-surface) text-(--color-fg) focus:border-(--color-brand) focus:outline-none"
                  aria-label={`Demo code digit ${i + 1}`}
                />
              ))}
            </div>
            <Button className="w-full" onClick={handleSubmit} disabled={code.join('').length !== 6}>
              Complete demo
            </Button>
          </>
        )}

        {state === 'loading' && (
          <div className="flex flex-col items-center py-8 gap-4">
            <Spinner className="w-8 h-8" />
            <p className="text-sm text-(--color-muted)">Recording the demo outcome...</p>
          </div>
        )}

        {state === 'success' && (
          <motion.div initial={{ scale: 0.8, opacity: 0 }} animate={{ scale: 1, opacity: 1 }} className="flex flex-col items-center py-8 gap-3">
            <CheckCircle size={48} className="text-(--color-success)" />
            <p className="font-semibold text-(--color-fg)">Demo outcome recorded</p>
          </motion.div>
        )}
      </DialogContent>
    </Dialog>
  );
}
