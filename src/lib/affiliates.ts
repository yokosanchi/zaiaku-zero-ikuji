/**
 * アフィリエイト提携先。ここに1回貼れば、全 service 記事から参照できる。
 * URL を差し替えたいときはこのファイルだけ直す。
 *
 * `link`  : クリック先（A8 の px.a8.net リンク）
 * `pixel` : インプレッション計測用の 1x1 gif（A8 が広告リンクとセットで渡すもの）。無ければ空文字
 * `label` : ボタンの既定文言（記事側で上書き可）
 * `note`  : 紹介文。「①今の疲れ → ②何か → ③どう楽になるか」の3文だけ（CLAUDE.md §7「紹介文の型」）
 * `caution`: ボタンの下に小さく出す条件・注意（任意。先頭の ※ は自動で付く）
 */
export interface Affiliate {
  link: string;
  pixel?: string;
  label: string;
  note?: string;
  caution?: string;
}

export const AFFILIATES: Record<string, Affiliate> = {
  carryon: {
    link: 'https://px.a8.net/svt/ejp?a8mat=4BC4QV+FEW1CQ+3OGM+5YJRM',
    pixel: 'https://www19.a8.net/0.gif?a8mat=4BC4QV+FEW1CQ+3OGM+5YJRM',
    label: 'キャリーオンで子供服を見てみる',
    note: '子供服のUSED通販。新規会員登録で300ポイント、3,900円以上で送料無料。',
  },
  novakid: {
    link: 'https://px.a8.net/svt/ejp?a8mat=4BC4QV+FRZKNU+4KYW+65U41',
    pixel: 'https://www11.a8.net/0.gif?a8mat=4BC4QV+FRZKNU+4KYW+65U41',
    label: 'NovaKid の無料お試しレッスンを見てみる',
    note: '「英語、そろそろ？」と気になっても、送迎や付き添いまで考えると、それだけで疲れてしまいますよね。NovaKidは、4〜12歳向けのオンライン英会話です。家で受けられるので送迎がいらず、まずは無料で1回、合うかどうかだけ試せます。',
    caution: '対象年齢・料金・無料体験の条件は変わることがあります。公式ページでご確認ください。',
  },
  magicalsherry: {
    link: 'https://px.a8.net/svt/ejp?a8mat=4BC6AW+218CYI+43OO+15P77L',
    pixel: 'https://www16.a8.net/0.gif?a8mat=4BC6AW+218CYI+43OO+15P77L',
    label: 'マジカルシェリーを見てみる',
    note: '抱っこや授乳が続くと、腰や骨盤まわりがずっしり重く感じる日もありますよね。マジカルシェリーは、骨盤まわりをサポートするタイプの、産後・子育て世代向け着圧インナーです。着替えのついでに身につけられるので、自分のケアに時間を取れない日でも取り入れやすくなっています。',
    caution: '医療器具ではなく、着用感には個人差があります。産後すぐの時期や痛みがあるときは、使う前に医師へ相談しておくと安心です。',
  },
  hariti: {
    link: 'https://px.a8.net/svt/ejp?a8mat=4BC6AW+1ZG256+5EV0+5ZEMP',
    pixel: 'https://www18.a8.net/0.gif?a8mat=4BC6AW+1ZG256+5EV0+5ZEMP',
    label: 'Hariti でベビーグッズを見てみる',
    note: '子どもの安全グッズや親の負担を減らすアイテムのショップ。高価な育児用品はレンタルでも試せます。2週間返品保証あり（利用すると成果対象外）。',
  },
  worldeyekids: {
    link: 'https://px.a8.net/svt/ejp?a8mat=4BC736+9TNIVU+4MZ4+5YZ77',
    label: 'ワールドアイキッズの無料体験を見てみる',
    note: '「楽しさ」を重視した子ども向けオンライン英会話。自宅から、無料で体験できます。',
  },
  // elmo: { link: '', pixel: '', label: 'ELMO for Family を見てみる' },
};
