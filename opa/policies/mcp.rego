# opa/policies/mcp.rego
package mcp.authz

default allow = {"result": false, "reasons": ["default deny"]}

is_safe_query(q) {
  not re_match("(?i)drop\\s+table", q)
}

allow = {"result": true, "reasons": []} {
  input.principal.roles[_] == "dev"
  input.client.name == "claude-desktop" or input.client.name == "cursor"
  input.tool.name == "aws.ec2.start_instances" or input.tool.name == "search.docs"
  input.args.region == "ap-northeast-1"
  not input.args.query or is_safe_query(input.args.query)
}
