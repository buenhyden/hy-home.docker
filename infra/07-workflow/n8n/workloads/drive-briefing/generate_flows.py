"""Generate the drive-briefing n8n workflows.

Usage: python3 generate_flows.py [OUT_DIR]  (default: this folder). The two JSON
files are generated; edit this file, never the JSON.
"""

import itertools
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from message_templates import TELEGRAM, slack_fallback

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
SETTINGS = {
    "executionOrder": "v1",
    "executionTimeout": 300,
    "timezone": "Asia/Seoul",
    "saveExecutionProgress": False,
    "saveManualExecutions": False,
    "saveDataErrorExecution": "none",
    "saveDataSuccessExecution": "none",
    "callerPolicy": "workflowsFromSameOwner",
    "errorWorkflow": "OpsErrorAlert001",
}
# job, node suffix, label, log tab. Without a log tab the rounds are read from the
# month tab, whose name changes.
JOBS = (
    ("drive-world-news-briefing", "World", "국내·세계 뉴스", None),
    ("drive-it-news-briefing", "IT", "IT 뉴스", None),
    ("drive-business-ideas-briefing", "Business", "사업화 아이템", "외부탐색·수집로그"),
    ("drive-email-dev", "Email", "이메일 개발·IT", None),
    ("drive-jobs-briefing", "Jobs", "취업", "05_시간대별_수집로그"),
    ("drive-money-briefing", "Money", "돈벌이", "일일_보고서_추적"),
)
# The tabs that hold the items, where they are not in the month tab.
ITEM_TABS = {
    "drive-jobs-briefing": ["02_IT채용원장_트랙1_2", "03_비개발채용원장_트랙3"],
    "drive-money-briefing": ["수집_자료_목록"],
}
# A round without items leaves no row in the month tab, so it looks like a missing one.
# The world news keep such a run in a tab of their own, but no such row was seen yet.
NO_ZERO_ROW = ("drive-world-news-briefing", "drive-it-news-briefing", "drive-email-dev")
RUN_LOG = "실행 로그"
# After the rounds only, and at night for late rows and repeats: 50 runs a day.
# A round that the first run of the night finds in the common log goes out in the second.
WINDOWS = (
    "5-55/10 7-10 * * *",
    "5-55/10 13-14 * * *",
    "5-55/10 19-20 * * *",
    "5-15/10 23 * * *",
)
# The common round log. A tracker without the tab has no report for the vault yet.
ROUND_LOG = "회차 로그"
# The scheduled rounds and the time (KST) at which their rows must exist: the full hours
# after the rounds, because some rows wait for an approval by hand (owner decision of
# 2026-12-25). The jobs are written until 08:40 and are checked early as well.
EXPECTED = (
    ("drive-world-news-briefing", "am", "10:00"),
    ("drive-world-news-briefing", "pm", "14:00"),
    ("drive-world-news-briefing", "night", "20:00"),
    ("drive-it-news-briefing", "am", "10:00"),
    ("drive-it-news-briefing", "pm", "14:00"),
    ("drive-it-news-briefing", "night", "20:00"),
    ("drive-business-ideas-briefing", "t1", "10:00"),
    ("drive-email-dev", "am", "10:00"),
    ("drive-jobs-briefing", "am", "08:45"),
    ("drive-money-briefing", "am", "10:00"),
)

# Shared by both flows. A log tab ends in a total row and holds audit rows, so a
# round is a row with a date and a known slot. `T0` rows are custom ranges and
# audits: several share a day, so they are no round. A layout with `report` is a
# month tab: its rows are the items, and a round is the rows that share a date and
# a slot. A layout with `id` names each round by the day and time in a report ID,
# because a day can have two rounds of one slot; its items carry the same ID.
PARSE = r"""
const LAYOUT = {
  'drive-world-news-briefing': { date: '수집일', slot: '시간대', span: '수집 구간', title: '제목', report: '분석 보고서 URL' },
  'drive-it-news-briefing': { date: '수집일', slot: '시간대', span: '수집 구간', title: '제목', report: '보고서 URL' },
  'drive-business-ideas-briefing': { date: '탐색실행일시(KST)', slot: '수집시간대_슬롯', span: '수집대상_시간구간(KST)',
    count: '유효병합 신호수(K=m1+m2+m3)' },
  'drive-email-dev': { date: '날짜', slot: '시간대', span: '수집 지정 구간(KST)', title: '브리핑 제목', report: '분석 보고서 URL' },
  'drive-jobs-briefing': { date: '수집일자', slot: '지정시간대', span: '수집구간_시작', count: '총신규건수',
    id: '보고서ID', link: '분석보고서_링크' },
  'drive-money-briefing': { date: '작성일자', slot: '지정시간대', span: '수집지정구간_KST', count: '신규수집건수',
    id: '보고서ID', link: '보고서_문서링크' },
};
const SLOTS = { '오전': 'am', '오후': 'pm', '야간': 'night', '수시': 'adhoc', '새벽': 'dawn', '종일': 'day',
  // The trackers change to these names, and old rows keep the ones above.
  am: 'am', pm: 'pm', night: 'night', adhoc: 'adhoc' };
const linkOf = (v) => /^https:\/\/[^\s<>"]{1,2000}$/.test(String(v ?? '').trim()) ? String(v).trim() : '';
const dateOf = (v) => {
  const m = /^\s*(20\d\d)[-./]\s?(\d{1,2})[-./]\s?(\d{1,2})(?!\d)/.exec(String(v ?? ''));
  if (!m) return '';
  const day = `${m[1]}-${m[2].padStart(2, '0')}-${m[3].padStart(2, '0')}`;
  // A day that does not exist would stop the SQL of every tracker.
  const at = Date.parse(`${day}T00:00:00Z`);
  return Number.isFinite(at) && new Date(at).toISOString().startsWith(day) ? day : '';
};
const slotOf = (v) => {
  const s = String(v ?? '').trim();
  return SLOTS[s] ?? SLOTS[s.toLowerCase()] ?? (/^T([1-9])(?!\d)/.test(s) ? `t${s[1]}` : '');
};
// The morning round of the business tracker is T1 under each of its names.
const slotIn = (job, v) => { const s = slotOf(v); return job === 'drive-business-ideas-briefing' && s === 'am' ? 't1' : s; };
// 'RPT-20261224-0800-SKIP' on that day is the round 'h0800'.
const slotOfId = (v, day) => {
  const m = /^RPT-(\d{8})-(\d{4}|ALL)(?![0-9A-Za-z])/.exec(String(v ?? '').trim());
  return m && m[1] === day.replaceAll('-', '') ? `h${m[2].toLowerCase()}` : '';
};
// Before the first round of a month its tab does not exist. On the first day that is
// waiting and no failure.
const noTab = (items) => items.length > 0
  && items.every((i) => /Sheet with .+ not found/.test(String(i.json.error?.message ?? i.json.error ?? '')));
const noTabYet = (items) => new Date(Date.now() + 9 * 3600 * 1000).getUTCDate() === 1 && noTab(items);
// Rows of one read, or the reason why they cannot be trusted. A failed read is an
// item with `error`; an empty tab is one empty item; a renamed column would look
// like a day without rounds, so it is an error too.
const readRows = (items, columns) => {
  const rows = items.map((i) => i.json);
  if (rows.length === 0 || rows.some((r) => r.error !== undefined)) return { problem: 'read_failed', rows: [] };
  const filled = rows.filter((r) => Object.keys(r).some((k) => k !== 'row_number'));
  // Names in a list are alternatives: one of them is enough.
  if (filled.length && columns.some((c) => ![c].flat().some((k) => filled.some((r) => Object.hasOwn(r, k))))) return { problem: 'columns_changed', rows: [] };
  return { problem: '', rows: filled };
};
// The number of items in a cell, or null when it cannot be read. A row of the common log
// with neither a count nor a report is not finished and says nothing yet.
const countOf = (v) => { const n = /^\d[\d,]*/.exec(String(v ?? '').trim()); return n ? Math.min(Number(n[0].replace(/,/g, '')), 999999) : null; };
const isWritten = (r) => String(r['건수'] ?? '').trim() !== '' || linkOf(r['보고서 URL']) !== '';
// The morning round in the log of a tracker that has one. The slot decides, but a run of
// the evening can carry the name of the morning, so its report ID must not be of the afternoon.
const isMorning = (c, r, day) => dateOf(r[c.date]) === day && ['am', 't1'].includes(slotOf(r[c.slot]))
  && !(c.id && /^h(1[2-9]|2\d)/.test(slotOfId(r[c.id], day))) && !/소급/.test(String(r[c.span] ?? ''));
// A key of the common round log: name-YYYYMMDD-HHMM-slot, and -rN for a repeat.
const RUN_KEY = /^(?!RPT-)([A-Za-z0-9]{1,60})-(\d{4})(\d\d)(\d\d)-((?:[01]\d|2[0-3])[0-5]\d)-((?!r\d)[a-z][a-z0-9]{0,9})(?:-r([1-9]\d?))?$/;
// A backfill has one of these marks in the common log.
const isPast = (r) => /^\s*\[소급\]/.test(String(r['수집 구간'] ?? '')) || String(r['생성 구분'] ?? '').trim() === '소급';
// The same round in the common log: the first of the day that is neither a repeat nor marked
// as a backfill. Until its row is finished no later one takes its place.
const morningOf = (rows, day) => {
  const [first] = rows.map((r) => ({ r, m: RUN_KEY.exec(String(r['회차 키'] ?? '').trim()) }))
    .filter(({ r, m }) => m && !m[7] && m[6] === 'am' && `${m[2]}-${m[3]}-${m[4]}` === day && !isPast(r))
    .map(({ r, m }) => ({ row: r, time: m[5] })).sort((a, b) => Number(a.time) - Number(b.time));
  return first && isWritten(first.row) ? first : undefined;
};
"""

