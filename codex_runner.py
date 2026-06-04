from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from . import __name__ as _unused
from ..config import Settings
from ..models import CaseInput


def write_codex_prompt(case: CaseInput, output_dir: Path) -> str:
    case_json = json.dumps(case.model_dump(), ensure_ascii=False, indent=2)
    return f"""
「新規案件」の案件資料を作成してください。

必ず参照するもの:
- AGENTS.md
- 住友林業案件の場合は 住友林業_公式商品情報.md
- 既存例として outputs/plusky_telapo のWord/PPT作成粒度

案件情報:
```json
{case_json}
```

出力先:
{output_dir}

必ず作成するファイル:
- {case.case_name}_初回アポイント実践ガイド.docx
- {case.case_name}_初回アポイント提案資料.pptx

資料には必ず以下を含めてください:
- 提案内容
- リスク
- リスクに対しての打ち手
- マストでの質問内容
- 案件の見立て
- 初回アポイントのゴール
- 初回アポイントの進行
- 次回アクション

不足情報は「要確認」として扱い、マスト質問に入れてください。
完了時は、作成したファイルパスだけを簡潔に報告してください。
""".strip()


def run_codex(settings: Settings, case: CaseInput, output_dir: Path) -> tuple[bool, str]:
    if not settings.codex_enabled:
        return False, "CODEX_ENABLED=false のためCodex実行をスキップしました。"

    command = shutil.which(settings.codex_command)
    if not command:
        return False, f"Codex CLIが見つかりません: {settings.codex_command}"

    output_dir.mkdir(parents=True, exist_ok=True)
    prompt = write_codex_prompt(case, output_dir)
    prompt_path = output_dir / "codex_prompt.md"
    prompt_path.write_text(prompt, encoding="utf-8")

    cmd = [
        command,
        "exec",
        "--cd",
        str(settings.resolve_workspace()),
        "--skip-git-repo-check",
        "--sandbox",
        "workspace-write",
        "--ask-for-approval",
        "never",
    ]
    if settings.codex_model:
        cmd.extend(["--model", settings.codex_model])
    cmd.append("-")

    try:
        result = subprocess.run(
            cmd,
            input=prompt,
            text=True,
            cwd=settings.resolve_workspace(),
            capture_output=True,
            timeout=settings.codex_timeout_seconds,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return False, "Codex CLI実行がタイムアウトしました。"

    log = (result.stdout or "") + ("\n" + result.stderr if result.stderr else "")
    if result.returncode != 0:
        return False, f"Codex CLIが失敗しました。\n{log[-4000:]}"
    return True, log[-4000:]
