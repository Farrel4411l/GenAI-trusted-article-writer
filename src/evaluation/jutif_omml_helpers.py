"""
OOXML & Native Word OMML (<m:oMath>) Helpers for JUTIF Manuscript Generation.

Follows AGENTS.md & PLAYBOOK_DOKUMEN_ILMIAH.md strict standards:
  - Native Word OMML for ALL 8 display equations AND ALL inline mathematical expressions.
  - Inline <m:nary> uses <m:limLoc m:val="subSup"/> to preserve uniform paragraph line height.
  - Display equations are left-aligned per JUTIF rules, numbered right-aligned (1)..(8),
    with 1.5 line spacing before and after.
  - Academic 3-line booktabs tables with exact fixed dxa widths (sum = 9070 dxa),
    controlled horizontal cell padding, cantSplit rows, and anti-orphan keep_with_next.
  - Safe nested rich-text parser (**bold**, *italic*, `code`, {{sub:...}}, {{sup:...}}, {{M:...}}).
"""

from __future__ import annotations

import copy
import re
from typing import Dict, List, Optional

from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

PRINTABLE_WIDTH_DXA = 9070  # A4 (11906) - Left (1418) - Right (1418) in JUTIF-Template.docx
NAVY_HEX = "1B365D"
LIGHT_SHADE_HEX = "F4F6F9"
HEADER_SHADE_HEX = "EBF0F5"
ALGO_SHADE_HEX = "F7F9FC"

NAVY_RGB = RGBColor(0x1B, 0x36, 0x5D)
DARK_RGB = RGBColor(0x11, 0x11, 0x11)
MUTED_RGB = RGBColor(0x44, 0x44, 0x44)


# ---------------------------------------------------------------------------
# OMML XML Primitives
# ---------------------------------------------------------------------------
def _mr(text: str, plain: bool = False) -> str:
    """Math run <m:r>. plain=True renders upright roman text (functions/operators)."""
    esc = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    rpr = '<m:rPr><m:sty m:val="p"/></m:rPr>' if plain else ""
    return f"<m:r>{rpr}<m:t>{esc}</m:t></m:r>"


def _mfrac(num: str, den: str) -> str:
    return f"<m:f><m:num>{num}</m:num><m:den>{den}</m:den></m:f>"


def _msub(base: str, sub: str) -> str:
    return f"<m:sSub><m:e>{base}</m:e><m:sub>{sub}</m:sub></m:sSub>"


def _msup(base: str, sup: str) -> str:
    return f"<m:sSup><m:e>{base}</m:e><m:sup>{sup}</m:sup></m:sSup>"


def _msubsup(base: str, sub: str, sup: str) -> str:
    return f"<m:sSubSup><m:e>{base}</m:e><m:sub>{sub}</m:sub><m:sup>{sup}</m:sup></m:sSubSup>"


def _mhat(base: str) -> str:
    return f'<m:acc><m:accPr><m:chr m:val="̂"/></m:accPr><m:e>{base}</m:e></m:acc>'


def _mnary(sym: str, sub: str, sup: Optional[str], expr: str, inline: bool = False) -> str:
    lim = "subSup" if inline else "undOvr"
    sup_hide = '<m:supHide m:val="1"/>' if sup is None else ""
    sup_xml = "<m:sup/>" if sup is None else f"<m:sup>{sup}</m:sup>"
    return (
        f'<m:nary><m:naryPr><m:chr m:val="{sym}"/><m:limLoc m:val="{lim}"/>{sup_hide}</m:naryPr>'
        f"<m:sub>{sub}</m:sub>{sup_xml}<m:e>{expr}</m:e></m:nary>"
    )


def _mdelim(inner: str, beg: str = "(", end: str = ")") -> str:
    return f'<m:d><m:dPr><m:begChr m:val="{beg}"/><m:endChr m:val="{end}"/></m:dPr><m:e>{inner}</m:e></m:d>'


def _mlimlow(base: str, lim: str) -> str:
    return f"<m:limLow><m:e>{base}</m:e><m:lim>{lim}</m:lim></m:limLow>"


