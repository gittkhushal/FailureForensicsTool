"""Isolated Windows Word automation worker; invoked by docx_pdf.py."""

import sys
from pathlib import Path


def main():
    import pythoncom
    import win32com.client
    import win32process
    pythoncom.CoInitialize()
    app = document = None
    try:
        app = win32com.client.DispatchEx("Word.Application")
        app.Visible = False
        app.DisplayAlerts = 0
        app.AutomationSecurity = 3
        app.Options.UpdateLinksAtOpen = False
        document = app.Documents.Open(
            FileName=sys.argv[1], ConfirmConversions=False,
            ReadOnly=True, AddToRecentFiles=False,
        )
        # Word exposes the window handle on Window, not Application.
        # DispatchEx owns this dedicated instance, including its hidden window.
        _, pid = win32process.GetWindowThreadProcessId(document.ActiveWindow.Hwnd)
        Path(sys.argv[3]).write_text(str(pid), encoding="ascii")
        document.ExportAsFixedFormat(OutputFileName=sys.argv[2], ExportFormat=17)
    finally:
        try:
            if document is not None:
                document.Close(SaveChanges=0)
        finally:
            if app is not None:
                app.Quit(SaveChanges=0)
            pythoncom.CoUninitialize()


if __name__ == "__main__":
    main()
