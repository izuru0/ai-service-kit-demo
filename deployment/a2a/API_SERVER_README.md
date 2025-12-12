# A2A API Server

A2AエージェントをラップしてREST API経由で呼び出し可能にするAPIサーバーです。Eclipse Dataspace Connector (EDC)と統合し、データスペース環境でのエージェント通信を実現します。

## 概要

このAPIサーバーは、A2Aエージェントの機能をREST APIとして公開します。EDCを経由したセキュアなエージェント通信と、直接通信の両方をサポートします。

### 主な機能

1. **エージェントカード取得** - パブリックまたは認証付き拡張カードの取得
2. **メッセージ送信** - エージェントへのメッセージ送信と応答受信
3. **EDC統合** - Eclipse Dataspace Connector経由のセキュアな通信
4. **認証サポート** - 拡張カード/スキル用の認証ヘッダーサポート

## アーキテクチャ

```
[クライアント] --> [API Server (port 8000)] --> [EDC Data Plane] --> [A2A Agent (port 9999)]
                     (FastAPI)                     (Alice EDC)         (A2AStarletteApplication)
```

## セットアップ

### 前提条件

```bash
# プロジェクトディレクトリに移動
cd ~/tutorial-resources/a2a

# 仮想環境を作成・アクティベート
python3 -m venv .venv
source .venv/bin/activate

# 依存関係をインストール
pip install -r requirements.txt
```

### Kubernetes環境へのデプロイ

```bash
# Terraformでデプロイ (推奨)
cd ~/tutorial-resources/mxd
terraform init
terraform apply

# デプロイ確認
kubectl get pods -n mxd | grep helloworld
```

## 使い方

### 1. エージェントカード取得

```bash
curl -X POST http://localhost:8000/agent/card \
  -H "Content-Type: application/json" \
  -d '{
    "agent_base_url": "http://helloworld-agent.mxd.svc.cluster.local:9999",
    "use_extended_card": false
  }'
```

### 2. 直接メッセージ送信 (EDC経由なし)

```bash
curl -X POST http://localhost:8000/agent/message \
  -H "Content-Type: application/json" \
  -d '{
    "message": {
      "role": "user",
      "parts": [
        {
          "kind": "text",
          "text": "Hello!"
        }
      ]
    },
    "agent_base_url": "http://helloworld-agent.mxd.svc.cluster.local:9999",
    "use_extended_card": false
  }'
```

### 3. EDC経由でメッセージ送信

```bash
curl -X POST http://localhost:8000/agent/message \
  -H "Content-Type: application/json" \
  -d '{
    "auth": "dummy-auth-token",
    "provider_edc_endpoint": "http://alice-tractusx-connector-dataplane:8081/api/public",
    "agent_card_without_url": {
      "name": "Hello World Agent",
      "description": "Just a hello world agent",
      "version": "1.0.0",
      "default_input_modes": ["text"],
      "default_output_modes": ["text"],
      "capabilities": {"streaming": true},
      "skills": [
        {
          "id": "hello_world",
          "name": "Returns hello world",
          "description": "just returns hello world",
          "tags": ["hello world"],
          "examples": ["hi", "hello world"]
        }
      ]
    },
    "message": {
      "role": "user",
      "parts": [
        {
          "kind": "text",
          "text": "Hello!"
        }
      ]
    }
  }'
```

## APIエンドポイント

### GET /
ヘルスチェックエンドポイント

**レスポンス:**
```json
{
  "status": "running",
  "service": "A2A Agent API Server"
}
```

### POST /agent/card
エージェントカードを取得

**リクエストボディ:**
```json
{
  "agent_base_url": "http://helloworld-agent.mxd.svc.cluster.local:9999",
  "use_extended_card": false
}
```

