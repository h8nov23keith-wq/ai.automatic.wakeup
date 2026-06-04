from __future__ import annotations

from pathlib import Path
from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from pptx import Presentation
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches as PptInches, Pt as PptPt
from pptx.dml.color import RGBColor as PptRGBColor
from .models import CaseInput, CaseSummary
from .text_utils import compact, split_items


GREEN = "30523B"
MOSS = "6E8B63"
PALE = "EEF3EA"
CREAM = "F7F3EA"
INK = "243529"
LINE = "D7DED5"


def _set_east_asia(run, font_name: str = "Yu Gothic") -> None:
    run.font.name = font_name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), font_name)


def _cell_shading(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def _cell_text(cell, text: str, bold: bool = False, color: str = "222222", size: float = 9.3) -> None:
    cell.text = ""
    paragraph = cell.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
    run = paragraph.add_run(text)
    run.bold = bold
    _set_east_asia(run)
    run.font.size = Pt(size)
    run.font.color.rgb = RGBColor.from_string(color)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def _table_borders(table, color: str = LINE, size: str = "6") -> None:
    borders = table._tbl.tblPr.first_child_found_in("w:tblBorders")
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        table._tbl.tblPr.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        elem = borders.find(qn("w:" + edge))
        if elem is None:
            elem = OxmlElement("w:" + edge)
            borders.append(elem)
        elem.set(qn("w:val"), "single")
        elem.set(qn("w:sz"), size)
        elem.set(qn("w:space"), "0")
        elem.set(qn("w:color"), color)


def _heading(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(6)
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), MOSS)
    p._p.get_or_add_pPr().append(shd)
    run = p.add_run("  " + text + "  ")
    run.bold = True
    _set_east_asia(run)
    run.font.size = Pt(13.5)
    run.font.color.rgb = RGBColor.from_string("FFFFFF")


def _kv_table(doc: Document, rows: list[tuple[str, str]]) -> None:
    table = doc.add_table(rows=1, cols=2)
    table.autofit = False
    table.columns[0].width = Inches(1.65)
    table.columns[1].width = Inches(5.75)
    _table_borders(table)
    for i, (key, value) in enumerate(rows):
        cells = table.rows[0].cells if i == 0 else table.add_row().cells
        _cell_text(cells[0], key, bold=True, color=GREEN)
        _cell_shading(cells[0], PALE)
        _cell_text(cells[1], value)


def _bullet(doc: Document, text: str) -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.left_indent = Inches(0.24)
    p.paragraph_format.first_line_indent = Inches(-0.12)
    p.paragraph_format.space_after = Pt(2)
    run = p.add_run(text)
    _set_east_asia(run)
    run.font.size = Pt(10)


def summarize_case(case: CaseInput) -> CaseSummary:
    proposal_axis = compact(
        case.proposal_direction,
        f"{compact(case.product_or_service)}を前提に、初回アポイントでは売り込みではなく課題整理と意思決定材料づくりに置く。",
    )
    risks = split_items(case.risks) or [
        "決裁者・同席者が未確認",
        "予算感や導入時期が未確認",
        "競合比較の軸が未確認",
    ]
    countermeasures = [
        "初回は断定提案より、課題・条件・意思決定者を整理する相談にする",
        "懸念は否定せず、比較表と次回提案の材料に変える",
        "最後に次回アクションと確認資料を明確にする",
    ]
    must_questions = split_items(case.must_ask) or [
        "今回検討を始めた背景は何か",
        "最終的に誰が意思決定に関わるか",
        "現状で最も避けたい失敗は何か",
        "予算・時期・比較先はどの程度決まっているか",
        "初回後に社内・家族へ共有したい判断材料は何か",
    ]
    short_text = f"提案軸: {proposal_axis}\n主なリスク: {' / '.join(risks[:3])}\nマスト質問: {' / '.join(must_questions[:3])}"
    return CaseSummary(
        proposal_axis=proposal_axis,
        main_risks=risks,
        countermeasures=countermeasures,
        must_questions=must_questions,
        short_text=short_text,
    )


