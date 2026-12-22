---
title: '{{TITLE}}'
version: 0.1.0
type: governance/rule
status: draft
owner: '{{OWNER}}'
document_scope:
  subject: '{{DOCUMENT_SUBJECT}}'
  layer: agent
updated: '{{UPDATED}}'
action: warn
enabled: true
event: '{{EVENT}}'
name: '{{NAME}}'
---

# {{TITLE}}

<!-- Author prompt: Replace every {{UPPER_SNAKE_CASE}} value and remove this comment before publishing. -->
<!-- Author prompt: Write body prose in English; keep headings, paths, identifiers, and commands unchanged. -->

## Purpose

<!-- Author prompt: Link the policy that owns this rule and name the test that covers it. State no owner here; the frontmatter carries it. -->

{{OWNING_POLICY_LINK_AND_TEST}}

## Scope

<!-- Author prompt: State the event and what the rule matches, then what it deliberately does not match. -->

{{RULE_NAME_EVENT_AND_MATCHING_SCOPE}}

## Rules

{{MESSAGE_SHOWN_WHEN_THE_RULE_FIRES}}

## Enforcement

<!-- Author prompt: Optional. Name the code that enforces the rule and what it cannot see. Remove this section when the frontmatter match is all there is. -->

{{ENFORCING_CODE_AND_LIMITS}}

## Exceptions

<!-- Author prompt: Optional. Name the approved alternative and who approves it. Remove this section when there is no exception. -->

{{APPROVED_ALTERNATIVE_AND_APPROVER}}
