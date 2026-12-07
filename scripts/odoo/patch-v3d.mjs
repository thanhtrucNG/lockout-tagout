// Fourth patch on make-import-v3.mjs (user, 10-11 Oct): the confined-space covers AND manhole signs belong to Lockout/Tagout Devices & Accessories -> 23.7.4.4 (easier management and internal lookup).
import fs from 'node:fs';
const f = new URL('./make-import-v3.mjs', import.meta.url);
let s = fs.readFileSync(f, 'utf8');
const a = "...T('23.2.8', 'csp-cover-elastic', 'csp-cover-magnetic'), ...T('23.7.8.5', 'csp-sign'),";
if (!s.includes(a)) throw new Error('not found');
s = s.replace(a, () => "...T('23.7.4.4', 'csp-cover-elastic', 'csp-cover-magnetic', 'csp-sign'),");
fs.writeFileSync(f, s);
console.log('patched make-import-v3.mjs (covers and signs -> 23.7.4.4)');
