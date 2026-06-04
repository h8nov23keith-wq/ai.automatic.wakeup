from __future__ import annotations

from pathlib import Path
from .case_builder import build_materials, summarize_case
from .config import Settings
from .job_store import JobStore
from .models import JobRecord, JobStatus
from .services.codex_runner import run_codex
from .text_utils import safe_slug


def process_case_job(settings: Settings, store: JobStore, job_id: str) -> None:
    record = store.get(job_id)
    if not record:
        return

    try:
        store.update_status(record, JobStatus.running, log="資料生成を開始しました。")
        slug = safe_slug(record.case_input.case_name)
        output_dir = settings.resolve_outputs_dir() / slug / "output"
        output_dir.mkdir(parents=True, exist_ok=True)
        record.output_dir = str(output_dir)
        store.save(record)

        codex_ok, codex_log = run_codex(settings, record.case_input, output_dir)
        record.logs.append(codex_log)

        word_path = output_dir / f"{record.case_input.case_name}_初回アポイント実践ガイド.docx"
        ppt_path = output_dir / f"{record.case_input.case_name}_初回アポイント提案資料.pptx"
        summary = summarize_case(record.case_input)

        if not codex_ok or not word_path.exists() or not ppt_path.exists():
            record.logs.append("Codex生成結果が不足していたため、内蔵生成器でWord/PPTを作成しました。")
            word_path, ppt_path, summary = build_materials(record.case_input, output_dir)

        record.word_path = str(word_path)
        record.ppt_path = str(ppt_path)
        record.summary = summary
        if settings.public_base_url:
            base = settings.public_base_url.rstrip("/")
            record.file_links.word_url = f"{base}/jobs/{job_id}/files/word?token={record.download_token}"
            record.file_links.ppt_url = f"{base}/jobs/{job_id}/files/ppt?token={record.download_token}"
        store.save(record)

        record.status = JobStatus.completed
        store.save(record)
    except Exception as exc:
        store.update_status(record, JobStatus.failed, error=str(exc), log="ジョブが失敗しました。")