FIND_ROUNDS = (
    PARSE
    + r"""
const NODES = __NODES__;
const enabled = new Set($('Sources').all().map((i) => i.json.job_id));
const recent = new Date(Date.now() + (9 - 24) * 3600 * 1000).toISOString().slice(0, 10);
return NODES.filter(([job]) => enabled.has(job)).map(([job, name]) => {
  const c = LAYOUT[job];
  if (c.report && noTabYet($(name).all())) return { json: { job_id: job, read_ok: false, problem: '', rounds: '[]' } };
  const { problem, rows } = readRows($(name).all(), Object.values(c));
  const rounds = new Map();
  let bad = '';
  for (const [i, r] of rows.entries()) {
    if (c.report && !String(r[c.title] ?? '').trim()) continue;
    const date = dateOf(r[c.date]);
    const text = String(r[c.id ?? c.slot] ?? '').trim();
    const slot = c.id ? slotOfId(text, date) : slotIn(job, text);
    // Only the common log starts an extra run of the business tracker, or it goes out twice.
    if (job === 'drive-business-ideas-briefing' && slot === 'adhoc') continue;
    if (!slot && (date || !c.id)) {
      // Only of today and yesterday, or one old row would fail every run. A month
      // tab has a title here and a dated row of a log a report ID, so a blank would lose
      // items without a word.
      if (date >= recent && (text || c.report || c.id) && !/^T0/.test(text)) bad = 'unknown_slot';
      continue;
    }
    if (!date) {
      // Rows are appended, so only the end of the log is news.
      if ((String(r[c.date] ?? '').trim() || c.report) && i >= rows.length - 10) bad = 'bad_date';
      continue;
    }
    if (c.report) {
      // The ledger waits until the count rests and every row names the report.
      const past = /^\s*\[(소급|시범)\]/.test(String(r[c.span] ?? ''));
      const seen = rounds.get(`${date}:${slot}`) ?? { date, slot, count: 0, record: 'backfilled', complete: true };
      // Only recorded when every row is marked: a real round can share the slot.
      rounds.set(`${date}:${slot}`, { ...seen, count: seen.count + 1, record: past ? seen.record : null,
        complete: seen.complete && linkOf(r[c.report]) !== '' });
      continue;
    }
    // An unreadable count is no zero: the month tab decides.
    const raw = String(r[c.count] ?? '').trim();
    const number = /^\d[\d,]*/.exec(raw);
    const count = number ? Math.min(Number(number[0].replace(/,/g, '')), 999999) : 0;
    const record = /소급/.test(String(r[c.span] ?? '')) ? 'backfilled'
      : (number ? count === 0 : raw === '') ? 'empty' : null;
    // The first row of a key wins, but an audit row with 0 items is no round.
    if ((rounds.get(`${date}:${slot}`) ?? { record: 'empty' }).record === 'empty') {
      rounds.set(`${date}:${slot}`, { date, slot, count, record });
    }
  }
  return { json: { job_id: job, read_ok: problem === '', problem: problem || bad,
    rounds: JSON.stringify([...rounds.values()]) } };
});
"""
)