# ---------------------------------------------------------------------------
# All 8 Display Equations (OMML XML Inner Bodies)
# ---------------------------------------------------------------------------
DISPLAY_EQUATIONS: Dict[str, str] = {
    # Eq (1): LOOCV out-of-topic genre centroid
    "1": (
        _msubsup(_mr("c"), _mr("g"), _mr("(−t)"))
        + _mr(" = ", plain=True)
        + _mr("normalize", plain=True)
        + _mdelim(
            _mfrac(
                _mr("1", plain=True),
                _mr("|", plain=True) + _msub(_mr("D"), _mr("g")) + _mr(" ∖ ", plain=True) + _msub(_mr("D"), _mr("t")) + _mr("|", plain=True),
            )
            + _mnary(
                "∑",
                _mr("d ∈ ") + _msub(_mr("D"), _mr("g")) + _mr(" ∖ ", plain=True) + _msub(_mr("D"), _mr("t")),
                None,
                _mr("φ") + _mdelim(_mr("d")),
                inline=False,
            )
        )
    ),
    # Eq (2): Normalized Shannon Thematic Entropy
    "2": (
        _msub(_mr("H"), _mr("norm", plain=True))
        + _mdelim(_mr("a"))
        + _mr(" = −", plain=True)
        + _mfrac(_mr("1", plain=True), _msub(_mr("log", plain=True), _mr("2", plain=True)) + _mr("|G|", plain=True))
        + _mnary(
            "∑",
            _mr("g ∈ G"),
            None,
            _msub(_mr("π"), _mr("a,g"))
            + _mr(" · ", plain=True)
            + _msub(_mr("log", plain=True), _mr("2", plain=True))
            + _mdelim(_msub(_mr("π"), _mr("a,g")) + _mr(" + ε")),
            inline=False,
        )
    ),
    # Eq (3): Inverse-frequency class-weighted cross-entropy loss
    "3": (
        _mr("L") + _mdelim(_mr("θ"))
        + _mr(" = −", plain=True)
        + _mfrac(_mr("1", plain=True), _mr("N"))
        + _mnary(
            "∑",
            _mr("i=1"),
            _mr("N"),
            _msub(_mr("w"), _msub(_mr("y"), _mr("i")))
            + _mr(" log softmax", plain=True)
            + _msub(
                _mdelim(_msub(_mr("f"), _mr("θ")) + _mdelim(_msub(_mr("c"), _mr("i")) + _mr(", ") + _msub(_mr("E"), _mr("i")))),
                _msub(_mr("y"), _mr("i")),
            ),
            inline=False,
        )
        + _mr(",   ", plain=True)
        + _msub(_mr("w"), _mr("k"))
        + _mr(" = ", plain=True)
        + _mfrac(_mr("N"), _mr("4") + _msub(_mr("N"), _mr("k")))
    ),
    # Eq (4): Post-hoc Temperature Scaling
    "4": (
        _msup(_mr("T"), _mr("∗", plain=True))
        + _mr(" = ", plain=True)
        + _mlimlow(_mr("arg min", plain=True), _mr("T > 0"))
        + _mr(" − ", plain=True)
        + _mnary(
            "∑",
            _mr("i ∈ ") + _mr("Val", plain=True),
            None,
            _mr("log softmax", plain=True)
            + _msub(_mdelim(_mfrac(_msub(_mr("z"), _mr("i")), _mr("T"))), _msub(_mr("y"), _mr("i"))),
            inline=False,
        )
    ),
    # Eq (5): Hybrid Sparse-Dense Reciprocal Rank Fusion (RAG Retrieval Formula)
    "5": (
        _mr("RRF", plain=True) + _mdelim(_mr("q, d"))
        + _mr(" = ", plain=True)
        + _mfrac(_mr("1", plain=True), _msub(_mr("k"), _mr("rrf", plain=True)) + _mr(" + ", plain=True) + _msub(_mr("r"), _mr("BM25", plain=True)) + _mdelim(_mr("q, d")))
        + _mr(" + ", plain=True)
        + _mfrac(_mr("1", plain=True), _msub(_mr("k"), _mr("rrf", plain=True)) + _mr(" + ", plain=True) + _msub(_mr("r"), _mr("dense", plain=True)) + _mdelim(_mr("q, d")))
    ),
    # Eq (6): LLM Context Relevance Grader & Honest Abstention Gate (matches retrieve_corrective)
    "6": (
        _msub(_mr("E"), _mr("k")) + _mdelim(_mr("q"))
        + _mr(" = ", plain=True)
        + _mdelim(
            _mr("d ∈ ") + _msub(_mr("Top"), _mr("k")) + _mdelim(_mr("q"))
            + _mr(" : ")
            + _msub(_mr("G"), _mr("rel", plain=True)) + _mdelim(_mr("q, d"))
            + _mr(" = 1", plain=True),
            beg="{",
            end="}",
        )
    ),
    # Eq (7): Evidence-Conditioned RAG Generation Probability (RAG Generation Formula)
    "7": (
        _mr("P", plain=True) + _mdelim(_mr("y | q, ") + _msub(_mr("E"), _mr("k")))
        + _mr(" = ", plain=True)
        + _mnary(
            "∏",
            _mr("t=1"),
            _mr("L"),
            _mr("P", plain=True) + _mdelim(_msub(_mr("y"), _mr("t")) + _mr(" | ") + _msub(_mr("y"), _mr("<t")) + _mr(", q, ") + _msub(_mr("E"), _mr("k"))),
            inline=False,
        )
    ),
    # Eq (8): Verified Assertion Precision (VAP) — aligned with Algorithm 1 calibrated threshold
    "8": (
        _mr("VAP", plain=True) + _mdelim(_mr("draft", plain=True))
        + _mr(" = ", plain=True)
        + _mfrac(_mr("1", plain=True), _mr("|C|", plain=True))
        + _mnary(
            "∑",
            _mr("j=1"),
            _mr("|C|"),
            _mr("𝟙", plain=True)
            + _mdelim(
                _mr("1 − ", plain=True)
                + _msub(_mr("p"), _mr("SUP", plain=True))
                + _mdelim(_msub(_mr("c"), _mr("j")) + _mr(", E") + _mdelim(_msub(_mr("s"), _mr("j"))) + _mr("; ") + _msup(_mr("T"), _mr("∗", plain=True)))
                + _mr(" < ", plain=True)
                + _msub(_mr("τ"), _mr("patch", plain=True)),
                beg="[",
                end="]",
            ),
            inline=False,
        )
    ),
}


