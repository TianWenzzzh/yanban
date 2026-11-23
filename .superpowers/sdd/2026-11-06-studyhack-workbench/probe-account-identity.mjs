import { DatabaseSync } from 'node:sqlite';
const db = new DatabaseSync('C:/Users/天问/AppData/Roaming/com.qodercn.app.stable/main.sqlite', { readOnly: true });
const tables = ['account_profiles'];
const ident = /(^|_)(id|uid|email|name|nick|username|account|user|display|login|phone|avatar|created|updated|active|current)(_|$)/i;
const secret = /token|secret|password|cookie|credential|refresh|access_key|apikey|api_key|auth|payload|json|blob/i;
for (const t of tables) {
  const cols = db.prepare(`PRAGMA table_info("${t}")`).all().map(c => c.name);
  const keep = cols.filter(c => ident.test(c) && !secret.test(c));
  console.log(`\nTABLE ${t} cols=${JSON.stringify(cols)} keep=${JSON.stringify(keep)}`);
  const sel = (keep.length ? keep : cols).map(c => `"${c}"`).join(',');
  const rows = db.prepare(`SELECT ${sel} FROM "${t}" LIMIT 30`).all();
  for (const r of rows) console.log(JSON.stringify(r));
}
db.close();