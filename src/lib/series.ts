import type { CollectionEntry } from 'astro:content';
import type { AccentKey } from './site';

/**
 * 連載（シリーズ）の定義。記事の tags にシリーズ名（tag）が入っていれば、そのシリーズの記事として扱う。
 * 自動生成の記事は topic-bank の `series` がタグの先頭に付くので、何もしなくても一覧に入る。
 * シリーズを増やすときは、ここに1件足すだけ（/series/ と記事末のシリーズ枠に自動で出る）。
 */
export interface SeriesMeta {
  key: string;
  tag: string;
  label: string;
  emoji: string;
  accent: AccentKey;
  /** 一覧ページ・meta description 用 */
  description: string;
  /** 手書き文字のひとこと */
  hand: string;
}

export const SERIES: SeriesMeta[] = [
  {
    key: 'risou',
    tag: '理想形シリーズ',
    label: '理想形シリーズ',
    emoji: '🌟',
    accent: 'sun',
    description:
      '「IQが高い子」「運動神経がいい子」など、親が思わず気になる「こんな子に」を、研究や公的データで見直すシリーズ。家でできることと、なぜそうなるのかのロジックを短くまとめています。家庭環境が子どもに与える影響の回もあります。',
    hand: '全部やらなくて大丈夫',
  },
  {
    key: 'osusume',
    tag: 'おすすめ度シリーズ',
    label: 'おすすめ度シリーズ',
    emoji: '⭐',
    accent: 'mint',
    description:
      '読み聞かせ、一緒にごはん、早寝など、毎日できる行動を1つずつ取り上げて、期待できる効果とオススメ度（★5段階）、根拠の強さをまとめるシリーズ。できる日だけで大丈夫です。',
    hand: 'できそうな1つから',
  },
];

export const SERIES_MAP: Record<string, SeriesMeta> = Object.fromEntries(
  SERIES.map((s) => [s.key, s])
);

type Post = CollectionEntry<'blog'>;

/** 記事が属するシリーズ（最初に一致したもの）。 */
export function seriesOf(post: Post): SeriesMeta | undefined {
  const tags = post.data.tags ?? [];
  return SERIES.find((s) => tags.includes(s.tag));
}

/** シリーズの記事を、読む順（公開の古い順）で返す。 */
export function postsInSeries(posts: Post[], series: SeriesMeta): Post[] {
  return posts
    .filter((p) => !p.data.draft && (p.data.tags ?? []).includes(series.tag))
    .sort(
      (a, b) =>
        a.data.pubDate.valueOf() - b.data.pubDate.valueOf() ||
        a.slug.localeCompare(b.slug)
    );
}