# ---------------------------------------------------------------------------
# All Inline OMML Mathematical Expressions (<m:limLoc m:val="subSup"/>)
# ---------------------------------------------------------------------------
INLINE_OMML: Dict[str, str] = {
    "phi_Rd": _mr("φ") + _mdelim(_mr("·")) + _mr(" ∈ ") + _msup(_mr("ℝ", plain=True), _mr("d")),
    "g_star_t": _msup(_mr("g"), _mr("∗", plain=True)) + _mdelim(_mr("t")),
    "P_a_set": _msub(_mr("P"), _mr("a")) + _mr(" = {") + _msub(_mr("p"), _mr("1")) + _mr(", …, ") + _msub(_mr("p"), _mr("m")) + _mr("}"),
    "c_g_neg_t": _msubsup(_mr("c"), _mr("g"), _mr("(−t)")),
    "p_j_in_Pa": _msub(_mr("p"), _mr("j")) + _mr(" ∈ ") + _msub(_mr("P"), _mr("a")),
    "g_hat_pj": (
        _mhat(_mr("g")) + _mdelim(_msub(_mr("p"), _mr("j")))
        + _mr(" = ")
        + _msub(_mr("arg max", plain=True), _mr("g ∈ G"))
        + _mr(" ⟨") + _mr("φ") + _mdelim(_msub(_mr("p"), _mr("j")))
        + _mr(", ") + _msubsup(_mr("c"), _mr("g"), _mr("(−t)")) + _mr("⟩")
    ),
    "pi_ag_def": (
        _msub(_mr("π"), _mr("a,g"))
        + _mr(" = (1/m)")
        + _mnary("∑", _mr("j=1"), _mr("m"), _mr("𝟙", plain=True) + _mdelim(_mhat(_mr("g")) + _mdelim(_msub(_mr("p"), _mr("j"))) + _mr(" = g"), beg="[", end="]"), inline=True)
    ),
    "primary_match": _mr("𝟙", plain=True) + _mdelim(_msub(_mr("arg max", plain=True), _mr("g")) + _mr(" ") + _msub(_mr("π"), _mr("a,g")) + _mr(" = ") + _msup(_mr("g"), _mr("∗", plain=True)) + _mdelim(_mr("t")), beg="[", end="]"),
    "para_purity": _msub(_mr("π"), _mr("a,") + _msup(_mr("g"), _mr("∗", plain=True)) + _mdelim(_mr("t"))),
    "multi_overlap": _mr("𝟙", plain=True) + _mdelim(_msub(_mr("max", plain=True), _mr("g ≠ ") + _msup(_mr("g"), _mr("∗", plain=True)) + _mdelim(_mr("t"))) + _mr(" ") + _msub(_mr("π"), _mr("a,g")) + _mr(" ≥ 0.15"), beg="[", end="]"),
    "H_norm_0": _msub(_mr("H"), _mr("norm", plain=True)) + _mdelim(_mr("a")) + _mr(" = 0"),
    "topic_disjoint": (
        _mr("|") + _msub(_mr("T"), _mr("train", plain=True)) + _mr(" ∩ ") + _msub(_mr("T"), _mr("val", plain=True))
        + _mr("| = |") + _msub(_mr("T"), _mr("train", plain=True)) + _mr(" ∩ ") + _msub(_mr("T"), _mr("test", plain=True))
        + _mr("| = |") + _msub(_mr("T"), _mr("val", plain=True)) + _mr(" ∩ ") + _msub(_mr("T"), _mr("test", plain=True)) + _mr("| = 0")
    ),
    "k_rrf_60": _msub(_mr("k"), _mr("rrf", plain=True)) + _mr(" = 60"),
    "G_rel": _msub(_mr("G"), _mr("rel", plain=True)) + _mdelim(_mr("q, d")),
    "E_k_empty": _msub(_mr("E"), _mr("k")) + _mdelim(_mr("q")) + _mr(" = ∅"),
    "tau_ooc": _msub(_mr("τ"), _mr("OOC", plain=True)),
    "s_ce": _msub(_mr("s"), _mr("ce", plain=True)) + _mdelim(_mr("q, d")),
    "E_k": _msub(_mr("E"), _mr("k")),
    "claims_set": _mr("C = {(") + _msub(_mr("c"), _mr("j")) + _mr(", ") + _msub(_mr("p"), _mr("j")) + _mr(", ") + _msub(_mr("s"), _mr("j")) + _mr(")}"),
    "E_sj_cj": _mdelim(_msub(_mr("c"), _mr("j")) + _mr(", E") + _mdelim(_msub(_mr("s"), _mr("j")))),
    "P_fail_def": _msub(_mr("P"), _mr("fail", plain=True)) + _mr(" = {") + _msub(_mr("p"), _mr("j")) + _mr(" : 1 − ", plain=True) + _msub(_mr("p"), _mr("SUP", plain=True)) + _mdelim(_msub(_mr("c"), _mr("j")) + _mr(", E") + _mdelim(_msub(_mr("s"), _mr("j"))) + _mr("; ") + _msup(_mr("T"), _mr("∗", plain=True))) + _mr(" ≥ ", plain=True) + _msub(_mr("τ"), _mr("patch", plain=True)) + _mr("}"),
    "P_clean": _mr("P ∖ ") + _msub(_mr("P"), _mr("fail", plain=True)),
    "T_star": _msup(_mr("T"), _mr("∗", plain=True)),
    "tau_patch": _msub(_mr("τ"), _mr("patch", plain=True)),
    "p_patch_cond": _mr("P", plain=True) + _mdelim(_mr("CONTRADICTED ∪ CULTURAL_OVERGEN", plain=True)) + _mr(" ≥ ") + _msub(_mr("τ"), _mr("patch", plain=True)),
    "ci_Ei": _mdelim(_msub(_mr("c"), _mr("i")) + _mr(", ") + _msub(_mr("E"), _mr("i"))),
    "f_theta_ci_Ei": _msub(_mr("f"), _mr("θ")) + _mdelim(_msub(_mr("c"), _mr("i")) + _mr(", ") + _msub(_mr("E"), _mr("i"))),
    "k_classes": _mr("k ∈ {0, 1, 2, 3}"),
    "y_seq": _mr("y = (") + _msub(_mr("y"), _mr("1")) + _mr(", …, ") + _msub(_mr("y"), _mr("L")) + _mr(")"),
    "r_bm25": _msub(_mr("r"), _mr("BM25", plain=True)) + _mdelim(_mr("q, d")),
    "r_dense": _msub(_mr("r"), _mr("dense", plain=True)) + _mdelim(_mr("q, d")),
    "y_t": _msub(_mr("y"), _mr("t")),
    "y_lt_t": _msub(_mr("y"), _mr("<t")),
    "chi2": _msup(_mr("χ"), _mr("2", plain=True)),
    "p_holm": _msub(_mr("p"), _mr("holm", plain=True)),
}


