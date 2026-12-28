"""Read exact stress values and test outcomes at archived worksheet addresses."""

from fractions import Fraction
from pathlib import PurePosixPath
from xml.etree import ElementTree as ET
from zipfile import ZipFile


def need(condition, detail):
    if not condition:
        raise ValueError(detail)


def read_tests(path, sheet_plan):
    with ZipFile(path) as book:
        strings = [node.findtext("{*}t") for node in ET.fromstring(book.read("xl/sharedStrings.xml"))]
        relationships = {node.attrib["Id"]: node.attrib["Target"]
                         for node in ET.fromstring(book.read("xl/_rels/workbook.xml.rels"))}
        workbook = ET.fromstring(book.read("xl/workbook.xml"))
        sheets = workbook.findall("./{*}sheets/{*}sheet")
        need({s.attrib["name"] for s in sheets} == set(sheet_plan), "frozen source worksheet roster")
        for sheet in sheets:
            name = sheet.attrib["name"]
            relation = sheet.attrib["{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"]
            member = PurePosixPath("xl") / relationships[relation]
            need(member.parts[:2] == ("xl", "worksheets") and len(member.parts) == 3, "worksheet source path")
            xml = ET.fromstring(book.read(str(member)))
            need(not xml.findall(".//{*}f"), "stored numeric observations and no formulas")
            table = xml.findall("./{*}sheetData/{*}row")
            headers = {cell.attrib["r"]: strings[int(cell.findtext("{*}v"))]
                       for cell in table[0] if cell.attrib["r"] in {c + "1" for c in "ABCDEF"}}
            need(list(headers.values()) == ["Sm", "Tm", "Sa", "Ta", "Nexp", "crack"], "native column identities")
            records = []
            for position, row in enumerate(table[1:], 2):
                need(int(row.attrib["r"]) == position, "contiguous source addresses")
                cells = {c.attrib["r"]: c for c in row if c.findtext("{*}v") is not None}
                selected = [cells[c + str(position)] for c in "ABCDEF"]
                need(all(c.get("t", "n") == "n" for c in selected), "literal numeric test cells")
                tokens = [c.findtext("{*}v") for c in selected]
                stress = tuple(map(Fraction, tokens[:4]))
                cycles, event = Fraction(tokens[4]), int(tokens[5])
                note = cells.get(f"G{position}")
                need(cycles > 0 and event in (0, 1)
                     and ((note is None and event == 1) or
                          (note is not None and event == 0 and note.get("t") == "s"
                           and strings[int(note.findtext("{*}v"))] == "runout")),
                     "publisher runout flag agrees with source note")
                need(stress[0] >= 0 and stress[1] >= 0 and stress[3] >= 0, "source stress domains")
                records.append((position, stress, cycles, event))
            expected = sheet_plan[name]
            need(len(records) == expected["records"] and sum(1 - r[-1] for r in records) == expected["runouts"],
                 "complete experimental roster and stopping labels")
            yield name, records
