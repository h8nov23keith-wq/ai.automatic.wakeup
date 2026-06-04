from __future__ import annotations

import uuid
from pathlib import Path
from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, PlainTextResponse
from .config import get_settings
from .job_store import JobStore
from .models import CaseInput, JobRecord, JobStatus
from .security import require_api_key
from .worker import process_case_job


settings = get_settings()
store = JobStore(settings.resolve_data_dir() / "jobs.json")

app = FastAPI(
    title="商談戦略アナリスト Automation API",
    version="1.0.0",
    description="ChatGPT Actionsから案件情報を受け取り、CodexでWord/PPTを生成します。",
)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/privacy", response_class=PlainTextResponse)
def privacy() -> str:
    return (
        "This API receives sales case information from the user's Custom GPT, "
        "generates Word and PowerPoint files for that user, and returns temporary "
        "download links. It does not intentionally share generated files with third "
        "parties. Operators should configure access controls and retention according "
        "to their deployment policy."
    )


@app.get("/openapi-actions.yaml", response_class=PlainTextResponse)
def openapi_actions_yaml() -> str:
    base = (settings.public_base_url or "https://ai-automatic-wakeup.onrender.com").rstrip("/")
    return f"""openapi: 3.1.0
info:
  title: 商談戦略アナリスト Automation API
  version: 1.0.0
  description: ChatGPT Actionsから案件情報を送信し、CodexでWord/PPTを生成するAPI。
servers:
  - url: {base}
security:
  - ApiKeyAuth: []
components:
  securitySchemes:
    ApiKeyAuth:
      type: apiKey
      in: header
      name: X-API-Key
  schemas:
    CaseInput:
      type: object
      required:
        - case_name
      properties:
        case_name:
          type: string
          description: 案件名
        customer_name:
          type: string
          description: 顧客名 / 会社名
        industry_or_profile:
          type: string
          description: 業種 / 属性
        product_or_service:
          type: string
          description: 商材 / サービス
        appointment_goal:
          type: string
          description: 初回アポイントの目的
        current_situation:
          type: string
          description: 顧客の現状
        customer_issues:
          type: string
          description: 顧客の課題
        previous_touchpoints:
          type: string
          description: これまでの接点
        temperature:
          type: string
          description: 先方の温度感
        competitors:
          type: string
          description: 競合
        risks:
          type: string
          description: 懸念 / リスク
        proposal_direction:
          type: string
          description: こちらが提案したい方向性
        must_ask:
          type: string
          description: 必ず聞きたいこと
        notes:
          type: string
          description: その他メモ
paths:
  /cases:
    post:
      operationId: createCaseMaterials
      summary: 新規案件資料の生成を開始する
      security:
        - ApiKeyAuth: []
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: "#/components/schemas/CaseInput"
      responses:
        "200":
          description: ジョブ作成結果
          content:
            application/json:
              schema:
                type: object
  /jobs/{{job_id}}:
    get:
      operationId: getCaseJob
      summary: 案件資料生成ジョブの状態を確認する
      security:
        - ApiKeyAuth: []
      parameters:
        - in: path
          name: job_id
          required: true
          schema:
            type: string
      responses:
        "200":
          description: ジョブ状態
          content:
            application/json:
              schema:
                type: object
  /jobs/{{job_id}}/files/{{kind}}:
    get:
      operationId: downloadCaseFile
      summary: 生成済みWord/PPTファイルをダウンロードする
      parameters:
        - in: path
          name: job_id
          required: true
          schema:
            type: string
        - in: path
          name: kind
          required: true
          schema:
            type: string
            enum: [word, ppt]
        - in: query
          name: token
          required: true
          schema:
            type: string
      responses:
        "200":
          description: 生成済みファイル
          content:
            application/octet-stream:
              schema:
                type: string
                format: binary
"""


@app.post("/cases", dependencies=[Depends(require_api_key)])
def create_case(case: CaseInput, background_tasks: BackgroundTasks) -> dict:
    job_id = uuid.uuid4().hex
    record = JobRecord(
        job_id=job_id,
        status=JobStatus.queued,
        case_input=case,
    )
    store.save(record)
    background_tasks.add_task(process_case_job, settings, store, job_id)
    return record.public_dict()


@app.get("/jobs/{job_id}", dependencies=[Depends(require_api_key)])
def get_job(job_id: str) -> dict:
    record = store.get(job_id)
    if not record:
        raise HTTPException(status_code=404, detail="Job not found.")
    return record.public_dict()


@app.get("/jobs/{job_id}/files/{kind}")
def download_job_file(job_id: str, kind: str, token: str = Query(...)) -> FileResponse:
    record = store.get(job_id)
    if not record:
        raise HTTPException(status_code=404, detail="Job not found.")
    if token != record.download_token:
        raise HTTPException(status_code=401, detail="Invalid download token.")
    if kind == "word":
        path = record.word_path
    elif kind == "ppt":
        path = record.ppt_path
    else:
        raise HTTPException(status_code=404, detail="Unknown file kind.")
    if not path or not Path(path).exists():
        raise HTTPException(status_code=404, detail="File not found.")
    return FileResponse(path, filename=Path(path).name)