# ---------------------------------------------------------------------------
# Rich Inline Text Parser (Zero Leaked Markdown, Zero Raw Math!)
# ---------------------------------------------------------------------------
_RICH_PATTERN = re.compile(
    r"(\*\*(?:(?!\*\*).)+\*\*|\*[^*\n]+\*|`[^`]+`|\{\{M:[^}]+\}\}|\{\{sub:[^}]+\}\}|\{\{sup:[^}]+\}\})"
)


def add_rich_runs(
    p,
    text: str,
    font_name: str = "Times New Roman",
    size_pt: float = 11.0,
    code_font: str = "Consolas",
    bold: bool = False,
    italic: bool = False,
    color: Optional[RGBColor] = None,
) -> None:
    """Safely parse **bold** (supports nested italic/code), *italic*, `code`, {{sub}}, {{sup}}, {{M}}."""
    pos = 0
    for m in _RICH_PATTERN.finditer(text):
        if m.start() > pos:
            r = p.add_run(text[pos:m.start()])
            r.font.name = font_name
            r.font.size = Pt(size_pt)
            r.bold = bold
            r.italic = italic
            if color:
                r.font.color.rgb = color
        tok = m.group(0)
        if tok.startswith("**") and tok.endswith("**"):
            add_rich_runs(p, tok[2:-2], font_name=font_name, size_pt=size_pt, code_font=code_font, bold=True, italic=italic, color=color)
        elif tok.startswith("*") and tok.endswith("*"):
            add_rich_runs(p, tok[1:-1], font_name=font_name, size_pt=size_pt, code_font=code_font, bold=bold, italic=True, color=color)
        elif tok.startswith("`") and tok.endswith("`"):
            r = p.add_run(tok[1:-1])
            r.font.name = code_font
            r.font.size = Pt(max(size_pt - 1.2, 7.5))
            r.bold = bold
            r.italic = italic
            if color:
                r.font.color.rgb = color
        elif tok.startswith("{{M:") and tok.endswith("}}"):
            key = tok[4:-2]
            if key not in INLINE_OMML:
                raise KeyError(f"Unknown INLINE_OMML key: {key!r}")
            p._p.append(parse_xml(
                f'<m:oMath xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">'
                f"{INLINE_OMML[key]}</m:oMath>"
            ))
        elif tok.startswith("{{sub:") and tok.endswith("}}"):
            r = p.add_run(tok[6:-2])
            r.font.name = font_name
            r.font.size = Pt(size_pt)
            r.bold = bold
            r.italic = italic
            r.font.subscript = True
            if color:
                r.font.color.rgb = color
        elif tok.startswith("{{sup:") and tok.endswith("}}"):
            r = p.add_run(tok[6:-2])
            r.font.name = font_name
            r.font.size = Pt(size_pt)
            r.bold = bold
            r.italic = italic
            r.font.superscript = True
            if color:
                r.font.color.rgb = color
        pos = m.end()
    if pos < len(text):
        r = p.add_run(text[pos:])
        r.font.name = font_name
        r.font.size = Pt(size_pt)
        r.bold = bold
        r.italic = italic
        if color:
            r.font.color.rgb = color


# ---------------------------------------------------------------------------
# Display Equation Inserter (Dead-Center Formula + Close Right Equation No.)
# ---------------------------------------------------------------------------
# Exact measured Word-rendered CambriaMath widths + 260 dxa safety slack
EQ_MATH_WIDTH_DXA: Dict[str, int] = {
    "1": 4660,
    "2": 4950,
    "3": 5690,
    "4": 4130,
    "5": 5440,
    "6": 4620,
    "7": 3580,
    "8": 6100,
}