BUILD_BRIEFING = (
    PARSE
    + TELEGRAM
    + r"""
const LABELS = __LABELS__;
const NAMES = { am: '오전', pm: '오후', night: '야간', adhoc: '수시', dawn: '새벽', day: '종일', hall: '종일' };
const NEWS = { date: '수집일', slot: '시간대', title: '제목', summary: '핵심 요약', url: '원문 URL', rank: '중요도', from: '출처' };
// `summary` can name several columns. Pay and price columns stay out of a briefing.
const COLUMNS = {
  'drive-jobs-briefing': { id: '연결보고서ID', title: '직무', summary: ['근무지', '마감일', '등급'], url: '공고 URL', rank: ['대표점수', 'T3_점수'], from: '회사' },
  'drive-money-briefing': { id: '연결보고서ID', title: '기회_공고명', summary: ['지역_수행형태', '검토판정'], url: '참고URL',
    rank: '검증보정점수_100', from: '출처플랫폼' },
  'drive-world-news-briefing': NEWS,
  'drive-it-news-briefing': NEWS,
  'drive-business-ideas-briefing': { date: '수집일', slot: '수집시간대', title: '아이템명 / 클러스터명',
    summary: '한줄피치 / Zero-PII 핵심가치', url: '원문_URL', rank: '총점(/35)', from: '검증상태' },
  'drive-email-dev': { date: '날짜', slot: '시간대', title: '브리핑 제목', summary: '핵심 내용 요약(What)', url: '원문 URL', rank: '중요도', from: '발신자/매체' },
};
// The mail is a report: what the columns below add to an item, in groups. They are
// optional, so a renamed one only leaves its line out. Several columns of one line are
// joined; `group` takes the first one that has a value; `log` reads the log row. Pay and
// price columns of the jobs and the money tracker do not belong here either.
const REPORT = {
  'drive-world-news-briefing': { group: ['분류'], span: '수집 구간',
    fields: [['핵심 내용', '핵심 요약'], ['출처', ['출처', '구분·권역', '원문 날짜']], ['태그', '태그']] },
  'drive-it-news-briefing': { group: ['분류'], span: '수집 구간',
    fields: [['핵심 내용', '핵심 요약'], ['출처', ['출처', '출처 계층', '원문 날짜']], ['키워드', '핵심 키워드'], ['검증 경고', '검증 경고']] },
  'drive-email-dev': { group: ['분류'], span: '수집 지정 구간(KST)',
    fields: [['핵심 내용', '핵심 내용 요약(What)'], ['시사점', '기술·실무 시사점(Why It Matters)'], ['출처', ['발신자/매체', '라벨']], ['키워드', '핵심 키워드']] },
  'drive-business-ideas-briefing': { group: ['문제유형'],
    fields: [['가치 제안', '한줄피치 / Zero-PII 핵심가치'], ['평가(35점)', ['총점(/35)', '우선순위', '게이트진단']], ['시행·마감', ['핵심시행·마감일', '이중기한·고시상태']],
      ['근거', ['근거등급', '권역', '유래도메인']], ['수익 모델', ['과금·GTM유형', '제안과금·BEP·MVP(추정)']],
      ['검증할 가설', '최치명가설_3트랙_GoKill'], ['검증 상태', ['검증상태', '검증마감일']]], sheet: '보고서_검증시트_URL' },
  'drive-jobs-briefing': { group: ['주력트랙', '직무분류'],
    fields: [['회사', '회사'], ['근무지', '근무지'], ['마감', ['마감일', '상태']], ['등급', '등급'], ['출처', ['출처', '신뢰도']]],
    log: [['수집 시작', '수집구간_시작'], ['수집 종료', '수집구간_종료(워터마크)'], ['스캔 범위', '스캔채널군_커버리지'], ['회차 메모', '회차요약메모']] },
  'drive-money-briefing': { group: ['수익트랙'],
    fields: [['조건', '지역_수행형태'], ['마감 목표', '마감_목표일'], ['판정', ['검토판정', '검토상태', '적합도']], ['근거', ['출처플랫폼', '자료성격_구분', '근거등급_코드']],
      ['위험·제약', '핵심리스크_제약']],
    log: [['수집 구간', '수집지정구간_KST'], ['회차 요약', '핵심검토요약']] },
};
const WARNING = '[확인 전] 자동으로 모은 내용이며 원문과 대조하지 않았습니다. 쓰기 전에 원문을 확인하세요.';
// The page that the sender makes must stay below 100,000 bytes: three for a character
// and about 260 of markup for a line.
const MAIL_SIZE = 90000;
const sizeOf = (text) => text.length * 3 + text.split('\n').length * 260;
// One round per loop iteration: this run index names it.
const round = $('Open Rounds').all()[$runIndex].json;
const c = COLUMNS[round.job_id];
// Each tab is checked by itself, or a renamed column of one would go unseen.
const needed = Object.values({ ...c, rank: null, summary: null }).filter(Boolean).concat(c.summary, [c.rank]);
const tabs = [$('Read Items').all()];
if ($('Item Tabs').last().json.second) tabs.push($('Read Second Tab').all());
const reads = tabs.map((t) => readRows(t, needed));
// An extra run of a new month does not wait for the first tab of that month.
const extra = round.job_id === 'drive-business-ideas-briefing' && /^adhoc\d{4}$/.test(round.slot);
const problem = extra && noTab(tabs[0]) ? '' : reads.find((x) => x.problem)?.problem ?? '';
const rows = problem ? [] : reads.flatMap((x) => x.rows);
// jsonb refuses a NUL and half of a surrogate pair, which a cut can leave.
const line = (v, max = 2000) => String(v ?? '').replace(/[\s\u0000-\u001f]+/g, ' ').trim().slice(0, max).toWellFormed();
const score = (v) => new Map([['높음', 100], ['보통', 50], ['낮음', 10]]).get(line(v)) ?? (Number(line(v)) || 0);
// An extra run of the business tracker: its items have the slot T0. It is told even when no
// item names it, because its finds can have gone into items of earlier rounds.
const isExtra = (v) => /^T0(?!\d)/.test(String(v ?? '').trim()) || slotOf(v) === 'adhoc';
const mine = rows.filter((r) => line(r[c.title]) && (c.id ? slotOfId(r[c.id], round.round_date) === round.slot
  : dateOf(r[c.date]) === round.round_date && (extra ? isExtra(r[c.slot]) : slotIn(round.job_id, r[c.slot]) === round.slot)));
const briefs = mine
  .map((r) => ({ row: r, title: line(r[c.title], 300), summary: line([c.summary].flat().map((k) => line(r[k])).filter(Boolean).join(' · '), 600),
    url: linkOf(r[c.url]), rank: line([c.rank].flat().map((k) => r[k]).find((v) => line(v)), 20), from: line(r[c.from], 80) }))
  .sort((a, b) => score(b.rank) - score(a.rank));
const items = briefs.map(({ row, ...x }) => x);
const label = LABELS[round.job_id];
const runKey = String(round.run_key ?? '').replace(/-r\d+$/, '');
const count = items.length || (extra && !problem ? Math.max(1, Number(round.log_count) || 0) : 0);
const slot = extra ? `추가 수집 ${runKey || round.slot.replace(/^adhoc(..)(..)$/, '$1:$2')}` : NAMES[round.slot] ?? round.slot.toUpperCase().replace(/^H(\d\d)(\d\d)$/, '$1:$2');
const head = `${label} · ${round.round_date} ${slot} · ${count}건`;
const nameless = extra && items.length < (Number(round.log_count) || 1)
  ? `회차 로그에는 ${Number(round.log_count) || 1}건이고, 항목 표에서 ${items.length}건을 찾았습니다. 나머지는 분석 보고서를 확인하세요.` : '';
// The report of the round. Its text is not read: the link opens for the owner only.
// A log can show the title of the report instead of its address.
const layout = LAYOUT[round.job_id];
const LOGS = __LOGS__;
// A skipped run can share the time of a real one, so a row with a link comes first, then one with items.
const logs = layout.id ? $(LOGS[round.job_id]).all().map((i) => i.json)
  .filter((r) => slotOfId(r[layout.id], round.round_date) === round.slot) : [];
const logRow = logs.find((r) => linkOf(r[layout.link])) ?? logs.find((r) => /[1-9]/.test(String(r[layout.count] ?? ''))) ?? logs.at(-1);
const logged = logRow?.[layout.link];
const link = layout.report ? mine.map((r) => linkOf(r[layout.report])).find(Boolean)
  : linkOf(logged) || ((layout.id || extra) && round.doc_id ? `https://docs.google.com/document/d/${round.doc_id}/edit` : '');
const reportLine = layout.report || layout.id || extra ? [`분석 보고서: ${link || line(logged, 200) || '아직 없음'}`] : [];
const report = REPORT[round.job_id];
// Values that say nothing are left out.
const cell = (r, columns) => [columns].flat().map((k) => line(r?.[k])).filter((v) => v && !/^(-|정상|해당없음|없음)$/.test(v)).join(' · ');
const groupOf = (r) => report.group.map((k) => line(r[k], 60)).find(Boolean) || '기타';
// The eight largest are enough, and a strange column cannot fill the mail.
const tally = (names, sort = true) => {
  const all = [...names.reduce((m, n) => m.set(n, (m.get(n) ?? 0) + 1), new Map())].sort((a, b) => (sort ? b[1] - a[1] : 0));
  return [...all.slice(0, 8).map(([n, k]) => `${n} ${k}`), ...(all.length > 8 ? [`그 밖 ${all.length - 8}종`] : [])].join(' · ');
};
const words = briefs.some((x) => /^(높음|보통|낮음)$/.test(x.rank));
const overview = [
  ['항목', `${count}건${words ? ` (중요도 ${tally(items.map((x) => x.rank || '미정'), false)})` : ''}`],
  ...(report.span ? [['수집 구간', cell(mine[0], report.span)]] : (report.log ?? []).map(([name, column]) => [name, cell(logRow, column)])),
  ['분류', tally(briefs.map((x) => groupOf(x.row)))],
].filter(([, v]) => v).map(([name, v]) => `- ${name}: ${v}`);
const first = briefs.filter((x) => !words || x.rank === '높음').slice(0, words ? 5 : 3);
const detail = (x) => [`${x.rank ? `[${x.rank}] ` : ''}${x.title}`,
  ...report.fields.map(([name, columns]) => [name, cell(x.row, columns)]).filter(([, v]) => v).map(([name, v]) => `   ${name}: ${v}`),
  report.sheet && linkOf(x.row[report.sheet]) && `   검증 시트: ${linkOf(x.row[report.sheet])}`,
  x.url && `   원문: ${x.url}`].filter(Boolean).join('\n');
const front = [WARNING, head, ...reportLine, ...(nameless ? [nameless] : []), `■ 개요\n${overview.join('\n')}`].join('\n\n');
// The mail holds every item. When they do not all fit in full, the least important ones
// keep their title and address, whatever group they are in.
const brief = (x) => [`- ${x.rank ? `[${x.rank}] ` : ''}${x.title}`, x.url && `  - 원문: ${x.url}`].filter(Boolean).join('\n');
const compose = (full) => {
  const groups = new Map();
  for (const x of briefs.slice(0, full)) groups.set(groupOf(x.row), [...(groups.get(groupOf(x.row)) ?? []), x]);
  let number = 0;
  const place = new Map([...groups.values()].flat().map((x) => [x, (number += 1)]));
  const top = first.filter((x) => place.has(x));
  const rest = briefs.slice(full);
  return [front,
    ...(items.length > 3 && top.length ? [`■ 먼저 볼 것\n${top.map((x) => `- ${x.title} (본문 ${place.get(x)}번)`).join('\n')}`] : []),
    ...[...groups].flatMap(([name, xs]) => [`■ ${name} (${xs.length}건)`, ...xs.map((x) => `${place.get(x)}. ${detail(x)}`)]),
    ...(rest.length ? [`■ 제목만 싣는 항목 (${rest.length}건)\n${rest.map(brief).join('\n')}`] : [])].join('\n\n');
};
let full = briefs.length;
while (full > 0 && sizeOf(compose(full)) > MAIL_SIZE) full -= 1;
// The renderer of the mail ledger refuses its own placeholder marks in a value.
const whole = compose(full);
const cut = whole.slice(0, MAIL_SIZE / 3).lastIndexOf('\n- ');
const mail = (sizeOf(whole) > MAIL_SIZE && cut > 0 ? `${whole.slice(0, cut)}\n\n(그 밖의 항목은 트래커에 있습니다)` : whole).replace(/\{(?=\{)/g, '{ ');
const telegram = tgDigest({
  title: `${label} ${round.round_date.slice(5)} ${slot} · ${count}건`,
  facts: [nameless, words ? tally(items.map((x) => x.rank || '미정'), false).replace(/높음|보통|낮음/g, (w) => `${TG_MARKS[w]} ${w}`) : '',
    briefs.some((x) => groupOf(x.row) !== '기타') ? `분류: ${tgCut(tally(briefs.map((x) => groupOf(x.row))), 150)}` : ''],
  items: items.map((x) => ({ ...x, note: x.summary })),
  link, linkText: '분석 보고서 열기',
  foot: ['확인 전 자동 수집입니다. 전체 내용은 메일로 보냅니다.'],
});
return [{ json: { round_id: round.round_id, problem, count, rows: JSON.stringify(items), label, slot_label: slot, mail, telegram } }];
"""
)

