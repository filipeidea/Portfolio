"""Second step after edit_cv_pdf.py: Senior Architect since 2024 (Filipe, 22 Dec 2026).
Usage: python3 tools/cv_senior.py <cv.pdf> <output.pdf>
Uses only characters already in the CV's embedded Helvetica Light."""
import re, sys
import pikepdf

EDITS = {  # whole line -> replacement, page 1
    "Architect": "Senior Architect",
    "Architect with over ten years of ": "Senior architect with over ten years of ",
    "Architect · São Paulo, Brazil": "Senior Architect since 2024 · São Paulo, Brazil",
}
pdf = pikepdf.open(sys.argv[1])
page = pdf.pages[0]
cmap = page.Resources.Font["/T1_2"].ToUnicode.read_bytes().decode("latin1")
dec = {}
for blk in re.findall(r"beginbfchar(.*?)endbfchar", cmap, re.S):
    for a, b in re.findall(r"<(\w+)>\s*<(\w+)>", blk):
        dec[int(a, 16)] = bytes.fromhex(b).decode("utf-16-be")
for blk in re.findall(r"beginbfrange(.*?)endbfrange", cmap, re.S):
    for a, b, c in re.findall(r"<(\w+)>\s*<(\w+)>\s*<(\w+)>", blk):
        for k in range(int(a, 16), int(b, 16) + 1):
            dec[k] = chr(int(c, 16) + k - int(a, 16))
enc = {v: k for k, v in dec.items()}
todo, font, out = dict(EDITS), None, []
for operands, op in pikepdf.parse_content_stream(page):
    if str(op) == "Tf": font = str(operands[0])
    if str(op) in ("TJ", "Tj") and font == "/T1_2":
        arr = operands[0] if str(op) == "TJ" else [operands[0]]
        text = "".join(dec.get(b, "?") for e in arr if isinstance(e, pikepdf.String) for b in bytes(e))
        if text in todo:
            new = bytes(enc[ch] for ch in todo.pop(text))
            operands, op = [pikepdf.Array([pikepdf.String(new)])], pikepdf.Operator("TJ")
    out.append((operands, op))
if todo: raise SystemExit(f"not found: {list(todo)}")
page.Contents = pdf.make_stream(pikepdf.unparse_content_stream(out))
pdf.docinfo["/Title"] = "Filipe Meltzer — Senior Architect — CV"
pdf.docinfo["/Subject"] = "Curriculum vitae: senior architect based in São Paulo, Brazil"
pdf.save(sys.argv[2])