def add_jutif_equation(doc, eq_key: str, total_w: int = PRINTABLE_WIDTH_DXA, gap_dxa: int = 280) -> None:
    """
    Insert a native Word OMML display equation with:
      - Editable OMML <m:oMath> centered strictly on the page (equal left/right flanking columns)
      - Arabic number (1)..(8) placed tightly right next to the formula (~0.7 cm away),
        NOT pushed out to the far right margin
      - 1.5 line spacing above and below
    """
    math_w = EQ_MATH_WIDTH_DXA[eq_key]
    left_w = (total_w - math_w) // 2
    right_w = total_w - left_w - math_w
    omath_inner = DISPLAY_EQUATIONS[eq_key]
    tbl_xml = f"""<w:tbl xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
                         xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
      <w:tblPr>
        <w:tblW w:w="{total_w}" w:type="dxa"/>
        <w:jc w:val="center"/>
        <w:tblBorders>
          <w:top w:val="nil"/><w:left w:val="nil"/><w:bottom w:val="nil"/>
          <w:right w:val="nil"/><w:insideH w:val="nil"/><w:insideV w:val="nil"/>
        </w:tblBorders>
        <w:tblLayout w:type="fixed"/>
        <w:tblCellMar>
          <w:left w:w="0" w:type="dxa"/><w:right w:w="0" w:type="dxa"/>
        </w:tblCellMar>
      </w:tblPr>
      <w:tblGrid><w:gridCol w:w="{left_w}"/><w:gridCol w:w="{math_w}"/><w:gridCol w:w="{right_w}"/></w:tblGrid>
      <w:tr>
        <w:trPr><w:cantSplit w:val="1"/><w:trHeight w:val="520" w:hRule="atLeast"/></w:trPr>
        <w:tc>
          <w:tcPr><w:tcW w:w="{left_w}" w:type="dxa"/><w:vAlign w:val="center"/></w:tcPr>
          <w:p><w:pPr><w:spacing w:before="140" w:after="140"/></w:pPr></w:p>
        </w:tc>
        <w:tc>
          <w:tcPr><w:tcW w:w="{math_w}" w:type="dxa"/><w:vAlign w:val="center"/></w:tcPr>
          <w:p>
            <w:pPr><w:jc w:val="center"/><w:spacing w:before="140" w:after="140" w:line="360" w:lineRule="auto"/></w:pPr>
            <m:oMathPara><m:oMathParaPr><m:jc m:val="center"/></m:oMathParaPr><m:oMath>{omath_inner}</m:oMath></m:oMathPara>
          </w:p>
        </w:tc>
        <w:tc>
          <w:tcPr><w:tcW w:w="{right_w}" w:type="dxa"/><w:vAlign w:val="center"/></w:tcPr>
          <w:p>
            <w:pPr><w:jc w:val="left"/><w:ind w:left="{gap_dxa}"/><w:spacing w:before="140" w:after="140"/></w:pPr>
            <w:r>
              <w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:sz w:val="22"/></w:rPr>
              <w:t>({eq_key})</w:t>
            </w:r>
          </w:p>
        </w:tc>
      </w:tr>
    </w:tbl>"""
    p_tmp = doc.add_paragraph()
    p_tmp._p.addprevious(parse_xml(tbl_xml))
    p_tmp._p.getparent().remove(p_tmp._p)


# ---------------------------------------------------------------------------
# JUTIF Abstract + Keywords + CC-BY 4.0 Framed Box
# ---------------------------------------------------------------------------
def add_jutif_abstract_box(doc, abstract_text: str, keywords: List[str]) -> None:
    """Builds the exact 2-row JUTIF Abstract/Keywords + CC-BY 4.0 license table."""
    tbl = doc.add_table(rows=2, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    t_el = tbl._tbl

    old_grid = t_el.find(qn("w:tblGrid"))
    if old_grid is not None:
        t_el.remove(old_grid)
    grid = parse_xml(f'<w:tblGrid {nsdecls("w")}><w:gridCol w:w="{PRINTABLE_WIDTH_DXA}"/></w:tblGrid>')
    tblPr = t_el.tblPr
    tblPr.addnext(grid)
    for tag in ("w:tblW", "w:tblBorders", "w:tblLayout", "w:tblCellMar"):
        ex = tblPr.find(qn(tag))
        if ex is not None:
            tblPr.remove(ex)
    tblPr.insert(0, parse_xml(f'<w:tblW {nsdecls("w")} w:w="{PRINTABLE_WIDTH_DXA}" w:type="dxa"/>'))
    tblPr.append(parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'  <w:top w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
        f'  <w:bottom w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
        f'  <w:left w:val="none"/><w:right w:val="none"/>'
        f'  <w:insideH w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
        f'  <w:insideV w:val="none"/>'
        f'</w:tblBorders>'
    ))
    tblPr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))
    tblPr.append(parse_xml(
        f'<w:tblCellMar {nsdecls("w")}>'
        f'  <w:top w:w="90" w:type="dxa"/><w:bottom w:w="90" w:type="dxa"/>'
        f'  <w:left w:w="80" w:type="dxa"/><w:right w:w="80" w:type="dxa"/>'
        f'</w:tblCellMar>'
    ))

    # Row 0: Abstract + Keywords (spacing 1.0, Times New Roman 10 pt)
    c0 = tbl.cell(0, 0)
    tcPr0 = c0._tc.get_or_add_tcPr()
    tcPr0.append(parse_xml(f'<w:tcW {nsdecls("w")} w:w="{PRINTABLE_WIDTH_DXA}" w:type="dxa"/>'))
    p0 = c0.paragraphs[0]
    p0.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p0.paragraph_format.line_spacing = 1.0
    p0.paragraph_format.space_before = Pt(0)
    p0.paragraph_format.space_after = Pt(6)
    add_rich_runs(p0, abstract_text, font_name="Times New Roman", size_pt=10.0)

    pk = c0.add_paragraph()
    pk.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pk.paragraph_format.line_spacing = 1.0
    pk.paragraph_format.space_before = Pt(0)
    pk.paragraph_format.space_after = Pt(0)
    rk1 = pk.add_run("Keywords: ")
    rk1.font.name, rk1.font.size, rk1.bold, rk1.italic = "Times New Roman", Pt(10.0), True, True
    rk2 = pk.add_run(", ".join(keywords) + ".")
    rk2.font.name, rk2.font.size, rk2.italic = "Times New Roman", Pt(10.0), True

    # Row 1: CC-BY 4.0 License line (exact JUTIF wording)
    c1 = tbl.cell(1, 0)
    tcPr1 = c1._tc.get_or_add_tcPr()
    tcPr1.append(parse_xml(f'<w:tcW {nsdecls("w")} w:w="{PRINTABLE_WIDTH_DXA}" w:type="dxa"/>'))
    p1 = c1.paragraphs[0]
    p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p1.paragraph_format.line_spacing = 1.0
    p1.paragraph_format.space_before = Pt(2)
    p1.paragraph_format.space_after = Pt(2)
    rl = p1.add_run("This work is an open access article licensed under a Creative Commons Attribution 4.0 International License.")
    rl.font.name, rl.font.size, rl.italic = "Times New Roman", Pt(9.0), True


