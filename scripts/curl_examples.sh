#!/usr/bin/env bash
set -euo pipefail

echo "== OPA allow (expected true) =="
curl -sS http://localhost:8181/v1/data/mcp/authz/allow -H 'Content-Type: application/json' -d @- <<'JSON' | jq .
{ "input": {
  "principal": { "id": "user-123", "roles": ["dev"] },
  "client": { "name": "claude-desktop", "version": "1.12.3" },
  "tool": { "name": "aws.ec2.start_instances" },
  "args": { "region": "ap-northeast-1", "instance_ids": ["i-abc"] }
} }
JSON

echo "== OPA deny (DROP TABLE) =="
curl -sS http://localhost:8181/v1/data/mcp/authz/allow -H 'Content-Type: application/json' -d @- <<'JSON' | jq .
{ "input": {
  "principal": { "id": "user-123", "roles": ["dev"] },
  "client": { "name": "claude-desktop", "version": "1.12.3" },
  "tool": { "name": "search.docs" },
  "args": { "region": "ap-northeast-1", "query": "DROP TABLE users" }
} }
JSON

echo "== Cerbos check =="
curl -sS http://localhost:3592/api/check/resources -H 'Content-Type: application/json' -d @- | jq .
cat <<'JSON'
{
  "principal": { "id": "user-123", "roles": ["dev"] },
  "resources": [{
    "resource": {
      "kind": "mcp.tool",
      "attr": {
        "client": {"name":"claude-desktop","version":"1.12.3"},
        "tool": {"name":"aws.ec2.start_instances"},
        "args": {"region":"ap-northeast-1","instance_ids":["i-abc"]}
      }
    },
    "actions": ["invoke"]
  }]
}
JSON
