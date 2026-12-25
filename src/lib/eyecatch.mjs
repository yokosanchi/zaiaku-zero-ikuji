// Category/stage/tag eyecatch photos (Unsplash, warm family/home scenes).
// Each pool has 10 distinct photos; no photo or near-duplicate series is shared.
const BABY = ['1732051853741-b8718a44212a','1780965149537-9ff475543fa6','1519689680058-324335c77eba','1471286174890-9c112ffca5b4','1544776193-352d25ca82cd','1566004100631-35d015d6a491','1492725764893-90b379c2b6e7','1555009393-f20bdb245c4d','1519340241574-2cec6aef0c01','1602052577122-f73b9710adba'];
const TODDLER = ['1532330393533-443990a51d10','1795151838205-08db49ffe12a','1758687126675-20f581772d7a','1758598737955-7c8a9556706a','1758687127126-c7f3a536da09','1629839423284-9499d8aa4857','1769720205685-65cabfd7772e','1772761463725-e57b54d56f62','1503454537195-1dcabb73ffb9','1515488042361-ee00e0ddd4e4'];
const KIDS = ['1758687126227-48c2fa04b653','1549068294-04a001ee0638','1770872937716-6b55ed18188a','1758687126165-15540f06288b','1502086223501-7ea6ecd79368','1596461404969-9ae70a2830c1','1529156069898-49953e39b3ac','1511895426328-dc8714191300','1469571486292-0ba58a3f068b','1543269865-cbf427effbad'];
const FOOD = ['1793727669323-0683eacc627a','1547595628-c61a29f496f0','1493770348161-369560ae357d','1504674900247-0877df9cc836','1546069901-ba9599a7e63c','1567620905732-2d1ec7ab7445','1484723091739-30a097e8f929','1547592180-85f173990554','1490645935967-10de6ba17061','1466637574441-749b8f19452f'];
const HOME = ['1484154218962-a197022b5858','1522708323590-d24dbb6b0267','1493809842364-78817add7ffb','1519710164239-da123dc03ef4','1567016432779-094069958ea5','1505691938895-1758d7feb511','1524758631624-e2822e304c36','1493663284031-b7e3aefcae8e','1513694203232-719a280e022f','1560448204-e02f11c3d0e2'];
const POOLS = { pregnancy: BABY, baby0: BABY, toddler: TODDLER, preschool: KIDS, school: KIDS, food: FOOD, sleep: BABY, health: TODDLER, work: HOME, partner: HOME, mental: HOME };
const STAGE = { pregnancy: BABY, baby: BABY, toddler: TODDLER, preschool: KIDS, school: KIDS };
const ALL = [...new Set([...BABY, ...TODDLER, ...KIDS, ...FOOD, ...HOME])];
function hash(s) { let h = 0; for (const c of String(s || '')) h = (h * 31 + c.codePointAt(0)) >>> 0; return h; }
function poolFor(post) {
  const d = (post && post.data) || post || {};
  const tags = (d.tags || []).join(' ');
  let pool = POOLS[d.category] || STAGE[d.stage] || HOME;
  if (/離乳食|食事|ごはん|食べ/.test(tags)) pool = FOOD;
  else if (/夜泣き|睡眠|寝かしつけ/.test(tags)) pool = BABY;
  else if (/保育園|幼稚園|公園|遊び/.test(tags)) pool = KIDS;
  return pool;
}
function slugFor(post) { const d = (post && post.data) || post || {}; return (post && (post.slug || post.id)) || d.title || ''; }
const url = (id, width) => `https://images.unsplash.com/photo-${id}?auto=format&fit=crop&w=${width}&q=80`;
export function eyecatchFor(post, width = 1200, offset = 0) {
  const pool = poolFor(post);
  return url(pool[(hash(slugFor(post)) + offset) % pool.length], width);
}
// Deterministic assignment in display order: start from each slug's hashed
// photo, then walk its pool (then all pools) to the first unused photo, so
// cards shown together on one page never repeat the same photo. Once every
// photo has been used, only the most recent 12 stay excluded.
export function assignEyecatches(posts, width = 640, excludeUrls = []) {
  const used = new Set(excludeUrls.map((u) => String(u).match(/photo-([0-9]+-[a-z0-9]+)/)?.[1]).filter(Boolean));
  return posts.map((post) => {
    const pool = poolFor(post);
    const start = hash(slugFor(post)) % pool.length;
    let id = null;
    for (let i = 0; i < pool.length && !id; i++) { const c = pool[(start + i) % pool.length]; if (!used.has(c)) id = c; }
    if (!id) { const s = hash(slugFor(post)) % ALL.length; for (let i = 0; i < ALL.length && !id; i++) { const c = ALL[(s + i) % ALL.length]; if (!used.has(c)) id = c; } }
    if (!id) { const recent = [...used].slice(-12); used.clear(); recent.forEach((x) => used.add(x)); for (let i = 0; i < ALL.length && !id; i++) { const c = ALL[(hash(slugFor(post)) + i) % ALL.length]; if (!used.has(c)) id = c; } }
    id = id || pool[start];
    used.add(id);
    return url(id, width);
  });
}