def create_docx(case: CaseInput, summary: CaseSummary, out_path: Path) -> None:
    doc = Document()
    section = doc.sections[0]
    section.top_margin = Inches(0.65)
    section.bottom_margin = Inches(0.65)
    section.left_margin = Inches(0.7)
    section.right_margin = Inches(0.7)
    style = doc.styles["Normal"]
    style.font.name = "Yu Gothic"
    style._element.rPr.rFonts.set(qn("w:eastAsia"), "Yu Gothic")
    style.font.size = Pt(10.5)

    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run(f"{case.case_name} 初回アポイント実践ガイド")
    run.bold = True
    _set_east_asia(run)
    run.font.size = Pt(19)
    run.font.color.rgb = RGBColor.from_string(GREEN)

    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    s = sub.add_run(f"対象: {compact(case.customer_name)} / {compact(case.industry_or_profile)} / 商材: {compact(case.product_or_service)}")
    _set_east_asia(s)
    s.font.size = Pt(10)
    s.font.color.rgb = RGBColor.from_string("666666")

    _heading(doc, "1. 案件の見立て")
    _kv_table(doc, [
        ("顧客", compact(case.customer_name)),
        ("属性", compact(case.industry_or_profile)),
        ("現状", compact(case.current_situation)),
        ("課題", compact(case.customer_issues)),
        ("温度感", compact(case.temperature)),
        ("初回ゴール", compact(case.appointment_goal, "課題整理、検討条件の確認、次回提案に必要な情報取得。")),
    ])

    _heading(doc, "2. 提案内容")
    _kv_table(doc, [
        ("提案軸", summary.proposal_axis),
        ("商材", compact(case.product_or_service)),
        ("提案方向", compact(case.proposal_direction, summary.proposal_axis)),
        ("初回で渡す価値", "相手が社内・家族・関係者へ共有しやすい判断材料を整理する。"),
    ])

    _heading(doc, "3. リスクと打ち手")
    for idx, risk in enumerate(summary.main_risks, start=1):
        _kv_table(doc, [
            (f"リスク {idx}", risk),
            ("打ち手", summary.countermeasures[min(idx - 1, len(summary.countermeasures) - 1)]),
        ])

    _heading(doc, "4. マストで聞く質問")
    for q in summary.must_questions:
        _bullet(doc, q)

    _heading(doc, "5. 初回アポイントの進行")
    _kv_table(doc, [
        ("冒頭", "資料請求・問い合わせ・紹介など、これまでの接点に触れて安心感を作る。"),
        ("深掘り", "課題、理想、制約、意思決定者、比較先、時期を質問で整理する。"),
        ("提案", "商品説明を長くせず、相手の条件に合わせた比較・判断材料として提案する。"),
        ("締め", "次回までに確認すること、用意する資料、日程候補を明確にする。"),
    ])

    _heading(doc, "6. 断り・懸念への返し")
    for item in [
        "まだ検討初期: 今決める話ではなく、判断材料を整理する時間として位置づける。",
        "予算不安: 予算を詰める前に、必要条件と優先順位を一緒に整理する。",
        "競合比較: 競合を否定せず、比較軸を言語化して次回提案に反映する。",
        "決裁者不在: 共有しやすい資料化を約束し、次回同席の必要性を自然に確認する。",
    ]:
        _bullet(doc, item)

    _heading(doc, "7. 公式情報・確認事項")
    for item in [
        "住友林業案件では、住友林業_公式商品情報.md を公式情報として参照する。",
        "価格、仕様、販売条件、キャンペーン、保証は公式情報または担当者確認なしに断定しない。",
        "仮説は顧客向け断定表現にせず、確認ポイントとして扱う。",
    ]:
        _bullet(doc, item)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(out_path)


def _ppt_color(hex_color: str) -> PptRGBColor:
    return PptRGBColor(int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16))


def _add_text(slide, text: str, x: float, y: float, w: float, h: float, size: int = 18, bold: bool = False, color: str = INK):
    box = slide.shapes.add_textbox(PptInches(x), PptInches(y), PptInches(w), PptInches(h))
    frame = box.text_frame
    frame.clear()
    p = frame.paragraphs[0]
    p.text = text
    p.font.name = "Yu Gothic"
    p.font.size = PptPt(size)
    p.font.bold = bold
    p.font.color.rgb = _ppt_color(color)
    return box


def _slide_title(slide, title: str, sub: str = "") -> None:
    _add_text(slide, title, 0.65, 0.35, 8.5, 0.45, 24, True)
    if sub:
        _add_text(slide, sub, 0.68, 0.88, 10.5, 0.25, 10, False, "666666")
    line = slide.shapes.add_shape(1, PptInches(0.68), PptInches(1.22), PptInches(1.2), PptInches(0.05))
    line.fill.solid()
    line.fill.fore_color.rgb = _ppt_color("C9B38A")
    line.line.color.rgb = _ppt_color("C9B38A")


