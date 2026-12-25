// Category/stage/tag eyecatch photos (Unsplash, warm family/home scenes).
// Each pool has 10 distinct photos; no photo is shared between pools.
const BABY = ['1732051853741-b8718a44212a','1732051842183-6c459aab5e9a','1780965149537-9ff475543fa6','1783459513512-6525ab889eb4','1519689680058-324335c77eba','1471286174890-9c112ffca5b4','1544776193-352d25ca82cd','1566004100631-35d015d6a491','1492725764893-90b379c2b6e7','1555009393-f20bdb245c4d'];
const TODDLER = ['1532330393533-443990a51d10','1600880291319-1a7499c191e8','1587235587178-e4a6dbe63726','1795151838205-08db49ffe12a','1758687126675-20f581772d7a','1758598737955-7c8a9556706a','1758687127126-c7f3a536da09','1629839423284-9499d8aa4857','1769720205685-65cabfd7772e','1772761463725-e57b54d56f62'];
const KIDS = ['1758687126227-48c2fa04b653','1774641373955-a63eab385d2c','1774641373717-1065850897ea','1549068294-04a001ee0638','1770872937716-6b55ed18188a','1758687126165-15540f06288b','1503454537195-1dcabb73ffb9','1502086223501-7ea6ecd79368','1515488042361-ee00e0ddd4e4','1596461404969-9ae70a2830c1'];
const FOOD = ['1793727669323-0683eacc627a','1782944440228-f03f9923804e','1628191013085-990d39ec25b8','1634393305859-dfb151e2fd54','1547595628-c61a29f496f0','1493770348161-369560ae357d','1504674900247-0877df9cc836','1546069901-ba9599a7e63c','1567620905732-2d1ec7ab7445','1484723091739-30a097e8f929'];
const HOME = ['1761839258568-fd466a93f68b','1605433247501-698725862cea','1605433246995-23f532d1e001','1761839258075-585182da7521','1713942589752-6c6bb58ca8b6','1678285901330-bb80e5432cd5','1524758631624-e2822e304c36','1493663284031-b7e3aefcae8e','1513694203232-719a280e022f','1560448204-e02f11c3d0e2'];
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
// cards shown together on one page never repeat the same photo.
export function assignEyecatches(posts, width = 640, excludeUrls = []) {
  const used = new Set(excludeUrls.map((u) => String(u).match(/photo-([0-9]+-[a-z0-9]+)/)?.[1]).filter(Boolean));
  return posts.map((post) => {
    const pool = poolFor(post);
    const start = hash(slugFor(post)) % pool.length;
    let id = null;
    for (let i = 0; i < pool.length && !id; i++) { const c = pool[(start + i) % pool.length]; if (!used.has(c)) id = c; }
    if (!id) { const s = hash(slugFor(post)) % ALL.length; for (let i = 0; i < ALL.length && !id; i++) { const c = ALL[(s + i) % ALL.length]; if (!used.has(c)) id = c; } }
    if (!id) { const recent = [...used].slice(-12); used.clear(); recent.forEach((x) => used.add(x)); for (let i = 0; i < pool.length && !id; i++) { const c = pool[(start + i) % pool.length]; if (!used.has(c)) id = c; } } id = id || pool[start];
    used.add(id);
    return url(id, width);
  });
}