# ok -> sent. A refusal is final. 429 and a failure before the connection are
# definite: deferred, failed after 3 attempts. Anything else may have delivered
# the message: unknown, never sent again.
# The newest report of each round in the common round log. The tab and its keys are new,
# so a key of another form fails the run and does not stop the others.
FIND_REPORTS = (
    PARSE
    + r"""
const NODES = __NODES__;
const LOGS = __LOGS__;
// The slot under which the briefing knows a round. A second round in one slot of a day,
// such as another adhoc one, gets its time added, so that neither report is lost.
// What is wrong with a row whose report would go to the vault, or null. The rules are the
// owner's: six columns, a known slot, a span '[from, to) KST' and a Google document.
const SPAN = /^(?:\[소급\]\s*)?\[20\d\d-\d\d-\d\d \d\d:\d\d, 20\d\d-\d\d-\d\d \d\d:\d\d\) KST$/;
const wrongWith = (r, m, doc) => !['am', 'pm', 'night', 'adhoc'].includes(m[6]) || m[7] === '1' ? 'bad_key'
  : !['am', 'pm', 'night'].includes(String(r['시간대'] ?? '').trim()) ? 'bad_slot'
  : !SPAN.test(String(r['수집 구간'] ?? '').trim()) ? 'bad_span' : !doc ? 'bad_url' : null;
const slotOfKey = (job, time, slot, first) => LAYOUT[job].id ? `h${time}`
  : time !== first || (job === 'drive-business-ideas-briefing' && slot === 'adhoc') ? `${slot}${time}` : job === 'drive-business-ideas-briefing' && slot === 'am' ? 't1' : slot;
const recent = new Date(Date.now() + (9 - 24) * 3600 * 1000).toISOString().slice(0, 10);
const [today, clock] = new Date(Date.now() + 9 * 3600 * 1000).toISOString().slice(0, 16).split('T');
// As it was before this run. The first read of a tracker sends nothing.
const seeded = new Map($('Sources').all().map((i) => [i.json.job_id, i.json.seeded]));
return NODES.filter(([job]) => seeded.has(job)).map(([job, name]) => {
  const items = $(name).all();
  if (noTab(items)) {
    return { json: { job_id: job, problem: '', whole: false, reports: '[]', rounds: '[]' } };
  }
  const { problem, rows } = readRows(items, ['회차 키', '보고서 URL']);
  // A lost column keeps the reports back, but not the briefings.
  const whole = ['시간대', '수집 구간', '건수', '생성 구분'].every((k) => rows.some((r) => Object.hasOwn(r, k)));
  const reports = new Map();
  const firsts = new Map();
  const found = [];
  const extras = new Map();
  const c = LAYOUT[job];
  let bad = '';
  for (const [i, r] of rows.entries()) {
    const key = String(r['회차 키'] ?? '').trim();
    if (!key) continue;
    const m = RUN_KEY.exec(key);
    const url = String(r['보고서 URL'] ?? '').trim();
    const doc = /^https:\/\/docs\.google\.com\/document\/d\/([A-Za-z0-9_-]{20,128})(?:[/?#]|$)/.exec(url)?.[1];
    const day = /(\d{4})(\d\d)(\d\d)/.exec(key);
    const date = day ? dateOf(`${day[1]}-${day[2]}-${day[3]}`) : '';
    // An old row must not fail every run; one without a day counts while it is new.
    if (!m || !date) { if (date ? date >= recent : i >= rows.length - 3) bad = 'bad_run_key'; continue; }
    const place = `${date}:${m[6]}`;
    if (m[5] < (firsts.get(place) ?? '9999')) firsts.set(place, m[5]);
    // An extra run of the business tracker. Its own log names it T0, as it does old
    // backfills and audits, so only the key of the common log starts a briefing.
    if (job === 'drive-business-ideas-briefing' && m[6] === 'adhoc' && !m[7] && date >= recent && isWritten(r) && !isPast(r)) {
      const n = countOf(r['건수']);
      if (n !== null) extras.set(`${date}:${m[5]}`, { date, slot: `adhoc${m[5]}`, count: n, record: !seeded.get(job) ? 'history' : n === 0 ? 'empty' : null });
      else if (String(r['건수'] ?? '').trim()) bad = 'bad_extra_count';
    }
    // Words such as '없음' stand for no report.
    if (!/^https?:/.test(url)) continue;
    if (!doc && date >= recent) bad = 'bad_report_url';
    found.push({ date, place, time: m[5], name: m[6], key, revision: Number(m[7] ?? 1), doc, invalid: whole ? wrongWith(r, m, doc) : 'bad_columns' });
  }
  // The last row of a key counts, and one document belongs to the first key that names it.
  const last = new Map(found.map((f) => [f.key, f.doc]));
  const owners = new Map();
  for (const [key, doc] of last) if (doc && !owners.has(doc)) owners.set(doc, key);
  for (const { date, place, time, name, key, revision, doc, invalid } of found) {
    const slot = slotOfKey(job, time, name, firsts.get(place));
    reports.set(key, { date, slot, run_key: key, revision, doc_id: doc ?? null,
      invalid: invalid ?? (last.get(key) === doc && owners.get(doc) !== key ? 'doc_twice' : null) });
  }
  // A tracker with a log of its own can stop writing it and keep the common one. Then the
  // first morning round of today, the one that the absence check waits for, comes from
  // here. The own log gets until 09:00, because it knows more: its morning round decides
  // even with 0 items, since the common log can count closed items too. Its audits and
  // later rounds say nothing about the morning.
  const own = c.count ? readRows($(LOGS[job]).all(), Object.values(c)) : { problem: 'none', rows: [] };
  const morning = own.rows.some((r) => isMorning(c, r, today));
  // At the first read of a tracker the round is history, whatever the time is.
  const candidate = own.problem || morning || (seeded.get(job) && clock < '09:00') ? undefined : morningOf(rows, today);
  // The own log has this very round, for example marked as a backfill: then it decides.
  const first = candidate && c.id && own.rows.some((r) => slotOfId(r[c.id], today) === `h${candidate.time}`) ? undefined : candidate;
  const count = first && countOf(first.row['건수']);
  // Without its own log the first read is not done, and a round here would end it.
  const rounds = [...(own.problem && !seeded.get(job) ? [] : extras.values()), ...(first ? [{ date: today, slot: c.id ? `h${first.time}` : 't1', count: count ?? 0,
    record: !seeded.get(job) ? 'history' : count === 0 ? 'empty' : null }] : [])];
  return { json: { job_id: job, problem: problem || bad, whole: problem === '', reports: JSON.stringify([...reports.values()]), rounds: JSON.stringify(rounds) } };
});
"""
)