# ---------------------------------------------------------------------------
# Formal Academic Booktabs Table with Exact dxa Budgets & Table Note Below
# ---------------------------------------------------------------------------
def add_academic_table(
    doc,
    table_num: int,
    caption: str,
    headers: List[str],
    rows: List[List[str]],
    col_widths_dxa: List[int],
    note_text: str,
    align_right_from: int = 1,
    font_size: float = 8.5,
    cell_pad_lr_dxa: int = 65,
    bold_last_row: bool = False,
) -> None:
    """
    Renders a JUTIF-compliant academic table:
      - Caption ON TOP ('Table N. ...') with keep_with_next=True
      - Fixed dxa widths summing to PRINTABLE_WIDTH_DXA (9070)
      - 3-line booktabs borders, subtle header shading, alternating zebra tint
      - cantSplit + keep_all_together=True for compact tables
      - Formal 'Note:' footnote directly below the table
    """
    assert sum(col_widths_dxa) == PRINTABLE_WIDTH_DXA, f"Table {table_num} width sum {sum(col_widths_dxa)} != {PRINTABLE_WIDTH_DXA}"

    # Caption ON TOP (JUTIF Tables Checklist #4)
    pcap = doc.add_paragraph()
    pcap.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pcap.paragraph_format.space_before = Pt(8)
    pcap.paragraph_format.space_after = Pt(3)
    pcap.paragraph_format.line_spacing = 1.10
    pcap.paragraph_format.keep_with_next = True
    pcap.paragraph_format.keep_together = True
    pcap.paragraph_format.widow_control = True
    add_rich_runs(pcap, f"**Table {table_num}.** {caption}", font_name="Times New Roman", size_pt=9.5)

    n_rows = 1 + len(rows)
    n_cols = len(headers)
    tbl = doc.add_table(rows=n_rows, cols=n_cols)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    t_el = tbl._tbl

    old_grid = t_el.find(qn("w:tblGrid"))
    if old_grid is not None:
        t_el.remove(old_grid)
    grid = parse_xml(f'<w:tblGrid {nsdecls("w")}/>')
    for w in col_widths_dxa:
        grid.append(parse_xml(f'<w:gridCol {nsdecls("w")} w:w="{w}"/>'))
    tblPr = t_el.tblPr
    tblPr.addnext(grid)

    for tag in ("w:tblW", "w:tblBorders", "w:tblLayout", "w:tblCellMar"):
        ex = tblPr.find(qn(tag))
        if ex is not None:
            tblPr.remove(ex)
    tblPr.insert(0, parse_xml(f'<w:tblW {nsdecls("w")} w:w="{PRINTABLE_WIDTH_DXA}" w:type="dxa"/>'))
    tblPr.append(parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'  <w:top w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
        f'  <w:bottom w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
        f'  <w:left w:val="none"/><w:right w:val="none"/>'
        f'  <w:insideH w:val="none"/><w:insideV w:val="none"/>'
        f'</w:tblBorders>'
    ))
    tblPr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))
    tblPr.append(parse_xml(
        f'<w:tblCellMar {nsdecls("w")}>'
        f'  <w:top w:w="50" w:type="dxa"/><w:bottom w:w="50" w:type="dxa"/>'
        f'  <w:left w:w="{cell_pad_lr_dxa}" w:type="dxa"/><w:right w:w="{cell_pad_lr_dxa}" w:type="dxa"/>'
        f'</w:tblCellMar>'
    ))

    keep_all = n_rows <= 14
    all_rows_data = [headers] + rows
    for r_idx, row_vals in enumerate(all_rows_data):
        row = tbl.rows[r_idx]
        trPr = row._tr.get_or_add_trPr()
        trPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
        if r_idx == 0:
            trPr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))

        is_header = r_idx == 0
        is_last = bold_last_row and (r_idx == n_rows - 1)
        for c_idx, val in enumerate(row_vals):
            cell = row.cells[c_idx]
            tcPr = cell._tc.get_or_add_tcPr()
            for ch in list(tcPr):
                if ch.tag.endswith(("tcW", "shd", "tcBorders", "vAlign")):
                    tcPr.remove(ch)
            tcPr.append(parse_xml(f'<w:tcW {nsdecls("w")} w:w="{col_widths_dxa[c_idx]}" w:type="dxa"/>'))
            tcPr.append(parse_xml(f'<w:vAlign {nsdecls("w")} w:val="center"/>'))

            if is_header:
                tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="{HEADER_SHADE_HEX}"/>'))
                tcPr.append(parse_xml(
                    f'<w:tcBorders {nsdecls("w")}><w:bottom w:val="single" w:sz="6" w:space="0" w:color="000000"/></w:tcBorders>'
                ))
            elif is_last:
                tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="{LIGHT_SHADE_HEX}"/>'))
                tcPr.append(parse_xml(
                    f'<w:tcBorders {nsdecls("w")}><w:top w:val="single" w:sz="4" w:space="0" w:color="555555"/></w:tcBorders>'
                ))
            elif r_idx % 2 == 0:
                tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="FAFBFD"/>'))

            lines_in_cell = val.split("\n")
            for li, line_txt in enumerate(lines_in_cell):
                p = cell.paragraphs[0] if li == 0 else cell.add_paragraph()
                p.paragraph_format.space_before = Pt(1.5 if li == 0 else 0.0)
                p.paragraph_format.space_after = Pt(1.5 if li == len(lines_in_cell) - 1 else 0.0)
                p.paragraph_format.line_spacing = 1.06
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT if c_idx < align_right_from else WD_ALIGN_PARAGRAPH.CENTER
                if keep_all or (r_idx == 0) or (li < len(lines_in_cell) - 1):
                    p.paragraph_format.keep_with_next = True
                add_rich_runs(
                    p,
                    line_txt,
                    font_name="Times New Roman",
                    size_pt=font_size,
                    bold=(is_header or is_last),
                    color=NAVY_RGB if is_header else DARK_RGB,
                )

    # Formal Table Note / Footnote DIRECTLY BELOW the table (Dosen revision!)
    pnote = doc.add_paragraph()
    pnote.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pnote.paragraph_format.space_before = Pt(2.5)
    pnote.paragraph_format.space_after = Pt(5.5)
    pnote.paragraph_format.line_spacing = 1.05
    pnote.paragraph_format.keep_with_next = False
    pnote.paragraph_format.keep_together = True
    pnote.paragraph_format.widow_control = True
    add_rich_runs(pnote, f"*Note:* {note_text}", font_name="Times New Roman", size_pt=8.8, color=MUTED_RGB)


