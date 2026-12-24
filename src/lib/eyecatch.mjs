// Category/stage/tag eyecatch photos (Unsplash). Deterministic per slug.
const u = (id) => `photo-${id}`;
const BABY = [u('1732051853741-b8718a44212a'), u('1732051842183-6c459aab5e9a'), u('1780965149537-9ff475543fa6'), u('1783459513512-6525ab889eb4')];
const TODDLER = [u('1532330393533-443990a51d10'), u('1600880291319-1a7499c191e8'), u('1587235587178-e4a6dbe63726')];
const KIDS = [u('1758687126227-48c2fa04b653'), u('1774641373955-a63eab385d2c'), u('1774641373717-1065850897ea'), u('1549068294-04a001ee0638')];
const FOOD = [u('1793727669323-0683eacc627a'), u('1782944440228-f03f9923804e'), u('1628191013085-990d39ec25b8'), u('1634393305859-dfb151e2fd54')];
const HOME = [u('1761839258568-fd466a93f68b'), u('1605433247501-698725862cea'), u('1605433246995-23f532d1e001'), u('1761839258075-585182da7521'), u('1713942589752-6c6bb58ca8b6'), u('1678285901330-bb80e5432cd5')];
const POOLS = { pregnancy: BABY, baby0: BABY, toddler: TODDLER, preschool: KIDS, school: KIDS, food: FOOD, sleep: BABY, health: TODDLER, work: HOME, partner: HOME, mental: HOME };
const STAGE = { pregnancy: BABY, baby: BABY, toddler: TODDLER, preschool: KIDS, school: KIDS };
function hash(s) { let h = 0; for (const c of String(s || '')) h = (h * 31 + c.codePointAt(0)) >>> 0; return h; }
export function eyecatchFor(post, width = 1200, offset = 0) {
  const d = (post && post.data) || post || {};
  const tags = (d.tags || []).join(' ');
  let pool = POOLS[d.category] || STAGE[d.stage] || HOME;
  if (/離乳食|食事|ごはん|食べ/.test(tags)) pool = FOOD;
  else if (/夜泣き|睡眠|寝かしつけ/.test(tags)) pool = BABY;
  else if (/保育園|幼稚園|公園|遊び/.test(tags)) pool = KIDS;
  const slug = (post && (post.slug || post.id)) || d.title || '';
  const id = pool[(hash(slug) + offset) % pool.length];
  return `https://images.unsplash.com/${id}?auto=format&fit=crop&w=${width}&q=80`;
}
