---
title: "Exam App Official Source Register"
version: 0.1.0
type: reference/research
status: draft
owner: '@buenhyden'
document_scope:
  subject: Exam App Official Source Register
  layer: reference
updated: '2026-11-29'
layer: references
artifact_id: RES-0097-m0002
parent_ids:
- RES-0097
created: '2026-11-29'
---

# Exam App Official Source Register

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the research payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Question and Scope

##### Question

D13-T02: which official national and local civil-service exam sources
(past questions, provisional and final answers, appeals and corrections,
schedules, statistics, enforcement-date law) can the exam app adopt, under
which rights, formats, costs, update cycles and limits, and how must the
data contract handle correction, removal, duplicates and schema change?

##### Scope

Read on 2026-11-29: the official pages listed below, opened one by one.
Not done: no file or ZIP was downloaded, no row was counted from a real
file, no API key was requested and no authenticated call was made, and no
provider was contacted. A figure below is what the page states, not a
measured value. Facts are marked C (confirmed on the page) or NC (not
confirmed). National and local sources were researched separately; a
national finding is not applied to local exams unless the page says so.

#### Sources

##### Primary Sources

- [data.go.kr 15168062 `인사혁신처_공무원시험 기출문제`(Ai `학습용`)](https://www.data.go.kr/data/15168062/fileData.do)
- [`인사혁신처 공무원시험 기출문제`(AI `학습용`) posting](https://www.mpm.go.kr/mpm/info/infoJobs/jobsBoard/?boardId=bbs_0000000000000118&cntId=94&mode=view)
- [`국가공무원 채용시스템 문제/정답 안내`](https://gongmuwon.gosi.kr/oprut/EvmArPrblmCransGdLst.do)
  and its [`정답 이의제기` page](https://gongmuwon.gosi.kr/oprut/EvmArCransObjcRaisLst.do)
- [`지방자치단체 인터넷원서 접수센터 시험문제 및 정답`](https://local.gosi.go.kr/klid/sihum/exampaper.do)
  and its [notice board](https://local.gosi.go.kr/klid/gosi/gosi.do)
- [data.go.kr 15139459 `행정안전부_지방자치단체 공무원 시험통계`](https://www.data.go.kr/data/15139459/fileData.do)
- [`국가법령정보 공동활용 시행일 법령 본문` API](https://open.law.go.kr/LSO/openApi/guideResult.do?htmlName=lsEfYdInfoGuide)
- `인사혁신처` press releases on
  [2027 schedule and `한국사` substitution (cntId=4360)](https://www.mpm.go.kr/mpm/comm/newsPress/newsPressRelease/?cntId=4360&mode=view),
  [`한국사` substitution from 2027 (cntId=4195)](https://www.mpm.go.kr/mpm/comm/newsPress/newsPressRelease/?cntId=4195&mode=view),
  [25 questions per subject from 2027 (cntId=4086)](https://www.mpm.go.kr/mpm/comm/newsPress/newsPressRelease/?cntId=4086&mode=view),
  [`9급 출제기조 전환` (cntId=3753)](https://www.mpm.go.kr/mpm/comm/newsPress/newsPressRelease/?cntId=3753&mode=view)
  and the [`9급` subject page](https://www.mpm.go.kr/mpm/info/fair/recruit/recruit01/recruit01_04/recruit01_04_01/)
- [gongmuwon.gosi.kr home notice](https://gongmuwon.gosi.kr/oprut/indexMain.do):
  `사이버국가고시센터` service ended on 2026-04-30.
- [WCAG 2 Overview](https://www.w3.org/WAI/standards-guidelines/wcag/) and
  the [Seoul city accessibility page](https://news.seoul.go.kr/gov/archives/47485) citing KWCAG 2.2.

##### Versions and Dates

| Source ID | Source | Version | Checked At | Finding | Application | Limits |
| --- | --- | --- | --- | --- | --- | --- |
| RES-0097-m0002-S1 | data.go.kr 15168062 | `등록·수정` 2026-09-28 | 2026-11-29 | `인사혁신처 데이터정보담당관실`; CSV/JSON file data; `무료`; "`이용허락범위 제한 없음`"; `수시`, "`1회성 데이터`"; no API linked (C) | SRC-01 candidate | Page states both "2000~2023, `약` 5,000 `문항`" and metadata 2005-01 to 2026-09 (C); no `공공누리` type |
| RES-0097-m0002-S2 | mpm.go.kr `기출`(AI `학습용`) posting | posted 2026-09-28 | 2026-11-29 | Exams set 2005 to 2026; tables `시험` 225, `과목` 312, `시험과목` 6,137, `문항` 131,812, `정답` 131,166, `중복그룹` 67,445, `이미지` 31,748, `수식` 81,461, `제외문항` 8,233, `통합문항` 65,457; keys `시험ID`, `과목코드`, `과목행ID`, `문항ID`, `중복그룹→대표문항ID`; original answer ZIP for checking; error-free conversions released first; figure crops may be off (C) | SRC-01 data contract and quality plan | No `해설` listed; answer state (`가안` or `최종`) of `정답` not stated; licence not stated on the post (NC) |
| RES-0097-m0002-S3 | gongmuwon.gosi.kr `문제/정답` | none | 2026-11-29 | "`문제 및 정답가안 공개` / `정답 이의제기 안내`" then "`최종정답 공개`", also for `지방 7급` (posted 2026-10-31 and 2026-11-09); appeal board by `연도/시험/과목/책형/문항` (C) | SRC-02 answer-state source | Footer "All rights reserved" only; formats, appeal eligibility and deadlines NC |
| RES-0097-m0002-S4 | local.gosi.go.kr `시험문제 및 정답` | none | 2026-11-29 | KLID board, 17 posts 2022 to 2026; Seoul posts its own `정답가안` and `최종정답`; `대구` "`자체출제과목 정답공개`"; no appeal menu (C) | SRC-03 local answer source | "© KLID All Rights Reserved" only; attachments not read; who sets each paper only indirectly shown |
| RES-0097-m0002-S5 | data.go.kr 15139459 | `등록` 2024-11-26, `수정` 2026-01-09 | 2026-11-29 | `행정안전부 지방인사제도과`; `7급/9급 필기 응시율·합격선` XLSX; `공공누리 제4유형` (`출처표시`, `상업적 이용금지`, `변경금지`); `무료`; `수시` (C) | SRC-04 statistics, display only | No API; Type 4 bars commercial use and modification |
| RES-0097-m0002-S6 | open.law.go.kr eflaw guide | none | 2026-11-29 | `lawService.do?target=eflaw`; `OC` key required; ID returns current text, MST (lsi_seq) with `efYd` selects a version; `JO` six-digit article; XML, JSON, HTML, MD (C) | SRC-05 law link | Terms, cost and rate limits not read (NC); page inconsistent on `type`; `efYd` format inferred from samples |
| RES-0097-m0002-S7 | mpm.go.kr press releases and `9급` page | 2023-11-20 to 2026-11-05 | 2026-11-29 | `9급`: `국어·영어·한국사` + 2 `전문과목`; `한국사` replaced by `한국사능력검정 3급 이상` from 2027; 25 questions per subject from 2027; `9급 국어·영어 출제기조 전환` from 2025; `7급 1차` uses PSAT `기본` from 2027; 2027 `9급 필기` 3/27 (C) | Taxonomy and dated exam rules in m0001 | 2026 `공고문` body and `7급 한국사 2급` for 2027 NC |
| RES-0097-m0002-S8 | gongmuwon.gosi.kr home notice | 2026-04-27 | 2026-11-29 | `사이버국가고시센터` (`www.gosi.kr`) ended 2026-04-30 (C) | Do not register `www.gosi.kr` as a source | Where its content moved NC |
| RES-0097-m0002-S9 | local.gosi.go.kr notice board | 2026-11-26 post | 2026-11-29 | "`2027년도 지방공무원 공개경쟁 임용시험 일정`" posted (C) | SRC-06 schedule source | Post body not read; no schedule API found for national or local exams (NC) |

#### Analysis

##### Findings

###### Source register

| ID | Level | Source and provider | Content | Format and access | Rights | Update and correction path | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- |
| SRC-01 | National (`인사혁신처-set` papers, including local `9급` papers it set) | data.go.kr 15168062 and mpm.go.kr posting; `인사혁신처 데이터정보담당관` | Questions, answers, images, formulas, duplicate groups, excluded items; no `해설` | File data: CSV/JSON, ZIP (question files, original answer files); no API | data.go.kr: "`제한 없음`"; post: none stated; third-party passages and images unknown | `수시` / one-off; correction notice path unknown | ADOPT_CANDIDATE: blocked for publication until OPEN-01 and OPEN-02 close |
| SRC-02 | National and local `7급` answers (`인사혁신처`) | gongmuwon.gosi.kr `문제/정답`, `이의제기` | Per exam `정답가안`, appeal notice, `최종정답` | Web posts with attachments; no API | "All rights reserved"; no reuse licence | Post sequence `가안` → `이의제기` → `최종정답` | REFERENCE_ONLY: answer-state check and link-out; attachments not redistributed |
| SRC-03 | Local (KLID board; Seoul and city-set subjects) | local.gosi.go.kr `시험문제 및 정답` | Local `정답가안`, `최종정답`, self-set subject answers | Web posts with attachments; no API | "© KLID All Rights Reserved" | Per post; no appeal menu on the board | REFERENCE_ONLY until each issuer's terms are read (OPEN-03) |
| SRC-04 | Local statistics | data.go.kr 15139459; `행정안전부` | `7급/9급 필기 응시율`, `합격선` | XLSX file data | `공공누리 제4유형` | `수시` | DISPLAY_ONLY with attribution, unchanged, non-commercial |
| SRC-05 | Law (national) | open.law.go.kr eflaw | Law text by version and enforcement date | Callable API, `OC` key | Terms not read | Per law version (MST) | ADOPT_CANDIDATE for law links; key, budget and terms open (OPEN-06) |
| SRC-06 | Schedules | mpm.go.kr press releases (national), local.gosi.go.kr notices (local) | Yearly exam dates; detailed `공고` in January via `전자관보`, mpm.go.kr, gongmuwon.gosi.kr | PDF/HWPX attachments, web posts; no API | No `공공누리` type shown | Yearly; changes by a new notice | REFERENCE_ONLY: dates entered by an operator with the notice link |
| SRC-07 | Accessibility | W3C WCAG 2.2; KWCAG 2.2 | Success criteria | Web standard | W3C document licence | Versioned | ADOPT as the acceptance basis (m0003) |
| SRC-X1 | National | `www.gosi.kr` | none | Service ended 2026-04-30 | none | none | BLOCKED: retired site |
| SRC-X2 | Local | `gosi.seoul.go.kr` | none | TLS certificate covers only local.gosi.go.kr; Seoul content found on local.gosi.go.kr | none | none | BLOCKED: unreachable; use SRC-03 |

Every source row in the product keeps these fields: level (national or
local), administering and answer-issuing body, provider, official URL,
dataset or notice identifier, whether it holds question text, answers and
explanations, exam type, series, grade, subject, year and booklet, release
version and checked-at time, licence and attribution, third-party content
rights, personal data, format and schema, API auth, rate limit and cost,
correction and removal notice path, method of checking against the
original, and the adoption decision with its reason. No API key or source
credential is stored in documents.

###### Data contract for SRC-01

| Entity | Key | Rule |
| --- | --- | --- |
| `exam` | `시험ID` | One exam session (year, exam type, grade, stage) |
| `subject` | `과목코드` | Shared subject code |
| `exam_subject` | `과목행ID` | One subject of one exam in one booklet (`책형`); foreign keys `시험ID` and `과목코드` |
| `question` | `문항ID` | Belongs to one `exam_subject`; item number unique within it |
| `answer` | `문항ID` + answer key version | One row per answer key version; `state` is `provisional`, `final` or `corrected` |
| `duplicate_group` | `중복그룹` → `대표문항ID` | Same item across booklets or reuse; grading and statistics count the representative once |
| `asset` | image or formula path | PNG/SVG image or LaTeX formula linked to a question |
| `excluded_item` | `문항ID` | Listed parse failure; never published, kept for counting |

###### Quality plan before publication

1. Key checks: every foreign key resolves, no duplicate `문항ID`, every
   published question has exactly one answer per answer key version.
2. Missing data: questions without an answer, answers without a question,
   and items in `제외문항` are counted and reported per exam and subject.
3. Booklet mapping: each `책형` of one exam has the same item set by
   duplicate group; a mismatch blocks that exam.
4. Rendering: a sample per exam renders images and formulas; a figure whose
   crop boundary is wrong is quarantined (the posting warns of this).
5. Original comparison: answers are compared with the original answer ZIP
   and, for recent exams, with the `최종정답` post on SRC-02 or SRC-03.
6. Scale conflict: the stated scales (about 5,000 items, 2000 to 2023 on
   data.go.kr; 131,812 items, 2005 to 2026 on mpm.go.kr) are recorded as a
   conflict; the release file actually downloaded is the reference and its
   counts replace both statements.

###### Answer, law and generated-content rules

- Answer states are kept separate: `provisional` (`정답가안`), `final`
  (`최종정답`) and `corrected` (a later official correction). Only `final` or
  `corrected` answers grade diagnosis and mock exams. A change regrades the
  affected attempts and recomputes reviews, recommendations and statistics,
  keeps the old result in history, and notifies the affected users.
- Law links store the law ID, MST (version), enforcement date and article
  (`JO`). The answer is judged by the law in force on the exam date; a
  current-law note is shown separately when the law has changed since.
- Exam rules that changed by year (`한국사` replaced from 2027, 25 questions per
  subject from 2027, `9급 국어·영어` style change from 2025, `7급` PSAT) are stored
  as dated rules, so a past paper is shown under the rules of its year.
- Generated questions or explanations are labelled as generated, never
  marked as official, never used to set an answer without an official
  source, and never published before human review. The app makes no pass or
  score-improvement guarantee.

###### Stop, quarantine and recovery

| Trigger | Action | Recovery |
| --- | --- | --- |
| Source withdrawn or access stopped | Stop collection for that source; keep the last checked release | Resume only after the source is back and re-checked |
| Schema change in a new release | The new release goes to quarantine; nothing is published | Map the new schema, rerun the quality plan, publish as a new `data_version` |
| Wrong answer found | Mark the item `under_review` and remove it from grading | Publish the corrected answer version and regrade |
| Rights withdrawn or unclear | Unpublish the affected items | Republish only after the rights are confirmed |
| Reprocessing | Idempotent by source, release version and item key | A rerun of the same release changes nothing |

##### Alternatives

- Scraping gongmuwon.gosi.kr or local.gosi.go.kr attachments as the main
  question source: rejected; both carry only "All rights reserved", and
  SRC-01 is the structured release of the same papers with a stated licence.
- Using the data.go.kr statement "`제한 없음`" as the final rights answer: not
  adopted alone; the posting states no licence and neither page covers
  third-party passages (OPEN-01, OPEN-02).

#### Application and Limits

##### Design Implications

- The product's ingestion design ([RES-0097-m0004](m0004-architecture-and-work-plan.md))
  implements SRC-01 as file ingestion, SRC-05 as an API adapter, and SRC-02,
  SRC-03 and SRC-06 as operator-entered references with links.
- The answer-state and regrading rules are acceptance scenario S7 in
  [RES-0097-m0003](m0003-daily-learning-flow.md).
- SRC-04 is excluded from any commercial build.

##### Unverified Conditions

- Real file contents, row counts and accuracy of SRC-01 (no download).
- Whether SRC-01 answers are `가안` or `최종정답`; whether any `해설` exists.
- Rights in third-party passages and images inside past papers.
- Appeal eligibility, deadlines and login on gongmuwon.gosi.kr; whether
  local appeals use only that site.
- The legal basis and current status of `인사혁신처` setting local papers by
  delegation (secondary news sources only).
- open.law.go.kr terms, cost and rate limits; any key approval.
- The KWCAG 2.2 standard text and its standard number.
- Any schedule API; the body of the 2027 local schedule post.
- The content of the unavailable share page (D13-R06).

## 적용과 확인

### 적용 방법

Use the procedures or reading order stated in the role payload.

### 확인 기준

Apply only this document's stated checks and limits; execution, verification and acceptance remain separate.

## 관계와 출처

### 관련 문서

The role payload retains the current owner and dependency references.

### 외부 근거

External basis and its limits remain those stated in the role payload; a citation grants no authority.