def _card(slide, x: float, y: float, w: float, h: float, head: str, body: str, fill: str = "FFFFFF") -> None:
    shape = slide.shapes.add_shape(5, PptInches(x), PptInches(y), PptInches(w), PptInches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = _ppt_color(fill)
    shape.line.color.rgb = _ppt_color(LINE)
    _add_text(slide, head, x + 0.16, y + 0.12, w - 0.32, 0.25, 12, True, GREEN)
    _add_text(slide, body, x + 0.16, y + 0.48, w - 0.32, h - 0.56, 10, False, INK)


def create_pptx(case: CaseInput, summary: CaseSummary, out_path: Path) -> None:
    prs = Presentation()
    prs.slide_width = PptInches(13.333)
    prs.slide_height = PptInches(7.5)
    blank = prs.slide_layouts[6]

    slide = prs.slides.add_slide(blank)
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = _ppt_color(CREAM)
    _add_text(slide, f"{case.case_name}\n初回アポイント\n提案資料", 0.8, 1.15, 5.4, 1.8, 30, True)
    _add_text(slide, f"{compact(case.customer_name)} / {compact(case.product_or_service)}", 0.83, 3.35, 5.7, 0.4, 15, True, GREEN)
    _add_text(slide, "目的は売り込みではなく、状況整理と意思決定材料づくり。", 0.85, 4.25, 5.4, 0.7, 16, False, INK)
    _card(slide, 7.0, 1.25, 4.8, 1.25, "提案軸", summary.proposal_axis, PALE)
    _card(slide, 7.0, 2.85, 4.8, 1.25, "温度感", compact(case.temperature), "FFFFFF")
    _card(slide, 7.0, 4.45, 4.8, 1.25, "初回ゴール", compact(case.appointment_goal, "次回提案に必要な情報を取る"), "FFF8EB")

    slide = prs.slides.add_slide(blank)
    _slide_title(slide, "提案内容", "顧客の状況整理から次回提案へつなげる")
    _card(slide, 0.8, 1.6, 3.8, 1.45, "商材", compact(case.product_or_service), PALE)
    _card(slide, 4.8, 1.6, 3.8, 1.45, "課題", compact(case.customer_issues), "FFFFFF")
    _card(slide, 8.8, 1.6, 3.8, 1.45, "方向性", compact(case.proposal_direction, summary.proposal_axis), "FFF8EB")
    _card(slide, 1.0, 4.0, 11.3, 1.3, "初回での価値", "判断材料を整理し、相手が関係者へ共有しやすい状態を作る。", "FFFFFF")

    slide = prs.slides.add_slide(blank)
    _slide_title(slide, "リスクと打ち手", "懸念は否定せず、確認と比較材料に変える")
    for i, risk in enumerate(summary.main_risks[:4]):
        x = 0.8 + (i % 2) * 6.0
        y = 1.55 + (i // 2) * 2.05
        body = f"{risk}\n打ち手: {summary.countermeasures[min(i, len(summary.countermeasures)-1)]}"
        _card(slide, x, y, 5.45, 1.55, f"リスク {i + 1}", body, PALE if i == 0 else "FFFFFF")

    slide = prs.slides.add_slide(blank)
    _slide_title(slide, "マスト質問", "この初回アポで必ず確認する")
    questions = summary.must_questions[:8]
    for i, q in enumerate(questions):
        x = 0.9 + (i % 2) * 6.0
        y = 1.45 + (i // 2) * 0.85
        _add_text(slide, f"{i + 1}. {q}", x, y, 5.4, 0.45, 13, False)

    slide = prs.slides.add_slide(blank)
    _slide_title(slide, "次回アクション", "初回を次の提案に接続する")
    for i, item in enumerate([
        "意思決定者・同席者を確認する",
        "比較軸、予算、時期、優先順位を整理する",
        "懸念を次回提案の論点にする",
        "次回日程と用意する資料を明確にする",
    ]):
        _card(slide, 1.0 + (i % 2) * 5.8, 1.6 + (i // 2) * 1.8, 5.2, 1.25, f"Step {i + 1}", item, PALE if i == 0 else "FFFFFF")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(out_path)


def build_materials(case: CaseInput, output_dir: Path) -> tuple[Path, Path, CaseSummary]:
    summary = summarize_case(case)
    word_path = output_dir / f"{case.case_name}_初回アポイント実践ガイド.docx"
    ppt_path = output_dir / f"{case.case_name}_初回アポイント提案資料.pptx"
    create_docx(case, summary, word_path)
    create_pptx(case, summary, ppt_path)
    return word_path, ppt_path, summary
