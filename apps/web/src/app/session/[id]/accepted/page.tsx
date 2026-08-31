'use client';
import { CheckCircle, Download } from 'lucide-react';
import type { Offer } from '@loan-wizard/contracts';

export default function AcceptedPage({ params }: { params: { id: string } }) {
  function downloadKFS() {
    let offer: Offer | null = null;
    try {
      const stored = sessionStorage.getItem(`offer_${params.id}`);
      if (stored) offer = JSON.parse(stored) as Offer;
    } catch {
      /* sessionStorage unavailable, so fall back to a reference-only summary */
    }

    const inr = (n?: number | null) =>
      n == null ? 'Not available' : `₹${Number(n).toLocaleString('en-IN')}`;
    const amount = offer?.amount ?? null;
    const emi = offer?.emi ?? null;
    const tenure = offer?.tenure_months ?? null;
    const rate = offer?.interest_rate ?? null;
    const processingFee = amount != null ? Math.round(amount * 0.01) : null;
    const totalPayable = emi != null && tenure != null ? emi * tenure : null;
    const generated = new Date().toLocaleString('en-IN', { timeZone: 'Asia/Kolkata' });

    const row = (label: string, value: string) =>
      `<tr><td class="l">${label}</td><td class="v">${value}</td></tr>`;

    const html = `<!doctype html>
<html lang="en"><head><meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>Prototype Offer Summary | LoanWizard</title>
<style>
  *{box-sizing:border-box} body{font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;color:#1a2b22;margin:0;padding:32px;background:#fff}
  .wrap{max-width:720px;margin:0 auto}
  .hd{border-bottom:3px solid #1f4d3a;padding-bottom:12px;margin-bottom:8px}
  .hd h1{margin:0;font-size:22px;color:#1f4d3a;letter-spacing:.3px}
  .hd p{margin:4px 0 0;font-size:12px;color:#5a6b62}
  .meta{display:flex;justify-content:space-between;font-size:12px;color:#5a6b62;margin:14px 0 18px}
  table{width:100%;border-collapse:collapse;font-size:14px}
  td{padding:10px 12px;border-bottom:1px solid #e6ece9;vertical-align:top}
  td.l{color:#5a6b62;width:55%} td.v{text-align:right;font-weight:600}
  .note{margin-top:18px;font-size:12px;color:#5a6b62;line-height:1.6;background:#f6f9f7;border:1px solid #e6ece9;border-radius:10px;padding:14px}
  .amber{margin-top:12px;font-size:12px;color:#7a5a12;background:#fdf6e3;border:1px solid #f0e2b8;border-radius:10px;padding:14px}
  .ft{margin-top:22px;font-size:11px;color:#9aa8a0;text-align:center}
  @media print{body{padding:0}}
</style></head>
<body><div class="wrap">
  <div class="hd">
    <h1>Prototype Offer Summary</h1>
    <p>LoanWizard demonstration. Not issued by a lender.</p>
  </div>
  <div class="meta">
    <span>Generated: ${generated} IST</span>
    <span>Session Ref: ${params.id}</span>
  </div>
  <table>
    ${row('Illustrative Loan Amount', inr(amount))}
    ${row('Illustrative Interest Rate', rate != null ? `${rate}% p.a. (fixed)` : 'Not available')}
    ${row('Illustrative Tenure', tenure != null ? `${tenure} months` : 'Not available')}
    ${row('Monthly Instalment (EMI)', inr(emi))}
    ${row('Processing Fee Assumption', processingFee != null ? `${inr(processingFee)} (1% of loan amount)` : '1% of loan amount')}
    ${row('Illustrative Instalment Total', inr(totalPayable))}
    ${row('Prepayment Assumption', 'Nil after 12 months')}
    ${row('Cooling-off Example', '3 days, illustrative only')}
  </table>
  <div class="note">
    These values illustrate a product flow. No loan was offered, no application was
    submitted, and this document does not calculate an Annual Percentage Rate. The
    instalment total excludes the processing-fee assumption.
  </div>
  <div class="amber">
    <strong>Cooling-off example:</strong> The three-day value is a product-design example,
    not a lender term or legal entitlement.
  </div>
  <div class="ft">Prototype artifact. Not a loan agreement or Key Fact Statement.</div>
</div></body></html>`;

    const blob = new Blob([html], { type: 'text/html;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `LoanWizard-Demo-Offer-${params.id}.html`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="min-h-screen flex items-center justify-center px-4">
      <div className="max-w-md w-full text-center">
        <CheckCircle size={64} className="text-(--color-success) mx-auto mb-6" />
        <h1 className="text-2xl font-bold text-(--color-brand) mb-2">Demo complete</h1>
        <p className="text-gray-600 mb-6">
          No loan application was submitted and no team will contact you.
        </p>

        <div className="bg-gray-50 border border-gray-200 rounded-xl p-4 mb-6 text-sm text-left">
          <p className="text-gray-500 mb-1">Session Reference</p>
          <p className="font-mono font-medium text-(--color-brand) break-all">{params.id}</p>
        </div>

        <div className="bg-amber-50 border border-amber-200 rounded-xl p-4 mb-6 text-sm text-amber-900 text-left">
          <strong>Illustrative cooling-off value:</strong> The three-day value shown in this demo
          is not a lender term or legal entitlement.
        </div>

        <button
          className="flex items-center justify-center gap-2 w-full border border-(--color-brand) text-(--color-brand) py-3 rounded-xl font-medium hover:bg-(--color-brand) hover:text-white transition-colors"
          onClick={downloadKFS}
        >
          <Download size={18} />
          Download prototype offer summary
        </button>
      </div>
    </div>
  );
}
