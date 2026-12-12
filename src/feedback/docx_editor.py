"""Apply small language edits to original Word XML without rebuilding its layout."""

import base64
from difflib import SequenceMatcher
from io import BytesIO
import re
from zipfile import ZipFile

from lxml import etree

from src.feedback.proofreading import proofread
from src.pipeline.documents import MAX_UPLOAD_BYTES, MAX_DOCUMENT_CHARS

NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
      "m": "http://schemas.openxmlformats.org/officeDocument/2006/math"}
W = "{" + NS["w"] + "}"
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"


def open_docx(data):
    if not data or len(data) > MAX_UPLOAD_BYTES:
        raise ValueError("Choose a nonempty DOCX smaller than 10 MB.")
    archive = ZipFile(BytesIO(data))
    entries = archive.infolist()
    if len(entries) > 5000 or sum(entry.file_size for entry in entries) > 50 * 1024 * 1024:
        archive.close()
        raise ValueError("Expanded Word document exceeds the supported size.")
    names = archive.namelist()
    if len(names) != len(set(names)) or "word/document.xml" not in names:
        archive.close()
        raise ValueError("Invalid Word document package.")
    if any("vbaproject" in name.lower() for name in names):
        archive.close()
        raise ValueError("Use a DOCX without embedded macros.")
    return archive


def parse_xml(data):
    return etree.fromstring(data, etree.XMLParser(resolve_entities=False, no_network=True))


def _paragraphs(root):
    return root.xpath("./w:body//w:p", namespaces=NS)


def _editable(paragraph):
    # Fields, hyperlinks, equations, drawings, tracked revisions and content
    # controls stay byte-for-byte intact inside the document XML tree.
    protected = paragraph.xpath(
        ".//m:oMath | .//m:oMathPara | .//w:drawing | .//w:object | .//w:fldChar | "
        ".//w:fldSimple | .//w:hyperlink | .//w:ins | .//w:del | .//w:sdt | .//w:pict | .//w:tab | .//w:br",
        namespaces=NS,
    )
    if protected or any(ancestor.tag in {W + "sdt", W + "ins", W + "del", W + "txbxContent"}
                        for ancestor in paragraph.iterancestors()):
        return False
    return True


def _set_text(node, value):
    node.text = value
    if value[:1].isspace() or value[-1:].isspace():
        node.set(XML_SPACE, "preserve")


def _replace_range(nodes, start, end, replacement):
    offset = 0
    first = True
    for node in nodes:
        value = node.text or ""
        finish = offset + len(value)
        if end == start:
            if offset <= start <= finish:
                _set_text(node, value[:start - offset] + replacement + value[start - offset:])
                return
        elif offset < end and finish > start:
            left, right = max(start - offset, 0), min(end - offset, len(value))
            _set_text(node, value[:left] + (replacement if first else "") + value[right:])
            first = False
        offset = finish


def _apply_edit(nodes, start, end, replacement):
    original = "".join(node.text or "" for node in nodes)[start:end]
    # Retain unchanged characters in their original runs, including bold/italic.
    operations = SequenceMatcher(a=original, b=replacement, autojunk=False).get_opcodes()
    for action, i, j, x, y in reversed(operations):
        if action != "equal":
            _replace_range(nodes, start + i, start + j, replacement[x:y])


def _tidy_styles(root, archive):
    if "word/styles.xml" not in archive.namelist():
        return []
    styles = parse_xml(archive.read("word/styles.xml"))
    recognized = {}
    for style in styles.findall(W + "style"):
        name = style.find(W + "name")
        label = name.get(W + "val", "") if name is not None else ""
        if label.lower() in {"title", "subtitle", "caption"} or re.fullmatch(r"heading\s*[1-9]", label, re.I):
            recognized[style.get(W + "styleId")] = style
    changes = []
    for index, paragraph in enumerate(_paragraphs(root), 1):
        if not _editable(paragraph):
            continue
        style_ref = paragraph.find("w:pPr/w:pStyle", NS)
        style_id = style_ref.get(W + "val") if style_ref is not None else None
        style = recognized.get(style_id)
        if style is None:
            continue
        changed = False
        ppr = paragraph.find(W + "pPr")
        for tag in ("spacing", "jc"):
            # Only remove overrides when the original named style defines them.
            if style.find(f"w:pPr/w:{tag}", NS) is not None:
                node = ppr.find(W + tag)
                if node is not None:
                    ppr.remove(node)
                    changed = True
        for run in paragraph.findall(W + "r"):
            rpr = run.find(W + "rPr")
            if rpr is None:
                continue
            for tag in ("rFonts", "sz", "szCs", "color"):
                if style.find(f"w:rPr/w:{tag}", NS) is not None:
                    node = rpr.find(W + tag)
                    if node is not None:
                        rpr.remove(node)
                        changed = True
        if changed:
            changes.append({"paragraph": index, "style": style_id,
                            "reason": "Restored the document's named heading/caption style overrides"})
    return changes


