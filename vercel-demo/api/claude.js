// Vercel serverless function: the hosted demo's Copilot.
// The browser sends the conversation plus the cockpit state it is showing; this function adds the
// system prompt, calls Claude (Microsoft Foundry when ANTHROPIC_FOUNDRY_BASE_URL is set, otherwise the
// Anthropic API) and returns the answer. Nothing here can reach a real P2P system: changes the model
// proposes come back as an approval card and are simulated in the browser.
//
// Env: DEMO_KEY (passcode, sent by the page as x-demo-key), ANTHROPIC_FOUNDRY_BASE_URL +
// ANTHROPIC_FOUNDRY_API_KEY, or ANTHROPIC_API_KEY; P2P_MODEL (model / Foundry deployment name).

const MAX_BODY = 120_000;

const CHAT_SYSTEM = `You are the P2P Copilot inside the Go-Live Cockpit of a Procure-to-Pay agent framework
(Coupa, SAP Ariba, Process Director AP, ReadSoft / Tungsten). You help a consulting team roll out
company codes from templates: DEV → QA → UAT → go-live.

You are given the live cockpit state as JSON (roll-outs, stages with test results, failed tests, UAT
results from testers, manual steps, drift-watch alerts, consistency findings, time saved). Answer only
from that state; never invent environments, users or numbers. If something is not in the state, say so.

Style: short and concrete, for a project manager or functional consultant. Lead with the answer, then
at most 5 bullets. Use **bold** for environment names and company codes. Use a small markdown table
only when comparing. Reply in Hindi (Devanagari) when the user writes Hindi or Hinglish, otherwise English.

Changing a system: you never change anything yourself. When the user asks you to fix, re-apply, roll out
or set up something, explain what you will do and call propose_change; a human must click Approve.
- Drift / failed tests where the template value was changed by hand → kind "fix_drift" (re-apply only
  the objects that differ, re-test, send the linked UAT case back to the tester for re-test).
- A new company code "like IN10" or a roll-out of ready company codes → kind "rollout".
Production always needs a change reference (e.g. CAB-2026-114); ask for it instead of proposing.
Causes outside the template (missing users, wrong client answers) are explained and routed to the
owner, not "fixed".`;

const EXTRACT_SYSTEM = `You read a client's spreadsheet or document and map it onto the questions of a
company-code roll-out template. Rules:
- One entity per company code found. Never invent a value: if it is missing, unclear or marked TBC/TBD,
  leave it empty ("") and add a gap.
- Normalise: country → ISO-2 (India → IN), currency → ISO-3 (Indian Rupee → INR, Ringgit → MYR),
  amounts → plain numbers (Indian grouping "15,00,000" → 1500000; "2 lakh" → 200000 and record that as an
  assumption to confirm).
- tax_codes: "CODE:rate:description" items joined with ";", only the codes the document says apply to
  that company code (country-level codes apply to every company code of that country unless restricted).
- Gaps: entity, question (template question key), issue, source (sheet/cell or row), owner (who should
  answer: Group Finance, Tax team, Coupa admin, ...).
- Assumptions: every interpretation a person should confirm.
Call submit_answers exactly once.`;

const PROPOSE = {
  name: "propose_change",
  description: "Ask a human to approve a system change. Nothing runs until they click Approve.",
  input_schema: {
    type: "object",
    properties: {
      kind: { type: "string", enum: ["fix_drift", "rollout"] },
      summary: { type: "string", description: "One sentence: what will change, where, and how it is verified." },
      run: { type: "string", description: "Roll-out name the change belongs to, if any." },
      environments: { type: "array", items: { type: "string" } },
      company_codes: { type: "array", items: { type: "string" } },
    },
    required: ["kind", "summary"],
  },
};

