// Second patch on make-import-v3.mjs: Public References the user already set in the system (reserved before the automatic renumbering); changed rows highlighted yellow.
//   10 Oct: GS SLPC-1F..5F        = 23.7.4.8.64..68  (order 2F, 4F, 1F, 3F, 5F)
//   11 Oct: GS LS-6220..36230      = 23.7.4.5.50..54
import fs from 'node:fs';
const f = new URL('./make-import-v3.mjs', import.meta.url);
let s = fs.readFileSync(f, 'utf8');
const rep = (a, b) => { if (!s.includes(a)) throw new Error('not found: ' + a.slice(0, 80)); s = s.replace(a, () => b); };

// reserve the user's numbers: they are never handed out to anything else
rep("const startSeq = new Map(maxSeq);",
`const USER_PUB = {
  'GS SLPC-2F': '23.7.4.8.64', 'GS SLPC-4F': '23.7.4.8.65', 'GS SLPC-1F': '23.7.4.8.66', 'GS SLPC-3F': '23.7.4.8.67', 'GS SLPC-5F': '23.7.4.8.68',
  'GS LS-6220': '23.7.4.5.50', 'GS LS-12210': '23.7.4.5.51', 'GS LS-24120': '23.7.4.5.52', 'GS LS-24850': '23.7.4.5.53', 'GS LS-36230': '23.7.4.5.54',
  'GS LS-6210': '23.7.4.5.48',   // 11 Oct: already assigned in the system (the old export lists PHC.MPR-S163-PE under .48)
};
for (const pub of Object.values(USER_PUB)) { const p = pub.split('.'), k = p.slice(0, -1).join('.'); maxSeq.set(k, Math.max(maxSeq.get(k) ?? 0, Number(p.at(-1)))); }
const startSeq = new Map(maxSeq);`);
rep("const c = CAT(want), seq = (maxSeq.get(want) ?? 0) + 1; maxSeq.set(want, seq);", "const c = CAT(want), reserved = USER_PUB[e.oldRef], seq = reserved ? null : (maxSeq.get(want) ?? 0) + 1; if (seq) maxSeq.set(want, seq);");
rep("e.pub = want + '.' + seq; e.pubChanged = true;", "e.pub = reserved ?? (want + '.' + seq); e.pubChanged = true; if (reserved) e.userPub = true;");

rep("const importRows = all.map(", "const hiImport = new Set(); all.forEach((r, i) => { if (r.userPub) hiImport.add(i); });\nconst importRows = all.map(");
rep("{ name: 'Import', headers: importHeaders, rows: importRows,", "{ name: 'Import', headers: importHeaders, rows: importRows, highlight: hiImport,");
rep("rows: movedRows,", "rows: movedRows, highlight: new Set(movedRows.flatMap((m, i) => USER_PUB[m[0]] ? [i] : [])),");
rep("{ name: 'Existing in Odoo', headers:", "{ name: 'Existing in Odoo', highlight: new Set(inCatalogue.flatMap((r, i) => r.userPub ? [i] : [])), headers:");
rep("['Public Reference', '',", "['Yellow rows', '', 'Public References that you already set in the system (GS SLPC-1F to 5F = 23.7.4.8.64 to .68; GS LS-6210 = 23.7.4.5.48; GS LS-6220 to 36230 = 23.7.4.5.50 to .54); this file follows them and never gives those numbers to another SKU'],\n  ['Public Reference', '',");
fs.writeFileSync(f, s);
console.log('patched make-import-v3.mjs (user-set Public References, highlight)');
