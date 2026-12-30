"""
Records a real 1920x1080 screen-recorded walkthrough of the running PROMISE.AI app
using Playwright Chromium and converts it to H.264 MP4 via imageio-ffmpeg.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import time
from pathlib import Path

import imageio_ffmpeg
from playwright.sync_api import Page, sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DEMO_DIR = ROOT / "demo"
TMP_VIDEO_DIR = DEMO_DIR / "tmp_video"
FINAL_MP4 = DEMO_DIR / "PROMISE_AI_Product_Demo.mp4"
BASE_URL = "http://127.0.0.1:5173"

FY2023_PDF = DEMO_DIR / "NOVA_RETAIL_FY2023_Annual_Report.pdf"
FY2025_PDF = DEMO_DIR / "NOVA_RETAIL_FY2025_Annual_Report.pdf"

CAPTION_JS = """
({ title, text }) => {
  let bar = document.getElementById('promise-demo-caption');
  if (!bar) {
    bar = document.createElement('div');
    bar.id = 'promise-demo-caption';
    bar.style.cssText = [
      'position:fixed',
      'bottom:24px',
      'left:50%',
      'transform:translateX(-50%)',
      'z-index:99999',
      'max-width:1180px',
      'width:calc(100% - 96px)',
      'background:rgba(11,18,32,0.92)',
      'color:#ffffff',
      'border:1px solid rgba(96,165,250,0.45)',
      'border-radius:14px',
      'padding:14px 24px',
      'box-shadow:0 16px 40px rgba(0,0,0,0.38)',
      'font-family:Inter,system-ui,sans-serif',
      'backdrop-filter:blur(8px)',
      'transition:opacity 0.3s ease',
      'pointer-events:none'
    ].join(';');
    document.body.appendChild(bar);
  }
  bar.innerHTML = `<div style="font-size:11px;font-weight:700;letter-spacing:0.08em;color:#60a5fa;text-transform:uppercase;margin-bottom:4px;">${title}</div>`
    + `<div style="font-size:16px;font-weight:500;line-height:1.4;color:#f8fafc;">${text}</div>`;
}
"""


def set_caption(page: Page, title: str, text: str) -> None:
    page.evaluate(CAPTION_JS, {"title": title, "text": text})


def smooth_scroll(page: Page, y: int, pause: float = 1.6) -> None:
    page.evaluate(f"window.scrollTo({{ top: {y}, behavior: 'smooth' }})")
    time.sleep(pause)


def wait_for_server(url: str, timeout: float = 25.0) -> None:
    import urllib.request
    start = time.time()
    while time.time() - start < timeout:
        try:
            with urllib.request.urlopen(url, timeout=2) as r:
                if r.status < 500:
                    return
        except Exception:
            time.sleep(0.5)
    raise RuntimeError(f"Timed out waiting for {url}")


def record() -> Path:
    DEMO_DIR.mkdir(parents=True, exist_ok=True)
    if TMP_VIDEO_DIR.exists():
        shutil.rmtree(TMP_VIDEO_DIR)
    TMP_VIDEO_DIR.mkdir(parents=True, exist_ok=True)

    # Start backend and frontend dev server
    backend_py = ROOT / "backend" / ".venv" / "Scripts" / "python.exe"
    backend_proc = subprocess.Popen(
        [str(backend_py), "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"],
        cwd=str(ROOT / "backend"),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    frontend_proc = subprocess.Popen(
        ["cmd", "/c", "npm", "run", "dev", "--", "--host", "127.0.0.1", "--port", "5173"],
        cwd=str(ROOT / "frontend"),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    webm_path: Path | None = None
    try:
        print("Waiting for backend & frontend servers...")
        wait_for_server("http://127.0.0.1:8000/api/health")
        wait_for_server(BASE_URL)
        print("Servers ready. Recording 1920x1080 walkthrough...")

        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome", headless=True)
            context = browser.new_context(
                viewport={"width": 1920, "height": 1080},
                record_video_dir=str(TMP_VIDEO_DIR),
                record_video_size={"width": 1920, "height": 1080},
            )
            page = context.new_page()

            # SCENE 1 — INTRODUCTION
            page.goto(BASE_URL, wait_until="networkidle")
            time.sleep(1.0)
            set_caption(
                page,
                "Scene 1 of 7 — Introduction",
                "PROMISE.AI is an AI-powered corporate accountability platform that verifies whether companies fulfilled their publicly stated commitments.",
            )
            time.sleep(5.5)
            smooth_scroll(page, 680, pause=3.5)
            smooth_scroll(page, 0, pause=2.0)

            # SCENE 2 — DASHBOARD
            page.goto(f"{BASE_URL}/dashboard", wait_until="networkidle")
            time.sleep(1.2)
            set_caption(
                page,
                "Scene 2 of 7 — Analytics Dashboard",
                "Live KPI overview: companies analyzed, kept, missed, and unclear commitments, with fulfilment rate = Kept / (Kept + Missed) × 100.",
            )
            time.sleep(5.0)
            smooth_scroll(page, 480, pause=4.0)
            smooth_scroll(page, 0, pause=1.8)

            # SCENE 3 — DOCUMENT UPLOAD
            page.goto(f"{BASE_URL}/upload", wait_until="networkidle")
            time.sleep(1.0)
            set_caption(
                page,
                "Scene 3 of 7 — Document Upload",
                "Upload two PDF annual reports for the same company: the older commitments report (FY2023) and the newer outcomes report (FY2025).",
            )
            page.fill('input[placeholder*="Acme"]', "NORTHSTAR DEMO AUDIT")
            time.sleep(1.2)
            file_inputs = page.locator('input[type="file"]')
            file_inputs.nth(0).set_input_files(str(FY2023_PDF))
            time.sleep(1.2)
            file_inputs.nth(1).set_input_files(str(FY2025_PDF))
            time.sleep(2.5)

            # SCENE 4 — REAL ANALYSIS PIPELINE
            page.click('button:has-text("Start Verification Pipeline")')
            time.sleep(1.2)
            set_caption(
                page,
                "Scene 4 of 7 — Verification Pipeline (Live Rule/Hybrid Fallback Mode)",
                "Extracting text page-by-page, parsing measurable commitments, building the hybrid RAG index, and verifying against FY2025 evidence.",
            )
            # Wait for processing to finish and auto-redirect to /results/:id
            page.wait_for_url("**/results/**", timeout=25000)
            time.sleep(3.5)

            # SCENE 5 — VERIFICATION RESULTS (PRECOMPUTED ILLUSTRATIVE DEMO)
            page.goto(f"{BASE_URL}/results", wait_until="networkidle")
            time.sleep(1.2)
            set_caption(
                page,
                "Scene 5 of 7 — Verification Results (Illustrative Precomputed Demo)",
                "NOVA RETAIL GROUP: 13 synthetic commitments audited across KEPT, MISSED, and UNCLEAR with page-level citations.",
            )
            time.sleep(4.0)
            # Filter MISSED
            page.select_option('select >> nth=0', 'MISSED')
            time.sleep(2.8)
            # Filter KEPT
            page.select_option('select >> nth=0', 'KEPT')
            time.sleep(2.8)
            # Back to ALL and open first commitment detail
            page.select_option('select >> nth=0', 'ALL')
            time.sleep(1.5)
            page.locator('a[href^="/commitments/"]').first.click()
            page.wait_for_url("**/commitments/**")
            time.sleep(1.0)
            set_caption(
                page,
                "Scene 5 of 7 — Individual Commitment Evidence",
                "Side-by-side comparison of the original FY2023 promise quote, FY2025 reported outcome, exact page citations, and human review override.",
            )
            smooth_scroll(page, 380, pause=4.5)
            smooth_scroll(page, 0, pause=1.5)

            # SCENE 6 — SCORECARD & COMPANY COMPARISON
            page.goto(f"{BASE_URL}/compare", wait_until="networkidle")
            time.sleep(1.0)
            set_caption(
                page,
                "Scene 6 of 7 — Accountability Scorecard & Comparison",
                "Compare verified commitment fulfilment side-by-side across companies and export audit-ready PDF scorecards or CSV datasets.",
            )
            smooth_scroll(page, 320, pause=4.0)

            # SCENE 7 — CONCLUSION
            page.goto(f"{BASE_URL}/dashboard", wait_until="networkidle")
            time.sleep(1.0)
            set_caption(
                page,
                "Scene 7 of 7 — Conclusion",
                "PROMISE.AI — Turning Corporate Promises into Verified Accountability.",
            )
            time.sleep(5.0)

            video = page.video
            context.close()
            browser.close()
            if video:
                webm_path = Path(video.path())

        if not webm_path or not webm_path.exists():
            raise RuntimeError("Playwright did not produce a recorded video file.")

        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
        print(f"Converting {webm_path.name} -> {FINAL_MP4.name} using FFmpeg...")
        subprocess.run(
            [
                ffmpeg_exe,
                "-y",
                "-i",
                str(webm_path),
                "-c:v",
                "libx264",
                "-preset",
                "fast",
                "-crf",
                "22",
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                str(FINAL_MP4),
            ],
            check=True,
        )
        print(f"Saved final demo video: {FINAL_MP4} ({FINAL_MP4.stat().st_size / 1024 / 1024:.2f} MB)")
        return FINAL_MP4
    finally:
        backend_proc.terminate()
        frontend_proc.terminate()
        if TMP_VIDEO_DIR.exists():
            shutil.rmtree(TMP_VIDEO_DIR, ignore_errors=True)


if __name__ == "__main__":
    record()
