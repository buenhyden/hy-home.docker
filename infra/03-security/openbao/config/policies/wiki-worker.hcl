# LLM Wiki worker (project hy-home-llm-wiki, SPEC-0274 TSK-0004): read-only on the
# exact KV v2 entries for indexing and migration. No list, no sibling, no
# Qdrant management key. Bound to an AppRole.

path "secret/data/projects/hy-home-llm-wiki/db-runtime" {
  capabilities = ["read"]
}

path "secret/data/projects/hy-home-llm-wiki/db-migrator" {
  capabilities = ["read"]
}

path "secret/data/projects/hy-home-llm-wiki/qdrant-collector" {
  capabilities = ["read"]
}

path "secret/metadata/projects/hy-home-llm-wiki/db-runtime" {
  capabilities = ["read"]
}

path "secret/metadata/projects/hy-home-llm-wiki/db-migrator" {
  capabilities = ["read"]
}

path "secret/metadata/projects/hy-home-llm-wiki/qdrant-collector" {
  capabilities = ["read"]
}
