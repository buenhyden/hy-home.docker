---
title: "Exam App Daily Learning Flow"
version: 0.1.0
type: reference/research
status: draft
owner: '@buenhyden'
document_scope:
  subject: Exam App Daily Learning Flow
  layer: reference
updated: '2026-11-29'
layer: references
artifact_id: RES-0097-m0003
parent_ids:
- RES-0097
created: '2026-11-29'
---

# Exam App Daily Learning Flow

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

D13-T03: what single-user daily flow must the minimum viable product (MVP)
deliver, from diagnosis through the daily plan, concept recall, questions,
wrong-answer and spaced review, mock exam, and outcome and recovery, and
which screens, states, events and acceptance scenarios does each step need?

##### Scope

Read: the D13 prompt and its preserved requirements EXT-02 and H-제약-11/12,
the official sources D13-R03, D13-R04 and D13-R05 (recorded in
[RES-0097-m0002](m0002-official-source-register.md)), and the requirement
table in [RES-0097-m0001](m0001-scope-and-requirements.md). Out of scope:
screen visuals, copywriting, app code, and any measured learning effect. The
flow is one user's day, not a list of separate features (EXT-02).

#### Sources

##### Primary Sources

- D13 prompt sections 2, 4 and 5 and the crosswalk rows EXT-02, H-제약-11 and
  H-제약-12 of the v10 package (2026-11-29).
