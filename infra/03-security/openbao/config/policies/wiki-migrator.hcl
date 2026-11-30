# LLM Wiki migration job (project hy-home-llm-wiki, SPEC-0274 TSK-0004): read-only
# on the migrator credential only, for a short-lived AppRole used by the
# migration run; the long-running worker and API cannot read it.

path "secret/data/projects/hy-home-llm-wiki/db-migrator" {
  capabilities = ["read"]
}

path "secret/metadata/projects/hy-home-llm-wiki/db-migrator" {
  capabilities = ["read"]
}
