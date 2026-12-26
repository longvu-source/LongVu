"""Tạo báo cáo HTML có ảnh nhúng, không tạo kết quả giả."""

import base64
from html import escape
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    Image as PDFImage,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.lib import colors


def export_html_report(
    path: str | Path,
    report: dict[str, Any],
    result_image: np.ndarray | None = None,
) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for match in report.get("matches", []):
        rows.append(
            "<tr>"
            f"<td>{escape(str(match.get('template', '')))}</td>"
            f"<td>{match.get('reference_nodes', 0)}</td>"
            f"<td>{match.get('reference_edges', 0)}</td>"
            f"<td>{match.get('ged', 0):.2f}</td>"
            f"<td>{match.get('similarity', 0):.1f}%</td>"
            "</tr>"
        )
    image_html = ""
    if result_image is not None:
        success, encoded = cv2.imencode(".jpg", result_image)
        if success:
            data = base64.b64encode(encoded.tobytes()).decode("ascii")
            image_html = (
                '<h2>Ảnh kết quả</h2>'
                f'<img alt="Kết quả nhận dạng" src="data:image/jpeg;base64,{data}" />'
            )
    warnings = "".join(
        f"<li>{escape(str(warning))}</li>"
        for warning in report.get("warnings", [])
    )
    html = f"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8">
<title>Báo cáo nhận dạng sơ đồ khối</title>
<style>body{{font-family:'Segoe UI',Arial,sans-serif;margin:32px;color:#172033}}
table{{border-collapse:collapse;width:100%}}th,td{{border:1px solid #cbd5e1;padding:8px}}
th{{background:#e2e8f0}}img{{max-width:100%;border:1px solid #cbd5e1}}</style></head>
<body><h1>Báo cáo nhận dạng sơ đồ khối</h1>
<p><b>Tên ảnh:</b> {escape(str(report.get('source', 'Không xác định')))}</p>
<p><b>Thời gian xử lý:</b> {report.get('elapsed_seconds', 0):.3f} giây</p>
<p><b>Số Node:</b> {report.get('node_count', 0)}</p>
<p><b>Số Edge:</b> {report.get('edge_count', 0)}</p>
<p><b>Kết quả tốt nhất:</b> {escape(str(report.get('best_match') or 'Không đủ dữ liệu'))}</p>
<h2>Bảng so sánh mẫu</h2><table><thead><tr>
<th>Tên mẫu</th><th>Số Node</th><th>Số Edge</th><th>GED</th><th>Tương đồng</th>
</tr></thead><tbody>{''.join(rows)}</tbody></table>
<h2>Cảnh báo</h2><ul>{warnings or '<li>Không có cảnh báo.</li>'}</ul>
<p><i>Điểm tương đồng không được xem là độ chính xác thực nghiệm.</i></p>
{image_html}</body></html>"""
    target.write_text(html, encoding="utf-8")
    return target


def export_pdf_report(
    path: str | Path,
    report: dict[str, Any],
    result_image: np.ndarray | None = None,
) -> Path:
    """Xuất PDF thực bằng ReportLab, không dùng trang HTML giả."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    document = SimpleDocTemplate(
        str(target),
        pagesize=A4,
        rightMargin=1.5 * cm,
        leftMargin=1.5 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm,
    )
    styles = getSampleStyleSheet()
    story = [
        Paragraph("Báo cáo nhận dạng sơ đồ khối", styles["Title"]),
        Spacer(1, 0.3 * cm),
        Paragraph(
            f"Tên ảnh: {escape(str(report.get('source', 'Không xác định')))}",
            styles["BodyText"],
        ),
        Paragraph(
            f"Thời gian xử lý: {report.get('elapsed_seconds', 0):.3f} giây",
            styles["BodyText"],
        ),
        Paragraph(
            f"Số Node: {report.get('node_count', 0)}",
            styles["BodyText"],
        ),
        Paragraph(
            f"Số Edge: {report.get('edge_count', 0)}",
            styles["BodyText"],
        ),
        Paragraph(
            f"Kết quả tốt nhất: {escape(str(report.get('best_match') or 'Không đủ dữ liệu'))}",
            styles["BodyText"],
        ),
        Spacer(1, 0.3 * cm),
        Paragraph("Bảng so sánh mẫu", styles["Heading2"]),
    ]

    table_data = [["Tên mẫu", "Node", "Edge", "GED", "Tương đồng"]]
    for match in report.get("matches", []):
        table_data.append([
            str(match.get("template", "")),
            str(match.get("reference_nodes", 0)),
            str(match.get("reference_edges", 0)),
            f"{match.get('ged', 0):.2f}",
            f"{match.get('similarity', 0):.1f}%",
        ])
    table = Table(table_data, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dbeafe")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#94a3b8")),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.extend([table, Spacer(1, 0.3 * cm)])

    warnings = report.get("warnings", [])
    warning_text = "; ".join(str(warning) for warning in warnings) or "Không có cảnh báo."
    story.append(Paragraph(f"Cảnh báo: {escape(warning_text)}", styles["BodyText"]))
    story.append(Paragraph(
        "Điểm tương đồng không được xem là độ chính xác thực nghiệm.",
        styles["Italic"],
    ))

    if result_image is not None:
        success, encoded = cv2.imencode(".png", result_image)
        if success:
            import tempfile
            temporary = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
            temporary.write(encoded.tobytes())
            temporary.close()
            story.extend([
                Spacer(1, 0.5 * cm),
                Paragraph("Ảnh kết quả", styles["Heading2"]),
                PDFImage(temporary.name, width=16 * cm, height=10 * cm, kind="proportional"),
            ])
    document.build(story)
    return target
