import type { CollectionEntry } from 'astro:content';
import type { AccentKey } from './site';

/**
 * 連載（シリーズ）の定義。記事の tags にシリーズ名（tag）が入っているか、slugs に載っていれば、そのシリーズの記事として扱う。
 * 公開済みの記事は slugs に足すだけで入る（記事ファイルもURLも変えない）。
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
  /** タグが無くてもこのシリーズに入れる公開済み記事 */
  slugs?: string[];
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
    slugs: [
      'todai-kosodate-hon-nomikomi-nai',
      'seikousha-interview-goudoku',
      'souki-kyouiku-yaranakya-ate',
      'okane-kakeru-hodo-yuuri-gokai',
      'hininchi-nouryoku-toha',
      'suki-koto-bocchuu-dekita-ko',
    ],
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
  {
    key: 'koekake',
    tag: '声かけ・叱り方シリーズ',
    label: '声かけ・叱り方シリーズ',
    emoji: '💬',
    accent: 'coral',
    description:
      '「早くして！」「ダメ！」と言ってしまう日に。そのまま使える言い換え、叱り方の基準、怒りすぎた後のやり直し方まで、公的な資料をもとに場面ごとにまとめるシリーズです。',
    hand: '1日ひとつ言い換えられたら花丸',
    slugs: [
      'koekake-iikae-bamenbetsu-basics',
      'dame-no-tsutaekata-koudou',
      'jinkaku-hitei-shita-ato-iinaoshi',
      'kanjou-ni-namae-wo-tsukeru',
      'kibun-de-shikaru-kijun',
      'oya-ga-gomen-to-ieru',
      'tatakanai-donaranai-yoyuu-nakutemo',
      'taibatsu-gyakukouka-riyuu',
      'hanashi-wo-saigo-made-kiku',
      'batsu-toshite-mushi-yametai',
      'jouken-tsuki-no-aijou-voice',
      'kyou-okorisugita-nakaonori-cheer',
    ],
  },
  {
    key: 'katei',
    tag: '家庭環境と子どもの心シリーズ',
    label: '家庭環境と子どもの心シリーズ',
    emoji: '🏠',
    accent: 'grape',
    description:
      '夫婦げんか、暴言、共働き、生まれ順、家の経済状況など、家庭環境が子どもに与える影響を、研究や公的情報で落ち着いて整理するシリーズ。親を責めるためではなく、できることと相談先を知るためのものです。',
    hand: '知っておくだけで十分',
    slugs: [
      'maltreatment-toha-nanika',
      'bougen-izon-jiko-koutei-kan',
      'menzen-dv-shinriteki-gyakutai',
      'kodomo-no-mae-de-hitei-shiai',
      'neglect-aichaku-kaifuku',
      'sedaikan-rensa-tachikiru',
      'oya-kara-aisareta-jikkan-nai',
      'kizutsuketa-to-kizuitara-soudan',
      'sns-3sai-shinwa',
    ],
  },
  {
    key: 'shiburi',
    tag: '登園・登校しぶりシリーズ',
    label: '登園・登校しぶりシリーズ',
    emoji: '🎒',
    accent: 'sky',
    description:
      '慣らし保育の大泣きから、毎朝の登園しぶり、小学生の行き渋りまで。「行きたくない」の朝を少し軽くする考え方と相談先を、時期ごとにまとめるシリーズです。',
    hand: '行けない朝があっても大丈夫',
    slugs: [
      'hoikuen-narashi-voice',
      'hoikuen-okuri-namida-cheer',
      'hoikuen-ikitakunai-asa-cheer',
      'toen-shiburi',
      'toen-shiburi-nukedashi-voice',
      'toukou-shiburi-hajimattara-voice',
    ],
  },
];

export const SERIES_MAP: Record<string, SeriesMeta> = Object.fromEntries(
  SERIES.map((s) => [s.key, s])
);

type Post = CollectionEntry<'blog'>;

/** 記事が属するシリーズ（最初に一致したもの）。 */
function inSeries(post: Post, s: SeriesMeta): boolean {
  return (post.data.tags ?? []).includes(s.tag) || (s.slugs ?? []).includes(post.slug);
}

export function seriesOf(post: Post): SeriesMeta | undefined {
  return SERIES.find((s) => inSeries(post, s));
}

/** シリーズの記事を、読む順（公開の古い順）で返す。 */
export function postsInSeries(posts: Post[], series: SeriesMeta): Post[] {
  return posts
    .filter((p) => !p.data.draft && inSeries(p, series) && seriesOf(p)?.key === series.key)
    .sort(
      (a, b) =>
        a.data.pubDate.valueOf() - b.data.pubDate.valueOf() ||
        a.slug.localeCompare(b.slug)
    );
}
