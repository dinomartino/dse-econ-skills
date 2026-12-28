/**
 * Runs the Econ Worksheet editor's own house-style and wording code on
 * tests/fixtures/editor-cases.json and writes tests/fixtures/editor-golden.json. Not part
 * of this repo's tests and never shipped: run.sh copies it into a temporary export of the
 * editor's sources and runs it there with vitest. The golden holds results, data and
 * hashes only, never the editor's code or prompt text.
 */
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync } from 'node:fs';
import { test } from 'vitest';
import { checkDseStyle, optionNumber, STYLE_FINDING_IDS, DSE_STYLE_PROFILE, DSE_STYLE_PROFILE_VERSION, DSE_STYLE_MARKER } from '@/dseStyle';
import { DSE_STYLE_WORDS } from '@/dseStyle/words';
import { POLISH_PROMPT_VERSION, POLISH_RULES, POLISH_SCHEMA } from '@/polish/prompt';
import { numbersMoved, orderMoved } from '@/polish/guard';
import { diffText } from '@/polish/diff';
import { OPTION_LETTER, STATEMENT_NUMBER, STEM_NUMBER, toRuns } from '@/generate/validate';
import { digitGroups, spacesAsBlanks } from '@/translate/wire';
import { SIMPLIFIED_PAIRS, simplifiedChars } from '@/translate/simplified';
import { DENY } from '@/glossary/deny';
import { parseGlossary, type RawGlossary } from '@/glossary/parse';

const CASES = JSON.parse(readFileSync(process.env.GOLDEN_CASES!, 'utf8'));
const FACTS = JSON.parse(readFileSync(process.env.GOLDEN_FACTS!, 'utf8'));
const RAW = JSON.parse(readFileSync(process.env.GOLDEN_GLOSSARY!, 'utf8')) as RawGlossary;
const OUT = process.env.GOLDEN_OUT!;

const sha = (s: string) => createHash('sha256').update(s, 'utf8').digest('hex');

/** Each word's parameters: a function word is exported as a template with {name} holes. */
const PARAMS: Record<string, string[]> = {
  styleQuestionMark: ['side'], styleComboForm: ['side'], styleComboOnly: ['side'], styleComboOrder: ['side'],
  styleNumberOrder: ['side'], styleThousandsComma: ['example'], styleOptionStops: ['side'], styleStatementStops: ['side'],
  styleBlankSeparator: ['side'], stylePaperWord: ['example', 'paper'], styleZhMoney: ['example'], styleZhPunctuation: ['example'],
  styleZhSimplified: ['example'], styleContraction: ['example'], styleFiller: ['example'], styleLongSentence: ['side', 'length'],
  styleSpelling: ['example', 'british'],
};

function words(language: 'en' | 'zh') {
  const out: Record<string, string> = {};
  for (const [key, entry] of Object.entries(DSE_STYLE_WORDS)) {
    const value = (entry as Record<string, unknown>)[language];
    if (typeof value === 'string') out[key] = value;
    else {
      const fn = value as (...a: unknown[]) => string;
      const names = PARAMS[key] ?? Array.from({ length: fn.length }, (_, i) => `?${i}`);
      out[key] = fn(...names.map((n) => `{${n}}`));
    }
  }
  return out;
}

const strip = (kind: string, s: string) => s.replace(kind === 'stem' ? STEM_NUMBER : kind === 'option' ? OPTION_LETTER : STATEMENT_NUMBER, '');
const biRuns = (pair: [string, string]) => ({ en: toRuns(pair[0]), zh: toRuns(pair[1]) });

test('export editor golden', () => {
  const entries = parseGlossary(RAW).map((e) => ({
    en: e.en,
    forms: e.enForms,
    ...(e.abbreviation ? { abbreviation: e.abbreviation } : {}),
    zh: [...new Set(e.senses.flatMap((s) => s.ranks.flat()))],
    preferred: e.preferred,
    tier: e.tier,
  }));
  const golden = {
    note: 'Written by tools/editor-golden/run.sh from the Econ Worksheet editor. Never edit by hand.',
    profile: {
      version: DSE_STYLE_PROFILE_VERSION,
      marker: DSE_STYLE_MARKER,
      sha256: sha(DSE_STYLE_PROFILE),
      sections: DSE_STYLE_PROFILE.split('\n').filter((l) => /^[A-Z]\. /.test(l)).map((l) => l.slice(0, 1)),
      facts: Object.fromEntries((FACTS.profile as string[]).map((f) => [f, DSE_STYLE_PROFILE.includes(f)])),
    },
    polish: {
      version: POLISH_PROMPT_VERSION,
      sha256: sha(POLISH_RULES),
      rules: POLISH_RULES.split('\n').filter((l) => /^\d+\. /.test(l)).length,
      facts: Object.fromEntries((FACTS.polish as string[]).map((f) => [f, POLISH_RULES.includes(f)])),
      replyKeys: {
        item: Object.keys((POLISH_SCHEMA as any).properties.items.items.properties),
        field: Object.keys((POLISH_SCHEMA as any).properties.items.items.properties.fields.items.properties),
        why: Object.keys((POLISH_SCHEMA as any).properties.items.items.properties.fields.items.properties.why.properties),
      },
    },
    findingIds: STYLE_FINDING_IDS,
    words: { en: words('en'), zh: words('zh') },
    simplifiedPairs: [...SIMPLIFIED_PAIRS.entries()].map(([s, t]) => s + t).join(''),
    deny: DENY.map(({ en, forms, fix, reversal, means, kind }) => ({ en, forms, ...(fix ? { fix } : {}), ...(reversal ? { reversal, means } : {}), kind })),
    glossary: { meta: RAW.meta, entries },
    results: {
      style: Object.fromEntries((CASES.style as any[]).map((c) => [c.name, checkDseStyle(c.item, c.sides)])),
      numbers: (CASES.numbers as [string, string][]).map(([a, b]) => numbersMoved(toRuns(a), toRuns(b))),
      digitGroups: (CASES.digitGroups as string[]).map(digitGroups),
      order: (CASES.order as any[]).map((c) => orderMoved(c.before.map(biRuns), c.after.map(biRuns), c.sides ?? ['en', 'zh'])),
      diffs: (CASES.diffs as [string, string][]).map(([a, b]) => diffText(a, b)),
      strips: (CASES.strips as [string, string][]).map(([k, s]) => strip(k, s)),
      optionNumbers: (CASES.optionNumbers as string[]).map(optionNumber),
      simplified: (CASES.simplified as string[]).map(simplifiedChars),
      spacedBlanks: (CASES.spacedBlanks as string[]).map(spacesAsBlanks),
    },
  };
  writeFileSync(OUT, JSON.stringify(golden, null, 1) + '\n');
});
