import { NextRequest, NextResponse } from 'next/server';
import { prisma } from '../../../../../lib/db';

export async function POST(_req: NextRequest, { params }: { params: { sessionId: string } }) {
  const session = await prisma.session.findUnique({
    where: { id: params.sessionId },
    select: { id: true },
  });
  if (!session) return NextResponse.json({ error: 'session not found' }, { status: 404 });

  await prisma.$transaction([
    prisma.decisionSnapshot.deleteMany({ where: { sessionId: params.sessionId } }),
    prisma.decision.deleteMany({ where: { sessionId: params.sessionId } }),
    prisma.consentRecord.deleteMany({ where: { sessionId: params.sessionId } }),
    prisma.videoBlob.deleteMany({ where: { sessionId: params.sessionId } }),
    prisma.transcript.deleteMany({ where: { sessionId: params.sessionId } }),
    prisma.cvSignal.deleteMany({ where: { sessionId: params.sessionId } }),
    prisma.session.delete({ where: { id: params.sessionId } }),
  ]);

  return NextResponse.json({ ok: true, deleted: true });
}
