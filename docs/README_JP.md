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