CLASSIFY_TELEGRAM = r"""
// The loop handles one round at a time, so this is the round just prepared.
const m = $('Prepare Round').last().json;
const r = $input.first().json;
const e = typeof r.error === 'string' ? r.error : typeof r.error?.message === 'string' ? r.error.message : '';
const out = { round_id: m.round_id, generation: m.generation, attempts: m.attempts, state: 'unknown', reason: 'telegram_unknown', receipt: '', retry: 0 };
if (!e && r.ok === true && Number.isInteger(r.result?.message_id)) {
  Object.assign(out, { state: 'sent', reason: '', receipt: String(r.result.message_id) });
} else if (/Too Many Requests|retry after|\b429\b/i.test(e)) {
  const n = Number((e.match(/retry after (\d+)/i) ?? [])[1]);
  Object.assign(out, { state: m.attempts >= 3 ? 'failed' : 'deferred', reason: 'telegram_429', retry: n > 0 ? Math.min(n, 86400) : 600 });
} else if (/Bad Request|Unauthorized|Forbidden|Not Found|chat not found|bot was blocked|\b40[0134]\b/i.test(e)) {
  Object.assign(out, { state: 'failed', reason: 'telegram_refused' });
} else if (/ECONNREFUSED|ENOTFOUND|EAI_AGAIN|EHOSTUNREACH|ENETUNREACH|certificate|self[- ]signed/i.test(e)) {
  Object.assign(out, { state: m.attempts >= 3 ? 'failed' : 'deferred', reason: 'telegram_definite' });
}
return [{ json: out }];
"""

