import { createClient } from "npm:@supabase/supabase-js@2";

const allowedOrigins = new Set([
  "https://pixel-francophone.pages.dev",
  "https://pixelfrancophone.github.io",
]);

function corsHeaders(origin: string | null) {
  const headers: Record<string, string> = {
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    "Access-Control-Allow-Headers": "apikey, content-type",
    "Vary": "Origin",
    "Cache-Control": "no-store",
  };
  if (origin && allowedOrigins.has(origin)) {
    headers["Access-Control-Allow-Origin"] = origin;
  }
  return headers;
}

Deno.serve(async (req: Request) => {
  const origin = req.headers.get("origin");
  const headers = corsHeaders(origin);

  if (req.method === "OPTIONS") {
    return new Response(null, {
      status: allowedOrigins.has(origin ?? "") ? 204 : 403,
      headers,
    });
  }

  if (!origin || !allowedOrigins.has(origin)) {
    return Response.json({ error: "Origin not allowed" }, { status: 403, headers });
  }
  if (req.method !== "GET" && req.method !== "POST") {
    return Response.json({ error: "Method not allowed" }, {
      status: 405,
      headers: { ...headers, "Allow": "GET, POST, OPTIONS" },
    });
  }

  const supabaseUrl = Deno.env.get("SUPABASE_URL");
  const secretKeysRaw = Deno.env.get("SUPABASE_SECRET_KEYS");
  let secretKey = "";
  try {
    secretKey = secretKeysRaw ? (JSON.parse(secretKeysRaw).default ?? "") : "";
  } catch {
    secretKey = "";
  }
  secretKey = secretKey || Deno.env.get("SUPABASE_SERVICE_ROLE_KEY") || "";
  if (!supabaseUrl || !secretKey) {
    return Response.json({ error: "Counter temporarily unavailable" }, { status: 503, headers });
  }

  const supabase = createClient(supabaseUrl, secretKey, {
    auth: { autoRefreshToken: false, persistSession: false },
  });

  if (req.method === "GET") {
    const { data, error } = await supabase.rpc("get_site_qualified_visit_totals").single();
    if (error) {
      console.error("Qualified visit totals read failed:", error.message);
      return Response.json({ error: "Counter temporarily unavailable" }, { status: 503, headers });
    }
    return Response.json({
      today: Number(data.today ?? 0),
      total: Number(data.total ?? 0),
    }, { status: 200, headers });
  }

  const { error } = await supabase.rpc("increment_site_qualified_visits");
  if (error) {
    console.error("Qualified visit increment failed:", error.message);
    return Response.json({ error: "Counter temporarily unavailable" }, { status: 503, headers });
  }
  return Response.json({ ok: true }, { status: 202, headers });
});