- [국가공무원 채용시스템 문제와 정답 안내](https://gongmuwon.gosi.kr/oprut/EvmArPrblmCransGdLst.do):
  provisional answers (정답가안), appeals and final answers are separate posts.
- [국가법령정보 공동활용 시행일 법령 본문 API](https://open.law.go.kr/LSO/openApi/guideResult.do?htmlName=lsEfYdInfoGuide):
  law text can be read for a given enforcement date.
- [WCAG 2 Overview](https://www.w3.org/WAI/standards-guidelines/wcag/):
  WCAG 2.0, 2.1 and 2.2 and their success criteria.

##### Versions and Dates

| Source ID | Source | Version | Checked At | Finding | Application | Limits |
| --- | --- | --- | --- | --- | --- | --- |
| RES-0097-m0003-S1 | D13 prompt, v10 package | v10, 2026-11-29 | 2026-11-29 | The MVP is one user's whole daily flow; recommendation reason, evidence, user adjustment, rejection and correction are required | Flow steps and the recommendation contract below | The unavailable share page (D13-R06) may hold more conditions |
| RES-0097-m0003-S2 | gongmuwon.gosi.kr answer list (D13-R03) | none | 2026-11-29 | 정답가안 with an appeal notice is posted first and 최종정답 later, for national and for local grade-7 exams | Answer state shown on every graded item; correction scenario S7 | Appeal eligibility and deadlines not confirmed |
| RES-0097-m0003-S3 | open.law.go.kr enforcement-date API guide (D13-R04) | none | 2026-11-29 | MST with `efYd` selects a law version by enforcement date; ID returns the current text | Explanations show the law as of the exam date next to the current law | No authenticated call was made |
| RES-0097-m0003-S4 | W3C WCAG 2 Overview (D13-R05) | WCAG 2.2, page updated 2026-09-17 | 2026-11-29 | WCAG 2.2 (2023-10-05, updated 2024-12-12) is the latest 2.x version | Accessibility rows below target WCAG 2.2 level AA | Overview only; conformance is tested at implementation |

#### Analysis

##### Findings

###### Daily flow

| Step | Screen | User action | System state and events | Step succeeds when |
| --- | --- | --- | --- | --- |
| F1 Onboarding | Exam target | Picks exam type (national or local), grade, series (직렬), subjects and exam date; may skip any | `profile.created`; the exam date links to an official schedule entry or stays `user_entered` | A profile exists with at least one subject; nothing outside the minimum data set is asked |
| F2 Diagnosis | Diagnostic set | Answers a short set per subject drawn only from official items with a final answer | `diagnosis.completed` with per-subject and per-topic accuracy | Each chosen subject has a starting level, or is marked `not_diagnosed` when the user skips |
| F3 Daily plan | Today | Sees today's items with the reason for each; changes the daily load, swaps or rejects an item | `plan.generated`, `plan.adjusted`, `recommendation.rejected` with the user's reason | The plan fits the user's daily load and every item shows its reason and evidence |
| F4 Concept recall | Concept card | Reads a short concept, answers a recall prompt, rates confidence | `recall.answered` | The answer and confidence are stored; low confidence schedules a review |
| F5 Questions | Question | Answers official past questions by subject and topic; sees the answer state and the source | `attempt.recorded` with item, answer key version and time spent | Grading uses the answer key version in force and shows provisional, final or corrected |
| F6 Wrong answers and review | Review queue | Reviews wrong and low-confidence items on their due date | `review.scheduled`, `review.completed` | A missed item comes back on its next interval until it is answered correctly on the last interval |
| F7 Mock exam | Mock exam | Sits a timed full set from one past exam session and booklet; may pause or extend the timer | `mock.started`, `mock.submitted` | The score uses that booklet's answer key; the timer can be extended or turned off |
| F8 Outcome | Progress | Sees accuracy by subject and topic, review backlog and plan adherence | `progress.viewed` | Figures come only from the user's own records; no pass prediction or score guarantee |
| F9 Recovery | Today, after a gap | Returns after missed days; chooses to catch up or reset | `plan.rebased` | Overdue reviews are capped per day and the plan restarts without losing history |

###### Recommendation contract

Each recommended item carries: the reason (for example "missed twice",
"due for review", "weak topic in diagnosis"), the evidence (the attempts or
diagnosis it rests on), the exam session, the law as of that exam's date
when the item depends on law, and the answer key version. The user can
change the daily load, swap an item, or reject it with a reason. A rejected
reason feeds the next plan. When an answer key or law link changes, the
affected recommendations are withdrawn and the user sees why (scenario S7).

###### Spaced review rule for the MVP

The MVP uses a fixed interval ladder (1, 3, 7, 14 and 30 days). A wrong
answer returns the item to the first step and a correct answer moves it one
step up. This is a design choice, not an externally verified method; the
ladder values are an open decision (RES-0097-m0001, OPEN-04).

###### Scenarios

| ID | Scenario | Expected behaviour | Accepted when |
| --- | --- | --- | --- |
| S1 | Normal day | The plan loads, items are answered, reviews are scheduled | Every event in the flow table is recorded once |
| S2 | Empty result | A subject has no published item with a final answer | The plan says so and offers other subjects; provisional or generated items are never shown as official |
| S3 | Slow or failed load | The question service does not answer in time | A retry is offered, finished answers are kept, no duplicate attempt is stored on retry |
| S4 | Permission error | The session expired or the user opens another user's record | The user is asked to sign in again; another user's record is never shown |
| S5 | Offline | The connection drops mid-session | Answers given offline are queued and sent once on reconnect; if the app cannot queue, it says the answer was not saved |
| S6 | Resume | The user leaves mid-mock exam and returns | The mock exam resumes with the remaining time and given answers, or the user can discard it |
| S7 | Answer correction | A final answer differs from the provisional one, or a later correction is published | Affected attempts are regraded, reviews and recommendations are recomputed, the user is told which items changed and why, the old result stays in history |
| S8 | Exam date change | The official schedule changes the exam date | The plan horizon is recomputed and the user is notified once |
| S9 | Notification opt-out | The user turns notifications off | No further reminder is sent; the plan keeps working |
| S10 | Data export and deletion | The user asks to export or delete their data | Export returns the user's records; deletion removes them and the account and is confirmed |

###### Accessibility acceptance (WCAG 2.2 level AA)

| Area | Success criterion | Acceptance check |
| --- | --- | --- |
| Keyboard | 2.1.1 Keyboard, 2.1.2 No Keyboard Trap | Every step F1 to F9 can be finished with the keyboard alone |
| Focus | 2.4.3 Focus Order, 2.4.7 Focus Visible, 2.4.11 Focus Not Obscured (Minimum) | Focus moves in reading order and stays visible, including next to the mock exam timer |
| Names | 4.1.2 Name, Role, Value | Choices, timer and review controls have names a screen reader announces |
| Status | 4.1.3 Status Messages | Saved, offline, regraded and error states are announced without moving focus |
| Colour | 1.4.1 Use of Color, 1.4.3 Contrast (Minimum) | Correct and wrong answers are marked by text or icon as well as colour |
| Errors | 3.3.1 Error Identification, 3.3.3 Error Suggestion | A failed save or input error names the problem and how to recover |
| Time | 2.2.1 Timing Adjustable | The mock exam timer can be turned off, adjusted or extended |
| Formulas and images | 1.1.1 Non-text Content | Question images and formulas have a text alternative, or the item is marked as not yet accessible |

Korean public-sector services also cite KWCAG 2.2 (한국형 웹 콘텐츠 접근성
지침 2.2, 2022-12-28), which a Seoul city page confirms; the TTA standard
text was not read, so its mapping to the rows above is open (OPEN-05).

###### Privacy and outcomes

The MVP keeps the minimum data: an account identifier, the exam target,
attempts, reviews, plans and notification consent. It asks for no national
ID, phone number or real name. Notifications need opt-in and can be turned
off. Outcomes are plan adherence (finished items over planned items), review
retention (share of due reviews answered correctly) and accuracy by subject
and topic over time. The app makes no pass prediction, score guarantee or
cut-off claim.

##### Alternatives

- Adaptive scheduling such as SM-2 or FSRS instead of the fixed ladder:
  compared from design knowledge only, not from opened sources. The fixed
  ladder is chosen for the MVP because the user can see why an item is due
  and it is easy to test; an adaptive scheduler is a later change behind the
  same review interface.
- AI-generated practice items in the MVP: not adopted. Generated items and
  explanations need separate labels and review (RES-0097-m0002); the MVP uses
  only official items with a final answer.

#### Application and Limits

##### Design Implications

- The follow-up product Spec takes F1 to F9 as one end-to-end acceptance
  journey and S1 to S10 as its scenario set
  ([RES-0097-m0004](m0004-architecture-and-work-plan.md), work items D13-W05
  and D13-W06).
- Every graded view shows the answer state; every law-dependent explanation
  shows the law as of the exam date and the current law separately.
- The accessibility table is the acceptance list for the product's screens.

##### Unverified Conditions

- No user research, learning-effect measurement or usability test was run.
- The interval ladder, daily load limits and catch-up caps are not set from
  evidence; they are open decisions.
- The Personal Information Protection Act and notification consent rules
  were not read for this member; the product's privacy review must confirm
  them.
- WCAG conformance is a target, not a result.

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
