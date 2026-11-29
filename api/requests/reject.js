// Vercel Serverless Function for /api/requests/reject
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
      body: JSON.stringify({
        action: 'request_rejected',
        request: {
          id: body.id,
          status: 'rejected',
          decidedAt: new Date().toISOString()
        }
      })
    });
  } catch (e) {}

  return res.status(200).json({ success: true });
}

