# Hello World A2A Agent（日本語訳）

このドキュメントは、Agent-to-Agent (A2A) プロトコルを示す Hello World 例の説明です。
Provider Agent Server（ポート9999）と Consumer Client Server（ポート8000）を含みます。

## コンポーネント

- **Provider Agent Server** (`__main__.py`) - A2A プロトコルのエージェント（"Hello World" を返す）
- **Consumer Client Server** (`api_server.py`) - EDC 経由で A2A エージェントへアクセスするための REST API ラッパー
- **Agent Executor** (`agent_executor.py`) - プロバイダ側エージェントのコア実装

## アーキテクチャ

```
Client (Postman/curl)
    ↓ HTTP POST with EDR token
Consumer Client Server (port 8000)
    ↓ A2A JSON-RPC over HTTP
Provider EDC Data Plane
    ↓ Proxied request
Provider Agent Server (port 9999)
    ↓ Response
Client
```

## ローカル開発

### 1. Agent サーバを起動

```bash
cd ~/tutorial-resources/a2a
uv run .
```

Agent は `http://localhost:9999` で起動します。

### 2. API サーバを起動（任意）

```bash
cd ~/tutorial-resources/a2a
uv run api_server.py
```

Consumer Client Server は `http://localhost:8000` で起動します。

### 3. 直接接続のテスト（EDC を介さない）

- Agent Card（エージェント情報）取得のテスト

```bash
curl http://localhost:9999/.well-known/agent-card.json | jq .
```

- メッセージ送信のテスト（例）

```bash
curl -X POST http://localhost:8000/agent/message \
  -H "Content-Type: application/json" \
  -d '{
    "auth": "",
    "provider_edc_endpoint": "http://localhost:9999",
    "agent_card_without_url": "{\"name\":\"Hello World Agent\",\"description\":\"Just a hello world agent\",\"version\":\"1.0.0\",\"defaultInputModes\":[\"text\"],\"defaultOutputModes\":[\"text\"],\"capabilities\":{\"streaming\":false},\"skills\":[{\"id\":\"hello_world\",\"name\":\"Returns hello world\",\"description\":\"just returns hello world\",\"tags\":[\"hello world\"],\"examples\":[\"hi\",\"hello world\"]}],\"supportsAuthenticatedExtendedCard\":false}",
    "message": "Hello!"
  }' | jq .
```

## コンテナイメージのビルド

### Agent サーバイメージ

```bash
cd ~/tutorial-resources/a2a
docker build -f Dockerfile.agent -t helloworld-agent:latest .
```

### API サーバイメージ

```bash
cd ~/tutorial-resources/a2a
docker build -f Dockerfile.api -t helloworld-api:latest .
```

> TIP: `podman` を使うことも可能です。

## Kubernetes（MXD）へデプロイ

### 前提

- MXD 環境（Alice と Bob の EDC）が稼働していること
- `mxd` という名前の kind クラスタがあること
- Terraform がインストール済みであること

### デプロイ手順（概要）

1. イメージを kind クラスタへロード

```bash
kind load docker-image --name mxd helloworld-agent:latest
kind load docker-image --name mxd helloworld-api:latest
```

2. Terraform 設定をコピー（README の例）

```bash
cp ~/tutorial-resources/a2a/helloworld.tf ~/tutorial-resources/mxd/
```

3. Terraform でデプロイ

```bash
cd ~/tutorial-resources/mxd
terraform init   # 初回のみ
terraform apply
```

4. デプロイ確認

```bash
kubectl get pods -n mxd | grep helloworld
kubectl get svc -n mxd | grep helloworld
```

### テスト（デプロイ後）

- Agent へ直接接続（Pod ネーム解決）

```bash
kubectl run -n mxd test-pod --image=curlimages/curl --rm -i --restart=Never -- \
  curl -s http://helloworld-agent:9999/.well-known/agent-card.json
```

- EDC 経由テスト（Ingress/port-forward を使う手順）

```bash
# 1. port-forward を開始
kubectl port-forward -n mxd svc/helloworld-api 8000:8000 --address 0.0.0.0 &

# 2. EDR トークン取得（MXD のワークフローに従う）
# 3. API へ送信
curl -X POST http://localhost:8000/agent/message \
  -H "Content-Type: application/json" \
  -d '{ ... }' | jq .

# 4. port-forward を停止
killall kubectl
```

## API エンドポイント

### Consumer Client Server (port 8000)

- `GET /` - ヘルスチェック
- `POST /agent/card` - Agent card を取得
- `POST /agent/message` - EDC 経由でエージェントへメッセージを送信

**/agent/message の要求ボディ**:

```json
{
  "auth": "string (EDR token)",
  "provider_edc_endpoint": "string (Provider EDC endpoint)",
  "agent_card_without_url": "string (Agent card JSON without url field)",
  "message": "string (Message to send)"
}
```

### Provider Agent Server (port 9999)

- `GET /.well-known/agent-card.json` - Agent card を取得
- `POST /` - A2A 用の JSON-RPC エンドポイント

## ファイル

- `agent_executor.py` - エージェントロジック
- `api_server.py` - EDC 統合用の REST API サーバ
- `__main__.py` - Agent サーバのエントリポイント
- `Dockerfile.agent`, `Dockerfile.api` - コンテナ化用 Dockerfile
- `helloworld.tf` - Kubernetes デプロイ用 Terraform 設定（mxd 配下に配置）

## トラブルシューティング

### ログ確認

```bash
# Agent ログ
kubectl logs -n mxd deployment/helloworld-agent --tail=100

# API ログ
kubectl logs -n mxd deployment/helloworld-api --tail=100

# リアルタイムで追う
kubectl logs -n mxd deployment/helloworld-api -f
```

### よくある問題

- **405 Method Not Allowed**: Agent へ間違った HTTP メソッドで送信している（POST 必須）。
- **400 Bad Request**: リクエストボディのバリデーション失敗。
  - `agent_card_without_url` は**文字列**である必要がある（JSON オブジェクトではなく、JSON をエスケープした文字列）。
  - `defaultInputModes`, `defaultOutputModes`, `skills` は配列であること。
- **401 Unauthorized**: EDR トークンの期限切れや無効。
- **500 Server Error**: EDC プロキシ設定の問題や内部のネットワークエラー。
  - EDC Asset に `edc:proxyBody: "true"` が設定されているかなどを確認。

## セキュリティ注意

サンプルコードは学習用です。外部のエージェントから受け取る AgentCard やメッセージは**信頼できない入力**として扱い、適切な検証・エスケープを必ず行ってください。
