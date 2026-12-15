-- Daily infra status mail: the general-mail template and registration it needs
-- (SPEC-0276 TSK-0046). Run by the owner on the operating database, after
-- ../general-mail/ledger.sql, as the role that owns the general_mail schema.
-- No address is here: 'owner' and 'main' are the recipient and sender refs
-- the owner already entered for ops-notice. Re-running changes nothing.
-- A template version is never edited in place; a new text is a new version
-- and a new registration row, and the generator's version number moves with it.

INSERT INTO general_mail.template (template_id, template_version, subject_template, body_template, allowed_vars)
VALUES ('infra-status', 1,
  '[일일 상태] GitHub·Docker·Kubernetes | {{date}} KST · 이상 {{issues}}건',
  '{{body}}',
  '{date,issues,body}')
ON CONFLICT (template_id, template_version) DO NOTHING;

INSERT INTO general_mail.registration (producer_id, purpose, recipient_ref, sender_profile, template_id, template_version, enabled)
VALUES ('n8n-ops', 'infra-status', 'owner', 'main', 'infra-status', 1, true)
ON CONFLICT (producer_id, purpose, recipient_ref, sender_profile, template_id, template_version) DO NOTHING;