**レスポンス:**
```json
{
  "name": "Hello World Agent",
  "description": "Just a hello world agent",
  "url": "http://helloworld-agent.mxd.svc.cluster.local:9999/",
  "version": "1.0.0",
  "default_input_modes": ["text"],
  "default_output_modes": ["text"],
  "capabilities": {
    "streaming": true
  },
  "skills": [
    {
      "id": "hello_world",
      "name": "Returns hello world",
      "description": "just returns hello world",
      "tags": ["hello world"],
      "examples": ["hi", "hello world"]
    }
  ],
  "supports_authenticated_extended_card": true
}
```

### POST /agent/message
エージェントにメッセージを送信 (直接またはEDC経由)

**リクエストボディ (直接通信):**
```json
{
  "message": {
    "role": "user",
    "parts": [
      {
        "kind": "text",
        "text": "Hello!"
      }
    ]
  },
  "agent_base_url": "http://helloworld-agent.mxd.svc.cluster.local:9999",
  "use_extended_card": false
}
```

**リクエストボディ (EDC経由):**
```json
{
  "auth": "dummy-auth-token",
  "provider_edc_endpoint": "http://alice-tractusx-connector-dataplane:8081/api/public",
  "agent_card_without_url": {
    "name": "Hello World Agent",
    "description": "Just a hello world agent",
    "version": "1.0.0",
    "default_input_modes": ["text"],
    "default_output_modes": ["text"],
    "capabilities": {"streaming": true},
    "skills": [...]
  },
  "message": {
    "role": "user",
    "parts": [
      {
        "kind": "text",
        "text": "Hello!"
      }
    ]
  }
}
```

**レスポンス:**
```json
{
  "jsonrpc": "2.0",
  "id": "...",
  "result": {
    "message": {
      "role": "agent",
      "parts": [
        {
          "kind": "text",
          "text": "Hello World from A2A Agent!"
        }
      ],
      "messageId": "..."
    }
  }
}
```

## ファイル構成

- `api_server.py` - APIサーバーのメイン実装
- `__main__.py` - Hello World A2Aエージェント
- `agent_executor.py` - エージェントのビジネスロジック
- `Dockerfile.api` - APIサーバー用Dockerイメージ
- `Dockerfile.agent` - エージェント用Dockerイメージ
- `requirements.txt` - Python依存関係
- `pyproject.toml` - プロジェクト設定

## トラブルシューティング

### ポートが既に使用されている

```bash
# ポート8000を使用しているプロセスを確認
lsof -i :8000

# プロセスを終了
kill -9 <PID>
```

### 接続エラー

- A2Aエージェント (port 9999) が起動していることを確認
- APIサーバー (port 8000) が起動していることを確認
- Kubernetes Service名が正しいことを確認

```bash
# Podの状態確認
kubectl get pods -n mxd | grep helloworld

# サービスの確認
kubectl get svc -n mxd | grep helloworld
```

### EDC統合のエラー

- EDCのAsset登録が正しいことを確認 (`edc:method`, `edc:proxyBody`が設定されているか)
- Transfer Processが完了していることを確認
- EDR (Endpoint Data Reference)が有効であることを確認

```bash
# Aliceのログを確認
kubectl logs -n mxd deployment/alice-tractusx-connector-dataplane -f

# ProviderのControl Planeログ
kubectl logs -n mxd deployment/alice-tractusx-connector-controlplane -f
```

### 依存関係エラー

```bash
# 仮想環境を再作成
deactivate
rm -rf .venv
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## カスタマイズ

### ポート番号を変更

`api_server.py` の最後の部分を編集:

```python
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8080)  # ポート番号を変更
```

### ログレベルを変更

```python
import logging
logging.basicConfig(level=logging.DEBUG)  # より詳細なログ
```

## 参考リンク

- [A2A SDK Documentation](https://github.com/google/a2a)
- [Eclipse Dataspace Connector](https://github.com/eclipse-tractusx/tractusx-edc)
- [Tractus-X MXD Tutorial](https://github.com/eclipse-tractusx/tutorial-resources)
