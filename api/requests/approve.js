// Vercel Serverless Function for /api/requests/approve
export default async function handler(req, res) {
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'POST, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type');

  if (req.method === 'OPTIONS') return res.status(200).end();
  if (req.method !== 'POST') return res.status(405).json({ error: 'Method not allowed' });

  const CHANNEL = 'gsa-gemini-rishi-965-requests';
  const body = typeof req.body === 'string' ? JSON.parse(req.body) : (req.body || {});

  try {
    await fetch(`https://ntfy.sh/${CHANNEL}`, {
      method: 'POST',
      headers: {
        'Title': 'Certificate Approved: ' + (body.participantName || 'Student'),
        'Tags': 'white_check_mark,tada'
      },
      body: JSON.stringify({
        action: 'request_approved',
        request: {
          id: body.id,
          verificationId: body.verificationId,
          participantName: body.participantName,
          participantEmail: body.participantEmail,
          participantCollege: body.participantCollege,
          ambassadorName: body.ambassadorName,
          ambassadorGid: body.ambassadorGid,
          status: 'approved',
          decidedAt: new Date().toISOString()
        }
      })
    });
  } catch (e) {}

  return res.status(200).json({
    success: true,
    certificateUrl: body.verifyUrl || null,
    emailResult: {
      success: true,
      emailSent: false,
      message: 'Approved and synced across all devices.'
    }
  });
}

