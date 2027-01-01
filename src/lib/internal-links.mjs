// 記事本文の内部リンク（例: /blog/foo）の末尾に「/」を足す rehype プラグイン。
// Cloudflare は /blog/foo を /blog/foo/ へリダイレクトするので、
// スラッシュなしのリンクが残ると Search Console で「ページにリダイレクトがあります」になる。
// 拡張子つき（/images/a.jpg, /rss.xml）や # だけ・? 付きの部分はそのまま残す。
export default function internalLinks() {
  const fix = (href) => {
    if (typeof href !== 'string' || !href.startsWith('/') || href.startsWith('//')) return href;
    const m = href.match(/^([^?#]*)(.*)$/);
    const path = m[1];
    const rest = m[2];
    if (path === '' || path.endsWith('/')) return href;
    const last = path.split('/').pop();
    if (last.includes('.')) return href;
    return `${path}/${rest}`;
  };
  const walk = (node) => {
    if (node.type === 'element' && node.tagName === 'a' && node.properties) {
      node.properties.href = fix(node.properties.href);
    }
    if (node.children) node.children.forEach(walk);
  };
  return (tree) => walk(tree);
}
