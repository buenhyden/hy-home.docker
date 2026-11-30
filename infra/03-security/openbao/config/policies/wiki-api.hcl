# LLM Wiki API (project hy-home-llm-wiki, SPEC-0274 TSK-0004): read-only on the
# exact KV v2 entries it renders. No list, no sibling, no client token values;
# the API holds only the hashes it verifies against. Bound to an AppRole.

path "secret/data/projects/hy-home-llm-wiki/db-runtime" {
  capabilities = ["read"]
}

path "secret/data/projects/hy-home-llm-wiki/qdrant-reader" {
  capabilities = ["read"]
}

path "secret/data/projects/hy-home-llm-wiki/client-token-hashes" {
  capabilities = ["read"]
}

path "secret/metadata/projects/hy-home-llm-wiki/db-runtime" {
  capabilities = ["read"]
}

path "secret/metadata/projects/hy-home-llm-wiki/qdrant-reader" {
  capabilities = ["read"]
}

path "secret/metadata/projects/hy-home-llm-wiki/client-token-hashes" {
  capabilities = ["read"]
}