FAIL_ON_PROBLEM = r"""
// Execution data is not stored, so a problem must fail the run to be seen.
const read = [...$('Find Rounds').all(), ...$('Find Reports').all()].filter((i) => i.json.problem).map((i) => `${i.json.job_id}:${i.json.problem}`);
const problems = Number($input.first().json.problems ?? 0);
if (read.length || problems) throw new Error(`DRIVE_BRIEFING ${[...read, problems ? `rounds:${problems}` : ''].filter(Boolean).join(' ')}`);
return [];
"""

FIND_MISSING = (
    PARSE
    + r"""
const NODES = __NODES__;
const REPORTS = __REPORTS__;
const EXPECTED = __EXPECTED__;
const now = new Date(Date.parse($('Check Times').first().json.timestamp) + 9 * 3600 * 1000).toISOString();
const [today, time] = [now.slice(0, 10), now.slice(11, 16)];
const enabled = new Set($('Sources').all().map((i) => i.json.job_id));
// Runs of the world news that ended without items. The last run of a slot that was not
// skipped decides, or a skip after a failed run would hide it. Only a known state
// excuses, and an unreadable tab excuses nothing.
const WORLD = 'drive-world-news-briefing';
const stateOf = (r) => String(r['상태'] ?? '').trim();
const lastRuns = new Map();
for (const { json: r } of enabled.has(WORLD) ? $('Read Runs (World)').all() : []) {
  const slot = slotOf(r['시간대']);
  if (dateOf(r['실행 시각(KST)']) !== today || (/^SKIP/.test(stateOf(r)) && lastRuns.has(slot))) continue;
  lastRuns.set(slot, r);
}
const emptyRuns = new Set([...lastRuns].filter(([, r]) => /^(ZERO|SKIP)/.test(stateOf(r))
  || /^(SUCCESS|WARN)/.test(stateOf(r)) && /^0\s*건?$/.test(String(r['적재 건수'] ?? '').trim()))
  .map(([slot]) => slot));
// Earlier rounds of today too: the ledger tells each one once and repeats an alert
// that failed or was held.
const missing = [];
// The common round log can prove a round too. For a month tab only rows that all say 0
// items do, because the items of any other round have to be in that tab. The other trackers
// are briefed from such a row, but not from a repeat. A missing tab proves nothing, and one
// that cannot be read is told as such.
const lookUp = (job, slot) => {
  const items = $(REPORTS[job]).all();
  if (noTab(items)) return 'missing';
  const { problem, rows } = readRows(items, ['회차 키', '건수']);
  if (problem) return 'unreadable';
  if (!LAYOUT[job].report) return morningOf(rows, today) ? '' : 'missing';
  const counts = rows.map((r) => [RUN_KEY.exec(String(r['회차 키'] ?? '').trim()), r])
    .filter(([m, r]) => m && `${m[2]}-${m[3]}-${m[4]}` === today && m[6] === slot && isWritten(r)).map(([, r]) => countOf(r['건수']));
  return counts.length && counts.every((n) => n === 0) ? '' : 'missing';
};
for (const [job, name] of NODES.filter(([j]) => enabled.has(j))) {
  const due = EXPECTED.filter(([j, , h]) => j === job && h <= time);
  if (!due.length) continue;
  const c = LAYOUT[job];
  const waiting = c.report && noTabYet($(name).all());
  const { problem, rows } = waiting ? { problem: '', rows: [] } : readRows($(name).all(), [c.date, c.slot]);
  // An unreadable tracker is not a missing round, but it must not stay silent.
  if (problem) missing.push({ job_id: job, date: today, slot: 'unreadable' });
  else for (const [, slot] of due) {
    if (rows.some((r) => (c.report ? dateOf(r[c.date]) === today && slotOf(r[c.slot]) === slot : isMorning(c, r, today)))) continue;
    if (job === WORLD && emptyRuns.has(slot)) continue;
    const why = lookUp(job, slot);
    // Under the name of its slot, or the first such alert would hide the later rounds.
    if (why) missing.push({ job_id: job, date: today, slot, why });
  }
}
return missing.length ? [{ json: { missing: JSON.stringify(missing) } }] : [];
"""
)

COMPOSE_ALERT = (
    TELEGRAM
    + r"""
const LABELS = __LABELS__;
// Only a tracker that also writes a row for zero items can prove an absence.
const NO_ZERO_ROW = new Set(__NOZERO__);
const NAMES = { am: '오전 회차', pm: '오후 회차', night: '야간 회차', t1: 'T1(오전) 회차' };
const why = new Map(JSON.parse($('Find Missing').first().json.missing).map((m) => [`${m.job_id}:${m.slot}`, m.why]));
const told = (m) => m.slot === 'unreadable' ? '트래커를 읽지 못함'
  : why.get(`${m.job_id}:${m.slot}`) === 'unreadable' ? `${NAMES[m.slot] ?? m.slot} 확인 못 함(기록이 없고 회차 로그를 읽지 못함)`
  : `${NAMES[m.slot] ?? m.slot} ${NO_ZERO_ROW.has(m.job_id) ? '기록 없음(0건이거나 아직 쓰기 전일 수 있음)' : '누락(RUN_MISSING)'}`;
const { chat_id, items, run_id } = $input.first().json;
const text = tgAlert({ title: `브리핑 회차 누락 ${items.length}건`, lines: items.map((m) => `${LABELS[m.job_id]} ${m.date}: ${told(m)}`),
  impact: '이 회차의 메일과 요약은 아직 나가지 않았습니다.', next: '트래커와 그 수집 작업을 확인하세요. 행이 생기면 브리핑은 자동으로 나갑니다.' });
return [{ json: { chat_id, run_id, text } }];
"""
)

# The Sheets node takes its tab from the first item only, so a second tab needs a node
# of its own. A job with one tab reads it twice, and the second read is not used.
ITEM_TABS_OF_ROUND = r"""
const TABS = __TABS__;
const { job_id, document_id, month_tab } = $input.first().json;
const [tab, second = ''] = TABS[job_id] ?? [month_tab];
return [{ json: { document_id, tab, second } }];
"""

