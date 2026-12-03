import argparse
from collections import Counter
from pathlib import Path
import re
import statistics
import subprocess
import tempfile
from time import perf_counter
from xml.sax.saxutils import escape, quoteattr
from xml.etree import ElementTree as ET
from datetime import datetime, timezone
from zipfile import ZIP_DEFLATED, ZipFile
def run_version(executable, graph, minimum_size, density, result_path):
    result_path.unlink(missing_ok=True)
    command = [
        str(executable), "M", "-l", str(minimum_size),
        str(graph), str(density), str(result_path),
    ]
    start = perf_counter()
    process = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    elapsed = perf_counter() - start
    if process.returncode:
        raise RuntimeError(f"{executable.name} 執行失敗（{process.returncode}）\n{process.stdout}")
    if not result_path.is_file():
        raise RuntimeError(f"{executable.name} 沒有產生結果檔\n{process.stdout}")
    calls = re.search(r"#calls of PCE_iter = (\d+)", process.stdout)
    prunes = re.search(r"Branches pruned by candidate EDGE bound = (\d+)", process.stdout)
    with result_path.open(encoding="utf-8") as result:
        cliques = [tuple(map(int, line.split())) for line in result if line.strip()]
    return elapsed, int(calls[1]) if calls else None, int(prunes[1]) if prunes else None, cliques
