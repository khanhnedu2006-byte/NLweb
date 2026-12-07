import catalog from './catalog.json' with { type: 'json' };

export const CATALOG = catalog;
export const BY_ID = new Map(catalog.map(doc => [doc.id, doc]));
export const BY_PATH = new Map(catalog.map(doc => [doc.path, doc]));

const stopWords = new Set('toi ban co cho can cua ve va la mot nhung nao gi duoc voi muon hay nhu the nao khi thi trong de den lay cho xem mo tim tat ca please i want to the a an can you me is are for of in on with how what where who help fpt o dau than'.split(' '));
const documentFrequency = new Map();

export function normalize(text) {
  return text.toLowerCase().replaceAll('đ', 'd').normalize('NFD').replace(/\p{Mn}/gu, '');
}

function tokenize(text) {
  return (normalize(text).match(/[a-z0-9]+/g) ?? []).filter(word => !stopWords.has(word));
}

const documents = catalog.map(doc => {
  const words = tokenize([
    doc.title, doc.title, doc.title, doc.keywords, doc.keywords,
    doc.summary, doc.body, ...(doc.aliases ?? []),
  ].join(' '));
  const bag = new Map();
  for (const word of words) bag.set(word, (bag.get(word) ?? 0) + 1);
  for (const word of bag.keys()) {
    documentFrequency.set(word, (documentFrequency.get(word) ?? 0) + 1);
  }
  return { doc, bag, length: words.length };
});
const averageLength = documents.reduce((sum, doc) => sum + doc.length, 0) / documents.length;

export function rank(query, limit = 10) {
  const terms = new Set(tokenize(query));
  const aiTopics = /\b(ung dung ai|cong nghe ai|giai phap ai|data ai|tri tue nhan tao|artificial intelligence)\b/;
  if (!/\bAI\b/.test(query) && !aiTopics.test(normalize(query))) terms.delete('ai');

  const ranked = documents.map(({ doc, bag, length }) => {
    let score = 0;
    for (const term of terms) {
      const frequency = bag.get(term);
      if (!frequency) continue;
      const df = documentFrequency.get(term);
      const idf = Math.log(1 + (documents.length - df + 0.5) / (df + 0.5));
      score += idf * frequency * 2.2 / (frequency + 1.2 * (0.25 + 0.75 * length / averageLength));
    }
    return { doc, score };
  }).sort((left, right) => right.score - left.score);
  const threshold = Math.max(0.8, ranked[0].score * 0.2);
  return ranked.filter(hit => hit.score >= threshold).slice(0, limit);
}

export function schema(doc, origin) {
  const data = {
    '@context': 'https://schema.org',
    '@type': doc.type,
    identifier: doc.id,
    name: doc.title,
    description: doc.summary,
    url: origin + doc.path,
  };
  if (doc.type === 'Article') data.headline = doc.title;
  if (doc.source) data.isBasedOn = doc.source;
  if (doc.type === 'JobPosting') {
    data.title = doc.title;
    data.hiringOrganization = { '@type': 'Organization', name: 'Nexora Digital (demo)' };
  }
  return data;
}

export function result(doc, origin, position) {
  return {
    id: doc.id, name: doc.title, description: doc.summary,
    url: origin + doc.path, path: doc.path, category: doc.category,
    source: doc.source, rank: position, features: doc.features ?? [],
    kind: doc.kind ?? null, schema_object: schema(doc, origin),
  };
}