CLASSIFY_ALERT = r"""
// Told means that Telegram or Slack took it. Otherwise the next check tells it again:
// an alert that comes twice is better than one that is lost.
const r = $input.first().json;
const state = !r.error && r.ok === true ? 'sent' : 'failed';
return [{ json: { run_id: $('Compose Alert').first().json.run_id, state } }];
"""

FAIL_ON_UNSENT = r"""
const { state } = $('Classify Alert').first().json;
if (state !== 'sent') throw new Error(`DRIVE_BRIEFING missing alert ${state}`);
return [];
"""

SOURCES = (
    "SELECT s.job_id, s.document_id, s.month_tab, x.seeded FROM drive_briefing.sources() s\n"
    "  JOIN drive_briefing.source x USING (job_id) ORDER BY 1;"
)


def fill(js, **values):
    for key, value in values.items():
        js = js.replace(f"__{key}__", json.dumps(value, ensure_ascii=False))
    return js


def node(name, ntype, version, x, params, y=0, **extra):
    slug = "".join(c if c.isalnum() else "-" for c in name.lower()).strip("-")
    return {
        "parameters": params,
        "name": name,
        "type": f"n8n-nodes-base.{ntype}",
        "typeVersion": version,
        "position": [x, y],
        "id": slug,
        **extra,
    }


def code(name, x, js, y=0):
    return node(name, "code", 2, x, {"jsCode": js.strip() + "\n"}, y)


def sql(name, x, query, params="", y=0, **extra):
    # 2.8+: each {{ }} is one bind value, so commas in data never split it.
    opts = {"queryReplacement": params} if params else {}
    params = {"operation": "executeQuery", "query": query.strip(), "options": opts}
    return node(name, "postgres", 2.9, x, params, y, **extra)


def read(name, x, document, tab, y=0):
    return node(
        name,
        "googleSheets",
        4.7,
        x,
        {
            "authentication": "serviceAccount",
            "resource": "sheet",
            "operation": "read",
            "documentId": {"__rl": True, "mode": "id", "value": document},
            "sheetName": {"__rl": True, "mode": "name", "value": tab},
            "options": {
                "outputFormatting": {
                    "values": {
                        "general": "FORMATTED_VALUE",
                        "date": "FORMATTED_STRING",
                    }
                }
            },
        },
        y,
        executeOnce=True,
        alwaysOutputData=True,
        onError="continueRegularOutput",
    )


def source_of(job, field):
    return (
        "={{ $('Sources').all().find((i) => i.json.job_id === '"
        + job
        + f"')?.json.{field} }}}}"
    )


def read_logs():
    # A tab with a fixed name, or the month tab that the ledger names.
    return [
        read(
            f"Read Log ({suffix})",
            400 + 200 * i,
            source_of(job, "document_id"),
            tab or source_of(job, "month_tab"),
        )
        for i, (job, suffix, _, tab) in enumerate(JOBS)
    ]


def read_round_logs(x, y=0):
    return [
        read(
            f"Read Round Log ({suffix})",
            x + 200 * i,
            source_of(job, "document_id"),
            ROUND_LOG,
            y=y,
        )
        for i, (job, suffix, _, _) in enumerate(JOBS)
    ]


def telegram(name, x, text, y=0):
    # Without a parse_mode n8n sends Markdown, which breaks on '_' or '*'.
    fields = {
        "appendAttribution": False,
        "disable_web_page_preview": True,
        "parse_mode": "HTML",
    }
    return node(
        name,
        "telegram",
        1.2,
        x,
        {
            "resource": "message",
            "operation": "sendMessage",
            "chatId": "={{ $json.chat_id }}",
            "text": f"={{{{ $json.{text} }}}}",
            "additionalFields": fields,
        },
        y,
        onError="continueErrorOutput",
        retryOnFail=False,
    )


def cron(name, *expressions):
    rule = {
        "interval": [{"field": "cronExpression", "expression": e} for e in expressions]
    }
    return node(name, "scheduleTrigger", 1.2, 0, {"rule": rule})


def route_rule(job):
    return {
        "conditions": {
            "options": {
                "caseSensitive": True,
                "leftValue": "",
                "typeValidation": "strict",
                "version": 2,
            },
            "conditions": [
                {
                    "id": job,
                    "leftValue": "={{ $json.route }}",
                    "rightValue": job,
                    "operator": {"type": "string", "operation": "equals"},
                }
            ],
            "combinator": "and",
        },
        "renameOutput": True,
        "outputKey": job,
    }


def chain(c, *names):
    for a, b in itertools.pairwise(names):
        branch(c, a, 0, b)
    return c


def branch(c, src, index, dst):
    outs = c.setdefault(src, {"main": [[]]})["main"]
    while len(outs) <= index:
        outs.append([])
    outs[index].append({"node": dst, "type": "main", "index": 0})


def flow(wid, name, nodes, connections):
    return {
        "id": wid,
        "name": name,
        "nodes": nodes,
        "connections": connections,
        "active": False,
        "settings": SETTINGS,
        "pinData": {},
    }


LABELS = {job: label for job, _, label, _ in JOBS}
REPORT_NODES = [[job, f"Read Round Log ({suffix})"] for job, suffix, _, _ in JOBS]
LOG_NODES = [[job, f"Read Log ({suffix})"] for job, suffix, _, _ in JOBS]

# --- Rounds: watch, brief ----------------------------------------------------

