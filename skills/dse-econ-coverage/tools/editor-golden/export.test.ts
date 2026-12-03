/**
 * Runs the worksheet editor's own coverage code on tests/fixtures/editor-cases.json and
 * writes tests/fixtures/editor-golden.json. Not part of this repo's tests: run.sh
 * copies it into a temporary export of the editor's sources and runs it there with vitest.
 */
import { readFileSync, writeFileSync } from 'node:fs';
import { test } from 'vitest';
import { buildReport } from '@/coverage/report';
import { insights } from '@/coverage/insights';
import { packBlocks } from '@/components/ai/CoverageReportSheets';
import { reportFileName, reportText } from '@/coverage/reportText';
import { excludedList, syllabusList, systemCoverage } from '@/coverage/promptText';
import { PROMPT_VERSION } from '@/coverage/prompt';
import { SYLLABUS } from '@/syllabus';
import { normalizeTopicScope, scopeCodesText, scopeKeyPoints } from '@/model/topicScope';

const CASES = process.env.GOLDEN_CASES!;
const OUT = process.env.GOLDEN_OUT!;

/** Every printed word: plain strings as they are, functions called with the sample args. */
const CALLS: Record<string, unknown[][]> = {
  scopePart: [[1], [3]],
  scopeSet: [['Paper 1, Paper 2']],
  analysed: [[1, 1], [3, 5]],
  ofN: [['3', '10']],
  hoursOf: [['12.5', '218']],
  confidence: [['60%', '30%', '10%']],
  electiveCounted: [['Elective Part 1']],
  untagged: [['2.5']],
  notAnalysed: [[1], [2]],
  paper: [[1], [2], [3]],
  keyPointsOf: [[2, 6]],
  pointsLine: [['A; B']],
  unitMarks: [['1'], ['4']],
  where: [[{ at: '3' }], [{ paper: 2, at: '12(b)(ii)' }]],
  page: [[1, 3]],
  fileName: [['Mock A']],
  // the redesigned report
  headline: [[16, 49]],
  partsWith: [['Elective Part 1']],
  glanceCoverage: [['This paper', 16, 49, '33%', 'the Compulsory Part']],
  glanceBest: [['A, B']],
  sectionCount: [['C', 'Market and Price', 2, 6]],
  glanceUntested: [['H, J']],
  glanceSkill: [['Apply', '55%']],
  gapsLead: [[1], [3]],
  aboutHours: [['6.5']],
  checkLow: [['12%']],
  runningHead: [['Mock A']],
  sure: [['high']],
  // a paper's topic scope
  partsScope: [['A–E']],
  scopeCounted: [['C']],
  outsideScope: [['P2 Q1, Q3(b)(ii)']],
};

/** Stored topic scopes (Worksheet.topicScope) as the editor reads them: kept codes, key points counted, the summary. */
const SCOPES: unknown[] = [
  undefined, [], 'C', ['junk', 7], ['C.ped', 'C'], ['C.ped', 'C.pes', 'C.ped'], ['E.policy', 'A'], ['EL2', 'C.ped', 'C.pes'],
  ['K.later'], ['C', 'K.later'], ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J'], ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'EL1', 'EL2'],
  ['A', 'B', 'C', 'E', 'F', 'H', 'EL1'], ['A', 'B', 'D'], ['D', 'C', 'B', 'A'], ['EL1', 'EL2'],
];

/** Report file names (in the language picked for the report's words). */
const FILE_TITLES = ['Mock A', 'Mock 2026: P1/P2', '  ', '卷二 "模擬"?'];

function words(language: 'en' | 'zh') {
  const t = reportText(language) as unknown as Record<string, unknown>;
  const out: Record<string, unknown> = {};
  for (const [key, value] of Object.entries(t)) {
    if (typeof value === 'string') out[key] = value;
    else if (key === 'date') out[key] = [(value as (d: Date) => string)(new Date(2026, 0, 5))];
    else out[key] = (CALLS[key] ?? [[]]).map((args) => (value as (...a: unknown[]) => string)(...args));
  }
  return out;
}

/** The report's summary facts, topics and key points as codes. */
function facts(report: ReturnType<typeof buildReport>) {
  const f = insights(report);
  const line = (s: (typeof f.sections)[number]) => [s.topic.code, s.hit, s.of, s.share];
  return {
    sections: f.sections.map(line),
    best: f.best.map(line),
    untested: f.untested.map(line),
    skills: f.skills,
    topSkill: f.topSkill,
    biggestGaps: f.biggestGaps.map((g) => [g.topic.code, g.keyPoint.code]),
    gapCount: f.gapCount,
    lowConfidence: f.lowConfidence,
  };
}

/** How the editor packs measured blocks into sheets: a table head on each sheet it starts, a heading kept with the next block, major sections not started in a corner. */
const PACKS = [
  { blocks: [{}, {}, {}, {}], heights: [300, 300, 300, 100], heads: {}, room: 700 },
  { blocks: [{}, { keepWithNext: true }, { table: 't' }, { table: 't' }, { table: 't' }], heights: [600, 40, 30, 30, 30], heads: { t: 20 }, room: 700 },
  { blocks: [{ table: 't' }, { table: 't' }, { table: 't' }, { table: 't' }], heights: [300, 300, 300, 300], heads: { t: 25 }, room: 700 },
  { blocks: [{}, { keepWithNext: true, breakUnless: 0.4 }, {}, { breakBefore: true }, {}], heights: [450, 40, 100, 50, 900], heads: {}, room: 700 },
  { blocks: [{ table: 'a' }, { table: 'b' }, {}, { table: 'a' }], heights: [100, 100, 100, 100], heads: { a: 10, b: 20 }, room: 700 },
];

test('export editor golden', () => {
  const cases = JSON.parse(readFileSync(CASES, 'utf8')).cases as Array<{ name: string; results: never[]; sent: number; choice?: 'auto' | 'EL1' | 'EL2'; topicScope?: string[] }>;
  // A case with a topic scope counts within it, as the editor's coverage check does (coverage/result.ts).
  const report = (c: (typeof cases)[number]) => buildReport(c.results, c.sent, c.choice ?? 'auto', scopeKeyPoints(c.topicScope) ?? undefined);
  const golden = {
    note: 'Written by tools/editor-golden/run.sh from the worksheet editor. Never edit by hand.',
    promptVersion: PROMPT_VERSION,
    syllabus: SYLLABUS,
    syllabusList: syllabusList(),
    excludedList: excludedList(),
    system: { en: systemCoverage('en'), zh: systemCoverage('zh') },
    words: { en: words('en'), zh: words('zh') },
    fileNames: { en: FILE_TITLES.map((t) => reportFileName(t, 'en')), zh: FILE_TITLES.map((t) => reportFileName(t, 'zh')) },
    reports: Object.fromEntries(cases.map((c) => [c.name, report(c)])),
    insights: Object.fromEntries(cases.map((c) => [c.name, facts(report(c))])),
    scopes: SCOPES.map((given) => {
      const keyPoints = scopeKeyPoints(given as string[]);
      return { given: given ?? null, kept: normalizeTopicScope(given) ?? null, keyPoints: keyPoints ? [...keyPoints] : null, text: scopeCodesText(given as string[]) ?? null };
    }),
    packs: PACKS.map((c) => ({ ...c, pages: packBlocks(c.blocks, c.heights, c.heads, c.room) })),
  };
  writeFileSync(OUT, JSON.stringify(golden, null, 1) + '\n');
});
