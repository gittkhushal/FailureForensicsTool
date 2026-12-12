"""Use an isolated Word automation process to export a retained DOCX to PDF."""

import os
from pathlib import Path
import subprocess
import tempfile
import threading
import sys
import importlib.util

_WORD_LOCK = threading.Lock()


def _close_timed_out_word(marker):
    """Terminate only the dedicated instance recorded by our export worker."""
    if not marker.exists():
        return
    try:
        import win32api
        import win32con
        import win32process
        pid = int(marker.read_text(encoding="ascii"))
        handle = win32api.OpenProcess(win32con.PROCESS_QUERY_INFORMATION | win32con.PROCESS_VM_READ | win32con.PROCESS_TERMINATE, False, pid)
        try:
            created = win32process.GetProcessTimes(handle)["CreationTime"].timestamp()
            recorded = marker.stat().st_mtime
            if (recorded - 30 <= created <= recorded
                    and Path(win32process.GetModuleFileNameEx(handle, 0)).name.lower() == "winword.exe"):
                win32api.TerminateProcess(handle, 1)
        finally:
            handle.Close()
    except Exception:
        pass


def pdf_converter_available():
    if os.name != "nt":
        return False
    if importlib.util.find_spec("win32com") is None:
        return False
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, r"Word.Application\CLSID"):
            return True
    except OSError:
        return False


def convert_docx_pdf(data):
    if not pdf_converter_available():
        raise RuntimeError("PDF export needs Microsoft Word installed on this Windows host. Download the corrected DOCX and use Word's Save as PDF.")
    if not _WORD_LOCK.acquire(blocking=False):
        raise RuntimeError("Another PDF export is running. Please retry shortly.")
    try:
        with tempfile.TemporaryDirectory(prefix="forensics_pdf_") as folder:
            source, target = Path(folder) / "corrected.docx", Path(folder) / "corrected.pdf"
            marker = Path(folder) / "word.pid"
            source.write_bytes(data)
            script = Path(__file__).with_name("word_export.py")
            try:
                completed = subprocess.run(
                    [sys.executable, str(script), str(source), str(target), str(marker)],
                    capture_output=True, timeout=120,
                    creationflags=subprocess.CREATE_NO_WINDOW,
                )
            except subprocess.TimeoutExpired as error:
                _close_timed_out_word(marker)
                raise RuntimeError("Word PDF export timed out. The corrected DOCX is still available.") from error
            if completed.returncode or not target.exists():
                raise RuntimeError("Word could not export the PDF. Download the corrected DOCX and export it in Word.")
            pdf = target.read_bytes()
            if not pdf.startswith(b"%PDF-"):
                raise RuntimeError("Word did not produce a valid PDF.")
            return pdf
    finally:
        _WORD_LOCK.release()
