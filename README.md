# MCP AuthZ Demo (Cerbos / OPA)

MCPサーバ（FastMCP, Python）の**ツール実行直前**に、Cerbos もしくは OPA へ照会して **allow/deny** を判定する最小デモです。  
判定材料は **「誰（principal）／どのクライアント（clientInfo）／どのツール（name）／どんな引数（args）」** の4点。

## リポジトリ構成

```
mcp-authz-demo/
├─ server/                 # FastMCPサーバ（Python）
│  ├─ app.py
│  ├─ requirements.txt
│  ├─ Dockerfile
│  └─ mcp.json.example    # Inspector/Claude用（stdio起動）
├─ cerbos/
│  ├─ policies/
│  │  └─ mcp_tool.yaml    # Cerbosのポリシー（RBAC+ABAC）
│  └─ cerbos.yaml
├─ opa/
│  ├─ policies/
│  │  └─ mcp.rego         # OPA/Regoのポリシー（RBAC+ABAC）
│  └─ data.json           # 参考データ（必要に応じて）
├─ scripts/
│  └─ curl_examples.sh    # Cerbos/OPAに対する動作確認用（任意）
└─ docker-compose.yml      # Cerbos/OPA を起動（MCPはローカル実行推奨）
```

> 📝 **注意**: MCPは通常 **stdio** でクライアントと接続します。  
> そのため **MCPサーバ（`server/app.py`）はローカル実行**し、Cerbos/OPA は Docker で起動する構成を推奨します。

## 前提

- Docker / Docker Compose
- Python 3.11+（ローカルで MCP サーバを動かす場合）

## クイックスタート

1) **Cerbos / OPAを起動**

```bash
docker compose up -d
```

- Cerbos: http://localhost:3592
- OPA:    http://localhost:8181

2) **Python依存を入れて MCP サーバ起動**

```bash
cd server
python -m venv .venv && source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

3) **Inspector などの MCP クライアントから接続**

- `server/mcp.json.example` を Inspector/Claude の設定にコピーして実行（stdio）。

## ポリシーを試す（allow/deny）

### OPA（Data API）

全deny（デフォルト）/ allow の確認：

```bash
# deny例
curl -sS http://localhost:8181/v1/data/mcp/authz/allow -H 'Content-Type: application/json' -d @- <<'JSON'
{ "input": {
  "principal": { "id": "user-123", "roles": ["dev"] },
  "client": { "name": "claude-desktop", "version": "1.12.3" },
  "tool": { "name": "aws.ec2.start_instances" },
  "args": { "region": "ap-northeast-1", "instance_ids": ["i-abc"] }
} }
JSON
```

### Cerbos（/api/check/resources）

```bash
curl -sS http://localhost:3592/api/check/resources -H 'Content-Type: application/json' -d @- <<'JSON'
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
```

`results[0].actions.invoke` が `EFFECT_ALLOW` なら許可です。

## 切替（Cerbos ↔ OPA）

MCPサーバの環境変数で切り替えます。

```bash
export AUTHZ_BACKEND=cerbos    # or opa
export CERBOS_URL=http://localhost:3592
export OPA_URL=http://localhost:8181
python server/app.py
```

## ライセンス

このサンプルは学習・検証目的で自由にご利用ください（必要に応じて適切なライセンスを付与してください）。
