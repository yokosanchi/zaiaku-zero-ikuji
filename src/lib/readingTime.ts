// 記事ページの「読む目安 約◯分」。本文（Markdown / MDX）の文字数から自動で出す。
// 疲れている日でも足りるように、ゆっくりめの1分500字で計算し、端数は切り上げる。
const CHARS_PER_MINUTE = 500;

export function countReadableChars(body: string): number {
  return body
    .replace(/^import\s.*$/gm, '')
    .replace(/<!--[\s\S]*?-->|\{\/\*[\s\S]*?\*\/\}/g, '')
    // PR枠などの部品は、画面に出る紹介文（note）だけ数える
    .replace(/<[A-Z][\s\S]*?\/>/g, (tag) => tag.match(/\bnote="([^"]*)"/)?.[1] ?? '')
    .replace(/<[^>]+>/g, '')
    .replace(/!\[[^\]]*\]\([^)]*\)/g, '')
    .replace(/\[([^\]]*)\]\([^)]*\)/g, '$1')
    .replace(/https?:\/\/\S+/g, '')
    .replace(/[\s#>*_`|~-]/g, '').length;
}

export function readingMinutes(body: string): number {
  return Math.max(1, Math.ceil(countReadableChars(body) / CHARS_PER_MINUTE));
}