w_nodes = [
    # Every run reads all trackers whole: a trigger of n8n returns the last rows only,
    # and it moves on even when the run fails.
    cron("Catch Up", *WINDOWS),
    sql("Sources", 200, SOURCES, executeOnce=True),
    *read_logs(),
    code("Find Rounds", 1500, fill(FIND_ROUNDS, NODES=LOG_NODES)),
    sql(
        "Register Rounds",
        1600,
        "SELECT added FROM drive_briefing.register_rounds($1, $2::boolean, $3::jsonb);",
        "={{ $json.job_id }},{{ $json.read_ok }},{{ $json.rounds }}",
    ),
    sql(
        "Open Rounds",
        1800,
        "SELECT * FROM drive_briefing.open_rounds();",
        executeOnce=True,
    ),
    node(
        "Loop Over Rounds",
        "splitInBatches",
        3,
        2000,
        {"batchSize": 1, "options": {}},
    ),
    code("Item Tabs", 2100, fill(ITEM_TABS_OF_ROUND, TABS=ITEM_TABS)),
    read(
        "Read Items",
        2200,
        "={{ $json.document_id }}",
        "={{ $json.tab }}",
    ),
    read(
        "Read Second Tab",
        2300,
        "={{ $('Item Tabs').last().json.document_id }}",
        "={{ $('Item Tabs').last().json.second || $('Item Tabs').last().json.tab }}",
    ),
    code(
        "Build Briefing",
        2400,
        fill(BUILD_BRIEFING, LABELS=LABELS, LOGS=dict(LOG_NODES)),
    ),
    sql(
        "Prepare Round",
        2600,
        "SELECT * FROM drive_briefing.prepare_round($1::uuid, $2, $3::integer, $4::jsonb, $5, $6, $7, $8);",
        "={{ $json.round_id }},{{ $json.problem }},{{ $json.count }},{{ $json.rows }},{{ $json.label }},"
        "{{ $json.slot_label }},{{ $json.mail }},{{ $json.telegram }}",
    ),
    node(
        "Route Job",
        "switch",
        3.2,
        2800,
        {
            "rules": {"values": [route_rule(job) for job, *_ in JOBS]},
            "options": {"fallbackOutput": "extra"},
        },
    ),
    *[
        telegram(f"Send Telegram ({suffix})", 3000, "telegram_text", 200 * i)
        for i, (_, suffix, _, _) in enumerate(JOBS)
    ],
    code("Classify Telegram", 3200, CLASSIFY_TELEGRAM),
    sql(
        "Record Telegram",
        3400,
        "SELECT * FROM drive_briefing.record_telegram($1::uuid, $2::bigint, $3::integer, $4, $5, $6, $7::integer);",
        "={{ $json.round_id }},{{ $json.generation }},{{ $json.attempts }},{{ $json.state }},"
        "{{ $json.reason }},{{ $json.receipt }},{{ $json.retry }}",
    ),
    # Below the loop: n8n finishes the upper branches first. A briefing goes out even
    # when the round log cannot be read.
    *read_round_logs(1800, y=1400),
    code(
        "Find Reports",
        3000,
        fill(FIND_REPORTS, NODES=REPORT_NODES, LOGS=dict(LOG_NODES)),
        y=1400,
    ),
    sql(
        "Register Reports",
        3200,
        "SELECT added, (SELECT r.added FROM drive_briefing.register_rounds($1, $3::boolean, $4::jsonb) r) AS rounds\n"
        " FROM drive_briefing.register_reports($1, $2::jsonb, $5::boolean);",
        "={{ $json.job_id }},{{ $json.reports }},{{ $json.rounds !== '[]' }},{{ $json.rounds }},{{ $json.whole }}",
        y=1400,
    ),
    sql(
        "Run Problems",
        3400,
        "SELECT problems FROM drive_briefing.recent_problems();",
        y=1400,
        executeOnce=True,
    ),
    code("Fail On Problem", 3600, FAIL_ON_PROBLEM, y=1400),
]
w_conn = {}
chain(
    w_conn,
    "Catch Up",
    "Sources",
    *(name for _, name in LOG_NODES),
    "Find Rounds",
    "Register Rounds",
    "Open Rounds",
    "Loop Over Rounds",
)
branch(w_conn, "Loop Over Rounds", 1, "Item Tabs")
chain(
    w_conn,
    "Item Tabs",
    "Read Items",
    "Read Second Tab",
    "Build Briefing",
    "Prepare Round",
    "Route Job",
)
for index, (_, suffix, _, _) in enumerate(JOBS):
    send = f"Send Telegram ({suffix})"
    branch(w_conn, "Route Job", index, send)
    branch(w_conn, send, 0, "Classify Telegram")
    branch(w_conn, send, 1, "Classify Telegram")
branch(w_conn, "Route Job", len(JOBS), "Loop Over Rounds")
chain(w_conn, "Classify Telegram", "Record Telegram", "Loop Over Rounds")
chain(
    w_conn,
    "Register Rounds",
    *(name for _, name in REPORT_NODES),
    "Find Reports",
    "Register Reports",
    "Run Problems",
    "Fail On Problem",
)

# --- Missing rounds ------------------------------------------------------------

m_nodes = [
    cron(
        "Check Times",
        # Two minutes after the times of EXPECTED, not in one minute with the other flow.
        "47 8 * * *",
        "2 10,14,20 * * *",
    ),
    sql("Sources", 200, SOURCES, executeOnce=True),
    *read_logs(),
    read("Read Runs (World)", 1600, source_of(JOBS[0][0], "document_id"), RUN_LOG),
    *read_round_logs(1800),
    code(
        "Find Missing",
        3000,
        fill(
            FIND_MISSING,
            NODES=LOG_NODES,
            REPORTS=dict(REPORT_NODES),
            EXPECTED=EXPECTED,
        ),
    ),
    sql(
        "Claim Missing",
        3200,
        "SELECT * FROM drive_briefing.claim_missing($1::jsonb, $2);",
        "={{ $json.missing }},{{ $execution.id }}",
    ),
    code(
        "Compose Alert",
        3400,
        fill(COMPOSE_ALERT, LABELS=LABELS, NOZERO=NO_ZERO_ROW),
    ),
    telegram("Send Telegram (Missing)", 3600, "text"),
    node(
        "Send Slack (Missing)",
        "slack",
        2.3,
        3700,
        slack_fallback("$('Compose Alert').first().json.text"),
        y=200,
        onError="continueErrorOutput",
        retryOnFail=False,
    ),
    code("Classify Alert", 3900, CLASSIFY_ALERT),
    sql(
        "Record Missing",
        4000,
        "SELECT recorded FROM drive_briefing.record_missing($1, $2);",
        "={{ $json.run_id }},{{ $json.state }}",
    ),
    code("Fail On Unsent", 4300, FAIL_ON_UNSENT),
]
m_conn = chain(
    {},
    "Check Times",
    "Sources",
    *(name for _, name in LOG_NODES),
    "Read Runs (World)",
    *(name for _, name in REPORT_NODES),
    "Find Missing",
    "Claim Missing",
    "Compose Alert",
    "Send Telegram (Missing)",
    "Classify Alert",
    "Record Missing",
    "Fail On Unsent",
)
branch(m_conn, "Send Telegram (Missing)", 1, "Send Slack (Missing)")
branch(m_conn, "Send Slack (Missing)", 0, "Classify Alert")
branch(m_conn, "Send Slack (Missing)", 1, "Classify Alert")

for fname, wf in (
    (
        "drive-briefing-rounds.json",
        flow("DriveBriefRound1", "Drive Briefing: Rounds", w_nodes, w_conn),
    ),
    (
        "drive-briefing-missing.json",
        flow("DriveBriefMiss01", "Drive Briefing: Missing Rounds", m_nodes, m_conn)
        # A Telegram that hangs may take 300 s, and Slack comes after it. The ledger
        # gives a run up after 600 s.
        | {"settings": SETTINGS | {"executionTimeout": 590}},
    ),
):
    (OUT / fname).write_text(
        json.dumps(wf, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
print("written", OUT)
