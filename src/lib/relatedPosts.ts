// Related posts are chosen by closeness of worries:
// shared tags first, then category/stage, then title/description overlap.
const bigrams = (text: string): Set<string> => {
const clean = text.replace(/[\s、。・「」『』【】（）()！？!?]/g, "");
const set = new Set<string>();
for (let i = 0; i + 2 <= clean.length; i++) set.add(clean.slice(i, i + 2));
return set;
};

export function pickRelated(current: any, all: any[]): any[] {
const currentTags: string[] = current.data.tags ?? [];
const currentWords = bigrams(`${current.data.title} ${current.data.description}`);
return all
.filter((candidate) => candidate.slug !== current.slug)
.map((candidate) => {
const tags: string[] = candidate.data.tags ?? [];
let score = candidate.data.category === current.data.category ? 2 : 0;
if (candidate.data.stage && candidate.data.stage === current.data.stage) score += 1;
for (const tag of currentTags) {
if (tags.includes(tag)) score += 4;
else if (tags.some((t: string) => t.includes(tag) || tag.includes(t))) score += 2;
}
let overlap = 0;
for (const word of bigrams(`${candidate.data.title} ${candidate.data.description}`)) {
if (currentWords.has(word)) overlap++;
}
score += Math.min(overlap, 12) / 4;
return { candidate, score };
})
.sort((a, b) => b.score - a.score || b.candidate.data.pubDate.valueOf() - a.candidate.data.pubDate.valueOf())
.slice(0, 3)
.map(({ candidate }) => candidate);
}