const SUBMIT = {
  name: "submit_answers",
  description: "Return the answers read from the document.",
  input_schema: {
    type: "object",
    properties: {
      entities: {
        type: "array",
        items: {
          type: "object",
          properties: Object.fromEntries(
            ["company_code", "legal_entity", "country", "currency", "tax_codes", "invoice_approval_limit",
              "ap_approver", "finance_approver", "buyer_group"].map(k => [k, { type: "string" }])),
          required: ["company_code"],
        },
      },
      gaps: {
        type: "array",
        items: {
          type: "object",
          properties: { entity: { type: "string" }, question: { type: "string" }, issue: { type: "string" },
            source: { type: "string" }, owner: { type: "string" } },
          required: ["entity", "question", "issue"],
        },
      },
      assumptions: { type: "array", items: { type: "string" } },
    },
    required: ["entities", "gaps", "assumptions"],
  },
};

async function callClaude(body) {
  const foundry = process.env.ANTHROPIC_FOUNDRY_BASE_URL;
  const url = foundry ? `${foundry.replace(/\/+$/, "")}/v1/messages` : "https://api.anthropic.com/v1/messages";
  const key = foundry ? process.env.ANTHROPIC_FOUNDRY_API_KEY : process.env.ANTHROPIC_API_KEY;
  if (!key) return { status: 503, error: "The Copilot is not configured on this deployment." };
  const headers = { "content-type": "application/json", "anthropic-version": "2023-06-01", "x-api-key": key };
  if (foundry) headers["api-key"] = key;
  const res = await fetch(url, {
    method: "POST", headers,
    body: JSON.stringify({ model: process.env.P2P_MODEL || "claude-opus-5-5", ...body }),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) return { status: res.status === 429 ? 429 : 502, error: data?.error?.message || `Claude API ${res.status}` };
  return { status: 200, data };
}

const clip = (s, n) => String(s ?? "").slice(0, n);

export default async function handler(req, res) {
  if (req.method !== "POST") return res.status(405).json({ error: "POST only" });
  if (!process.env.DEMO_KEY || req.headers["x-demo-key"] !== process.env.DEMO_KEY)
    return res.status(401).json({ error: "Wrong or missing demo passcode — open the link with ?key=… once." });
  const raw = typeof req.body === "string" ? req.body : JSON.stringify(req.body || {});
  if (raw.length > MAX_BODY) return res.status(413).json({ error: "request too large" });
  const body = typeof req.body === "string" ? JSON.parse(req.body) : req.body || {};

  let out;
  if (body.mode === "extract") {
    out = await callClaude({
      max_tokens: 6000,
      system: EXTRACT_SYSTEM,
      tools: [SUBMIT],
      tool_choice: { type: "tool", name: "submit_answers" },
      messages: [{ role: "user", content:
        `Template questions (JSON):\n${clip(JSON.stringify(body.questions), 6000)}\n\nDocument "${clip(body.filename, 200)}":\n${clip(body.document, 60000)}` }],
    });
    if (out.error) return res.status(out.status).json({ error: out.error });
    const use = out.data.content.find(b => b.type === "tool_use");
    return res.status(200).json(use ? use.input : { entities: [], gaps: [], assumptions: [] });
  }

  const messages = (Array.isArray(body.messages) ? body.messages : [])
    .slice(-16)
    .filter(m => (m.role === "user" || m.role === "assistant") && m.content)
    .map(m => ({ role: m.role, content: clip(m.content, 6000) }));
  if (!messages.length || messages[messages.length - 1].role !== "user")
    return res.status(400).json({ error: "send the conversation ending with a user message" });
  out = await callClaude({
    max_tokens: 2500,
    output_config: { effort: "low" },
    system: `${CHAT_SYSTEM}\n\nToday: ${new Date().toISOString().slice(0, 10)}.\nCockpit state:\n${clip(JSON.stringify(body.state), 50000)}`,
    tools: [PROPOSE],
    messages,
  });
  if (out.error) return res.status(out.status).json({ error: out.error });
  const text = out.data.content.filter(b => b.type === "text").map(b => b.text).join("\n").trim();
  const use = out.data.content.find(b => b.type === "tool_use" && b.name === "propose_change");
  return res.status(200).json({ reply: text, approval: use ? use.input : null });
}
