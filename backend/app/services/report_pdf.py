from __future__ import annotations

import io
import os
import re
import subprocess
import tempfile
from pathlib import Path

# xhtml2pdf does not understand CSS custom properties; flatten them.
CSS_VAR_MAP = {
    "--ink": "#2b2f38",
    "--muted": "#666666",
    "--paper": "#f7f7f9",
    "--panel": "#ffffff",
    "--line": "#e6e8ee",
    "--accent": "#f77e08",
    "--navy": "#001a4d",
    "--good": "#1f9d6a",
    "--bad": "#d64545",
    "--warn": "#d97706",
}

BROWSER_CANDIDATES = [
    os.environ.get("CHROME_PATH", ""),
    os.environ.get("EDGE_PATH", ""),
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "/usr/bin/google-chrome",
    "/usr/bin/google-chrome-stable",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
    "/usr/bin/microsoft-edge",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
]


def _flatten_css_vars(html: str) -> str:
    out = html
    for name, value in CSS_VAR_MAP.items():
        out = out.replace(f"var({name})", value)
    out = re.sub(r":root\s*\{[^}]*\}", "", out, count=1)
    return out


def _simplify_for_xhtml2pdf(html: str) -> str:
    simplified = _flatten_css_vars(html)
    simplified = re.sub(
        r"<link[^>]+fonts\.googleapis[^>]*>",
        "",
        simplified,
        flags=re.IGNORECASE,
    )
    simplified = simplified.replace('"Lato"', "Helvetica")
    simplified = simplified.replace('"Sora"', "Helvetica")
    return simplified


def _find_browser() -> str | None:
    for path in BROWSER_CANDIDATES:
        if path and Path(path).exists():
            return path
    return None


def _prepare_html_for_print(html: str) -> str:
    """Keep visual fidelity while tuning print layout for Chromium PDF."""
    print_css = """
<style>
  @page { size: A4; margin: 16mm 14mm; }
  html, body {
    background: #ffffff !important;
    font-size: 11.5pt !important;
    line-height: 1.55 !important;
    color: #1f2430 !important;
  }
  .page { max-width: none !important; padding: 0 !important; }
  .report-header { margin-bottom: 14px !important; }
  .brand-logo { height: 22px !important; max-width: 140px !important; }
  h1 { font-size: 22pt !important; line-height: 1.2 !important; margin-bottom: 10px !important; }
  h2 { font-size: 14pt !important; margin-bottom: 10px !important; }
  h3 { font-size: 11.5pt !important; }
  .lede { font-size: 11pt !important; line-height: 1.6 !important; color: #4b5563 !important; }
  .meta { font-size: 9.5pt !important; margin-bottom: 16px !important; }
  p, li { font-size: 10.5pt !important; line-height: 1.55 !important; }
  table { font-size: 9.5pt !important; break-inside: auto; }
  th, td { padding: 8px 9px !important; }
  tr { break-inside: avoid; page-break-inside: avoid; }
  .recommendation-box {
    break-inside: avoid;
    page-break-inside: avoid;
    box-shadow: none !important;
    padding: 14px 16px !important;
  }
  .recommendation-box .decision-line { font-size: 12pt !important; }
  .recommendation-box .body { font-size: 10.5pt !important; }
  .chart {
    break-inside: avoid;
    page-break-inside: avoid;
    padding: 8px !important;
    margin: 12px 0 4px !important;
  }
  .chart-takeaway {
    break-inside: avoid;
    page-break-inside: avoid;
    font-size: 10pt !important;
    margin-bottom: 14px !important;
    background: #fff8f0 !important;
  }
  section { break-inside: avoid; page-break-inside: avoid; }
  .flag { break-inside: avoid; page-break-inside: avoid; }
  .footer { font-size: 9pt !important; }
  img { max-width: 100% !important; height: auto !important; }
</style>
"""
    if "</head>" in html.lower():
        return re.sub(r"</head>", print_css + "</head>", html, count=1, flags=re.IGNORECASE)
    return print_css + html


def _html_to_pdf_chromium(html: str) -> bytes:
    browser = _find_browser()
    if not browser:
        raise RuntimeError("No Chrome/Edge browser found for PDF rendering")

    prepared = _prepare_html_for_print(html)
    with tempfile.TemporaryDirectory(prefix="iqtestsense-pdf-") as tmp:
        tmp_path = Path(tmp)
        html_path = tmp_path / "report.html"
        pdf_path = tmp_path / "report.pdf"
        html_path.write_text(prepared, encoding="utf-8")

        # file URI works cross-platform; charts are already inlined as data URIs
        file_url = html_path.resolve().as_uri()
        cmd = [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--allow-file-access-from-files",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path}",
            file_url,
        ]
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=90,
            check=False,
        )
        if not pdf_path.exists() or pdf_path.stat().st_size < 100:
            # Older Chromium flag fallback
            cmd = [
                browser,
                "--headless",
                "--disable-gpu",
                "--allow-file-access-from-files",
                "--no-pdf-header-footer",
                f"--print-to-pdf={pdf_path}",
                file_url,
            ]
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=90,
                check=False,
            )
        if not pdf_path.exists() or pdf_path.stat().st_size < 100:
            raise RuntimeError(
                "Chromium PDF export failed: "
                + (result.stderr or result.stdout or "empty output")
            )
        return pdf_path.read_bytes()


def _html_to_pdf_weasy(html: str) -> bytes:
    from weasyprint import HTML

    return HTML(string=_prepare_html_for_print(html), base_url=".").write_pdf()


def _html_to_pdf_xhtml2pdf(html: str) -> bytes:
    from xhtml2pdf import pisa

    simplified = _simplify_for_xhtml2pdf(html)
    out = io.BytesIO()
    result = pisa.CreatePDF(src=simplified, dest=out, encoding="utf-8")
    if result.err:
        raise RuntimeError("PDF generation failed")
    return out.getvalue()


def html_to_pdf(html: str) -> bytes:
    """
    Convert report HTML to PDF with visual fidelity matching the HTML report.

    Preference order:
    1) Chrome/Edge headless print (best CSS/layout parity)
    2) WeasyPrint
    3) xhtml2pdf (limited CSS)
    """
    errors: list[str] = []

    try:
        return _html_to_pdf_chromium(html)
    except Exception as exc:
        errors.append(f"chromium: {exc}")

    try:
        return _html_to_pdf_weasy(html)
    except Exception as exc:
        errors.append(f"weasyprint: {exc}")

    try:
        return _html_to_pdf_xhtml2pdf(html)
    except Exception as exc:
        errors.append(f"xhtml2pdf: {exc}")
        raise RuntimeError("PDF generation failed (" + "; ".join(errors) + ")") from exc
