// Vercel Serverless Function for /api/requests
export default async function handler(req, res) {
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET, POST, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type');

  if (req.method === 'OPTIONS') {
    return res.status(200).end();
  }

  const CHANNEL = 'gsa-gemini-rishi-965-requests';

  if (req.method === 'GET') {
    try {
      const cloudRes = await fetch(`https://ntfy.sh/${CHANNEL}/json?poll=1&since=all`);
      if (!cloudRes.ok) return res.status(200).json([]);
      const text = await cloudRes.text();
      const lines = text.trim().split('\n');
      const reqMap = new Map();
      lines.forEach(line => {
        if (!line) return;
        try {
          const parsed = JSON.parse(line);
          if (parsed.event === 'message' && parsed.message) {
            const data = JSON.parse(parsed.message);
            if (data.request && data.request.id) {
              const existing = reqMap.get(data.request.id);
              if (!existing || data.action === 'request_approved' || data.action === 'request_rejected') {
                reqMap.set(data.request.id, { ...(existing || {}), ...data.request });
              }
            }
          }
        } catch (e) {}
      });
      const requests = Array.from(reqMap.values()).reverse();
      return res.status(200).json(requests);
    } catch (err) {
      return res.status(200).json([]);
    }
  }

  if (req.method === 'POST') {
    try {
      const body = typeof req.body === 'string' ? JSON.parse(req.body) : req.body;
      await fetch(`https://ntfy.sh/${CHANNEL}`, {
        method: 'POST',
        headers: {
          'Title': 'New Certificate Request: ' + (body.participantName || 'Student'),
          'Tags': 'award,bell'
        },
        body: JSON.stringify({ action: 'new_request', request: body })
      });
      return res.status(200).json({ success: true, request: body });
    } catch (err) {
      return res.status(500).json({ error: err.message });
    }
  }

  return res.status(405).json({ error: 'Method not allowed' });
}

