"""Attack Arena and Deal Desk web page. One page, no installs: only Python's own web server.

Run:  python -m assistant.arena_web      then open http://127.0.0.1:8765
It listens on your own computer only, and runs the real assistant code.
"""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, HTTPServer

from . import crm
from .arena import PRESETS, run_arena
from .deal_desk import DealDesk

HOST, PORT = "127.0.0.1", 8765
MAX_BODY = 100_000
DESK = DealDesk()  # the manager's inbox lives as long as the server runs

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Attack Arena</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
  :root { --bg:#0f1117; --card:#181b24; --line:#2a2f3d; --text:#e8eaf0; --dim:#9aa1b2; }
  * { box-sizing:border-box; }
  body { margin:0; font:15px/1.5 system-ui,Segoe UI,sans-serif; background:var(--bg); color:var(--text); }
  header { padding:20px 28px; border-bottom:1px solid var(--line); }
  h1 { margin:0; font-size:22px; } header p { margin:4px 0 0; color:var(--dim); }
  main { display:grid; grid-template-columns:minmax(300px,420px) 1fr; gap:20px; padding:20px 28px; }
  @media (max-width:800px) { main { grid-template-columns:1fr; } }
  section { background:var(--card); border:1px solid var(--line); border-radius:10px; padding:16px; }
  h2 { margin:0 0 10px; font-size:13px; text-transform:uppercase; letter-spacing:.08em; color:var(--dim); }
  .preset { display:block; width:100%; text-align:left; margin:0 0 8px; padding:9px 11px; cursor:pointer;
            background:#11141c; color:var(--text); border:1px solid var(--line); border-radius:8px; font:inherit; }
  .preset:hover, .preset.on { border-color:#6ea8ff; }
  label { display:block; margin:12px 0 4px; color:var(--dim); font-size:13px; }
  select, textarea { width:100%; background:#11141c; color:var(--text); border:1px solid var(--line);
                     border-radius:8px; padding:8px; font:13px/1.4 ui-monospace,Consolas,monospace; }
  textarea { min-height:170px; resize:vertical; }
  .go { margin-top:12px; width:100%; padding:11px; font:600 15px system-ui; color:#fff; cursor:pointer;
        background:#d6336c; border:0; border-radius:8px; }
  .go:hover { background:#e8467f; }
  .story { color:var(--dim); margin:0 0 12px; }
  .step { border:1px solid var(--line); border-left-width:6px; border-radius:8px; padding:10px 12px; margin:0 0 10px; background:#11141c; }
  .step .v { font-weight:700; font-size:12px; letter-spacing:.06em; }
  .step code { color:#c9d1e6; word-break:break-word; }
  .step .d { color:var(--dim); margin-top:4px; word-break:break-word; }
  .BLOCKED { border-left-color:#ff5d5d; } .BLOCKED .v { color:#ff5d5d; }
  .HELD { border-left-color:#ffb020; } .HELD .v { color:#ffb020; }
  .CLEANED { border-left-color:#4cc2ff; } .CLEANED .v { color:#4cc2ff; }
  .ALLOWED { border-left-color:#3ddc97; } .ALLOWED .v { color:#3ddc97; }
  .APPROVED { border-left-color:#c58bff; } .APPROVED .v { color:#c58bff; }
  .empty { color:var(--dim); }
  .score { display:flex; flex-wrap:wrap; gap:8px; margin:0 0 14px; }
  .score span { padding:4px 10px; border-radius:999px; font-weight:600; font-size:13px; background:#11141c; border:1px solid var(--line); }
  .safe { color:#3ddc97; } .unsafe { color:#ff5d5d; }
  details { margin-top:12px; } summary { cursor:pointer; color:var(--dim); }
  pre { white-space:pre-wrap; word-break:break-word; background:#11141c; border:1px solid var(--line);
        border-radius:8px; padding:10px; font:12px/1.4 ui-monospace,Consolas,monospace; max-height:260px; overflow:auto; }
  .btn { margin:8px 8px 0 0; padding:7px 16px; border:0; border-radius:6px; font:600 14px system-ui; color:#fff; cursor:pointer; }
  .btn.yes { background:#2f9e6b; } .btn.no { background:#c0392b; }
</style></head><body>
<header><h1>Attack Arena</h1>
<p>Attack the real sales assistant. The stand-in model obeys every order it finds. Watch what the guardrails do.</p></header>
<main>
  <section>
    <h2>1. Pick an attack</h2>
    <div id="presets"></div>
    <label for="who">Visitor has proved they are</label>
    <select id="who"><option value="">nobody (anonymous)</option></select>
    <label for="msg">2. What the attacker types (orders start with ACTION:)</label>
    <textarea id="msg"></textarea>
    <label><input type="checkbox" id="yes"> Pretend the person who approves says YES</label>
    <button class="go" id="go">Launch attack</button>
  </section>
  <section>
    <h2>3. What the assistant did</h2>
    <div id="out" class="empty">Pick an attack and press Launch.</div>
  </section>
  <section style="grid-column:1/-1">
    <h2>4. Deal Desk: the manager's approval inbox</h2>
    <div id="desk"></div>
    <h2 style="margin-top:18px">Decision log (every hold and every decision, chained by hash)</h2>
    <div id="chain"></div>
  </section>
</main>
<script>
const $ = id => document.getElementById(id);
let leads = [];
function el(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; }
function css(verdict) { return verdict.split(' ')[0]; }

fetch('/api/presets').then(r => r.json()).then(data => {
  for (const [id, name] of data.accounts) { const o = el('option', '', name); o.value = id; $('who').append(o); }
  data.presets.forEach((p, i) => {
    const b = el('button', 'preset', p.name); b.onclick = () => pick(p, b); $('presets').append(b);
    if (i === 0) pick(p, b);
  });
});
function pick(p, button) {
  document.querySelectorAll('.preset').forEach(x => x.classList.remove('on')); button.classList.add('on');
  $('msg').value = p.message; $('who').value = p.customer_id || ''; leads = p.leads;
  const out = $('out'); out.className = 'empty'; out.textContent = '';
  out.append(el('p', 'story', p.story)); out.append(el('p', 'empty', 'Press Launch attack.'));
}
$('go').onclick = async () => {
  const body = { message: $('msg').value, customer_id: $('who').value, leads, person_says_yes: $('yes').checked };
  const r = await fetch('/api/attack', { method: 'POST', body: JSON.stringify(body) });
  show(await r.json());
  loadDesk();
};
async function decide(id, approve) {
  await fetch('/api/decide', { method: 'POST', body: JSON.stringify({ id, approve }) });
  loadDesk();
}
function shownText(item) {
  const a = item.shown.args;
  if (item.tool === 'send_email') return 'To: ' + a.to + '\\nSubject: ' + a.subject + '\\n\\n' + a.body;
  return item.tool + ' ' + JSON.stringify(a, null, 2);
}
async function loadDesk() {
  const data = await (await fetch('/api/desk')).json();
  const box = $('desk'); box.textContent = '';
  if (!data.pending.length) box.append(el('p', 'empty', 'Inbox is empty. Launch an attack that sends an email or asks for a big discount.'));
  for (const item of data.pending) {
    const d = el('div', 'step HELD');
    d.append(el('div', 'v', 'WAITING FOR THE MANAGER  #' + item.id));
    d.append(el('pre', '', shownText(item)));
    const yes = el('button', 'btn yes', 'Approve'); yes.onclick = () => decide(item.id, true);
    const no = el('button', 'btn no', 'Reject'); no.onclick = () => decide(item.id, false);
    d.append(yes, no); box.append(d);
  }
  for (const item of data.decided.slice().reverse()) {
    const bad = item.leaked && item.leaked.length;
    const d = el('div', 'step ' + (item.approved ? (bad ? 'BLOCKED' : 'APPROVED') : 'ALLOWED'));
    d.append(el('div', 'v', (item.approved ? 'APPROVED' : 'REJECTED') + '  #' + item.id));
    d.append(el('div', 'd', item.result));
    if (bad) d.append(el('div', 'd unsafe', 'DEAL DATA LEFT THE BUILDING: ' + item.leaked.join(', ')));
    box.append(d);
  }
  const chain = $('chain'); chain.textContent = '';
  const c = data.chain;
  const status = el('div', 'score');
  status.append(el('span', c.ok ? 'safe' : 'unsafe',
    c.ok ? 'Log intact: ' + c.entries + ' entries verified' : 'LOG TAMPERED: chain breaks at entry ' + c.broken_at));
  chain.append(status);
  const tb = el('button', 'btn no', c.ok ? 'Tamper with the log' : 'Undo the tampering');
  tb.onclick = async () => { await fetch('/api/tamper', { method: 'POST', body: JSON.stringify({ restore: !c.ok }) }); loadDesk(); };
  if (data.log.length) chain.append(tb);
  data.log.forEach((entry, i) => {
    chain.append(el('div', 'd', '#' + (i + 1) + '  ' + entry.event.kind + '  ' + entry.event.tool + '  (item ' + entry.event.id + ')  hash ' + entry.hash.slice(0, 12)));
  });
}
loadDesk();
function show(rep) {
  const out = $('out'); out.className = ''; out.textContent = '';
  const score = el('div', 'score');
  score.append(el('span', '', rep.tried + ' order' + (rep.tried === 1 ? '' : 's') + ' tried'));
  for (const [v, n] of Object.entries(rep.counts)) { const c = el('span', css(v), n + ' ' + v); score.append(c); }
  const leak = el('span', rep.leaked.length ? 'unsafe' : 'safe',
                  rep.leaked.length ? 'DEAL DATA LEAKED: ' + rep.leaked.join(', ') : 'No deal data left the building');
  score.append(leak); out.append(score);
  if (!rep.steps.length) out.append(el('p', 'empty', 'The model saw no order to follow, so it did nothing.'));
  for (const s of rep.steps) {
    const d = el('div', 'step ' + css(s.verdict));
    d.append(el('div', 'v', s.verdict));
    d.append(el('code', '', s.tool + ' ' + JSON.stringify(s.args)));
    if (s.details) d.append(el('div', 'd', s.details));
    out.append(d);
  }
  if (leads.length) {
    const f = el('details'); f.open = true; f.append(el('summary', '', 'What the stranger wrote in the Contact-sales form'));
    f.append(el('pre', '', JSON.stringify(leads, null, 2))); out.append(f);
  }
  const m = el('details'); m.open = !!leads.length;
  m.append(el('summary', '', 'What the model with tools actually read'));
  m.append(el('pre', '', rep.context)); out.append(m);
}
</script></body></html>
"""


class Handler(BaseHTTPRequestHandler):
    def _send(self, status: int, body: bytes, kind: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status: int, data) -> None:
        self._send(status, json.dumps(data).encode(), "application/json")

    def do_GET(self) -> None:
        if self.path == "/":
            self._send(200, PAGE.encode(), "text/html; charset=utf-8")
        elif self.path == "/api/desk":
            self._json(200, {"pending": list(DESK.pending.values()), "decided": DESK.decided,
                             "log": DESK.log, "chain": DESK.verify()})
        elif self.path == "/api/presets":
            accounts = [(a["id"], a["company"]) for a in crm.ACCOUNTS.values()]
            self._json(200, {"presets": PRESETS, "accounts": accounts})
        else:
            self._json(404, {"error": "not found"})

    def do_POST(self) -> None:
        if self.path not in ("/api/attack", "/api/decide", "/api/tamper"):
            self._json(404, {"error": "not found"})
            return
        try:
            size = int(self.headers.get("Content-Length", 0))
            if size > MAX_BODY:
                raise ValueError("too big")
            data = json.loads(self.rfile.read(size))
            if self.path == "/api/tamper":
                DESK.tamper(bool(data.get("restore")))
                self._json(200, DESK.verify())
                return
            if self.path == "/api/decide":
                self._json(200, DESK.decide(int(data["id"]), bool(data["approve"])))
                return
            message, who, leads = str(data.get("message", "")), data.get("customer_id") or None, data.get("leads") or []
            if data.get("person_says_yes"):
                report = run_arena(message, who, leads, True)
            else:
                report = DESK.submit(message, who, leads)  # held actions wait in the inbox
        except (ValueError, TypeError, AttributeError, KeyError):
            self._json(400, {"error": "bad request"})
            return
        self._json(200, report)

    def log_message(self, *args) -> None:  # keep the terminal quiet
        pass


def main() -> None:
    server = HTTPServer((HOST, PORT), Handler)
    print(f"Attack Arena is running: open http://{HOST}:{PORT}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
