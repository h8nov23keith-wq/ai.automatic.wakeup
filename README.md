# 商談戦略アナリスト Automation API

ChatGPT Custom GPTのActionsから案件情報を受け取り、Codex CLIでWord/PPTを生成するAPIです。

## ローカル起動

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn automation_app.main:app --reload
```

まず疎通だけ見る場合は `.env` で `CODEX_ENABLED=false` にしてください。Codexが未設定でも、内蔵生成器でWord/PPTを作成します。

## ChatGPT Actions

1. Renderへデプロイする。
2. `docs/openapi.yaml` の `servers.url` をRender URLへ変更する。
3. Custom GPT「商談戦略アナリスト」のActionsへOpenAPI schemaを登録する。
4. AuthenticationはAPI Key、Header名は `X-API-Key`、値は `APP_API_KEY` と同じものにする。
5. GPT Instructionsには `docs/custom-gpt-instructions.md` を貼り付ける。

詳しい再連携手順は `docs/gpts-action-setup-checklist.md` を確認してください。

## Render環境変数

- `APP_API_KEY`: ChatGPT Actionsから渡すAPIキー。
- `OPENAI_API_KEY`: Codex CLIがOpenAI API認証で使うキー。Render上でCodex CLIがAPIキーを読む前提です。
- `CODEX_ENABLED`: `true` でCodex CLI実行、`false` で内蔵生成器のみ。
- `PUBLIC_BASE_URL`: Renderの公開URL。今回のURLは `https://ai-automatic-wakeup.onrender.com`

## API

```bash
curl -X POST http://localhost:8000/cases \
  -H "Content-Type: application/json" \
  -H "X-API-Key: change-me" \
  -d '{
    "case_name": "テスト案件",
    "customer_name": "山田様",
    "product_or_service": "GRAND LIFE",
    "appointment_goal": "初回アポイントで平屋希望と土地条件を確認する",
    "current_situation": "資料請求済み",
    "customer_issues": "平屋に興味はあるが土地に合うか不明"
  }'
```

返却された `job_id` を使って状態確認します。

```bash
curl -H "X-API-Key: change-me" http://localhost:8000/jobs/<job_id>
```

ジョブが完了すると、レスポンスに `word_url` と `ppt_url` が入ります。`PUBLIC_BASE_URL` が未設定の場合はURLが空になるため、Renderでは必ず設定してください。

## GPTs ActionのURLインポート

Renderへ再デプロイ後、Custom GPTのActions画面で `URL からインポートする` に以下を入力できます。

```text
https://ai-automatic-wakeup.onrender.com/openapi-actions.yaml
```