def write_workbook(path, sheets):
    """Write an Excel-compatible .xlsx using only Python standard libraries."""
    ns = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    rel_ns = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    pkg_ns = "http://schemas.openxmlformats.org/package/2006/relationships"
    ct_ns = "http://schemas.openxmlformats.org/package/2006/content-types"
    core_ns = "http://schemas.openxmlformats.org/package/2006/metadata/core-properties"
    def attr(value):
        return quoteattr(str(value))
    def safe_text(value):
        # XML 1.0 does not permit most ASCII control characters.
        txt = str(value)
        txt = "".join(c for c in txt if c in "\t\n\r" or ord(c) >= 32)
        return escape(txt)
    def col_letter(n):
        result = ""
        while n:
            n, remainder = divmod(n - 1, 26)
            result = chr(65 + remainder) + result
        return result
    def xml(body):
        return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' + body).encode("utf-8")
    def rel(number, kind, target):
        return (f'<Relationship Id="rId{number}" '
                f'Type="{rel_ns}/{kind}" Target={attr(target)}/>')
    workbook_sheets_xml = []
    workbook_relationships = []
    worksheet_types = []
    with ZipFile(path, "w", ZIP_DEFLATED, compresslevel=6) as archive:
        for index, (name, rows, widths, filter_header) in enumerate(sheets, 1):
            filename = f"xl/worksheets/sheet{index}.xml"
            workbook_sheets_xml.append(
                f'<sheet name={attr(name)} sheetId="{index}" r:id="rId{index}"/>'
            )
            workbook_relationships.append(rel(index, "worksheet", f"worksheets/sheet{index}.xml"))
            worksheet_types.append(
                f'<Override PartName="/{filename}" '
                'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            )
            row_count = len(rows)
            if row_count > 1_048_576:
                raise ValueError(f"工作表 {name} 有 {row_count} 列，超過 Excel 上限")
            col_count = max((len(row) for row in rows), default=1)
            dimension = f"A1:{col_letter(col_count)}{max(1, row_count)}"
            view = '<sheetViews><sheetView workbookViewId="0">'
            if filter_header:
                view += ('<pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/>'
                         '<selection pane="bottomLeft" activeCell="A2" sqref="A2"/>')
            view += '</sheetView></sheetViews>'
            cols = ''.join(
                f'<col min="{i}" max="{i}" width="{float(width):g}" customWidth="1"/>'
                for i, width in enumerate(widths, 1)
            )
            parts = [f'<dimension ref="{dimension}"/>', view, '<sheetFormatPr defaultRowHeight="15"/>']
            if cols:
                parts.append(f'<cols>{cols}</cols>')
            parts.append('<sheetData>')
            for row_index, row in enumerate(rows, 1):
                cells = []
                for column_index, value in enumerate(row, 1):
                    if value is None:
                        continue
                    cell_ref = f"{col_letter(column_index)}{row_index}"
                    if isinstance(value, str):
                        content = safe_text(value)
                        # Preserve leading/trailing spaces when present.
                        preserve = ' xml:space="preserve"' if value != value.strip() else ''
                        cells.append(
                            f'<c r="{cell_ref}" t="inlineStr"><is><t{preserve}>{content}</t></is></c>'
                        )
                    elif isinstance(value, (int, float)) and not isinstance(value, bool):
                        cells.append(f'<c r="{cell_ref}"><v>{value}</v></c>')
                    else:
                        cells.append(
                            f'<c r="{cell_ref}" t="inlineStr"><is><t>{safe_text(value)}</t></is></c>'
                        )
                parts.append(f'<row r="{row_index}">{"".join(cells)}</row>')
            parts.append('</sheetData>')
            if filter_header and row_count:
                parts.append(f'<autoFilter ref="A1:{col_letter(col_count)}{row_count}"/>')
            worksheet_xml = f'<worksheet xmlns="{ns}">{"".join(parts)}</worksheet>'
            archive.writestr(filename, xml(worksheet_xml))
        workbook_xml = (
            f'<workbook xmlns="{ns}" xmlns:r="{rel_ns}">'
            '<bookViews><workbookView activeTab="0"/></bookViews>'
            f'<sheets>{"".join(workbook_sheets_xml)}</sheets>'
            '</workbook>'
        )
        archive.writestr('xl/workbook.xml', xml(workbook_xml))
        styles = (
            f'<styleSheet xmlns="{ns}">'
            '<fonts count="1"><font><sz val="11"/><name val="Calibri"/></font></fonts>'
            '<fills count="2"><fill><patternFill patternType="none"/></fill>'
            '<fill><patternFill patternType="gray125"/></fill></fills>'
            '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
            '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
            '<cellXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/></cellXfs>'
            '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>'
            '</styleSheet>'
        )
        archive.writestr('xl/styles.xml', xml(styles))
        workbook_relationships.append(rel(len(sheets) + 1, 'styles', 'styles.xml'))
        archive.writestr('xl/_rels/workbook.xml.rels', xml(
            f'<Relationships xmlns="{pkg_ns}">{"".join(workbook_relationships)}</Relationships>'
        ))
        archive.writestr('_rels/.rels', xml(
            f'<Relationships xmlns="{pkg_ns}">{rel(1, "officeDocument", "xl/workbook.xml")}</Relationships>'
        ))
        content_type_xml = (
            f'<Types xmlns="{ct_ns}">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
            f'{"".join(worksheet_types)}</Types>'
        )
        archive.writestr('[Content_Types].xml', xml(content_type_xml))

    # Check every generated XML part immediately; report any malformed XML.
    with ZipFile(path) as archive:
        bad_member = archive.testzip()
        if bad_member is not None:
            raise ValueError(f"Excel ZIP 損壞：{bad_member}")
        for filename in archive.namelist():
            if filename.endswith(('.xml', '.rels')):
                ET.fromstring(archive.read(filename))
EXCEL_DETAIL_ROWS_PER_SHEET = 500_000  # 每張明細最多 50 萬筆，低於 Excel 1,048,576 列限制
def workbook_sheets(args, times, results):
    original, candidate = results
    old_cliques, new_cliques = original[3], candidate[3]
    old_sets = Counter(tuple(sorted(vertices)) for vertices in old_cliques)
    new_sets = Counter(tuple(sorted(vertices)) for vertices in new_cliques)
    original_time, candidate_time = map(statistics.median, times)
    call_delta = candidate[1] - original[1] if original[1] is not None and candidate[1] is not None else None
    summary = [
        ["FPCE 實驗結果"],
        ["輸入圖檔", args.graph.name],
        ["最小頂點數", args.min_size],
        ["最低邊密度", args.density],
        ["每版執行次數", args.runs],
        ["指標", "作者原版", "改良版", "改良版 − 原版"],
        ["偽團數", len(old_cliques), len(new_cliques), len(new_cliques) - len(old_cliques)],
        ["遞迴呼叫次數", original[1], candidate[1], call_delta],
        ["候選頂點剪枝觸發次數", original[2], candidate[2]],
        ["執行時間中位數（秒）", round(original_time, 6), round(candidate_time, 6), round(candidate_time - original_time, 6)],
        ["輸出集合比對", "一致" if old_sets == new_sets else "不同"],
        [],
        ["輪次", "作者原版（秒）", "改良版（秒）"],
    ]
    summary.extend([i, round(old, 6), round(new, 6)] for i, (old, new) in enumerate(zip(*times), 1))
    sheets = [("新舊版比較", summary, (34, 24, 24, 24), False)]
    for label, cliques in (("原版偽團", old_cliques), ("改良版偽團", new_cliques)):
        # 第一列是欄名，每張表最多存放 50 萬筆資料。
        # 這樣即使輸出超過百萬組偽團，也不會超過 Excel 工作表的列數限制。
        for start in range(0, len(cliques), EXCEL_DETAIL_ROWS_PER_SHEET):
            number = start // EXCEL_DETAIL_ROWS_PER_SHEET + 1
            chunk = cliques[start:start + EXCEL_DETAIL_ROWS_PER_SHEET]
            detail_rows = [["行號", "頂點數", "頂點 ID（空白分隔）"]]
            detail_rows.extend(
                [start + i, len(vertices), " ".join(map(str, vertices))]
                for i, vertices in enumerate(chunk, 1)
            )
            sheets.append((f"{label}_{number}", detail_rows, (10, 12, 80), True))
        if not cliques:
            sheets.append((f"{label}_1", [["行號", "頂點數", "頂點 ID（空白分隔）"]], (10, 12, 80), True))
    return sheets
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph", type=Path, default=Path("biogrid.grh"))
    parser.add_argument("--original", type=Path, default=Path("code/FPCE/fpce"))
    parser.add_argument("--candidate", type=Path, default=Path("code/FPCE/fpce_candidate"))
    parser.add_argument("--min-size", type=int, default=10)
    parser.add_argument("--density", type=float, default=0.9)
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--output", type=Path, default=Path("FPCE_BioGRID_results.xlsx"))
    args = parser.parse_args()
    if args.runs < 1 or args.min_size < 2 or not 0 < args.density <= 1:
        parser.error("執行次數至少為 1，最小頂點數至少為 2，密度須大於 0 且不超過 1。")
    if args.output.suffix.lower() != ".xlsx":
        parser.error("輸出檔名須以 .xlsx 結尾。")
    graph = args.graph.resolve()
    executables = [args.original.resolve(), args.candidate.resolve()]
    for input_path in [graph, *executables]:
        if not input_path.is_file():
            parser.error(f"找不到檔案 {input_path}")
    times = [[], []]
    results = [None, None]
    try:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="fpce-export-", dir=args.output.parent) as temp_dir:
            temporary = Path(temp_dir)
            for round_index in range(args.runs):
                order = (0, 1) if round_index % 2 == 0 else (1, 0)
                for version in order:
                    elapsed, calls, prunes, cliques = run_version(
                        executables[version], graph, args.min_size, args.density,
                        temporary / f"{version}.out",
                    )
                    times[version].append(elapsed)
                    results[version] = (elapsed, calls, prunes, cliques)
            staged = temporary / "report.xlsx"
            write_workbook(staged, workbook_sheets(args, times, results))
            staged.replace(args.output)
    except (OSError, RuntimeError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print(f"Excel 已輸出到 {args.output.resolve()}")
    print(f"原版 {len(results[0][3]):,} 組，時間中位數 {statistics.median(times[0]):.4f} 秒")
    print(f"改良版 {len(results[1][3]):,} 組，時間中位數 {statistics.median(times[1]):.4f} 秒")
if __name__ == "__main__":
    main()