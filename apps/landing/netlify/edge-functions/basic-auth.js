export default async (request, context) => {
  const user = Deno.env.get('LANDING_USER') || 'kare-admin';
  const pass = Deno.env.get('LANDING_PASSWORD') || 'KARE-ULM-2026';
  const auth = request.headers.get('authorization') || '';
  if (auth.startsWith('Basic ')) {
    try {
      const decoded = atob(auth.slice(6));
      const i = decoded.indexOf(':');
      const u = decoded.slice(0, i);
      const p = decoded.slice(i + 1);
      if (u === user && p === pass) return context.next();
    } catch {}
  }
  return new Response('Authentication required', {
    status: 401,
    headers: { 'www-authenticate': 'Basic realm="KARE ULM Downloads", charset="UTF-8"' }
  });
};

export const config = { path: '/*' };
