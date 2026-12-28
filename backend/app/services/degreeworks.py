"""Read an incomplete 2024–25 IS worksheet. Never persist a student document."""
import re
import pymupdf


def parse_pdf(raw):
    try:
        with pymupdf.open(stream=raw, filetype="pdf") as pdf:
            if pdf.needs_pass or not 1 <= len(pdf) <= 40:
                raise ValueError
            text = " ".join(" ".join(p.get_text().split()) for p in pdf)
    except Exception as exc:
        raise ValueError("Unreadable worksheet") from exc
    return audit(text)


def audit(text):
    def find(pattern):
        match = re.search(pattern, text, re.I)
        if not match:
            raise ValueError("Unsupported worksheet")
        return match.groups()

    find(r"Information Systems BS")
    find(r"Catalog year: 2024-2025")
    date, requirements, credits = find(r"Audit date (\d{2}\.\d{2}\.\d{4}).{0,180}?(\d+)% (\d+)%")
    overall, = find(r"Overall GPA (\d[.,]\d+)")
    major, minimum = find(r"Your GPA is (\d[.,]\d+); a GPA of (\d[.,]\d+) is required")
    transfer, = find(r"Transfer Credits (\d+)")
    rows = []
    for title, label in [
        ("Degree", r"A minimum of (\d+) Credits are required"),
        ("Liberal arts", r"(\d+) Credits Required in Liberal Arts"),
        ("Upper level", r"(\d+) Upper-Level Credits Required"),
        ("Engineering", r"(\d+) Engineering Credits Required"),
    ]:
        required, applied, left = map(int, find(label + r"\. You have earned (\d+) credits.{0,95}?You need (\d+) more credits"))
        if required != applied + left:
            raise ValueError("Inconsistent credit totals")
        rows.append(dict(title=title, applied=applied, required=required, left=left))
    total = rows[0]
    if total["required"] != 126 or int(transfer) > total["applied"] or not 0 <= int(requirements) <= 100:
        raise ValueError("Unsupported audit")
    if abs(100 * total["applied"] / 126 - int(credits)) > 1:
        raise ValueError("Credit percentage mismatch")
    # Only explicit unsatisfied blocks. Do not infer waivers from the suggested course outline.
    pending = []
    for term, pattern, title in [
        ("GenEd", "AESTHETICS .{0,10}", "Aesthetics · A"),
        ("GenEd", "HUMANITIES .{0,10}", "Humanities · H"),
        ("GenEd", "Social Justice .{0,10}", "US Diversity · USD"),
        ("3", r"Coming of Voice .{0,10}", "WRIT 111 · confirm substitution with advisor"),
        ("5", "Two Turkish History Courses Required", "Two history courses · HIST 100 / 200 / 3ME / 3EH"),
        ("5", "Operating Systems Required", "CS 350 · ISE 302"),
        ("5", "Software Engineering Required", "CS 345 · ISE 304"),
        ("5", "Analysis of Algorithms", "CS 375 · ISE 315"),
        ("6", "Database Systems required", "CS 432 · ISE 305"),
        ("6", "IT Sys Anal and Des", "MIS 323 · ISE 307"),
        ("6", "One course in Information Ethics", "PHIL 3xx"),
        ("7", "Senior Project I", "CS 485"),
        ("8", "Senior Project II", "CS 486"),
        ("8", "Network Security", "CS 431 / 427 / 458"),
        ("8", "Project Management Required", "CS 402"),
        ("8", "ITU Confirmation Course", "DDP COMP"),
    ]:
        if re.search(pattern + r" Still needed:", text, re.I):
            pending.append([term, title])
    for block in re.split(r"(?=Year (?:3|4|IV):? (?:Fall|Spring))", text):
        start = re.match(r"Year (3|4|IV):? (Fall|Spring)", block)
        if not start:
            continue
        term = (5 if start[1] == "3" else 7) + int(start[2] == "Spring")
        if re.search("One Technical Electives?(?: Required)? Still needed:", block):
            pending.append([str(term), "Technical elective · EDD / WTSN TRTE / CS 3xx" if term < 7 else "Technical elective · approved CS list"])
        if "Independent Study Still needed: 2 Credits in CS 397" in block:
            pending.append([str(term), "CS 397 · 2 credits"])
    options = re.search(r"One Technical Elective Still needed: 1 Class in CS ([0-9A-Z]+(?: or [0-9A-Z]+)+)", text)
    electives = list(dict.fromkeys(options[1].split(" or "))) if options else []
    transfers = {}
    for source, targets in {
        "MTH101": ["MATH 224", "MATH 225"], "MTH102": ["MATH 226", "MATH 227"],
        "ISE101": ["CS 110"], "ISE102": ["CS 2XX"], "ISE111": ["MATH 304"],
        "ISE112": ["MATH 314"], "PHY127": ["PHYS 131"], "GED103": ["HIST XXX"],
        "TUR101": ["LART XXX"], "TUR102": ["LART XXX"],
    }.items():
        confirmed = [code for code in targets if re.search(
            rf"\b{code}\b(?:(?!Satisfied by:).){{0,220}}Satisfied by: {source}\b", text)]
        if confirmed:
            transfers["PHY127 + lab" if source == "PHY127" else source] = confirmed
    def gpa(s):
        return float(s.replace(",", "."))
    return dict(date=date, rows=rows, requirements=int(requirements), credits=int(credits),
                transfer=int(transfer), overall=gpa(overall), major=gpa(major), minimum=gpa(minimum),
                transfers=transfers, pending=sorted(pending), electives=electives,
                writing=bool(re.search(r"Joint Composition.{0,40}EML 218", text)),
                excluded=bool(re.search(r"DDP 304 .{0,80}Max of zero", text)))
