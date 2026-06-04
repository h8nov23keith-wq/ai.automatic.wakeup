# GPTs Actions 再連携チェックリスト

Custom GPT「商談戦略アナリスト」でCodex資料生成APIを呼ぶための確認手順。

## 1. Render側の確認

RenderのWeb Serviceが起動していることを確認する。

```text
https://<RenderのURL>/health
```

ブラウザで以下が表示されればOK。

```json
{"status":"ok"}
```

Render環境変数は最低限以下を設定する。

```text
APP_API_KEY=任意の長いAPIキー
CODEX_ENABLED=false
CASE_WORKSPACE=/app
PUBLIC_BASE_URL=https://ai-automatic-wakeup.onrender.com
```

まずは `CODEX_ENABLED=false` で疎通確認する。これでも内蔵生成器でWord/PPTは作成される。

Codex CLIで作成したい段階で以下に切り替える。

```text
CODEX_ENABLED=true
OPENAI_API_KEY=<OpenAI APIキー>
```

## 2. OpenAPI schemaを貼り替える

Custom GPTの設定画面で:

1. `Configure`
2. `Actions`
3. 既存Actionを開く、または作り直す
4. `docs/openapi.yaml` の内容を貼る
5. `servers.url` を実際のRender URLへ変更する

今回のURL:

```yaml
servers:
  - url: https://ai-automatic-wakeup.onrender.com
```

Renderを再デプロイした後は、Actions画面の `URL からインポートする` に以下を入力して取り込める。

```text
https://ai-automatic-wakeup.onrender.com/openapi-actions.yaml
```

## 3. Authenticationを設定する

ActionsのAuthenticationを以下にする。

```text
Authentication Type: API Key
Auth Type: Custom
Header Name: X-API-Key
API Key: RenderのAPP_API_KEYと同じ値
```

Header名が `X-API-Key` 以外だとAPIは401になる。

## 4. GPT Instructionsを貼り替える

Custom GPTのInstructionsに `docs/custom-gpt-instructions.md` の内容を貼る。

重要:

- 「新規案件」だけでは案件情報がないため、GPTはまず追加質問する。
- 案件名・商材・初回アポ目的・現状課題が揃ったら `createCaseMaterials` を呼ぶ。
- 完了後は `getCaseJob` で確認し、Word/PPTのダウンロードURLを返す。

## 5. テスト入力

Custom GPTに以下を送る。

```text
新規案件
案件名: GRAND LIFE 長門市 平屋検討
顧客名: 山田様
商材: GRAND LIFE
初回アポ目的: 平屋希望と土地条件を確認し、次回提案につなげる
現状: 資料請求済み。土地あり。時期未定。
課題: 平屋に興味はあるが、土地に入るか、予算が合うか分からない。
懸念: 家族内共有度未確認、競合未確認、予算未確認
```

期待する動き:

1. GPTが内容を整理する
2. `createCaseMaterials` Actionを呼ぶ
3. ジョブIDが返る
4. `getCaseJob` で完了確認する
5. `word_url` と `ppt_url` が返る

## 6. よくある失敗

- Actionが呼ばれない: Instructionsが古い、またはGPTが案件情報不足と判断している。
- 401になる: `X-API-Key` の値がRenderの `APP_API_KEY` と違う。
- URLが空: Renderの `PUBLIC_BASE_URL` が未設定。
- 生成は完了するがCodexではない: `CODEX_ENABLED=false` のため内蔵生成器で作成されている。
- Codexが失敗する: Render上のCodex CLI認証、`OPENAI_API_KEY`、またはCodex CLIインストールを確認する。