def _preview_blocks(root):
    """Expose retained body text/tables for on-screen results, including skipped prose."""
    def visible_text(element):
        return "".join(node.text or "" for node in element.iter()
                       if node.tag in {W + "t", "{" + NS["m"] + "}t"})
    blocks = []
    for element in root.find(W + "body"):
        if element.tag == W + "tbl":
            rows = [[visible_text(cell) for cell in row.findall(W + "tc")]
                    for row in element.findall(W + "tr")]
            if rows:
                blocks.append({"type": "table", "rows": rows})
        else:
            value = visible_text(element)
            if value.strip():
                blocks.append({"type": "paragraph", "text": value})
    return blocks


def proofread_docx(data, llm, normalize_formatting=True):
    with open_docx(data) as archive:
        root = parse_xml(archive.read("word/document.xml"))
        paragraphs = _paragraphs(root)
        records, pieces, offset, skipped = [], [], 0, 0
        references = False
        total_chars = sum(len("".join(p.itertext())) for p in paragraphs)
        if total_chars > MAX_DOCUMENT_CHARS:
            raise ValueError("Document exceeds 250,000 characters; split the document first.")
        for index, paragraph in enumerate(paragraphs, 1):
            nodes = paragraph.findall("w:r/w:t", NS)
            value = "".join(node.text or "" for node in nodes)
            if re.fullmatch(r"\s*(?:[IVX]+[.\s]+|\d+[.\s]+)?(?:references|bibliography)\s*", value, re.I):
                references = True
            if not value.strip() or not _editable(paragraph) or references:
                if "".join(paragraph.itertext()).strip():
                    skipped += 1
                continue
            records.append({"nodes": nodes, "start": offset, "end": offset + len(value), "paragraph": index})
            pieces.append(value)
            offset += len(value) + 2
        source = "\n\n".join(pieces)
        result = proofread(source, llm) if source.strip() else {
            "edits": [], "rejected_edits": [], "errors": [], "status": "needs_review", "corrected_text": "",
            "remaining_issues": [{"reason": "No eligible prose was available for writing checks."}],
            "quality": {"parts": 0, "parts_passed": 0, "repair_attempts": 0}}
        applied, failed = [], []
        for edit in sorted(result["edits"], key=lambda item: item["start"], reverse=True):
            record = next((record for record in records
                           if record["start"] <= edit["start"] and edit["end"] <= record["end"]), None)
            if record is None:
                failed.append({**edit, "reason": "Edit crosses paragraph boundaries"})
                continue
            _apply_edit(record["nodes"], edit["start"] - record["start"],
                        edit["end"] - record["start"], edit["replacement"])
            applied.append({**edit, "paragraph": record["paragraph"]})
        formatting_changes = _tidy_styles(root, archive) if normalize_formatting else []
        preview = source
        for edit in applied:  # edits are still in descending source order
            preview = preview[:edit["start"]] + edit["replacement"] + preview[edit["end"]:]
        output = BytesIO()
        with ZipFile(output, "w") as target:
            for info in archive.infolist():
                payload = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True) if info.filename == "word/document.xml" else archive.read(info.filename)
                target.writestr(info, payload)
        result.update({
            "edits": list(reversed(applied)), "rejected_edits": result["rejected_edits"] + failed,
            "corrected_text": preview,
            "preview_blocks": _preview_blocks(root),
            "docx_base64": base64.b64encode(output.getvalue()).decode("ascii"),
            "formatting_changes": formatting_changes, "protected_paragraphs": skipped,
            "reviewed_paragraphs": len(records), "source_format": "docx",
            "notice": "Writing checks and bounded repairs cover eligible prose only. Original document parts are retained; changed text can reflow. References, equations, fields and complex paragraphs are left unchanged. Scientific correctness is not verified.",
        })
        if failed:
            result["status"] = "needs_review" if not result["errors"] else "partial"
            result.setdefault("remaining_issues", []).extend(failed)
        return result