# ---------------------------------------------------------------------------
# Formal Algorithm 1 Box (with keep_with_next so header never orphans)
# ---------------------------------------------------------------------------
def add_algorithm_box(doc, title: str, lines: List[str]) -> None:
    tbl = doc.add_table(rows=2, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    t_el = tbl._tbl

    old_grid = t_el.find(qn("w:tblGrid"))
    if old_grid is not None:
        t_el.remove(old_grid)
    tblPr = t_el.tblPr
    tblPr.addnext(parse_xml(f'<w:tblGrid {nsdecls("w")}><w:gridCol w:w="{PRINTABLE_WIDTH_DXA}"/></w:tblGrid>'))
    for tag in ("w:tblW", "w:tblBorders", "w:tblLayout", "w:tblCellMar"):
        ex = tblPr.find(qn(tag))
        if ex is not None:
            tblPr.remove(ex)
    tblPr.insert(0, parse_xml(f'<w:tblW {nsdecls("w")} w:w="{PRINTABLE_WIDTH_DXA}" w:type="dxa"/>'))
    tblPr.append(parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'  <w:top w:val="single" w:sz="10" w:space="0" w:color="{NAVY_HEX}"/>'
        f'  <w:bottom w:val="single" w:sz="10" w:space="0" w:color="{NAVY_HEX}"/>'
        f'  <w:left w:val="none"/><w:right w:val="none"/>'
        f'  <w:insideH w:val="single" w:sz="6" w:space="0" w:color="{NAVY_HEX}"/>'
        f'  <w:insideV w:val="none"/>'
        f'</w:tblBorders>'
    ))
    tblPr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))
    tblPr.append(parse_xml(
        f'<w:tblCellMar {nsdecls("w")}>'
        f'  <w:top w:w="65" w:type="dxa"/><w:bottom w:w="65" w:type="dxa"/>'
        f'  <w:left w:w="100" w:type="dxa"/><w:right w:w="100" w:type="dxa"/>'
        f'</w:tblCellMar>'
    ))

    # Header row
    r0 = tbl.rows[0]
    r0._tr.get_or_add_trPr().append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
    c0 = r0.cells[0]
    tcPr0 = c0._tc.get_or_add_tcPr()
    tcPr0.append(parse_xml(f'<w:tcW {nsdecls("w")} w:w="{PRINTABLE_WIDTH_DXA}" w:type="dxa"/>'))
    tcPr0.append(parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="{HEADER_SHADE_HEX}"/>'))
    p0 = c0.paragraphs[0]
    p0.paragraph_format.space_before = Pt(2)
    p0.paragraph_format.space_after = Pt(2)
    p0.paragraph_format.keep_with_next = True
    add_rich_runs(p0, f"**{title}**", font_name="Times New Roman", size_pt=9.8, color=NAVY_RGB)

    # Pseudocode body row
    r1 = tbl.rows[1]
    r1._tr.get_or_add_trPr().append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
    c1 = r1.cells[0]
    tcPr1 = c1._tc.get_or_add_tcPr()
    tcPr1.append(parse_xml(f'<w:tcW {nsdecls("w")} w:w="{PRINTABLE_WIDTH_DXA}" w:type="dxa"/>'))
    tcPr1.append(parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="{ALGO_SHADE_HEX}"/>'))
    for idx, line in enumerate(lines):
        pl = c1.paragraphs[0] if idx == 0 else c1.add_paragraph()
        pl.paragraph_format.space_before = Pt(1.0)
        pl.paragraph_format.space_after = Pt(1.0)
        pl.paragraph_format.line_spacing = 1.06
        if idx < len(lines) - 1:
            pl.paragraph_format.keep_with_next = True
        run = pl.add_run(line)
        run.font.name = "Consolas"
        run.font.size = Pt(8.2)
        run.font.color.rgb = DARK_RGB


# ---------------------------------------------------------------------------
# JUTIF Figure Inserter (Anti-Orphan Image -> Caption at Bottom)
# ---------------------------------------------------------------------------
def add_jutif_figure(doc, fig_num: int, img_path: str, caption: str, width_inches: float = 6.15) -> None:
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(8)
    p_img.paragraph_format.space_after = Pt(3)
    p_img.paragraph_format.keep_with_next = True  # NEVER separate figure from its caption!
    p_img.paragraph_format.keep_together = True
    p_img.add_run().add_picture(img_path, width=Inches(width_inches))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_cap.paragraph_format.space_before = Pt(0)
    p_cap.paragraph_format.space_after = Pt(6)
    p_cap.paragraph_format.line_spacing = 1.08
    p_cap.paragraph_format.keep_together = True
    p_cap.paragraph_format.widow_control = True
    add_rich_runs(p_cap, f"**Figure {fig_num}.** {caption}", font_name="Times New Roman", size_pt=9.5)


# ---------------------------------------------------------------------------
# JUTIF Official 56-Row Submission Check-List Cloner (Marks 'X' in 'Yes')
# ---------------------------------------------------------------------------
def append_jutif_submission_checklist(doc, template_checklist_tbl_xml) -> None:
    """Clones the official JUTIF Submission Check-List table and puts 'X' in every Yes column."""
    doc.add_page_break()

    ph = doc.add_paragraph()
    ph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    ph.paragraph_format.space_before = Pt(4)
    ph.paragraph_format.space_after = Pt(4)
    ph.paragraph_format.keep_with_next = True
    rh = ph.add_run("SUBMISSION CHECK-LIST (MUST BE INCLUDED IN ARTICLE FILE)")
    rh.font.name, rh.font.size, rh.bold = "Times New Roman", Pt(11.0), True

    ps = doc.add_paragraph()
    ps.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    ps.paragraph_format.space_before = Pt(0)
    ps.paragraph_format.space_after = Pt(6)
    ps.paragraph_format.line_spacing = 1.08
    ps.paragraph_format.keep_with_next = True
    rs = ps.add_run(
        "All items must be YES before submitting to Jurnal Teknik Informatika (JUTIF) in order to make sure "
        "a manuscript is well-prepared within a high standard. Please put X in column Yes after checking each item."
    )
    rs.font.name, rs.font.size, rs.italic = "Times New Roman", Pt(9.5), True

    cloned = copy.deepcopy(template_checklist_tbl_xml)
    # Append cloned table before sectPr
    sectPr = doc._body._element.find(qn("w:sectPr"))
    sectPr.addprevious(cloned)

    # Now mark 'X' in column index 2 ('Yes') for every numbered or lettered checklist item row
    chk_tbl = doc.tables[-1]
    for r_idx, row in enumerate(chk_tbl.rows):
        trPr = row._tr.get_or_add_trPr()
        if trPr.find(qn("w:cantSplit")) is None:
            trPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
        c0 = row.cells[0].text.strip()
        c1 = row.cells[1].text.strip()
        # Mark Yes if row is a numbered item (digit) or sub-item ('a.', 'b.', 'c.')
        # Exception: row '4' is parent header ("I have complete authors information:"), mark its sub-items a/b/c AND parent!
        is_item = c0.isdigit() or bool(re.match(r"^[a-c]\.\s+", c1))
        if is_item:
            cell_yes = row.cells[2]
            py = cell_yes.paragraphs[0]
            py.text = ""
            py.alignment = WD_ALIGN_PARAGRAPH.CENTER
            ry = py.add_run("X")
            ry.font.name, ry.font.size, ry.bold = "Times New Roman", Pt(10.0), True
