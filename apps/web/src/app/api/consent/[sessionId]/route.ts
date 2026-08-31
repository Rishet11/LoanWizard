import { NextRequest, NextResponse } from 'next/server';
import { prisma } from '../../../../lib/db';

export async function GET(_req: NextRequest, { params }: { params: { sessionId: string } }) {
  const session = await prisma.session.findUnique({
    where: { id: params.sessionId },
    select: {
      id: true,
      consentRecords: {
        select: {
          id: true,
          consentType: true,
          verbalText: true,
          timestamp: true,
          audioRef: true,
        },
        orderBy: { timestamp: 'asc' },
      },
    },
  });

  if (!session) return NextResponse.json({ error: 'session not found' }, { status: 404 });
  return NextResponse.json({ session_id: session.id, consent_records: session.consentRecords });
}
