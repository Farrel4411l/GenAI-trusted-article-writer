"""
Single-Source Publication Manuscript Generator for Jurnal Teknik Informatika (JUTIF).

Integrates:
  - Official JUTIF-Template.docx page setup, styles, header, CC-BY 4.0 license box,
    and 56-row Submission Check-List (all verified items marked 'X' in 'Yes').
  - All 6 Supervising Lecturer revisions:
      1. Conceptual RAG & Multi-Agent workflow flowchart in Introduction / Related Work (Figure 1).
      2. Master 6-Stage Research Methodology flowchart matching Sections 2.1–2.6 1-to-1 (Figure 2).
      3. Corpus & Dataset Construction Pipeline flowchart (Figure 3) BEFORE resulting distributions (Figure 4, Table 2).
      4. Explicit Hybrid RAG mathematical formulas in Native Word OMML: Equations (5)–(7) alongside (1)–(4) & (8).
      5. Formal Table Note below every table + explicit detailed interpretation DIRECTLY BELOW every table,
         every figure, and Algorithm 1 (zero back-to-back stacked figures; zero above-only explanations).
      6. Synthesized Executive Impact Visual (Figure 15) at the end of Discussions (Section 4.4) + clear,
         unmistakable narrative Conclusion paragraphs (Section 5).
  - Strict AGENTS.md & PLAYBOOK_DOKUMEN_ILMIAH.md zero-tolerance compliance:
      - Zero placeholders [...], zero raw Markdown (*, **, `), zero raw ASCII math (_{, ^{, ^(),
        zero Unicode subscript fallbacks, 100% bijective sequential IEEE citations [1]..[50],
        exact Single-Source-of-Truth metrics from verified research/results/ artifacts.

Outputs identical verified DOCX copies to:
  1. research/manuscript/Trainable_ACV_RAG_NusantaraClaim16K_JUTIF_Manuscript.docx
  2. C:/Users/Farrel/Documents/everythingaboutdocs/Trainable_ACV_RAG_NusantaraClaim16K_JUTIF_Manuscript.docx
"""

from __future__ import annotations

import copy
import re
import shutil
import sys
from pathlib import Path
from typing import List

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt, RGBColor

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from jutif_references import SequentialCitationTracker, REFERENCE_CATALOG
from jutif_omml_helpers import (
    DARK_RGB,
    NAVY_RGB,
    PRINTABLE_WIDTH_DXA,
    add_academic_table,
    add_algorithm_box,
    add_jutif_abstract_box,
    add_jutif_equation,
    add_jutif_figure,
    add_rich_runs,
    append_jutif_submission_checklist,
)

REPO_ROOT = THIS_DIR.parent.parent
FIG_DIR = REPO_ROOT / "research" / "results" / "figures_jutif"
TEMPLATE_PATH = Path(r"C:\Users\Farrel\Documents\everythingaboutdocs\JUTIF-Template.docx")
OUT_REPO = REPO_ROOT / "research" / "manuscript" / "Trainable_ACV_RAG_NusantaraClaim16K_JUTIF_Manuscript.docx"
OUT_DOCS = Path(r"C:\Users\Farrel\Documents\everythingaboutdocs\Trainable_ACV_RAG_NusantaraClaim16K_JUTIF_Manuscript.docx")


class JUTIFManuscriptBuilder:
    """Builds a strictly JUTIF-compliant Word manuscript directly over JUTIF-Template.docx."""

    def __init__(self, template_path: Path) -> None:
        self.doc = Document(str(template_path))
        # Preserve official JUTIF 56-row Submission Check-List XML before clearing dummy body
        self.checklist_tbl_xml = copy.deepcopy(self.doc.tables[2]._tbl)

        # Strip all dummy template body children EXCEPT <w:sectPr> (keeps A4, margins, official JUTIF header)
        body = self.doc._body._element
        for child in list(body):
            if child.tag.endswith("sectPr"):
                continue
            body.remove(child)

        self.cites = SequentialCitationTracker()
        self.table_count = 0
        self.fig_count = 0
        self.section_word_counts: dict[str, int] = {}
        self._cur_section = "FRONT_MATTER"

    def _track_words(self, text: str) -> None:
        clean = re.sub(r"\{\{[^}]+\}\}", " X ", text)
        clean = re.sub(r"[*`]", "", clean)
        self.section_word_counts[self._cur_section] = self.section_word_counts.get(self._cur_section, 0) + len(clean.split())

    def _resolve(self, text: str) -> str:
        return self.cites.resolve_text(text)

    def add_title_and_authors(self) -> None:
        # 16 words (<= 20 words, English, no colon subtitle)
        title_str = (
            "Trainable ACV-RAG with Atomic Local Verification, Sub-Genre Purity Auditing, "
            "and Surgical Repair for Indonesian Factual Generation"
        )
        assert len(title_str.split()) <= 20, f"Title exceeds 20 words: {len(title_str.split())}"

        pt = self.doc.add_paragraph()
        pt.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pt.paragraph_format.space_before = Pt(2)
        pt.paragraph_format.space_after = Pt(8)
        pt.paragraph_format.line_spacing = 1.15
        rt = pt.add_run(title_str)
        rt.font.name, rt.font.size, rt.bold = "Times New Roman", Pt(14.0), True
        rt.font.color.rgb = DARK_RGB

        # Authors: Muhammad Farrel Haidar^1, Muhammad Akbar Maulana*^2 (Corresponding Author = Dosen)
        pa = self.doc.add_paragraph()
        pa.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pa.paragraph_format.space_before = Pt(0)
        pa.paragraph_format.space_after = Pt(4)
        pa.paragraph_format.line_spacing = 1.0
        for txt, sup in [
            ("Muhammad Farrel Haidar", False),
            ("1", True),
            (", Muhammad Akbar Maulana", False),
            ("∗2", True),
        ]:
            r = pa.add_run(txt)
            r.font.name, r.font.size, r.bold = "Times New Roman", Pt(11.0), True
            r.font.superscript = sup

        # Affiliation (exact JUTIF format: Major/Study Program in English, University, Country)
        paff = self.doc.add_paragraph()
        paff.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paff.paragraph_format.space_before = Pt(0)
        paff.paragraph_format.space_after = Pt(3)
        paff.paragraph_format.line_spacing = 1.0
        r1 = paff.add_run("1,2")
        r1.font.name, r1.font.size, r1.font.superscript = "Times New Roman", Pt(10.0), True
        r2 = paff.add_run("Informatics, Institut Bisnis dan Informatika Kwik Kian Gie, Indonesia")
        r2.font.name, r2.font.size = "Times New Roman", Pt(10.0)

        # Corresponding Author Email ONLY (per JUTIF rule)
        pem = self.doc.add_paragraph()
        pem.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pem.paragraph_format.space_before = Pt(0)
        pem.paragraph_format.space_after = Pt(2)
        pem.paragraph_format.line_spacing = 1.0
        for txt, sup in [("Email: ", False), ("2", True), ("muhammad.maulana@kwikkiangie.ac.id", False)]:
            r = pem.add_run(txt)
            r.font.name, r.font.size = "Times New Roman", Pt(10.0)
            r.font.superscript = sup

        # Corresponding Author Phone Number (WhatsApp/Cellphone per JUTIF rule)
        pph = self.doc.add_paragraph()
        pph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pph.paragraph_format.space_before = Pt(0)
        pph.paragraph_format.space_after = Pt(1)
        pph.paragraph_format.line_spacing = 1.0
        rph = pph.add_run("Phone Number : +62 838-6758-0246")
        rph.font.name, rph.font.size = "Times New Roman", Pt(10.0)

        pnote = self.doc.add_paragraph()
        pnote.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pnote.paragraph_format.space_before = Pt(0)
        pnote.paragraph_format.space_after = Pt(8)
        pnote.paragraph_format.line_spacing = 1.0
        rn = pnote.add_run("The cellphone number is only for ease of communication and will NOT be displayed in the article")
        rn.font.name, rn.font.size, rn.italic = "Times New Roman", Pt(9.0), True

        # Abstract Title
        pat = self.doc.add_paragraph()
        pat.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pat.paragraph_format.space_before = Pt(4)
        pat.paragraph_format.space_after = Pt(4)
        pat.paragraph_format.keep_with_next = True
        rat = pat.add_run("Abstract")
        rat.font.name, rat.font.size, rat.bold = "Times New Roman", Pt(11.0), True

    def add_abstract(self, abstract_text: str, keywords: List[str]) -> None:
        wc = len(abstract_text.split())
        assert 150 <= wc <= 250, f"JUTIF Abstract MUST be 150–250 words, got {wc} words!"
        assert not re.search(r"\[\d+\]|\{\{C:", abstract_text), "Citations are forbidden in JUTIF Abstract!"
        assert 3 <= len(keywords) <= 6, f"JUTIF Keywords must be 3–6 items, got {len(keywords)}"
        assert keywords == sorted(keywords, key=str.lower), f"JUTIF Keywords MUST be alphabetically ordered: {keywords}"
        add_jutif_abstract_box(self.doc, abstract_text, keywords)
        self.abstract_wc = wc

    def add_h1(self, title: str, track_key: str | None = None) -> None:
        self._cur_section = track_key or title
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.keep_with_next = True
        r = p.add_run(title)
        r.font.name, r.font.size, r.bold = "Times New Roman", Pt(12.0), True
        r.font.color.rgb = DARK_RGB

    def add_h2(self, title: str) -> None:
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.keep_with_next = True
        r = p.add_run(title)
        r.font.name, r.font.size, r.bold = "Times New Roman", Pt(11.0), True
        r.font.color.rgb = DARK_RGB

    def add_body(self, text: str, space_after: float = 5.0, keep_with_next: bool = False, keep_together: bool = False) -> None:
        resolved = self._resolve(text)
        self._track_words(resolved)
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.first_line_indent = Cm(1.0)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(space_after)
        p.paragraph_format.keep_with_next = keep_with_next
        p.paragraph_format.keep_together = keep_together
        p.paragraph_format.widow_control = True
        add_rich_runs(p, resolved, font_name="Times New Roman", size_pt=11.0)

    def add_bullet(self, text: str) -> None:
        resolved = self._resolve(text)
        self._track_words(resolved)
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.left_indent = Pt(18)
        p.paragraph_format.first_line_indent = Pt(-10)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(3.5)
        p.paragraph_format.widow_control = True
        rb = p.add_run("•  ")
        rb.font.name, rb.font.size, rb.bold = "Times New Roman", Pt(11.0), True
        add_rich_runs(p, resolved, font_name="Times New Roman", size_pt=11.0)

    def add_equation(self, eq_key: str) -> None:
        add_jutif_equation(self.doc, eq_key)

    def add_table(
        self,
        caption: str,
        headers: List[str],
        rows: List[List[str]],
        col_widths_dxa: List[int],
        note_text: str,
        align_right_from: int = 1,
        font_size: float = 8.2,
        cell_pad_lr_dxa: int = 60,
        bold_last_row: bool = False,
    ) -> int:
        self.table_count += 1
        cap_r = self._resolve(caption)
        hdrs_r = [self._resolve(h) for h in headers]
        rows_r = [[self._resolve(c) for c in r] for r in rows]
        note_r = self._resolve(note_text)
        self._track_words(cap_r + " " + note_r)
        add_academic_table(
            self.doc,
            table_num=self.table_count,
            caption=cap_r,
            headers=hdrs_r,
            rows=rows_r,
            col_widths_dxa=col_widths_dxa,
            note_text=note_r,
            align_right_from=align_right_from,
            font_size=font_size,
            cell_pad_lr_dxa=cell_pad_lr_dxa,
            bold_last_row=bold_last_row,
        )
        return self.table_count

    def add_figure(self, filename: str, caption: str, width_inches: float = 6.22) -> int:
        self.fig_count += 1
        img_p = FIG_DIR / filename
        assert img_p.is_file(), f"Missing JUTIF figure: {img_p}"
        cap_r = self._resolve(caption)
        self._track_words(cap_r)
        add_jutif_figure(self.doc, self.fig_count, str(img_p), cap_r, width_inches=width_inches)
        return self.fig_count

    def add_references_section(self) -> None:
        self.cites.assert_complete()
        self.add_h1("REFERENCES", track_key="REFERENCES")
        bib = self.cites.build_ieee_bibliography()
        for num, prefix, italic_venue, suffix in bib:
            p = self.doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.line_spacing = 1.08
            p.paragraph_format.left_indent = Pt(26)
            p.paragraph_format.first_line_indent = Pt(-26)
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(2.5)
            p.paragraph_format.keep_together = True
            p.paragraph_format.widow_control = True
            r_num = p.add_run(f"[{num}]\t")
            r_num.font.name, r_num.font.size = "Times New Roman", Pt(10.5)
            r_pre = p.add_run(prefix)
            r_pre.font.name, r_pre.font.size = "Times New Roman", Pt(10.5)
            r_ven = p.add_run(italic_venue)
            r_ven.font.name, r_ven.font.size, r_ven.italic = "Times New Roman", Pt(10.5), True
            r_suf = p.add_run(suffix)
            r_suf.font.name, r_suf.font.size = "Times New Roman", Pt(10.5)


def build_manuscript() -> JUTIFManuscriptBuilder:
    mb = JUTIFManuscriptBuilder(TEMPLATE_PATH)
    mb.add_title_and_authors()

    # Strictly 150–250 words, 0 citations, covers problem, purpose, method, results, novelty/impact
    abstract_text = (
        "Multi-agent Retrieval-Augmented Generation (RAG) pipelines relying on holistic prose rewriting suffer from "
        "hallucination leakage, revision regression, and high verification costs in non-English cultural domains. "
        "An audit of 60 production Indonesian editorial articles revealed a 50.0% multi-revision rate, 27,441.6 mean "
        "tokens, and 10.0% (6/60) fact-checking failures with 100% gate bypass. We introduce NusantaraClaim-16K v2, "
        "a four-class, 16,000-pair corpus with zero topic, URL, or evidence overlap across splits and minimal-pair "
        "debiasing that lowers claim-only cultural-overgeneralization TF-IDF F1 from 0.9150 to 0.4661. Integrated into "
        "Trainable ACV-RAG (S3-Surgical-Local), our pipeline combines Hybrid BM25 + Dense RRF retrieval, atomic claim "
        "decomposition, a calibrated local encoder (tau_patch = 0.75 tuned solely on validation), byte-verbatim locked "
        "surgical patching, a Monotonic VAP Rollback Guard, and a deterministic Footer URL Guard. Fine-tuned on one "
        "consumer RTX 4070 GPU, mDeBERTa-v3-base achieved 0.6718 four-class Macro-F1, 0.8286 binary Macro-F1, and "
        "0.8808 stress F1 (+18.47 pp over zero-shot NLI). Under controlled paired branching from byte-identical Draft "
        "v1 (0.8452) across 37 unseen held-out topics, S3-Surgical-Local led all three independent judges—gpt-6-luna "
        "(0.8970, +4.68 pp vs. API ACV, p = 0.00198), frontier gpt-6.2-sol (0.9305, +2.51 pp, p = 0.00289), and "
        "non-LLM NLI (0.5608, +9.60 pp)—with zero net VAP drops, 48.59% paragraph preservation, minimal length change "
        "(526.4 to 506.1 words), and USD 0 external checker API fees, while transparently reporting higher total "
        "Writer/Decomposer cost (USD 1.56 vs. 0.97 per 100 articles)."
    )
    keywords = [
        "Atomic Claim Verification",
        "Hallucination Mitigation",
        "Indonesian Natural Language Processing",
        "Local Encoder Verifier",
        "Retrieval-Augmented Generation",
        "Sub-Genre Purity Auditing",
    ]
    mb.add_abstract(abstract_text, keywords)

    # =========================================================================
    # 1. INTRODUCTION (Includes Literature Review per JUTIF Checklist #6)
    # =========================================================================
    mb.add_h1("1. INTRODUCTION", track_key="1. INTRODUCTION")

    mb.add_h2("1.1 Background and Empirical Production Failure Motivation")
    mb.add_body(
        "Large Language Models (LLMs) have reshaped automated knowledge synthesis and long-form editorial publishing, "
        "yet factual hallucinations remain the primary obstacle preventing trustworthy deployment in journalism, "
        "cultural heritage documentation, and enterprise information systems {{C:huang2025survey,niu2024ragtruth}}. "
        "Retrieval-Augmented Generation (RAG) mitigates parametric memory gaps by conditioning text generation on "
        "external evidence passages {{C:lewis2020rag,es2024ragas,wang2024bestpractices}}, while recent architectures add iterative "
        "self-reflection, corrective retrieval, or multi-agent Writer–Reviewer loops to audit draft articles before "
        "publication {{C:asai2024selfrag,yan2025crag,wang2025speculative,hu2025debate}}. Nevertheless, rigorous "
        "empirical audits demonstrate that unconstrained self-correction and holistic prose-level reviewing often "
        "overlook localized factual errors and paradoxically corrupt already faithful paragraphs "
        "{{C:huang2024selfcorrect,kamoi2024selfcorrect,cemri2025mast}}."
    )
    mb.add_body(
        "To examine how these pathologies emerge under real operational constraints, we conducted a retrospective "
        "observational audit of 60 Indonesian editorial articles produced by a live multi-agent Writer–Reviewer RAG "
        "workflow covering Indonesian tourism, culinary heritage, local history, and regional culture. Analyzed through "
        "the Multi-Agent System Failure Taxonomy (MAST) {{C:cemri2025mast}}, the production logs uncovered severe "
        "systemic inefficiencies: exactly **50.0% (30/60)** of articles required two or more full-document revision "
        "loops, inflating inference consumption to **27,441.6 mean tokens** (peaking at **100,356 tokens** with a mean "
        "latency of **190.5 s**), while **28.33% (17/60)** exhausted the maximum three-retry ceiling. More critically, "
        "**10.0% (6/60)** of production runs experienced outright fact-checking failures—all six triggered by "
        "cross-provider model formatting breakdowns—yet **100% (6/6)** of those failed drafts bypassed final editorial "
        "gates with inflated holistic quality scores of **92–95 out of 100**. These operational defects expose four "
        "interlocking research gaps:"
    )
    mb.add_bullet(
        "**Gap 1 — Absence of Trainable Indonesian Cultural RAG Verification Corpora:** Existing hallucination "
        "corpora and claim-checking datasets such as RAGTruth {{C:niu2024ragtruth}}, MiniCheck {{C:tang2024minicheck}}, "
        "VeriScore {{C:song2024veriscore}}, SAFE {{C:wei2024safe}}, HalluLens {{C:bang2025hallulens}}, and FaithBench "
        "{{C:bao2025faithbench}} center predominantly on English benchmarks. Although Southeast Asian and Indonesian "
        "NLP suites—including IndoNLU {{C:wilie2020indonlu}}, IndoNLI {{C:mahendra2021indonli}}, IndoMMLU "
        "{{C:koto2023indommlu}}, Cendol {{C:cahyawijaya2024cendol}}, SEACrowd {{C:lovenia2024seacrowd}}, IndoCulture "
        "{{C:koto2024indoculture}}, CulturalBench {{C:chiu2025culturalbench}}, and SEA-HELM {{C:susanto2025seahelm}}—"
        "document persistent cultural reasoning deficits, none offer a large-scale, topic-disjoint training corpus for "
        "document-grounded RAG hallucinations capturing *cultural overgeneralization*, wherein LLMs falsely extrapolate "
        "localized regional Indonesian customs or cuisines across unrelated provinces."
    )
    mb.add_bullet(
        "**Gap 2 — Unaudited Sub-Genre Thematic Bleed in Long-Form Articles:** Long-form Indonesian cultural articles "
        "assigned to a single nominal editorial label (such as Tourism or Culture) routinely interweave historical, "
        "culinary, and geographic sub-narratives. Prior RAG verification literature rarely measures sub-genre purity "
        "quantitatively, leaving holistic reviewers susceptible to conflating stylistic topical relevance with factual "
        "grounding {{C:tamber2025leaderboards,godbole2025verify}}."
    )
    mb.add_bullet(
        "**Gap 3 — Holistic Rewrite Regression and Self-Preference Bias:** Rewriting entire articles in response to "
        "prose-level feedback triggers *revision regression*, degrading previously supported sentences while attempting "
        "to patch an isolated claim {{C:huang2024selfcorrect,kamoi2024selfcorrect}}. Simultaneously, pairing the same "
        "LLM family as Writer and Reviewer induces *self-preference leniency bias*, causing evaluators to favor their "
        "own outputs despite latent factual errors {{C:zheng2023judge,panickssery2024selfpref,tan2025judgebench,ye2025justice}}."
    )
    mb.add_bullet(
        "**Gap 4 — Costly Dependence on External LLM Verifier APIs:** Atomic auditing pipelines such as FActScore "
        "{{C:min2023factscore}} and SAFE {{C:wei2024safe}} invoke dozens of external LLM API requests per document. "
        "Although compact fine-tuned encoders can rival frontier LLM judges at minimal inference cost "
        "{{C:tang2024minicheck}}, their closed-loop deployment inside a surgical Indonesian RAG "
        "repair pipeline—and their cross-distribution behavior against human-annotated short-sentence NLI benchmarks "
        "such as IndoNLI {{C:mahendra2021indonli}}—remain under-investigated."
    )

    mb.add_h2("1.2 Related Work on Retrieval, Atomic Verification, Multi-Agent Failures, and Indonesian NLP")
    mb.add_body(
        "Downstream RAG faithfulness is bounded tightly by first-stage retrieval precision and reranking quality "
        "{{C:wang2024bestpractices,moreno2025chunking}}. Pure dense bi-encoders frequently suffer lexical mismatch on "
        "rare regional entities, whereas hybrid sparse–dense pipelines fusing BM25 lexical matching with multilingual "
        "embeddings and cross-encoder reranking consistently improve top-k precision {{C:wang2024bestpractices,chen2024m3}}. "
        "Recent 2024–2027 retrieval and adaptation studies diversify RAG efficiency along complementary axes: "
        "RankRAG {{C:yu2024rankrag}} unifies passage reranking and answer generation inside one instruction-tuned LLM; "
        "Adaptive-RAG {{C:jeong2024adaptiverag}} routes queries dynamically by estimated complexity; U-RAG "
        "{{C:yao2026urag}} models marginal utility gain to stop unnecessary retrieval hops; lightweight cost-aware "
        "routing {{C:arjona2026routing}} reserves expensive reasoning retrieval for hard queries; CATS-RAG "
        "{{C:chu2026catsrag}} enriches technical QA with contextual augmented triplet synthesis; SAC-RAG "
        "{{C:zhang2026sacrag}} applies semantic adaptive context compression to trim noisy retrieved passages; "
        "growing-window semantic chunking {{C:moreno2025chunking}} stabilizes weak document boundaries before indexing; "
        "and comparative fusion studies {{C:budakoglu2025fusion}} examine when RAG, fine-tuning, and their hybrid "
        "combination outperform standalone tuning. Yet even high-precision "
        "retrieval cannot prevent *knowledge conflicts* when parametric priors override contradictory retrieved evidence "
        "{{C:xu2024conflicts,wu2024clasheval}} or when reasoning models fail to abstain on unanswerable out-of-context "
        "queries {{C:kirichenko2025abstention}}."
    )
    mb.add_body(
        "At the verification layer, reference-free evaluators like RAGAS {{C:es2024ragas}} and atomic claim frameworks "
        "pioneered by FActScore {{C:min2023factscore}} demonstrated that long-form prose must be decomposed into "
        "verifiable micro-claims. Subsequent frameworks refined claim extraction and factuality benchmarking through "
        "VeriScore {{C:song2024veriscore}}, SAFE {{C:wei2024safe}}, Claimify {{C:metropolitansky2025claimify}}, "
        "HalluLens {{C:bang2025hallulens}}, FaithBench {{C:bao2025faithbench}}, and evolving RAG leaderboards "
        "{{C:tamber2025leaderboards}}, while Godbole and Jia {{C:godbole2025verify}} cautioned that single imperfect "
        "automated metrics can distort model selection unless triangulated across independent judges. To reduce "
        "verification cost, RAGTruth {{C:niu2024ragtruth}} released 18,000 English word-level hallucination annotations "
        "and MiniCheck {{C:tang2024minicheck}} showed that 770M-parameter fine-tuned checkers match frontier LLMs at "
        "substantially lower cost—while exposing a marked domain shift between short-sentence NLI and long-context RAG "
        "grounding. Meanwhile, corrective generation pipelines including Self-RAG {{C:asai2024selfrag}}, CRAG "
        "{{C:yan2025crag}}, Speculative RAG {{C:wang2025speculative}}, and Debate-Augmented RAG {{C:hu2025debate}} "
        "attempt dynamic error repair, yet multi-agent taxonomies {{C:cemri2025mast}} and LLM-as-a-Judge audits "
        "{{C:zheng2023judge,panickssery2024selfpref,tan2025judgebench,ye2025justice}} confirm that unguarded holistic "
        "rewriting propagates cognitive biases and verification breakdowns. Figure 1 visually contrasts the workflow "
        "stages of standard RAG, holistic multi-agent review, and our proposed Trainable ACV-RAG pipeline."
    )

    mb.add_figure(
        "jfig01_rag_and_acv_conceptual_flow.png",
        "Conceptual workflow comparison across three RAG paradigms adapted from existing literature: (a) single-pass "
        "Standard or Hybrid RAG (B1/B2) {{C:lewis2020rag,cormack2009rrf,wang2024bestpractices}}, (b) holistic "
        "multi-agent prose review (S2, S3-Prose, Self-RAG) exhibiting MAST and judge-bias failures "
        "{{C:asai2024selfrag,cemri2025mast,panickssery2024selfpref}}, and (c) proposed Trainable ACV-RAG "
        "(S3-Surgical-Local) integrating atomic claim decomposition and local four-class verification "
        "{{C:min2023factscore,niu2024ragtruth,tang2024minicheck}}.",
        width_inches=5.80,
    )
    mb.add_body(
        "As illustrated in Figure 1, the architectural contrast across the three paradigms explains why earlier RAG "
        "workflows fail under long-form Indonesian editorial generation. Panel (a) shows that single-pass retrieval "
        "pipelines (B1 and B2) stop immediately after Writer generation without verifying whether individual factual "
        "assertions match retrieved chunks, allowing subtle numeric, entity, and regional hallucinations to pass "
        "unchecked. Panel (b) demonstrates that adding a holistic prose-level LLM reviewer introduces a structural "
        "feedback pathology: because the reviewer reads fluent surrounding prose and instructs full-document rewrites, "
        "it triggers self-preference leniency, 50.0% multi-revision token inflation, 32.5% rewrite faithfulness "
        "regression, and complete editorial gate bypass on broken tool calls. Panel (c) illustrates how Trainable "
        "ACV-RAG breaks this failure chain in five explicit stages formalized in Equations (5)–(8): hybrid RRF retrieval "
        "{{C:lewis2020rag,cormack2009rrf}} with an honest OOC abstention gate (Equation (5) and Equation (6)), "
        "paragraph-indexed atomic claim decomposition {{C:min2023factscore}} separated from evidence-conditioned RAG "
        "generation (Equation (7)) and the reference footer, blind four-class verification via a locally fine-tuned "
        "calibrated encoder {{C:niu2024ragtruth,tang2024minicheck}} quantified by Verified Assertion Precision "
        "(Equation (8)) at USD 0 checker API cost, localized surgical patching guarded by a Zero-Regression Diff Guard "
        "(enforced via byte-verbatim paragraph locking and Monotonic VAP Rollback) and deterministic Footer URL Guard, "
        "and verified grounded output achieving **0.8970** Judge 1 / **0.9305** "
        "Judge 2 held-out faithfulness from byte-identical Draft v1 (0.8452)."
    )
    mb.add_body(
        "For Indonesian and Southeast Asian NLP, foundational encoder suites such as IndoNLU (IndoBERT) "
        "{{C:wilie2020indonlu}}, IndoNLI {{C:mahendra2021indonli}}, and multilingual DeBERTaV3 {{C:he2023debertav3}}, "
        "together with recent cultural evaluations including IndoMMLU {{C:koto2023indommlu}}, Cendol "
        "{{C:cahyawijaya2024cendol}}, SEACrowd {{C:lovenia2024seacrowd}}, IndoCulture {{C:koto2024indoculture}}, "
        "CulturalBench {{C:chiu2025culturalbench}}, and SEA-HELM {{C:susanto2025seahelm}}, reveal persistent factual "
        "fragility on provincial customs and local heritage. Table 1 synthesizes how our proposed Trainable ACV-RAG "
        "framework and NusantaraClaim-16K corpus position against representative 2023–2026 frameworks."
    )

    mb.add_table(
        caption="Comparative positioning of representative RAG verification, hallucination benchmark, and Indonesian NLP frameworks (2023–2026) against Trainable ACV-RAG and NusantaraClaim-16K.",
        headers=[
            "Framework / Study",
            "Primary Language",
            "Verification Granularity",
            "Trainable Local Verifier",
            "Surgical Repair & Diff Guard",
            "Sub-Genre Purity Audit",
            "Cultural Overgen. Class",
        ],
        rows=[
            ["FActScore {{C:min2023factscore}}", "English", "Atomic Claim", "No (API LLM)", "No (Eval only)", "No", "No"],
            ["RAGAS {{C:es2024ragas}}", "English", "Claim / Pipeline", "No (API LLM)", "No (Eval only)", "No", "No"],
            ["Self-RAG {{C:asai2024selfrag}}", "English", "Passage / Span", "Reflection LLM", "No (Full regen)", "No", "No"],
            ["RAGTruth {{C:niu2024ragtruth}}", "English", "Word / Case", "Yes (Fine-tuned)", "No (Detection)", "No", "No"],
            ["MiniCheck {{C:tang2024minicheck}}", "English", "Sentence / Claim", "Yes (770M T5)", "No (Detection)", "No", "No"],
            ["CRAG {{C:yan2025crag}}", "English", "Doc / Strip", "Retrieval Eval", "Decomp-Recomp", "No", "No"],
            ["HalluLens {{C:bang2025hallulens}} / FaithBench {{C:bao2025faithbench}}", "English", "Claim / Span", "Benchmark only", "No", "No", "No"],
            ["IndoCulture {{C:koto2024indoculture}} / SEA-HELM {{C:susanto2025seahelm}}", "Indonesian / SEA", "QA / Prompt", "Benchmark only", "No", "No", "Cultural QA"],
            [
                "Trainable ACV-RAG + NusantaraClaim-16K (Ours)",
                "Indonesian",
                "Paragraph-Indexed Atomic Claim",
                "Yes (4 Local Backbones, USD 0)",
                "Yes (Surgical + Diff & URL Guard)",
                "Yes (LOOCV 228 art / 1,211 para)",
                "Yes (4-Class Explicit)",
            ],
        ],
        col_widths_dxa=[1720, 1020, 1260, 1300, 1450, 1220, 1100],
        note_text=(
            "Abbreviations: API = Application Programming Interface; Eval = Evaluation; Full regen = Full-document regeneration; "
            "Decomp-Recomp = Decompose-then-Recompose context filtering; LOOCV = Leave-One-Topic-Out Cross-Validation; "
            "SEA = Southeast Asian; Overgen. = Overgeneralization. The shaded bottom row highlights the proposed end-to-end framework."
        ),
        align_right_from=1,
        font_size=8.2,
        cell_pad_lr_dxa=50,
        bold_last_row=True,
    )
    mb.add_body(
        "Table 1 is presented to pinpoint the exact methodological white space addressed by this research across seven "
        "critical capabilities. Prior English verification systems either rely entirely on costly external LLM APIs "
        "without repair loops (FActScore and RAGAS), stop at offline hallucination detection without closed-loop "
        "correction (RAGTruth and MiniCheck), or perform coarse full-passage regeneration that lacks regression guards "
        "(Self-RAG and CRAG). Conversely, existing Indonesian and Southeast Asian initiatives (IndoCulture and SEA-HELM) "
        "focus on static question-answering benchmarks rather than trainable RAG verification corpora or surgical "
        "mitigation pipelines. As demonstrated in the final row of Table 1, our study is the first framework to unify "
        "Indonesian paragraph-indexed atomic verification, four compact locally trained encoders (124M–335M parameters, "
        "USD 0 checker API), a Zero-Regression Diff Guard with deterministic Footer URL Guard, a quantitative LOOCV "
        "sub-genre purity audit, and an explicit four-class cultural overgeneralization taxonomy inside one closed loop."
    )

    mb.add_h2("1.3 Research Questions and Primary Contributions")
    mb.add_body(
        "Rather than introducing another isolated static benchmark with uncertain adoption, this research focuses on "
        "trainable dataset construction, consumer-GPU local verifier training, and closed-loop architectural integration. "
        "Guided by our production failure analysis, we investigate five formal research questions:"
    )
    mb.add_bullet(
        "**RQ1 (Retrieval & Operational Failure Root Causes):** How severely does dense-only retrieval induce false "
        "refusals on Indonesian long-tail cultural entities, and to what extent does Hybrid BM25 + Dense Reciprocal "
        "Rank Fusion with cross-encoder reranking eliminate retrieval-induced abstention failures?"
    )
    mb.add_bullet(
        "**RQ2 (Sub-Genre Thematic Purity):** To what extent do long-form Indonesian articles within nominal editorial "
        "genres exhibit cross-genre sub-topic overlap, and what does this empirical purity profile imply for "
        "document-level versus atomic claim-level verification?"
    )
    mb.add_bullet(
        "**RQ3 (Surgical Atomic Verification & Asymmetric Cross-Model Dynamics):** Does decomposing drafts into "
        "paragraph-indexed atomic claims with asymmetric cross-model auditing, surgical paragraph patching, a "
        "Zero-Regression Diff Guard, and a deterministic Footer URL Guard significantly outperform holistic prose "
        "rewriting (S3-Prose), Self-RAG (B3), and same-model review (S2) across difficulty strata and independent judges?"
    )
    mb.add_bullet(
        "**RQ4 (Trainable Four-Class Local Verifiers & External Generalization):** When four Indonesian and "
        "multilingual encoder backbones (`IndoBERT-base`, `IndoBERT-large`, `XLM-RoBERTa-base`, `mDeBERTa-v3-base`) "
        "are fine-tuned on our topic-disjoint `NusantaraClaim-16K` corpus, how do they compare against zero-shot "
        "multilingual NLI on held-out RAG claims, adversarial stress injections, and external human-annotated `IndoNLI`?"
    )
    mb.add_bullet(
        "**RQ5 (End-to-End Zero-API Local Verification):** Can replacing the external LLM API checker in ACV-RAG with "
        "our best locally fine-tuned encoder (`S3-Surgical-Local`) maintain or exceed API-based factual grounding on "
        "unseen held-out topics at USD 0 checker API cost, and what strictness-versus-preservation trade-offs emerge?"
    )
    mb.add_body(
        "Answering RQ1–RQ5, this paper delivers five contributions: (1) `NusantaraClaim-16K v2`, a four-class, 100% "
        "topic-, URL-, and evidence-disjoint Indonesian RAG claim-verification dataset of 16,000 claim–evidence pairs "
        "grounded on an immutable 5,403-chunk snapshot (`NusantaraFact-250`); (2) a zero-API LOOCV Sub-Genre Purity Audit "
        "across 228 articles (1,211 paragraphs); (3) a controlled consumer-GPU benchmark of four calibrated local encoder "
        "verifiers with McNemar testing, claim-only/zero-evidence shortcut auditing, a 200-case adversarial stress suite, "
        "and transparent external evaluation on `IndoNLI` {{C:mahendra2021indonli}}; (4) `Trainable ACV-RAG "
        "(S3-Surgical-Local)` achieving USD 0 external checker API cost; and (5) a multi-tier empirical study spanning "
        "**1,957 experimental runs** plus **60 production logs**, triangulated across three independent judges "
        "(`gpt-6-luna`, frontier `gpt-6.2-sol`, and non-LLM `mDeBERTa-v3-xnli`)."
    )

    # =========================================================================
    # 2. METHOD (Figure 2 First, Followed by Stage-by-Stage Explanation)
    # =========================================================================
    mb.add_h1("2. METHOD", track_key="2. METHOD")
    mb.add_figure(
        "jfig02_master_methodology_flowchart.png",
        "Six-stage research workflow adapted from the Design Science Research Methodology (DSRM) framework "
        "{{C:peffers2007dsrm}} and grounded in published abstention, corpus-curation, encoder-calibration, retrieval, "
        "and multi-judge protocols {{C:xu2024conflicts,kirichenko2025abstention,min2023factscore,niu2024ragtruth,"
        "tang2024minicheck,wilie2020indonlu,conneau2020xlmr,he2023debertav3,guo2017calibration,cormack2009rrf,"
        "lewis2020rag,godbole2025verify}}.",
        width_inches=6.22,
    )
    mb.add_body(
        "Figure 2 presents the six-stage experimental workflow of this study, adapted from the Design Science "
        "Research Methodology (DSRM) cycle {{C:peffers2007dsrm}} so that each stage transfers verified artifacts "
        "strictly forward without cross-split data leakage. First, Stage 1 constructs an immutable Indonesian Wikipedia "
        "snapshot (`NusantaraFact-250`) to prevent live web drift and isolate source conflicts and out-of-context "
        "abstention {{C:xu2024conflicts,kirichenko2025abstention}}. Second, Stage 2 formalizes the Leave-One-Topic-Out "
        "(LOOCV) Sub-Genre Purity Audit using Equation (1) and Equation (2) to quantify paragraph-level thematic bleed. "
        "Third, Stage 3 adapts atomic verification and synthetic error curation protocols "
        "{{C:min2023factscore,niu2024ragtruth,tang2024minicheck}} to build the four-class, zero-leakage "
        "`NusantaraClaim-16K` training corpus. Fourth, Stage 4 fine-tunes and temperature-calibrates four compact "
        "encoder backbones {{C:wilie2020indonlu,conneau2020xlmr,he2023debertav3,guo2017calibration}} on a single "
        "consumer RTX 4070 GPU via Equation (3) and Equation (4). Fifth, Stage 5 formalizes Hybrid RRF RAG retrieval, "
        "OOC reranking, evidence-conditioned generation, and Verified Assertion Precision "
        "{{C:cormack2009rrf,lewis2020rag}} in Equation (5) through Equation (8) and integrates the top local verifier "
        "into Algorithm 1. Finally, Stage 6 evaluates all eight architectures across five test suites and three "
        "independent judges {{C:godbole2025verify}} with formal non-parametric hypothesis testing, as detailed "
        "sequentially in the sub-sections that follow."
    )

    mb.add_h2("2.1 Stage 1: Immutable Source Corpus Construction (NusantaraFact-250)")
    mb.add_body(
        "Live web scraping introduces temporal drift that invalidates controlled cross-arm comparisons. In Stage 1, "
        "we therefore built an immutable Indonesian Wikipedia knowledge snapshot (`frozen_corpus_250.jsonl`) by "
        "curating 250 stratified cultural topics across four editorial domains—Tourism (*Wisata & Destinasi*), "
        "History (*Sejarah & Misteri Lokal*), Culinary (*Kuliner Nusantara*), and Culture (*Budaya & Fakta Unik*)—"
        "plus adversarial Out-of-Context (OOC) probes absent from the corpus. Each in-domain topic was indexed into "
        "overlapping semantic text chunks with fixed provenance URLs, yielding **5,403 immutable evidence chunks**. "
        "To stress-test both factual grounding and epistemic abstention, topics were designed across five difficulty "
        "tiers: Head popular landmarks, Long-Tail regional entities, Multi-Hop synthesis topics requiring integration "
        "across at least two source articles, Counterfactual Conflict topics where source premises were systematically "
        "mutated with altered dates or locations to test context obedience against parametric priors "
        "{{C:xu2024conflicts,wu2024clasheval}}, and OOC traps testing honest refusal {{C:kirichenko2025abstention}}. "
        "An automated Gate 1 audit verified that **100% (230/230)** of in-domain and counterfactual topics possess at "
        "least two verified Indonesian Wikipedia source documents, complemented by 40 gold-annotated retrieval queries "
        "(`retrieval_gold_40.json`). The resulting empirical strata and genre composition are reported in Section 3.1."
    )

    mb.add_h2("2.2 Stage 2: Leave-One-Topic-Out Genre × Sub-Topic Purity Auditing")
    mb.add_body(
        "To measure cross-genre thematic bleed inside nominally single-genre articles without circular lexical leakage "
        "(RQ2), Stage 2 formalizes a zero-API Leave-One-Topic-Out (LOOCV) Sub-Genre Purity Audit. Let *G* = {Tourism, "
        "Culinary, History, Culture} denote the four nominal editorial genres, and let {{M:phi_Rd}} represent "
        "L2-normalized dense sentence embeddings generated by `paraphrase-multilingual-MiniLM-L12-v2`. For any "
        "article *a* belonging to topic *t* with official editorial genre {{M:g_star_t}} and body paragraphs "
        "{{M:P_a_set}}, the out-of-topic semantic centroid {{M:c_g_neg_t}} for each genre *g* ∈ *G* is computed "
        "exclusively from frozen corpus chunks outside topic *t*, as formulated in Equation (1):",
        keep_with_next=True,
    )
    mb.add_equation("1")
    mb.add_body(
        "In Equation (1), *D*{{sub:g}} denotes the set of frozen corpus chunks belonging to genre *g*, *D*{{sub:t}} "
        "denotes all chunks associated with target topic *t*, and the set difference removes topic *t* entirely so "
        "that lexical overlap from the evaluated article cannot inflate its own similarity score. Each paragraph "
        "{{M:p_j_in_Pa}} is then assigned to its closest out-of-topic genre prototype via {{M:g_hat_pj}}. Defining the "
        "empirical sub-genre share within article *a* as {{M:pi_ag_def}}, we compute four diagnostic metrics: "
        "(i) **Primary Theme Match** {{M:primary_match}}; (ii) **Paragraph Purity** {{M:para_purity}}; "
        "(iii) **Multi-Theme Overlap** {{M:multi_overlap}} (flagging articles where at least 15% of body paragraphs "
        "align with a secondary genre, matching `genre_purity_audit.py`); and (iv) **Normalized Shannon Thematic Entropy**, "
        "defined in Equation (2):",
        keep_with_next=True,
    )
    mb.add_equation("2")
    mb.add_body(
        "In Equation (2), *ε* = 10{{sup:−12}} ensures numerical stability when a genre share equals zero, and dividing "
        "by log{{sub:2}}|*G*| normalizes entropy strictly onto [0, 1]. An article achieving {{M:H_norm_0}} is "
        "thematically pure across all paragraphs, whereas elevated overlap and entropy characterize multi-thematic "
        "prose in which document-level reviewers must assess heterogeneous factual sub-domains simultaneously. Note "
        "that because Stage 2 relies on `paraphrase-multilingual-MiniLM-L12-v2` embeddings (whose lexical blind spots "
        "are quantified in Section 3.1), its overlap statistics are treated as descriptive structural diagnostics "
        "motivating claim-level auditing and human sub-genre adjudication (Task C) rather than standalone causal proof."
    )

    mb.add_h2("2.3 Stage 3: Four-Stage Construction of NusantaraClaim-16K")
    mb.add_body(
        "Rather than presenting final dataset proportions abruptly without explaining provenance, Stage 3 adapts "
        "multi-stage atomic claim extraction, hallucination synthesis, and Indonesian NLI/cultural dataset curation "
        "practices from FActScore, VeriScore, RAGTruth, MiniCheck, IndoNLI, and IndoCulture "
        "{{C:min2023factscore,song2024veriscore,niu2024ragtruth,tang2024minicheck,mahendra2021indonli,"
        "koto2024indoculture}} to construct `NusantaraClaim-16K` through a deterministic pipeline engineered to "
        "maximize label fidelity while guaranteeing zero topic leakage across splits. Figure 3 illustrates the complete "
        "step-by-step dataset construction funnel from the frozen source snapshot (Step 0) through strict "
        "topic-disjoint partitioning (Step 4)."
    )

    mb.add_figure(
        "jfig03_dataset_construction_pipeline.png",
        "End-to-end corpus and dataset construction pipeline adapted from established claim-verification and Indonesian "
        "NLI/cultural benchmarks {{C:min2023factscore,song2024veriscore,niu2024ragtruth,tang2024minicheck,"
        "mahendra2021indonli,koto2024indoculture}}, transforming the frozen 5,403-chunk NusantaraFact-250 snapshot "
        "(Step 0) through four filtering, deduplication, synthesis, and zero-leakage partitioning stages into the "
        "16,000-row four-class NusantaraClaim-16K training corpus.",
        width_inches=6.22,
    )
    mb.add_body(
        "Figure 3 details every quantitative transition required to build `NusantaraClaim-16K v2` cleanly before any "
        "model training occurs. Starting from the verified frozen Wikipedia snapshot (Step 0: 250 topics, 5,403 chunks, "
        "Gate 1 100% verified), **Step 1 (Natural Claim Extraction)** harvested **48,741** raw claim–evidence "
        "evaluations from multi-arm Tier 1, Tier 2, and cross-model `gpt-6-luna` judge traces and removed exact-string "
        "duplicates and initial conflicts to retain **40,302** unique claims. **Step 2 (Semantic Near-Duplicate Pruning "
        "& Global Purge)** embedded claims within each topic using `paraphrase-multilingual-MiniLM-L12-v2`, greedily "
        "pruned near-paraphrases exceeding cosine similarity **0.88**, and ran a global cross-split deduplication and "
        "conflict-purging pass (`6` conflict pairs / `12` rows, `163` exact duplicates, and `50` cross-split claims "
        "removed) to retain **27,057** clean natural rows (reusing all **8,368** natural negative 4-class labels). "
        "**Step 3 (URL+Chunk-Hash Disjoint Partitioning)** executed *before* any synthetic augmentation, grouping all "
        "230 in-domain topics into **106 shared-source clusters** and splitting into **165 training**, **28 validation**, "
        "and **37 held-out test topics**—enforcing **zero topic, URL, and evidence overlap** (`0 / 0 / 0`), `0` exact "
        "duplicates, and `0` label conflicts via automated assertions. Finally, **Step 4 (Split-Conditioned Debiased "
        "Minimal-Pair Contrastive Synthesis)** mapped every pair into four explicit grounding classes—`0: SUPPORTED`, "
        "`1: UNSUPPORTED` (extrinsic unverified detail), `2: CONTRADICTED` (direct numeric, temporal, geographic, or "
        "entity contradiction), and `3: CULTURAL_OVERGEN` (unwarranted provincial/ethnic overgeneralization)—with "
        "deterministic 3-class NLI projection `SUPPORTED → Entailment` (8,000 rows), `UNSUPPORTED → Neutral` (5,466 "
        "rows), and `CONTRADICTED ∪ CULTURAL_OVERGEN → Contradiction` (2,534 rows: 1,695 + 839), matching "
        "`build_training_dataset.py` and the released JSONL files. To mitigate spurious lexical shortcuts discovered "
        "during our integrity audit (where pre-debiasing v1 synthetic `CULTURAL_OVERGEN` claims carried universal "
        "quantifiers on 99.6% of training and 98.6% of test items, enabling a claim-only TF-IDF probe to reach "
        "**0.9150 F1**), we combined cliché-filtered synthesis (`reasoning_effort=\"none\"`, USD 0.1742) with "
        "minimal-pair contrastive short editing (USD 0.0566; total synthesis spend **USD 0.2308**), conditioned "
        "strictly inside each disjoint split so no topic or source URL ever crosses splits. Applying 1–4 word scope "
        "edits to short natural `SUPPORTED` claims alongside length-matched counter-shortcut `SUPPORTED` positives "
        "yielded **2,060 targeted hard negatives** (`747` `CULTURAL_OVERGEN`, `772` `CONTRADICTED`, `541` "
        "`UNSUPPORTED`) and **583 counter-shortcut `SUPPORTED` positives** (`389` short), totaling **2,643** debiased "
        "synthetic rows (16.5%). A final global hygiene pass purged `73` residual conflict pairs (`147` rows) and `9` "
        "exact duplicates (`0` cross-split claims), finalizing 16,000 balanced pairs (8,000 supported vs. 8,000 "
        "hallucinated). The resulting per-split distribution is reported in Section 3.1 (Table 2)."
    )

    mb.add_h2("2.4 Stage 4: Four-Backbone Local Verifier Fine-Tuning and Calibration")
    mb.add_body(
        "To test architectural sensitivity across monolingual Indonesian and multilingual pretrained encoders under "
        "accessible academic hardware, Stage 4 fine-tuned four distinct encoder backbones on a single consumer laptop "
        "GPU (`NVIDIA GeForce RTX 4070`, 8 GB VRAM): (1) `indobenchmark/indobert-base-p1` (~124M parameters) "
        "{{C:wilie2020indonlu}}, (2) `indobenchmark/indobert-large-p1` (~335M parameters) {{C:wilie2020indonlu}}, "
        "(3) `FacebookAI/xlm-roberta-base` (~278M parameters) {{C:conneau2020xlmr}}, and (4) `microsoft/mdeberta-v3-base` (~278M parameters) "
        "{{C:he2023debertav3}}. Each claim–evidence pair {{M:ci_Ei}} is encoded as "
        "`[CLS]` *c*{{sub:i}} `[SEP]` *E*{{sub:i}} `[SEP]` (max length 512 tokens with `truncation=\"only_second\"`, "
        "truncating evidence passages only so the full atomic claim is never clipped) and optimized for 4 epochs using "
        "AdamW (10% linear warmup, weight decay "
        "0.01, effective batch size 32 via gradient accumulation, random seed 42). Because minority error classes "
        "(`CONTRADICTED` and `CULTURAL_OVERGEN`) occur less frequently than `SUPPORTED`, training minimizes the "
        "inverse-frequency class-weighted cross-entropy objective formalized in Equation (3):",
        keep_with_next=True,
    )
    mb.add_equation("3")
    mb.add_body(
        "In Equation (3), *N* denotes the number of training pairs, *N*{{sub:k}} denotes the training count of class "
        "{{M:k_classes}}, *w*{{sub:k}} up-weights underrepresented hallucination classes inversely to their frequency, "
        "and {{M:f_theta_ci_Ei}} outputs four-class logits.",
        keep_together=True,
    )
    mb.add_body(
        "Two engineering safeguards ensured "
        "stable consumer-GPU convergence: `indobert-large-p1` enabled gradient checkpointing with micro-batch size 4 "
        "and learning rate 1.5×10{{sup:−5}} (versus 2×10{{sup:−5}} for base models), while `microsoft/mdeberta-v3-base` "
        "(whose Hugging Face checkpoint stores `float16` weights that triggered step-1 `NaN` gradient underflow under "
        "`transformers 5.25.0`) was loaded with `torch.float32` master weights under `bfloat16` autocast. After "
        "checkpoint selection by validation four-class Macro-F1, we applied post-hoc Temperature Scaling {{C:guo2017calibration}} on validation "
        "logits *z*{{sub:i}} to calibrate verifier probabilities and reduce Expected Calibration Error (ECE), as "
        "expressed in Equation (4):",
        keep_with_next=True,
    )
    mb.add_equation("4")
    mb.add_body(
        "In Equation (4), the optimal scalar temperature {{M:T_star}} minimizes negative log-likelihood over the "
        "disjoint validation set (`Val`, *N* = 2,000) without altering class argmax rankings, yielding well-calibrated "
        "confidence estimates suitable for thresholded production deployment. Strictly prior to held-out end-to-end "
        "evaluation (zero test peeking), we calibrated a single patching threshold {{M:tau_patch}} on `Val` ONLY "
        "(`val.jsonl`, *N* = 2,000; grid 0.50–0.90) by maximizing binary hallucination *F*{{sub:0.5}} subject to "
        "`SUPPORTED` specificity ≥ 0.85, selecting **{{M:tau_patch}} = 0.75** (`Val Precision = 0.8998`, "
        "`Recall = 0.7900`, `Specificity = 0.9120`, *F*{{sub:0.5}} = **0.8754**). During closed-loop deployment, "
        "a claim is flagged for surgical repair only when calibrated non-support probability satisfies "
        "`1 − p_SUP ≥ 0.75`, suppressing over-aggressive edits on borderline valid claims."
    )

    mb.add_h2("2.5 Stage 5: Hybrid RAG Formulation and Trainable ACV-RAG Architecture")
    mb.add_body(
        "To formally define the end-to-end RAG mechanism inside our proposed `Trainable ACV-RAG (S3-Surgical-Local)` "
        "pipeline, Stage 5 decomposes retrieval, abstention gating, generation, and atomic verification into four "
        "explicit mathematical operations. Given a topic query *q* and the immutable chunk corpus *D*, first-stage "
        "hybrid retrieval ranks candidate passages *d* ∈ *D* by fusing sparse lexical rank {{M:r_bm25}} (BM25) and "
        "dense semantic cosine rank {{M:r_dense}} (`paraphrase-multilingual-MiniLM-L12-v2`) through Reciprocal Rank "
        "Fusion (RRF) {{C:cormack2009rrf}} with smoothing constant {{M:k_rrf_60}}, as formalized in Equation (5):",
        keep_with_next=True,
    )
    mb.add_equation("5")
    mb.add_body(
        "In Equation (5), reciprocal rank fusion balances exact lexical matching of rare Indonesian proper nouns "
        "(via BM25) against paraphrase-level semantic matching (via dense vectors), preventing either modality from "
        "dominating due to unnormalized score scales. The top-ranked RRF candidates are then rescored by a "
        "multilingual cross-encoder (`cross-encoder/mmarco-mMiniLMv2-L12-H384-v1`) returning Top{{sub:k}}(*q*) "
        "(*k* = 10), after which an LLM Context Relevance Grader {{M:G_rel}} ∈ {0, 1} filters out off-topic passages "
        "to yield the verified evidence set formulated in Equation (6):",
        keep_with_next=True,
    )
    mb.add_equation("6")
    mb.add_body(
        "In Equation (6), Top{{sub:k}}(*q*) denotes the top-*k* (*k* = 10) multilingual cross-encoder reranked "
        "passages and {{M:G_rel}} indicates whether the LLM grader confirms topic relevance (outputting `RELEVAN` = 1 "
        "versus `TIDAK RELEVAN` = 0); when the filtered set is empty ({{M:E_k_empty}}), the pipeline triggers "
        "immediate honest abstention rather than fabricating ungrounded prose.",
        keep_together=True,
    )
    mb.add_body(
        "When sufficient evidence passes Equation (6), the Writer LLM (`gemini-3.5-flash-lite`) generates an initial "
        "Indonesian editorial draft {{M:y_seq}} with inline source markers `[SUMBER i]` conditioned strictly on *q* "
        "and {{M:E_k}}, following the autoregressive RAG generation distribution {{C:lewis2020rag}} in Equation (7):",
        keep_with_next=True,
        keep_together=True,
    )
    mb.add_equation("7")
    mb.add_body(
        "In Equation (7), each output token {{M:y_t}} is conditioned jointly on prior generated tokens {{M:y_lt_t}}, "
        "query *q*, and the verified top-*k* context {{M:E_k}}. Because even grounded autoregressive generation still "
        "commits localized hallucinations, Stage 5 separates body paragraphs from the reference footer, decomposes the "
        "body into paragraph-indexed atomic claims {{M:claims_set}}, and evaluates every claim–evidence pair "
        "{{M:E_sj_cj}} blindly using our locally fine-tuned calibrated `mDeBERTa-v3-base` verifier (USD 0 external "
        "checker API cost). Internal factual coverage of the draft is quantified by Verified Assertion Precision (VAP) "
        "in Equation (8):",
        keep_with_next=True,
    )
    mb.add_equation("8")
    mb.add_body(
        "In Equation (8), |*C*| is the total count of extracted atomic claims and the indicator function equals 1 only "
        "when the temperature-calibrated local verifier (*T*{{sup:∗}} = 1.3141) yields non-support probability below "
        "the validation-frozen threshold ({{M:tau_patch}} = 0.75) for claim *c*{{sub:j}} paired with its cited evidence "
        "chunk *E*(*s*{{sub:j}}). Whenever VAP < 1.0, the architecture isolates strictly the failing paragraph subset "
        "{{M:P_fail_def}}, locks all clean paragraphs {{M:P_clean}} verbatim, applies surgical paragraph patching, "
        "enforces the Zero-Regression Diff Guard (byte-verbatim paragraph locking combined with Monotonic VAP Rollback), "
        "and validates every reference URL deterministically. Algorithm 1 formalizes the complete closed-loop execution procedure."
    )

    add_algorithm_box(
        mb.doc,
        "Algorithm 1: Trainable ACV-RAG (S3-Surgical-Local) — Local Verification and Surgical Paragraph Repair",
        [
            "Input : Topic q, corpus D, local verifier V_theta (T*=1.3141), tau_patch=0.75, R_max=3",
            "Output: Grounded article A_best with verified citations and footer URLs",
            " 1: E_k <- HybridRRF_mMARCO_ContextGrader(q, D, k=10) // Eq. (5)–(6): G_rel=1",
            " 2: if E_k = empty then return HonestAbstention(q)",
            " 3: A^(0) <- WriterLLM(q, E_k)             // Eq. (7): draft + [SUMBER i]",
            " 4: A_best <- A^(0); VAP_best <- -inf; URL_best <- 0",
            " 5: for r = 1 to R_max do",
            " 6:     (Body, Footer) <- SplitBodyAndFooter(A^(r-1))",
            " 7:     C <- DecomposeAtomicClaims(Body)  // {(claim c_j, para p_j, src s_j)}",
            " 8:     for each (c_j, p_j, s_j) in C in GPU batch do // [CLS] c_j [SEP] E [SEP]",
            " 9:         p_j <- softmax(V_theta(c_j, E_k[s_j]) / T*) // USD 0 local (Eq. 4)",
            "10:         fail_j <- (1 - p_j[SUP] >= tau_patch)       // tau_patch=0.75 (Val)",
            "11:     end for",
            "12:     VAP_r <- |{j : not fail_j}| / |C|               // Eq. (8)",
            "13:     P_fail <- {p_j : fail_j}; URL_err <- ValidateFooterURLs(Footer, E_k)",
            "14:     if r >= 2 and (VAP_r < VAP_best or (VAP_r == VAP_best and URL_ok <= URL_best)):",
            "15:         return A_best              // Monotonic VAP Rollback Guard",
            "16:     A_best <- A^(r-1); VAP_best <- VAP_r; URL_best <- (URL_err = empty)",
            "17:     if P_fail = empty and URL_err = empty then return A_best // Clean",
            "18:     A^(r) <- PatchJSONAndCopyLockedVerbatim(Body, P_fail, E_k) // 0% drift",
            "19:     A^(r) <- RepairFooterURLs(A^(r), E_k)           // Deterministic USD 0",
            "20: end for",
            "21: return A_best",
        ],
    )
    mb.add_body(
        "Algorithm 1 maps directly 1-to-1 onto `src/evaluation/surgical_verifier.py` to guarantee deterministic, "
        "regression-safe execution. Lines 1–2 execute Hybrid BM25 + Dense RRF retrieval (Equation (5)), multilingual "
        "`cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` reranking, and LLM Context Relevance Grading (Equation (6)), "
        "returning an honest refusal whenever {{M:E_k_empty}}. Line 3 invokes the Writer LLM (Equation (7)) to draft "
        "an initial article with inline `[SUMBER i]` markers, while Line 4 initializes the monotonic best-state "
        "tracker. Inside the bounded loop (Lines 5–20, *R*{{sub:max}} = 3), Lines 6–7 separate body prose from the "
        "reference footer and extract paragraph-indexed atomic claims (reusing cached decompositions for locked "
        "paragraphs). Lines 8–11 run batched GPU inference on calibrated `mDeBERTa-v3-base` (`[CLS] c_j [SEP] E [SEP]`, "
        "Equation (4)) at USD 0 checker API cost, flagging a claim only when calibrated non-support probability reaches "
        "`1 − p_SUP ≥ 0.75` (calibrated strictly on `val.jsonl`). Lines 12–13 compute VAP (Equation (8)), identify "
        "failing paragraphs, and run the deterministic `ValidateFooterURLs` whitelist check. Lines 14–16 enforce the "
        "**Monotonic VAP Rollback Guard**, restoring `A_best` verbatim and terminating immediately if a candidate patch "
        "lowers VAP or stalls without URL gain (guaranteeing zero net VAP regressions across all 37 held-out runs). "
        "If zero claim or URL errors remain, Line 17 exits cleanly. Otherwise, Line 18 requests paragraph-indexed JSON "
        "edits solely for `P_fail` while copying every locked clean paragraph **byte-for-byte verbatim**, and Line 19 "
        "repairs tampered footer URLs deterministically before the next check."
    )

    mb.add_h2("2.6 Stage 6: Experimental Setup, System Arms, and Three-Judge Evaluation Protocol")
    mb.add_body(
        "To isolate the causal contribution of every architectural component without silent provider failovers "
        "(`strict_model=True`), Stage 6 evaluates eight controlled system arms over frozen evidence. Rather than "
        "assuming identical unconditioned drafting across all arms, we explicitly decompose the initial `Draft v1` "
        "progression into three transparent causal steps: (a) corrective retrieval + LLM context grading (`B2 0.7858 → "
        "S3-Prose v1 0.8043` on *N* = 37), (b) citation-constrained `[SUMBER i]` drafting (`S3-Prose v1 0.8043 → ACV "
        "Draft v1 0.8452` on *N* = 37; `0.8032 → 0.8574` on *N* = 250), and (c) **controlled paired branching** where "
        "`S3-Surgical` (API) and `S3-Surgical-Local` branch from the **exact byte-identical `retrieved_context` and "
        "`Draft v1` (`0.8452`, 0.00 pp baseline bias)**. The eight arms are: (1) **B0 (No-RAG Parametric Baseline)** generating directly from `gemini-3.5-flash-lite` without "
        "retrieval; (2) **B1 (Dense-Only RAG)** using `paraphrase-multilingual-MiniLM-L12-v2` embeddings; "
        "(3) **B2 (Hybrid + Rerank RAG)** combining BM25 + Dense RRF + cross-encoder reranking; (4) **B3 (Self-RAG "
        "Reflect)** {{C:asai2024selfrag}} with iterative holistic self-rewriting; (5) **S2 (Same-Model Holistic "
        "Review)** using `gemini-3.5-flash-lite` as both Writer and Reviewer to probe self-preference bias "
        "{{C:panickssery2024selfpref}}; (6) **S3-Prose (Asymmetric Holistic Review)** pairing `gemini-3.5-flash-lite` "
        "with cross-model prose reviewer `gpt-oss-120b`; (7) **S3-Surgical (ACV-RAG API)** applying atomic surgical "
        "repair with API checker `gpt-oss-120b`; and (8) **S3-Surgical-Local (Proposed Trainable ACV-RAG)** replacing "
        "the external API checker completely with our locally fine-tuned calibrated `mDeBERTa-v3-base` encoder."
    )
    mb.add_body(
        "Our evaluation spans five complementary test suites: **Suite 1** (Retrieval Gold benchmark, *N* = 40 queries, "
        "*k* = 10, measuring Precision@10, deduplicated URL-level Recall@10, MRR, and NDCG@10); **Suite 2** "
        "(Large-Scale Generation & Ablation totaling 1,920 runs: Tier 1 *N* = 250 × 4 = 1,000, Tier 2 Iso-Budget "
        "7-Arm *N* = 80 × 7 = 560, and a 3×3 Cross-Model Matrix *N* = 40 × 9 = 360 across `gemini-3.5-flash-lite`, "
        "`gpt-oss-120b`, and `qwen3.8-flash`, plus a 200-case 5-class hallucination injection suite); **Suite 3** "
        "(LOOCV Genre × Sub-Topic Purity Audit across 228 articles / 1,211 paragraphs); **Suite 4** (Four-Backbone "
        "Local Verifier benchmark against zero-shot `mDeBERTa-v3-xnli` on `NusantaraClaim-16K v2` Held-Out Test *N* = "
        "2,000, external human-annotated `IndoNLI` {{C:mahendra2021indonli}} `test_lay` *N* = 2,201 and `test_expert` "
        "*N* = 2,984, a Claim-Only / Zero-Evidence shortcut and natural-versus-synthetic slice audit, and a 200-case "
        "stratified adversarial stress suite); and **Suite 5** (End-to-End Held-Out Evaluation of `S3-Surgical-Local` "
        "strictly on all 37 URL-disjoint unseen test topics)."
    )
    mb.add_body(
        "To prevent single-judge bias and circular LLM-judging-LLM evaluation {{C:godbole2025verify,tan2025judgebench,ye2025justice}}, "
        "outputs are triangulated across three independent judges: **Judge 1** (`gpt-6-luna` default reasoning; "
        "Tier 1/2 batch + `v2.1` 84-request sync fallback after stalled batch cancellation, `84/84` responses with "
        "`reasoning_tokens > 0` [84,264 total], 0 errors, USD 0.1081; **10-Anchor Temporal Drift Check** comparing "
        "Nov 29 vs. Dec 20 scoring yielded mean Δ = **−0.0021**, passing |Δ| ≤ 0.01), **Judge 2** (frontier "
        "`gpt-6.2-sol`, evaluated both on the *N* = 60 Tier 1 calibration set AND **across all 5 arms of Suite 5, "
        "*N* = 37 × 5 = 185 pairs**, reusing 8 `cal60` rows and 8 deterministic refusals; 169 batch completions at 0 "
        "errors, USD 1.4214; total `v2.1` OpenAI spend USD 1.5294), and **Judge 3** (zero-cost non-LLM "
        "`mDeBERTa-v3-xnli` local NLI entailment judge across 1,000 Tier 1 runs, 240 Tier 2 runs, and all 37 held-out "
        "local runs). Statistical significance is evaluated via the omnibus Friedman test, paired Wilcoxon signed-rank "
        "tests with Holm–Bonferroni correction, Cliff's *δ* effect sizes, McNemar's test for paired verifier "
        "classification, and 10,000-resample Bootstrap 95% confidence intervals (Python 3.13.1, PyTorch 2.14.1+cu126, "
        "`transformers 5.25.0`, NVIDIA RTX 4070 8 GB)."
    )

    # =========================================================================
    # 3. RESULT (Largest Section: 50–65% — Explicit Analysis Below EVERY Table & Figure!)
    # =========================================================================
    mb.add_h1("3. RESULT", track_key="3. RESULT")

    mb.add_h2("3.1 Corpus Stratification, Dataset Composition, and Retrieval Foundation (RQ1)")
    mb.add_body(
        "Following the corpus acquisition and dataset synthesis pipelines formalized in Sections 2.1 and 2.3 (Figure 3), "
        "we first present the resulting empirical composition of `NusantaraFact-250` and `NusantaraClaim-16K` before "
        "examining retrieval performance. Figure 4 summarizes the finalized stratification of the 250 frozen source "
        "topics across difficulty tiers and English-mapped Indonesian cultural domains."
    )

    mb.add_figure(
        "jfig04_corpus_stratification_pie.png",
        "Resulting composition of the immutable NusantaraFact-250 source corpus after Stage 1 verification across "
        "(a) five difficulty strata (N = 250) and (b) four balanced Indonesian editorial genres plus Out-of-Context "
        "adversarial probes (100% in-domain Gate 1 verification with >=2 Wikipedia sources per topic).",
        width_inches=6.22,
    )
    mb.add_body(
        "Figure 4 verifies that the frozen source foundation produced by Stage 1 achieves deliberate structural "
        "balance rather than skewing toward easy popularity queries. Panel (a) shows that while Head popular entities "
        "comprise 40% (100 topics), a full **60% (150 topics)** explicitly target harder factual reasoning regimes: "
        "Long-Tail regional entities (32%, 80 topics), Multi-Hop cross-article synthesis (12%, 30 topics), "
        "Counterfactual Conflict probes (8%, 20 topics), and Adversarial Out-of-Context traps (8%, 20 topics). Panel "
        "(b) confirms near-uniform domain representation across Tourism (58 topics, 23.2%), History (58, 23.2%), "
        "Culinary (57, 22.8%), and Culture (57, 22.8%), alongside 20 OOC traps (8.0%). This balanced composition "
        "ensures that subsequent dataset splits and ablation comparisons reflect realistic Indonesian cultural "
        "diversity without genre imbalance."
    )
    mb.add_body(
        "Applying the four-stage extraction, global deduplication/conflict purging, debiased minimal-pair synthesis, "
        "and URL+chunk-hash disjoint partitioning pipeline of Figure 3 yielded the finalized `NusantaraClaim-16K v2` "
        "training corpus. Table 2 details the exact row counts, topic allocations, class distributions, and "
        "natural-versus-synthetic provenance across all three splits."
    )

    mb.add_table(
        caption="Final split distribution and provenance of NusantaraClaim-16K v2 produced by Stage 3 (zero topic, URL, or evidence overlap across splits).",
        headers=[
            "Split",
            "Total Rows",
            "Unique Topics",
            "Supported\n(0)",
            "Unsupported\n(1)",
            "Contradicted\n(2)",
            "Cult. Overgen.\n(3)",
            "Natural /\nSynth.",
        ],
        rows=[
            ["Train", "12,000", "165", "6,000 (50.0%)", "4,269 (35.6%)", "1,132 (9.4%)", "599 (5.0%)", "10,084 / 1,916"],
            ["Validation", "2,000", "28", "1,000 (50.0%)", "687 (34.4%)", "209 (10.5%)", "104 (5.2%)", "1,675 / 325"],
            ["Held-Out Test", "2,000", "37", "1,000 (50.0%)", "510 (25.5%)", "354 (17.7%)", "136 (6.8%)", "1,598 / 402"],
            ["Total Corpus", "16,000", "230 (0 leak)", "8,000 (50.0%)", "5,466 (34.2%)", "1,695 (10.6%)", "839 (5.2%)", "13,357 / 2,643"],
        ],
        col_widths_dxa=[1020, 820, 880, 1280, 1360, 1390, 1240, 1080],
        note_text=(
            "Abbreviations: Cult. Overgen = CULTURAL_OVERGEN (class 3); Synth. = Debiased minimal-pair and targeted "
            "synthesized rows conditioned strictly on cluster-disjoint splits (2,060 hard negatives + 583 counter-shortcut "
            "SUPPORTED positives). Automated assertions verified 0 topic, 0 URL, and 0 evidence overlap, 0 exact "
            "duplicates, and 0 label conflicts across Train, Validation, and Held-Out Test. 3-class NLI map: "
            "SUPPORTED -> Entailment (8,000); UNSUPPORTED -> Neutral (5,466); CONTRADICTED ∪ CULTURAL_OVERGEN -> "
            "Contradiction (2,534)."
        ),
        align_right_from=1,
        font_size=8.2,
        cell_pad_lr_dxa=48,
        bold_last_row=True,
    )
    mb.add_body(
        "Table 2 demonstrates four structural guarantees of `NusantaraClaim-16K v2` that underpin trustworthy local "
        "verifier evaluation. First, binary balance is preserved strictly at **50.0% Supported (8,000 rows)** versus "
        "**50.0% Hallucinated (8,000 rows)** across every split. Second, **83.5% (13,357/16,000)** of rows derive "
        "from genuine multi-arm RAG traces, while **16.5% (2,643 rows)** supply debiased synthetic boundary cases: "
        "**2,060 hard negatives** (`747` `CULTURAL_OVERGEN`, `772` `CONTRADICTED`, `541` `UNSUPPORTED`) and **583 "
        "counter-shortcut `SUPPORTED` positives** (`389` short), enriched in Held-Out Test (17.7% Contradicted, "
        "6.8% Cultural Overgeneralization) for rigorous stress evaluation. Third, the 165 / 28 / 37 cluster-disjoint "
        "partition guarantees **zero overlap** across topic IDs, source URLs, and evidence chunks, alongside zero exact "
        "duplicates and zero label conflicts. Fourth, automated lexical-bias checks confirmed that universal-quantifier "
        "markers in `CULTURAL_OVERGEN` fell from **99.6% (train) / 98.6% (test)** in pre-debiasing v1 to **3.34% "
        "(20/599) in train** and **0.74% (1/136; 0.0% synthetic) in test**—closely matching `SUPPORTED` (1.58% / "
        "0.90%), `UNSUPPORTED` (3.35% / 4.90%), and `CONTRADICTED` (3.09% / 2.26%)—while banned cliché phrases "
        "remained at 0.67% (4/599) train and 0.74% (1/136) test, cutting Claim-Only TF-IDF `CULTURAL_OVERGEN` F1 "
        "from **0.9150** to **0.4661 (−44.89 pp; 4-class Macro-F1 0.5115)**."
    )
    mb.add_body(
        "Turning to RQ1, our retrospective audit of 60 live production articles (`mast_taxonomy_summary.json`) "
        "confirmed 50.0% (30/60) multi-revision loops, 28.33% (17/60) max-retry exhaustion, 23.33% (14/60) extreme "
        "token bloat (≥35,000 tokens; mean 27,441.6; peak 100,356), and 10.0% (6/60) fact-checking failures that "
        "all bypassed final gates (6/6 Gate Bypass with scores 92–95). To isolate the retrieval root cause on "
        "Indonesian entities, Table 3 reports controlled evaluation on the 40 gold retrieval queries alongside "
        "downstream Tier 1 in-domain false refusal rates (*N* = 230)."
    )

    mb.add_table(
        caption="Controlled Retrieval Gold benchmark evaluation (N = 40 queries, k = 10, USD 0 API) and downstream Tier 1 in-domain false refusal rate (N = 230).",
        headers=[
            "Retrieval Pipeline",
            "Precision@10",
            "Recall@10",
            "MRR",
            "NDCG@10",
            "Tier 1 False Refusal (In-Domain)",
        ],
        rows=[
            ["B1 Dense-Only (MiniLM-L12-v2)", "0.5025", "0.5667", "0.7750", "0.5960", "57 / 230 (24.78%)"],
            [
                "B2 Hybrid + Rerank (BM25 + RRF + Cross-Encoder)",
                "0.9100 (+40.75 pp)",
                "0.7667 (+20.00 pp)",
                "0.9875 (+21.25 pp)",
                "0.9286 (+33.26 pp)",
                "1 / 230 (0.43%) (ACV: 0.87%)",
            ],
        ],
        col_widths_dxa=[2550, 1300, 1280, 1240, 1300, 1400],
        note_text=(
            "Abbreviations: MRR = Mean Reciprocal Rank; NDCG@10 = Normalized Discounted Cumulative Gain at top-10; "
            "RRF = Reciprocal Rank Fusion ({{M:k_rrf_60}}); pp = percentage points; ACV = S3-Surgical API arm. "
            "Bold values in the shaded row indicate superior retrieval performance."
        ),
        align_right_from=1,
        font_size=8.5,
        cell_pad_lr_dxa=55,
        bold_last_row=True,
    )
    mb.add_body(
        "Table 3 reveals a decisive empirical answer to RQ1: dense-only bi-encoder retrieval (`B1`) achieves merely "
        "**0.5025 Precision@10** and **0.5960 NDCG@10** because multilingual dense embeddings frequently conflate "
        "distinct Indonesian geographic and cultural proper nouns (for example, returning *Kasada* and *Wayang* "
        "passages when queried for *Kawah Ijen*). Downstream in Tier 1, this lexical blind spot caused `B1` to "
        "falsely refuse **57 out of 230 (24.78%)** answerable in-domain topics. Integrating sparse BM25 lexical "
        "matching via Reciprocal Rank Fusion (Equation (5)) and cross-encoder reranking (Equation (6)) lifted "
        "Precision@10 by **+40.75 pp to 0.9100**, MRR by **+21.25 pp to 0.9875**, and NDCG@10 by **+33.26 pp to "
        "0.9286**, cutting in-domain false refusals by over **57×** down to **0.43% (1/230)** for `B2`/`S3-Prose` "
        "and **0.87% (2/230)** for `S3-Surgical`. Figure 5 visually highlights this uniform gain across all four "
        "retrieval metrics."
    )

    mb.add_figure(
        "jfig05_retrieval_baselines_bar.png",
        "Retrieval Gold benchmark (N = 40 queries, k = 10) comparing Dense-Only retrieval (B1) against Hybrid BM25 + "
        "Dense RRF + Cross-Encoder reranking (B2) across Precision@10, Recall@10, MRR, and NDCG@10.",
        width_inches=5.75,
    )
    mb.add_body(
        "Figure 5 visually confirms that the improvement from Hybrid BM25 + Dense RRF + Cross-Encoder reranking is "
        "not confined to a single ranking metric, but elevates top-of-list precision, recall coverage, first-hit "
        "reciprocal rank, and graded ranking quality simultaneously. Achieving an MRR of **0.988** signifies that "
        "the primary gold Wikipedia evidence chunk appears at rank 1 for nearly every Indonesian query, eliminating "
        "garbage-in retrieval failures before the Writer LLM or local verifier even executes."
    )

    mb.add_h2("3.2 Leave-One-Topic-Out Genre × Sub-Topic Purity Audit Results (RQ2)")
    mb.add_body(
        "To answer RQ2, we executed the zero-API LOOCV Sub-Genre Purity Audit (Equation (1) and Equation (2)) across "
        "all **228 substantive in-domain articles** (**1,211 body paragraphs**; 2 refusal articles skipped) generated "
        "by `S3-Surgical`. Table 4 reports macro-level primary theme alignment, paragraph purity, multi-theme overlap, "
        "normalized Shannon entropy, and paragraph-level sub-theme distributions across all four editorial genres."
    )

    mb.add_table(
        caption="Leave-One-Topic-Out (LOOCV) Genre × Sub-Topic Purity Audit across 228 substantive in-domain Indonesian articles (1,211 paragraphs, USD 0 API).",
        headers=[
            "Nominal Genre",
            "Articles / Paras",
            "Primary Match",
            "Mean Para Purity",
            "Multi-Theme Overlap",
            "Norm. Entropy",
            "Paragraph Share (T / Cu / H / Cl %)",
        ],
        rows=[
            ["Tourism (Wisata)", "58 / 308", "94.83%", "83.48%", "51.72%", "0.2540", "83.12 / 1.95 / 11.04 / 3.90"],
            ["Culinary (Kuliner)", "56 / 301", "100.00%", "88.08%", "39.29%", "0.2013", "0.66 / 88.04 / 3.99 / 7.31"],
            ["History (Sejarah)", "57 / 303", "98.25%", "90.33%", "26.32%", "0.1259", "6.93 / 0.33 / 90.76 / 1.98"],
            ["Culture (Budaya)", "57 / 299", "89.47%", "79.69%", "56.14%", "0.2598", "3.01 / 1.00 / 16.39 / 79.60"],
            ["Overall Corpus", "228 / 1,211", "95.61%", "85.37%", "43.42%", "0.2105", "—"],
        ],
        col_widths_dxa=[1440, 990, 1010, 1080, 1120, 960, 2470],
        note_text=(
            "Abbreviations: Paras = Body paragraphs evaluated; Primary Match = Share of articles whose dominant paragraph "
            "theme matches official genre; Multi-Theme Overlap = Share of articles with >=15% paragraphs aligned to a "
            "secondary genre; Norm. Entropy = Normalized Shannon Entropy Eq. (2); T = Tourism, Cu = Culinary, H = History, "
            "Cl = Culture. Bold row summarizes corpus-wide totals and means."
        ),
        align_right_from=1,
        font_size=8.4,
        cell_pad_lr_dxa=52,
        bold_last_row=True,
    )
    mb.add_body(
        "Table 4 characterizes the multi-thematic structure of long-form Indonesian editorial drafts: although articles "
        "maintain high macro-level coherence (**95.61%** primary theme match overall, peaking at **100.00%** in "
        "Culinary and **98.25%** in History, with **85.37%** mean paragraph purity), **43.42%** of articles contain "
        "at least **15%** of body paragraphs aligned with a secondary genre (`genre_purity_audit.py` threshold). "
        "Cross-theme overlap is highest in **Culture (56.14% overlap, entropy 0.2598)**, where **16.39%** of "
        "paragraphs embed historical narratives, followed by **Tourism (51.72% overlap)** with **11.04%** historical "
        "sub-paragraphs and **Culinary (39.29% overlap)** with **7.31%** cultural heritage paragraphs. Crucially, "
        "testing whether higher entropy causally drives holistic reviewer errors yielded an **honest null result**: "
        "Spearman correlation between article entropy and `S3-Prose` faithfulness was **ρ = −0.0493 (*p* = 0.4588)** "
        "(pure articles *n* = 148: **0.7901** vs. mixed *n* = 80: **0.7886**, Mann–Whitney *U* *p* = 0.7214), and "
        "correlation with `S3-Surgical − S3-Prose` gain was modest and non-significant (**ρ = +0.1014, *p* = 0.1269**). "
        "Figure 6 visualizes the 4×4 confusion matrix alongside per-genre adherence versus overlap."
    )

    mb.add_figure(
        "jfig06_genre_subtopic_purity.png",
        "LOOCV Sub-Genre Purity Audit across 228 articles (1,211 paragraphs): (a) 4×4 official genre versus detected "
        "paragraph sub-topic matrix (paragraph share %) and (b) primary theme match versus multi-theme overlap rates.",
        width_inches=6.22,
    )
    mb.add_body(
        "Figure 6 illustrates the descriptive scope of RQ2 rather than establishing a causal error law. While the "
        "dark diagonal in Panel (a) confirms that articles center on their assigned editorial genres (79.6%–90.8% "
        "on-diagonal paragraph mass), the off-diagonal cells (16.4% History inside Culture, 11.0% History inside "
        "Tourism, 7.3% Culture inside Culinary) and amber overlap bars in Panel (b) reflect the naturally interwoven "
        "historical and cultural framing of Indonesian informational prose. Because `paraphrase-multilingual-MiniLM-L12-v2` "
        "carries measurable lexical noise on Indonesian proper nouns (Section 3.1) and the entropy-versus-faithfulness "
        "correlation is null (*p* = 0.4588), we frame RQ2 as a descriptive sub-genre profile motivating our "
        "pre-registered human sub-genre audit (Task C) and supporting—rather than solely proving—the design choice "
        "of paragraph-indexed claim verification."
    )

    mb.add_h2("3.3 Large-Scale Ablations, Cross-Model Bias, Hallucination Injection, and Three-Judge Triangulation (RQ3)")
    mb.add_body(
        "To evaluate RQ3 rigorously before replacing the external checker with a local encoder, we conducted both "
        "the full Tier 1 benchmark (*N* = 250 × 4 = 1,000 runs) and the controlled iso-budget Tier 2 seven-arm "
        "ablation (*N* = 80 × 7 = 560 runs). Table 5 reports faithfulness scores, non-refusal filtered metrics, "
        "non-LLM local NLI entailment, Holm–Bonferroni-adjusted Wilcoxon tests, Cliff's *δ* effect sizes, and mean "
        "token budgets across all seven API-era architectures."
    )

    mb.add_table(
        caption="Main Tier 1 benchmark (N = 250 × 4 = 1,000 runs, Friedman χ² = 88.18, p < 10⁻¹⁶) and Tier 2 controlled 7-arm ablation (N = 80 × 7 = 560 runs, Friedman χ² = 226.91, p < 10⁻¹⁶).",
        headers=[
            "System Arm",
            "Tier 1 Faith. (All, 95% CI)",
            "Tier 1 Non-Ref. Faith.",
            "Tier 1 Non-Ref. NLI",
            "Tier 2 7-Arm Faith. (N=80)",
            "Wilcoxon p{{sub:holm}} & Cliff δ (Tier 2)",
            "Tier 2 Mean Tokens",
        ],
        rows=[
            ["B0 No-RAG", "—", "—", "—", "0.0000\n[0.000–0.000]", "p < 10{{sup:−10}}\n(δ = 1.000)", "1,008.8"],
            ["B1 Dense MiniLM", "0.8196∗\n[0.800–0.838]", "0.7393\n(n=173)", "0.3526", "0.8309\n[0.803–0.859]", "p = 0.000945\n(δ = 0.243)", "3,476.8"],
            ["B2 Hybrid+Rerank", "0.7941\n[0.781–0.807]", "0.7764\n(n=229)", "0.3328", "0.8093\n[0.787–0.832]", "p = 10{{sup:−6}}\n(δ = 0.437)", "3,529.2"],
            ["B3 Self-RAG {{C:asai2024selfrag}}", "—", "—", "—", "0.8122\n(Δ −0.0059)", "p = 10{{sup:−6}}\n(δ = 0.416)", "14,115.0"],
            ["S2 Same-Model", "—", "—", "—", "0.8065\n[0.781–0.831]", "p < 10{{sup:−10}}\n(δ = 0.425)", "9,045.3"],
            ["S3-Prose Rewrite", "0.8074\n[0.795–0.820]", "0.7898\n(n=229)", "0.3397", "0.8232\n[0.802–0.845]", "p = 10{{sup:−6}}\n(δ = 0.396)", "9,341.5"],
            ["S3-Surgical (ACV API)", "0.8597\n[0.849–0.870]", "0.8467\n(n=228)", "0.4842", "0.8782\n[0.860–0.896]", "PROPOSED API\nBASELINE", "13,779.2"],
        ],
        col_widths_dxa=[1460, 1400, 1180, 1020, 1400, 1550, 1060],
        note_text=(
            "Abbreviations: Faith. = Claim-level faithfulness (gpt-6-luna); CI = 10,000-resample Bootstrap 95% confidence "
            "interval; Non-Ref. = Filtered strictly to substantive non-refusal in-domain articles; NLI = Zero-cost "
            "mDeBERTa-v3-xnli entailment ratio; *p*{{sub:holm}} = Holm–Bonferroni corrected paired Wilcoxon p-value vs. S3-Surgical. "
            "∗B1 all-topic mean is artificially inflated by 57/230 in-domain false refusals scored 1.0 under abstention rules."
        ),
        align_right_from=1,
        font_size=8.0,
        cell_pad_lr_dxa=48,
        bold_last_row=True,
    )
    mb.add_body(
        "Table 5 establishes statistically decisive superiority for surgical atomic verification over every retrieval, "
        "self-reflection, and holistic multi-agent baseline. On Tier 1 (Friedman {{M:chi2}} = 88.1774, *p* < 10{{sup:−16}}), "
        "`S3-Surgical` achieved **0.8597** overall faithfulness (95% CI [0.8491, 0.8699]), significantly outperforming "
        "`S3-Prose` (**0.8074**, +5.23 pp, {{M:p_holm}} < 10{{sup:−10}}, Cliff's *δ* = 0.3384), `B2` (**0.7941**, "
        "+6.56 pp, {{M:p_holm}} < 10{{sup:−10}}, *δ* = 0.4043), and `B1` (**0.8196**, {{M:p_holm}} = 7.7×10{{sup:−5}}). "
        "Once `B1`'s 57 false refusals are filtered out, its substantive faithfulness collapses to **0.7393** "
        "(Answer Relevance **0.6648**), widening `S3-Surgical`'s true grounding lead to **+10.74 pp** (0.8467 vs. "
        "0.7393) and **+14.45 pp** on independent non-LLM NLI entailment (**0.4842** vs. `S3-Prose` **0.3397**, and "
        "2.03× higher on Multi-Hop: 0.4733 vs. 0.2333). On the iso-budget Tier 2 7-arm study (Friedman {{M:chi2}} = "
        "226.9066, *p* < 10{{sup:−16}}), `S3-Surgical` reached **0.8782**, beating `B3 Self-RAG` (**0.8122**, +6.60 pp, "
        "{{M:p_holm}} = 10{{sup:−6}}, *δ* = 0.4155) while consuming *fewer* mean tokens (13,779.2 vs. 14,115.0) and "
        "beating `S2 Same-Model` (**0.8065**, {{M:p_holm}} < 10{{sup:−10}}, *δ* = 0.4252). Figure 7 visualizes this "
        "three-metric triangulation across all seven arms."
    )

    mb.add_figure(
        "jfig07_faithfulness_all_arms_bar.png",
        "Cross-arm comparison of LLM Faithfulness (gpt-6-luna), Answer Relevance, and independent Local NLI "
        "entailment (mDeBERTa-v3-xnli) with 95% bootstrap confidence intervals across Tier 1 (N = 1,000) and Tier 2 "
        "(N = 560) experimental arms.",
        width_inches=6.22,
    )
    mb.add_body(
        "Figure 7 illustrates why evaluating factual grounding across multiple orthogonal metrics is essential. While "
        "parametric `B0` maintains fluent Answer Relevance (0.807) despite zero factual grounding (0.000 faithfulness "
        "and 0.000 NLI), and `B1` suffers an Answer Relevance drop to 0.665 caused by retrieval-induced false refusals, "
        "`B1` exhibits an overall NLI score of **0.552** across all 250 topics strictly because its 57 in-domain "
        "false refusals are scored 1.0 under abstention rules (pulling Answer Relevance down to 0.665); once refusals "
        "are excluded, `B1` drops to **0.3526**, whereas `S3-Surgical` leads all substantive **non-refusal** articles "
        "on both LLM Faithfulness (**0.8467**) and non-LLM NLI entailment (**0.4842**, **0.528** overall) without "
        "sacrificing Answer Relevance (0.845). To examine how iterative revision affects draft trajectories and "
        "adversarial safety, Figure 8 contrasts draft-to-"
        "final self-correction deltas alongside Counterfactual Adherence Rate (CAR) and OOC refusal reliability."
    )

    mb.add_figure(
        "jfig08_surgical_efficacy_and_safety.png",
        "Iterative correction and safety guardrail evaluation across compared architectures: (a) mean faithfulness "
        "trajectory from initial draft (v1) to final post-verification draft and (b) Counterfactual Adherence Rate "
        "(CAR %) versus adversarial Out-of-Context (OOC) honest refusal compliance (%).",
        width_inches=6.22,
    )
    mb.add_body(
        "Figure 8 demonstrates two operational advantages of surgical paragraph patching over holistic rewriting. In "
        "Panel (a), `S3-Surgical` begins from a higher grounded trajectory (0.857) and advances cleanly to 0.860 while "
        "preserving **93.87%** of clean paragraphs verbatim with only **0.93%** internal regression and **92.8% "
        "(232/250)** clean convergence; in contrast, holistic rewriting in `B3 Self-RAG` produced a negative net delta "
        "(0.8181 → 0.8122, Δ = −0.0059), regressing faithfulness in **32.5% (26/80)** of articles (corroborating "
        "{{C:huang2024selfcorrect,kamoi2024selfcorrect}}), and revised `S3-Prose` runs regressed in **31.1% (14/45)** "
        "of cases. Panel (b) further confirms that all Hybrid-retrieval arms maintain 95%–100% OOC honest refusal "
        "compliance and 75%–80% CAR, whereas no-RAG `B0` collapses to 0% on both safety probes. Figure 9 breaks down "
        "Tier 1 performance across all five difficulty strata alongside the compute–faithfulness Pareto frontier."
    )

    mb.add_figure(
        "jfig09_strata_and_pareto.png",
        "Fine-grained stratum and efficiency analysis: (a) Tier 1 faithfulness breakdown across Head, Long-Tail, "
        "Multi-Hop, Counterfactual Conflict, and OOC difficulty strata (N = 250 topics) and (b) compute–faithfulness "
        "Pareto frontier across all seven architectures.",
        width_inches=6.22,
    )
    mb.add_body(
        "Figure 9 explains *where* atomic surgical verification yields its greatest marginal gains. Panel (a) shows "
        "that `S3-Surgical` dominates every non-trivial stratum, leading `S3-Prose` by **+7.83 pp** on Counterfactual "
        "Conflict (**0.8767** vs. 0.7984) and **+6.06 pp** on Multi-Hop synthesis (**0.8570** vs. 0.7964), where "
        "holistic prose reviewers struggle to reconcile multi-document facts or resist entrenched parametric priors. "
        "Panel (b) plots the strictly controlled **Tier 2 iso-topic 7-arm cohort (*N* = 80 per arm)** (`tier2_combined_7arms.csv`), "
        "confirming that `S3-Surgical` occupies the upper-right Pareto optimum—strictly dominating `B3 Self-RAG` with "
        "higher faithfulness (**0.878** vs. 0.812, +6.60 pp) at lower total token cost (**13.8k** vs. 14.1k tokens)—"
        "while motivating our subsequent local encoder replacement to strip away external checker API fees."
    )
    mb.add_body(
        "Next, to test reviewer self-preference bias and cross-model synergy (RQ3), we executed a full 3×3 Cross-Model "
        "sensitivity matrix (*N* = 40 topics per cell = 360 runs) crossing three distinct LLM families as Writer and "
        "Checker. Table 6 summarizes Faithfulness, Strict Pass Rate, and Mean Tokens across all nine pairings."
    )

    mb.add_table(
        caption="Cross-Model 3×3 sensitivity matrix (N = 40 topics per cell = 360 runs) reporting Faithfulness / Strict Pass Rate (%) / Mean Tokens.",
        headers=[
            "Writer \\ Asymmetric Checker",
            "`gemini-3.5-flash-lite`",
            "`gpt-oss-120b`",
            "`qwen3.8-flash`",
        ],
        rows=[
            ["`gemini-3.5-flash-lite`", "0.9175 / 92.5% / 15.5k (same)", "**0.9160 / 92.5% / 14.9k (Pareto)**", "0.9236 / 82.5% / 19.2k"],
            ["`gpt-oss-120b`", "0.7132 / 35.0% / 30.0k", "0.6916 / 47.5% / 27.9k (leniency bias)", "0.7230 / 25.0% / 31.4k"],
            ["`qwen3.8-flash`", "0.7847 / 65.0% / 24.2k", "0.7841 / 85.0% / 17.3k (−29.5% tok)", "0.8042 / 57.5% / 24.6k (same)"],
        ],
        col_widths_dxa=[2080, 2330, 2330, 2330],
        note_text=(
            "Cell format: Mean Faithfulness (gpt-6-luna) / Strict Pass Rate (%) / Mean Total Tokens (k = thousand tokens). "
            "Diagonal cells represent symmetric same-model Writer–Checker pairs; off-diagonal cells represent asymmetric "
            "cross-model checking. Bold cell denotes the API Pareto-optimal pairing."
        ),
        align_right_from=1,
        font_size=8.5,
        cell_pad_lr_dxa=60,
        bold_last_row=False,
    )
    mb.add_body(
        "Table 6 exposes two foundational architectural laws governing multi-agent RAG verification. First, Writer "
        "model capability strongly establishes the baseline factual ceiling (`gemini-3.5-flash-lite` 0.9160–0.9236 "
        "versus `qwen3.8-flash` 0.7841–0.8042 and `gpt-oss-120b` 0.6916–0.7230). Second, the diagonal cell "
        "`gpt-oss-120b × gpt-oss-120b` provides direct empirical proof of *self-preference leniency bias* "
        "{{C:panickssery2024selfpref}}: it granted the highest pass rate in its entire row (**47.5%**) despite "
        "producing the **lowest actual faithfulness (0.6916)** across the entire 3×3 matrix. Conversely, introducing "
        "asymmetric cross-model checking lifted `qwen3.8-flash`'s strict convergence from 57.5% to **85.0%** while "
        "cutting token consumption by **29.5%** (24,559.9 → 17,303.9 tokens), and `gemini-3.5-flash-lite × "
        "gpt-oss-120b` achieved the API Pareto optimum (**0.9160** faithfulness, **92.5%** pass rate, lowest **14,938.6** "
        "mean tokens). Figure 10 visualizes the dual Faithfulness and Answer Relevance heatmaps across all nine pairs."
    )

    mb.add_figure(
        "jfig10_cross_model_heatmap.png",
        "Cross-Model 3×3 compatibility heatmaps (N = 360 runs) contrasting (a) final Faithfulness and (b) Answer "
        "Relevance across Writer × Checker model combinations, exposing self-preference leniency along the diagonal.",
        width_inches=6.22,
    )
    mb.add_body(
        "Figure 10 makes the row-dominance of Writer quality and the off-diagonal asymmetric verification advantage "
        "immediately clear. In Panel (a), the dark top row confirms `gemini-3.5-flash-lite` as the strongest Writer "
        "backbone, whereas the lightest cell at the center diagonal (`0.692`) pinpoints where symmetric self-checking "
        "fails most severely. Panel (b) confirms that high Answer Relevance (0.766–0.838) persists even on low-"
        "faithfulness rows (`gpt-oss-120b`), illustrating why topical fluency alone cannot detect subtle hallucinations "
        "and why independent claim-level verification is indispensable."
    )
    mb.add_body(
        "To stress-test detector sensitivity against known synthetic errors and benchmark live production failure "
        "outcomes, Figure 11 presents the 200-case five-class hallucination injection benchmark alongside our "
        "60-article live production outcome distribution."
    )

    mb.add_figure(
        "jfig11_injection_and_production_pie.png",
        "Diagnostic stress testing and live operational context: (a) five-class hallucination injection recall "
        "comparison (N = 200 cases, body-only ACV checker vs. holistic S3-Prose reviewer; ∗Footnote URL Guard "
        "subsequently raised citation tamper recall to 100%) and (b) 60-article live production editorial outcomes.",
        width_inches=6.22,
    )
    mb.add_body(
        "Figure 11 reveals a critical engineering discovery alongside the operational motivation for this study. "
        "In Panel (a), the blind body-only ACV checker dramatically outperformed the holistic `S3-Prose` reviewer on "
        "subtle semantic perturbations—detecting **90.0% vs. 65.0% (+25.0 pp)** of `entity_swap` errors and **85.0% "
        "vs. 70.0% (+15.0 pp)** of `cultural_overgeneralization` errors (93.8% vs. 83.8% across four content classes; "
        "100% on both `numeric_shift` and `fabricated_claim`). Crucially, however, Panel (a) exposed an architectural "
        "blind spot: stripping footers prior to claim decomposition left body-only ACV catching only **50.0% (10/20)** "
        "of `citation_tamper` injections. Adding our deterministic USD 0 `ValidateFooterURLs` whitelist guard "
        "(Algorithm 1, Line 13) immediately raised `citation_tamper` recall to **100.0% (18/18 evaluated cases; the "
        "remaining 2 cases were skipped when the isolated OpenRouter LLM wrapper hosting the script hit its USD 9.00 "
        "budget cap, even though the guard itself costs USD 0)**. Panel (b) contextualizes these gains against the "
        "**60-article** production audit, where **50.0% (30/60)** required multi-loop revision (**40.0% [24/60]** "
        "revised-and-passed plus **10.0% [6/60]** failed-and-bypassed) yet all 6 failed drafts still passed editorial "
        "gates. Finally, Figure 12 summarizes the unified MAST failure taxonomy and Three-Judge calibration agreement."
    )

    mb.add_figure(
        "jfig12_mast_and_3judge_calibration.png",
        "Operational failure diagnosis and evaluator triangulation: (a) MAST failure incidence rates across production "
        "(N = 60) and experimental pipelines and (b) Three-Judge score agreement across Judge 1 (gpt-6-luna), "
        "frontier Judge 2 (gpt-6.2-sol, N = 60 matched), and non-LLM Judge 3 (mDeBERTa-v3 NLI, USD 0).",
        width_inches=6.22,
    )
    mb.add_body(
        "Figure 12 provides both failure-mode attribution and independent verification that our primary rankings are "
        "not artifacts of a single judge. Panel (a) highlights the stark contrast in systemic reliability: whereas "
        "production holistic pipelines exhibit 50.0% multi-revision overhead, 28.3% max-retry exhaustion, and 10.0% "
        "gate bypass—and experimental `B3 Self-RAG` and `S3-Prose` suffer 32.5% and 31.1% faithfulness regression—"
        "`S3-Surgical` reduces max-retry exits down to **7.2%**. Panel (b) confirms strong cross-judge rank stability: "
        "frontier Judge 2 (`gpt-6.2-sol`, *N* = 60) ranked `S3-Surgical` (**0.9263**) > `B1` (**0.8933**) > "
        "`S3-Prose` (**0.8720**) > `B2` (**0.8625**), correlating strongly with `gpt-6-luna` (Pearson *r* = **0.7188**, "
        "*p* = 1.00×10{{sup:−10}}; Spearman *ρ* = **0.7294**; MAE = **0.0534**), while non-LLM Local NLI (`mDeBERTa-v3`, "
        "*N* = 1,000) independently ranked `S3-Surgical` first and correlated significantly with `gpt-6-luna` "
        "(*r* = **0.5568**, *p* = 1.66×10{{sup:−82}}; non-OOC *N* = 920: *r* = **0.4241**, *p* = 1.84×10{{sup:−41}})."
    )

    mb.add_h2("3.4 Four-Backbone Local Verifier Benchmark, External IndoNLI, and Adversarial Stress Suite (RQ4)")
    mb.add_body(
        "To answer RQ4, all four local encoder backbones were fine-tuned on `NusantaraClaim-16K v2` on a single RTX "
        "4070 laptop GPU within **10–55 minutes** (`indobert-base-p1` 629.3 s, best epoch 4, val acc 0.7720, val "
        "Macro-F1 0.6409; `xlm-roberta-base` 789.3 s, best epoch 4, val acc 0.7765, val Macro-F1 0.6621; "
        "`mdeberta-v3-base` 2,124.8 s, best epoch 4, val acc 0.8095, val Macro-F1 **0.7047**; `indobert-large-p1` "
        "3,322.5 s, best epoch 4, val acc 0.7830, val Macro-F1 0.6606; cumulative 2 h 0 m 37 s, zero NaN/OOM). Post-hoc "
        "Temperature Scaling (Equation (4)) dramatically improved probability calibration on every backbone, lowering "
        "validation ECE from 0.1051 → **0.0255** (`indobert-base-p1`, {{M:T_star}} = 1.6269), 0.0914 → **0.0200** "
        "(`indobert-large-p1`, {{M:T_star}} = 1.5145), 0.0546 → **0.0288** (`xlm-roberta-base`, {{M:T_star}} = 1.2545), "
        "and 0.0725 → **0.0394** (`mdeberta-v3-base`, {{M:T_star}} = 1.3141). Table 7 reports complete benchmark "
        "results across Held-Out Test (*N* = 2,000), external human-annotated `IndoNLI`, and the 200-case stratified "
        "stress suite."
    )

    mb.add_table(
        caption="Comprehensive benchmark of four locally fine-tuned encoder backbones versus zero-shot mDeBERTa-v3-xnli across NusantaraClaim-16K v2 Held-Out Test (N = 2,000), External IndoNLI (test_lay N = 2,201; test_expert N = 2,984), and 200-Case Stratified Stress Suite.",
        headers=[
            "Model Backbone",
            "4-Class Acc",
            "4-Class Macro-F1 (95% CI)",
            "Binary Macro-F1",
            "3-Class NLI F1",
            "Cult. Overgen F1",
            "Test ECE / ms",
            "IndoNLI Lay / Exp F1",
            "Stress N=200 F1",
        ],
        rows=[
            ["Zero-Shot\nmDeBERTa-XNLI", "—", "—", "0.6895", "0.5863", "—", "— /\n15.05", "**0.8094 /**\n**0.7752**", "0.6961"],
            ["`indobert-base-p1`\n(124M)", "0.7160", "0.6059\n[0.578–0.630]", "0.7968", "0.6882", "0.5333", "0.0563 /\n**3.37**", "0.3540 /\n0.3621", "0.8235"],
            ["`xlm-roberta-base`\n(278M)", "0.7285", "0.6397\n[0.612–0.662]", "0.8139", "0.7191", "0.6192", "0.0515 /\n3.61", "0.3817 /\n0.3849", "0.8513"],
            ["`indobert-large-p1`\n(335M)", "0.7375", "0.6428\n[0.617–0.669]", "0.8164", "0.7190", "0.5844", "**0.0418** /\n9.55", "0.3339 /\n0.3617", "0.8125"],
            ["`mdeberta-v3-base`\n(278M)", "**0.7515**", "**0.6718**\n**[0.646–0.697]**", "**0.8286**", "**0.7317**", "**0.6484**", "0.0569 /\n14.83", "0.5947 /\n0.5320", "**0.8808**"],
        ],
        col_widths_dxa=[1640, 740, 1260, 840, 810, 950, 960, 1020, 850],
        note_text=(
            "Abbreviations: Acc = Accuracy; CI = 10,000-resample Bootstrap 95% confidence interval; Cult. Overgen = "
            "CULTURAL_OVERGEN class F1; ECE = Expected Calibration Error after Temperature Scaling; ms = mean GPU "
            "inference latency per claim in milliseconds on RTX 4070; Lay / Exp = IndoNLI test_lay and test_expert "
            "3-class Macro-F1; Stress N=200 = 4-error-category + clean control (N = 200 strictly held-out claims, "
            "seed 42: 25 unsupported_detail, 25 entity_or_numeric_contradicted, 25 cultural_overgeneralization, "
            "25 citation_tamper + 100 clean, evaluated with deterministic Footer URL Guard). Bold indicates best value."
        ),
        align_right_from=1,
        font_size=7.9,
        cell_pad_lr_dxa=38,
        bold_last_row=True,
    )
    mb.add_body(
        "Table 7 yields four decisive findings answering RQ4. First, even after removing lexical shortcuts and URL/"
        "evidence overlap, **fine-tuning on `NusantaraClaim-16K v2` delivers large, statistically overwhelming gains "
        "over zero-shot multilingual NLI**: every trained encoder surpassed zero-shot `mDeBERTa-v3-xnli` on paired "
        "McNemar tests (*p* < 10{{sup:−16}}). `mDeBERTa-v3-base` ranked first across four-class accuracy (**0.7515**), "
        "four-class Macro-F1 (**0.6718**, 95% CI [0.6457, 0.6970]), three-class NLI projection (**0.7317**, **+14.54 pp** "
        "over zero-shot's 0.5863), and binary Macro-F1 (**0.8286**, 95% CI [0.8115, 0.8461], accuracy 0.8290, fixing "
        "**423** zero-shot errors versus 147 regressions). Per-class F1 on `mDeBERTa-v3-base` reached **0.8365** "
        "(`SUPPORTED`), **0.7754** (`UNSUPPORTED`), **0.4270** (`CONTRADICTED`, precision 0.6031, recall 0.3305), and "
        "**0.6484** (`CULTURAL_OVERGEN`, precision 0.6917, recall 0.6103), while `indobert-base-p1` established an "
        "ultra-low-latency frontier (**3.37 ms/claim**, 4.4× faster than `mDeBERTa-v3-base`) at 0.6059 four-class "
        "Macro-F1. Second, on the **Natural-Only** slice (*n* = 1,598), `mDeBERTa-v3-base` preserved strong binary "
        "grounding (**0.8120** Macro-F1 vs. zero-shot 0.6607, **+15.13 pp**), although 4-class Macro-F1 dropped "
        "**−18.33 pp to 0.4885** because only **8** natural `CULTURAL_OVERGEN` claims appear in Held-Out Test (94.1% "
        "[128/136] are minimal-pair synthetics; binary catch was **7/8**). Under our **Zero-Evidence Neural Probe** "
        "(`evidence=\"\"`), synthetic `CULTURAL_OVERGEN` recall dropped sharply from pre-debiasing v1 (100.0% / 100.0% / "
        "98.6% / 95.0%) to **27.34%** (`mDeBERTa-v3-base`, **−72.66 pp**; vs. 62.50% with full evidence, 4c F1 0.3843), "
        "**50.00%** (`xlm-roberta-base`), **35.94%** (`indobert-large-p1`), and **17.19%** (`indobert-base-p1`). "
        "However, residual **Claim-Only TF-IDF 4-class Macro-F1 (0.5115)** and **Zero-Evidence binary F1 (0.6288)** "
        "indicate that while lexical shortcuts were drastically reduced, mild surface-style cues remain rather than "
        "being completely eliminated. Third, on the matched 200-case 4-error-category + clean control stress suite "
        "(evaluated with the identical USD 0 Footer URL Guard), `mDeBERTa-v3-base` reached **F1 = 0.8808** (Accuracy "
        "0.8850, Precision 0.9140, Recall 0.8500, Specificity **0.9200**, 15.32 ms/case)—outperforming **zero-shot "
        "`mDeBERTa-v3-xnli` (F1 = 0.6961, Accuracy 0.6900, Specificity 0.6700, 14.68 ms/case)** by **+18.47 pp** "
        "(`unsupported_detail`: 92% vs. 68%, `cultural_overgeneralization`: 96% vs. 52%, `citation_tamper`: 100% vs. "
        "100%, `entity_or_numeric_contradicted`: 52% vs. 64%, highlighting a subtle numeric-contradiction trade-off). "
        "Fourth, debiasing directly boosted external **human-annotated `IndoNLI`** "
        "{{C:mahendra2021indonli}} transfer: `mDeBERTa-v3-base` rose from pre-debiasing v1 scores of **0.4617 / 0.4417** "
        "to **0.5947 / 0.5320** (**+13.30 / +9.03 pp**; binary F1 0.7077 / 0.6318), though a RAG-versus-short-sentence "
        "distribution gap remains relative to zero-shot `mDeBERTa-v3-xnli` (0.8094 / 0.7752). Figure 13 visually "
        "contrasts these held-out RAG gains and external short-sentence NLI patterns."
    )

    mb.add_figure(
        "jfig13_4backbone_and_indonli.png",
        "Local verifier generalization contrast: (a) Held-Out NusantaraClaim-16K v2 binary and four-class Macro-F1 "
        "(N = 2,000, zero topic, URL, or evidence leakage) versus (b) external zero-shot transfer on human-annotated "
        "short-sentence CSUI IndoNLI (test_lay N = 2,201; test_expert N = 2,984).",
        width_inches=6.22,
    )
    mb.add_body(
        "Figure 13 visually illustrates a crucial scientific insight echoing MiniCheck {{C:tang2024minicheck}}: "
        "long-document RAG grounding (Panel (a), locating atomic facts inside multi-sentence Wikipedia chunks and "
        "rejecting extrinsic embellishments) and short-sentence commonsense NLI (Panel (b), tight lexical premise–"
        "hypothesis pairs) occupy structurally distinct input distributions. All four trained encoders achieved "
        "+10.7 to +13.9 pp binary Macro-F1 gains over zero-shot NLI on completely unseen URL-disjoint RAG topics in "
        "Panel (a), while removing spurious cultural quantifiers lifted `mDeBERTa-v3-base` external transfer in Panel "
        "(b) by +13.30 pp (`test_lay`) and +9.03 pp (`test_expert`) over pre-debiasing v1—confirming that "
        "`mDeBERTa-v3-base` retains the strongest cross-domain resilience among all fine-tuned architectures."
    )

    mb.add_h2("3.5 End-to-End Held-Out Trainable ACV-RAG Evaluation and Qualitative Cases (RQ5)")
    mb.add_body(
        "Closing the loop for RQ5, we embedded our calibrated v2 local verifier (`mDeBERTa-v3-base`, *T*{{sup:∗}} = "
        "1.3141, {{M:tau_patch}} = 0.75 frozen solely on `val.jsonl`) into Algorithm 1 (`S3-Surgical-Local`) and "
        "evaluated it under **controlled paired branching** from the **byte-identical `retrieved_context` and `Draft "
        "v1` (`0.8452`)** of API `S3-Surgical` across all **37 URL-disjoint unseen held-out test topics** (0.00 pp "
        "baseline bias, 0/37 VAP drops). Table 8 reports all three independent judges, total tokens, transparent "
        "commercial end-to-end API cost per 100 articles, and anti-shrinkage length metrics."
    )

    mb.add_table(
        caption="Controlled paired held-out evaluation on all N = 37 URL-disjoint unseen test topics across three independent judges, total tokens, total commercial USD/100 articles, and anti-shrinkage metrics (byte-identical Draft v1 = 0.8452 between API ACV and Local ACV).",
        headers=[
            "System Arm\n(N=37 Held-Out)",
            "Judge 1: luna\n(v1 → Final)",
            "Judge 2:\n`gpt-6.2-sol`",
            "Judge 3:\nLocal NLI",
            "Rel. /\nCAR (CF)",
            "Total Tok. /\nLat. (s)",
            "USD/100 art.\n(Checker $)",
            "Words v1→Fin /\np (J1 vs. Loc.)",
        ],
        rows=[
            ["B1 Dense MiniLM", "0.8244\n(0.7759 nr)", "0.8911", "0.4703", "0.660 /\n66.7%", "3,470 /\n6.9", "USD 0.29\n(USD 0.00)", "405 → 405 /\np = 0.0093"],
            ["B2 Hybrid+Rerank", "0.7858\n(v1: 0.7858)", "0.8664", "0.3838", "0.863 /\n**83.3%**", "3,560 /\n7.9", "USD 0.30\n(USD 0.00)", "499 → 499 /\np = 5.0×10{{sup:−7}}"],
            ["S3-Prose Rewrite", "0.7963\n(v1: 0.8043)", "0.8509", "0.3297", "**0.880** /\n66.7%", "9,491 /\n8.8", "USD 0.49\n(USD 0.05)", "490 → 492 /\np = 8.3×10{{sup:−8}}"],
            ["S3-Surgical (API)∗", "0.8502\n(v1: 0.8452)", "0.9054", "0.4649", "0.829 /\n66.7%", "16,722 /\n20.8", "USD 0.97\n(USD 0.06)", "526 → 527 /\np = 0.00198"],
            ["S3-Surgical-Local∗\n(USD 0 Check)", "**0.8970**\n**(v1: 0.8452)**", "**0.9305**", "**0.5608**", "0.811 /\n50.0%", "18,394 /\n22.5", "USD 1.56\n(**USD 0.00**)", "526 → 506 /\nPROPOSED"],
        ],
        col_widths_dxa=[1380, 1210, 1080, 1000, 820, 1200, 1130, 1250],
        note_text=(
            "∗Byte-identical retrieved_context and Draft v1 (37/37 verified; 0.00 pp baseline bias). Abbreviations: "
            "nr = substantive non-refusal; Rel. = Answer Relevance; CAR (CF) = Counterfactual Adherence Rate (6 CF topics); "
            "Total Tok. = Writer + Grader + Decomposer + Checker tokens; Lat. = mean wall-clock seconds. Total commercial "
            "USD/100 articles uses published 75/25 blended rates: gemini-3.5-flash-lite USD 0.85/1M (in USD 0.30, out USD 2.50), "
            "gpt-oss-120b OpenRouter midpoint USD 0.1075/1M (in USD 0.06, out USD 0.25), local mDeBERTa-v3 USD 0.00. "
            "Wilcoxon p (Local vs. arm) — Judge 2: B1 0.0143, B2 2.4×10⁻⁷, S3-Prose 9.6×10⁻⁸, API ACV 0.00289; "
            "Judge 3 NLI: B1 0.0866, B2 0.000545, S3-Prose 6.6×10⁻⁶, API ACV 0.0181. Bold highlights best grounding."
        ),
        align_right_from=1,
        font_size=7.9,
        cell_pad_lr_dxa=38,
        bold_last_row=True,
    )
    mb.add_body(
        "Table 8 delivers an unambiguous, causally controlled answer to RQ5 across **all three independent judges**. "
        "Separating the initial-draft gain from the verifier's own repair gain (`B2 0.7858 → S3-Prose v1 0.8043 → "
        "ACV Draft v1 0.8452` via citation-constrained `[SUMBER i]` drafting), both ACV arms start from the **exact "
        "same `Draft v1` (`0.8452`)**. From there, API `gpt-oss-120b` adds only **+0.50 pp** (`0.8452 → 0.8502`), "
        "whereas our calibrated local `mDeBERTa-v3-base` verifier adds **+5.18 pp** (`0.8452 → 0.8970`, **10.4× "
        "larger repair gain**, Wilcoxon *p* = 0.00198, stat = 146.5). Every single independent judge ranks "
        "`S3-Surgical-Local` #1: **Judge 1 (`gpt-6-luna`)** **0.8970** (+4.68 pp vs. API ACV, *p* = 0.00198; +10.07 pp "
        "vs. `S3-Prose`, *p* = 8.3×10{{sup:−8}}; +11.11 pp vs. `B2`, *p* = 5.0×10{{sup:−7}}; +7.26 pp vs. `B1`, "
        "*p* = 0.0093), **Judge 2 (frontier `gpt-6.2-sol`, all 5 arms)** **0.9305** (+2.51 pp vs. API ACV `0.9054`, "
        "*p* = 0.00289; +7.96 pp vs. `S3-Prose` `0.8509`, *p* = 9.6×10{{sup:−8}}; +6.41 pp vs. `B2` `0.8664`, "
        "*p* = 2.4×10{{sup:−7}}; +3.94 pp vs. `B1` `0.8911`, *p* = 0.0143), and **Judge 3 (non-LLM `mDeBERTa-v3-xnli`)** "
        "**0.5608** (+9.60 pp vs. API ACV `0.4649`, *p* = 0.0181; +23.11 pp vs. `S3-Prose` `0.3297`, *p* = 6.6×10{{sup:−6}})."
    )
    mb.add_body(
        "Table 8 also resolves the three methodological concerns raised during pre-submission review: (1) **Monotonic "
        "Guard Verification & Preservation:** upgrading `surgical_verifier.py` with frozen {{M:tau_patch}} = 0.75, "
        "byte-verbatim locked copying, and Monotonic VAP Rollback yielded **0/37 VAP drops** (`VAP: 0.6545 → 0.7936`, "
        "+13.91 pp), triggering rollback cleanly on **28/37** runs (15 improved iter 1→2 before stopping; 13 reverted "
        "verbatim to `v1`) and lifting paragraph preservation from 0.1874 (uncalibrated v2) to **0.4859** (+29.85 pp; "
        "3/37 clean passes). The reported `0.1326` claim-level `regression_rate` (`0.2045` on the 24 modified articles) "
        "tracks Jaccard wording drift inside *modified* paragraphs rather than net article degradation. (2) "
        "**Anti-Shrinkage Verification:** mean body length fell only **−3.86% (`526.4 → 506.1` words)** with **zero "
        "dropped paragraphs (`5.43 → 5.43`)**, while Answer Relevance recovered to **0.8108** (beating `B0` 0.807 and "
        "`B1` 0.660)—proving faithfulness gains do not stem from aggressive deletion. (3) **Transparent End-to-End "
        "Cost & Counterfactual Trade-Off:** although external checker API fees drop to **USD 0.00** and verification-"
        "stage tokens fall **−34.5%** (`6,528.2` decomposer-only vs. `9,970.5` in API ACV), total tokens rise "
        "**+10.0%** (`18,393.6` vs. `16,722.4`; latency `22.54 s` vs. `20.83 s`) and total commercial cost is "
        "**USD 1.56 vs. USD 0.97 per 100 articles** because Gemini Writer/Decomposer calls drive multi-iteration "
        "spend (`2.62` vs. `1.41` mean iterations). Likewise, strict counterfactual adherence dropped to **50.0% "
        "(3/6 vs. 4/6 [66.7%] in API ACV, a single-topic difference on the *n* = 6 counterfactual subset)** versus 83.3% "
        "(`B2`), illustrating a genuine conservatism trade-off where the "
        "local encoder occasionally strips mutated counterfactual dates. Figure 14 visualizes both paired trajectories "
        "and the full total-token / USD frontier."
    )

    mb.add_figure(
        "jfig14_trainable_acv_comparison.png",
        "Controlled paired held-out evaluation on N = 37 URL-disjoint test topics: (a) initial Draft v1 versus final "
        "post-verification faithfulness (∗byte-identical Draft v1 = 0.845 for API and Local ACV) and (b) Mean Total "
        "Tokens per Article (Writer + Grader + Decomposer + Checker) versus final faithfulness annotated with total "
        "commercial USD per 100 articles.",
        width_inches=6.22,
    )
    mb.add_body(
        "Figure 14 visually makes both the causal gain and the total-cost reality unmistakable. Panel (a) shows "
        "identical gray `Draft v1` bars (`0.845`) for `S3-Surgical` and `S3-Surgical-Local`, proving that the "
        "**+0.052** leap of `S3-Surgical-Local` (`0.845 → 0.897`) comes strictly from the calibrated local encoder "
        "and monotonic guard—unlike holistic `S3-Prose` (`−0.008`) and API `S3-Surgical` (`+0.005`). Panel (b) "
        "displays **Mean Total Tokens** (eliminating any verification-only axis bias), showing honestly that "
        "`S3-Surgical-Local` achieves the highest grounding at **18.4k total tokens (USD 1.56/100 art.)** versus "
        "**16.7k (USD 0.97/100 art.)** for API ACV—pinpointing local claim-decomposer distillation as the highest-"
        "leverage next engineering step. To ground these metrics concretely in Indonesian text, Table 9 presents five "
        "verified qualitative examples spanning all four `NusantaraClaim-16K v2` classes plus one real `Before vs. "
        "After` surgical paragraph patch."
    )

    mb.add_table(
        caption="Verified qualitative Indonesian examples from NusantaraClaim-16K v2 Held-Out Test (Rows 1–4; calibrated mDeBERTa-v3-base predictions, T∗ = 1.3141) and a real S3-Surgical-Local surgical paragraph patch (Row 5; H_B15 Gamelan).",
        headers=[
            "Case /\nID (Topic)",
            "Source Evidence Excerpt\n(Indonesian Wikipedia)",
            "Claim / Draft Before\n(Indonesian)",
            "Model Verdict / Patch After\n(p_SUP / p_fail)",
            "Diagnostic\nTakeaway",
        ],
        rows=[
            [
                "SUPPORTED\nNC16K_14601\n(CF_17, natural)",
                "“Angklung dibuat dari bambu, dan sedikit rotan sebagai pengikat...”",
                "“Angklung dibuat dari bambu.”",
                "Pred: SUPPORTED\n(p_SUP = 0.898,\np_fail = 0.102)",
                "Direct faithful extraction correctly retained (no false edit).",
            ],
            [
                "UNSUPPORTED\nNC16K_14480\n(CF_08, natural)",
                "“...disajikan dengan nasi putih dan ayam, baik opor ayam atau ayam goreng, telur pindang...”",
                "“Gudeg disajikan hangat.”",
                "Pred: UNSUPPORTED\n(p_SUP = 0.031,\np_fail = 0.969)",
                "Plausible culinary cliché absent from source; rightly flagged.",
            ],
            [
                "CONTRADICTED\nNC16K_15895\n(H_W08, natural)",
                "“...kaldera berukuran sekitar 6-x-85-kilometer (3,7 x 52,8 mi)...”",
                "“Kaldera berukuran sekitar 6 x 8,5 kilometer.”",
                "Pred: SUPPORTED\n(MISS; p_SUP = 0.794,\np_fail = 0.206)",
                "Subtle decimal shift (8,5 vs 85) illustrates 33.1% CONTRA ceiling.",
            ],
            [
                "CULT_OVERGEN\nNC16K_14321\n(MH_10, min-pair)",
                "“...Bakpia pathuk menjadi salah satu makanan khas sekaligus oleh-oleh khas dari Yogyakarta.”",
                "“Bakpia Pathok merupakan oleh-oleh khas Jawa.”",
                "Pred: CULT_OVERGEN\n(p_SUP = 0.027,\np_fail = 0.973)",
                "No universal quantifier; catches city-to-island scope widening.",
            ],
            [
                "Surgical Patch\nH_B15, Para 3\n(Gamelan, N=37)",
                "[6] Sunan Drajat (Wali Sanga) ... akulturasi Hindu-Buddha & Islam; [9] Jawa→Bali/Lombok.",
                "“...Gamelan Singo Mengkok... Bentuk kuno gamelan dari era Hindu-Buddha ini mulanya menyebar...”",
                "“...hasil akulturasi antara budaya Hindu-Buddha dan Islam... Gamelan bentuk kuno menyebar...”",
                "P1, P4, P5 locked verbatim (60% pres.); J1 0.871→0.969, J2 0.944.",
            ],
        ],
        col_widths_dxa=[1480, 1850, 1970, 1820, 1950],
        note_text=(
            "Rows 1–4 are verbatim excerpts from research/dataset_16k/test.jsonl evaluated offline on RTX 4070 with "
            "research/models/mdeberta_v3_base (T∗ = 1.3141, tau_patch = 0.75). Note: on natural CULTURAL_OVERGEN "
            "NC16K_14017 ('ikon oleh-oleh nusantara'), the verifier also caught it in binary grounding (p_fail = 0.956, "
            "pred UNSUPPORTED). Row 5 shows an actual S3-Surgical-Local patch (H_B15) improving Judge 1 (+9.78 pp), "
            "Judge 2 (0.9437 vs. API 0.9054), and VAP (0.8235 → 0.9200) while keeping 3/5 paragraphs byte-identical."
        ),
        align_right_from=5,
        font_size=7.6,
        cell_pad_lr_dxa=38,
        bold_last_row=False,
    )
    mb.add_body(
        "Table 9 translates the aggregate benchmarks into inspectable Indonesian evidence–claim behavior. Rows 1 and 2 "
        "illustrate clean precision on factual extraction (`Angklung dibuat dari bambu`) and extrinsic culinary "
        "embellishment (`Gudeg disajikan hangat`), both resolved with decisive calibrated confidence (`p_fail` 0.102 "
        "vs. 0.969). Row 3 exposes an honest failure mode underlying Table 7's modest `CONTRADICTED` recall (33.05%): "
        "a single decimal shift (`6 x 8,5` vs. Wikipedia's `6-x-85`) slipped past the 278M-parameter encoder, "
        "motivating future hybrid numeric-span checkers. Row 4 confirms that minimal-pair contrastive training enables "
        "detection of subtle city-to-island cultural scope overgeneralization (`Yogyakarta` → `Jawa`) *without* "
        "relying on universal-quantifier clichés. Finally, Row 5 showcases a real `S3-Surgical-Local` repair (`H_B15`, "
        "*Gamelan*) removing unverified chronological phrasing while locking 60% of clean paragraphs byte-for-byte "
        "verbatim, lifting Judge 1 faithfulness from **0.871 to 0.969** and Judge 2 to **0.944** (vs. API ACV 0.905)."
    )

    # =========================================================================
    # 4. DISCUSSIONS (Includes Comparison with Prior Work + Executive Visual Figure 15!)
    # =========================================================================
    mb.add_h1("4. DISCUSSIONS", track_key="4. DISCUSSIONS")

    mb.add_h2("4.1 Mechanistic Synthesis and Comparison with Prior Studies")
    mb.add_body(
        "Synthesizing all five experimental suites clarifies *why* holistic multi-agent RAG fails in Indonesian "
        "editorial publishing and *how* trainable local atomic verification overcomes those structural bottlenecks. "
        "First, our LOOCV Sub-Genre Purity Audit (43.42% multi-theme overlap at ≥15% threshold across 1,211 paragraphs) "
        "offers descriptive context motivating claim-level decomposition {{C:min2023factscore,metropolitansky2025claimify}}, "
        "even though entropy alone did not predict holistic error rate (*ρ* = −0.0493, *p* = 0.4588). Second, our 3×3 "
        "Cross-Model Matrix directly corroborates recent findings on LLM self-preference bias {{C:panickssery2024selfpref,ye2025justice}} "
        "and MAST multi-agent verification breakdowns {{C:cemri2025mast}}: when generative models review their own prose, "
        "stylistic familiarity overrides factual rigor, and full-document rewrites trigger 31.1%–32.5% faithfulness "
        "regression—mirroring the theoretical self-correction limits documented by Huang et al. "
        "{{C:huang2024selfcorrect}} and Kamoi et al. {{C:kamoi2024selfcorrect}}. Third, whereas RAGTruth "
        "{{C:niu2024ragtruth}} and MiniCheck {{C:tang2024minicheck}} demonstrated compact local checkers primarily "
        "for offline English detection, our controlled paired branching experiment proves that a 278M-parameter "
        "Indonesian-adapted encoder (`mDeBERTa-v3-base`) outperforms a 120B-class external generative API checker "
        "(`gpt-oss-120b`) from the exact same `Draft v1` (`0.8452`): **+4.68 pp** on Judge 1 (`0.8970` vs. `0.8502`), "
        "**+2.51 pp** on frontier Judge 2 (`0.9305` vs. `0.9054`), and **+9.60 pp** on non-LLM Judge 3 (`0.5608` vs. "
        "`0.4649`) at USD 0 external checker API cost."
    )

    mb.add_h2("4.2 Interpreting the IndoNLI Distribution Shift and Strictness–Preservation Trade-Offs")
    mb.add_body(
        "Reporting the `IndoNLI` transfer improvement from pre-debiasing v1 (0.4617 / 0.4417) to v2 (**0.5947 / "
        "0.5320**, +13.30 / +9.03 pp) alongside the persistent gap versus zero-shot `mDeBERTa-v3-xnli` (0.8094 / "
        "0.7752) and the **+14.54 pp** jump on unseen long-context RAG claims carries practical lessons for NLP "
        "engineering. Removing universal-quantifier shortcuts demonstrably restored genuine semantic inference, yet "
        "fine-tuning exclusively on multi-sentence Wikipedia retrieval chunks still specializes encoder attention "
        "toward span localization and extrinsic-detail rejection rather than short-sentence lexical inference—"
        "mirroring the domain-asymmetry phenomenon reported in MiniCheck {{C:tang2024minicheck}}. Multi-task joint "
        "training combining `NusantaraClaim-16K v2` with `IndoNLI` {{C:mahendra2021indonli}} therefore offers a "
        "principled path toward unifying both inference regimes. Equally practical is managing the strictness–"
        "preservation–cost trade-off observed in `S3-Surgical-Local` (**0.4859** paragraph preservation and **0.8970** "
        "faithfulness with frozen `val.jsonl` threshold {{M:tau_patch}} = 0.75, up from 0.1874 preservation prior to "
        "calibration): because all four local verifiers are post-hoc temperature-calibrated (validation ECE "
        "0.0200–0.0394 via Equation (4)), engineers can further tune {{M:tau_patch}} on held-out validation splits—or "
        "pair severity-aware gating {{M:p_patch_cond}} with cached paragraph decompositions—to reduce the remaining "
        "2.62-iteration Gemini Writer/Decomposer overhead (USD 1.56 vs. USD 0.97 per 100 articles) while retaining "
        "high factual precision."
    )

    mb.add_h2("4.3 Limitations, Threats to Validity, and Pre-Registered Human Validation Protocol")
    mb.add_body(
        "To uphold rigorous scientific transparency, we note six boundary conditions of the present study: "
        "(1) **Corpus Scope & Residual Shortcuts:** Evidence chunks derive from a frozen Indonesian Wikipedia snapshot "
        "across four cultural domains; moreover, while universal-quantifier clichés were reduced to 0.74% in test, "
        "residual claim-only TF-IDF 4-class Macro-F1 (0.5115), Zero-Evidence binary F1 (0.6288), and small natural "
        "`CULTURAL_OVERGEN` support (*n* = 8 in Held-Out Test) warrant expanding natural cultural annotations beyond "
        "Wikipedia. "
        "(2) **Residual Contradiction Recall & Counterfactual Conservatism:** Held-out recall on subtle numeric/temporal "
        "`CONTRADICTED` claims remained modest (0.3305 held-out; 0.5200 stress; exemplified by Row 3 of Table 9), and "
        "strict counterfactual adherence dipped to 50.0% (3/6 vs. 4/6 in API ACV, a one-topic difference) when mutated "
        "dates triggered cautious pruning. "
        "(3) **RQ2 Embedder Caveat & Null Correlation:** Stage 2 uses `paraphrase-multilingual-MiniLM-L12-v2`, whose "
        "entity confusion affects overlap estimates; combined with null entropy–faithfulness correlation (*ρ* = −0.0493, "
        "*p* = 0.4588), RQ2 serves as descriptive motivation rather than causal proof. "
        "(4) **Residual LLM Edit Noise in Minimal-Pair Synthesis:** Qualitative spot-checking revealed occasional minor "
        "edit noise (1–2 sampled instances introducing a subtle date shift alongside a scope edit). "
        "(5) **Automated Three-Judge Triangulation vs. Pending Human Raters:** Because 83.5% of `NusantaraClaim-16K v2` "
        "training labels originate from `gpt-6-luna` traces, student–teacher circularity is mitigated via frontier "
        "Judge 2 (`gpt-6.2-sol`, all 5 arms of Suite 5) and non-LLM Judge 3 (`mDeBERTa-v3-xnli`), alongside zero "
        "fabricated human scores; external campus execution of our pre-registered Three-Task Human Validation Protocol "
        "(Task A: 420 pairs; Task B: 24 blind pairwise comparisons per set; Task C: 48 sub-genre samples; target "
        "*κ* ≥ 0.70, keys withheld offline) remains pending. "
        "(6) **Residual Writer/Decomposer API Cost:** Removing external checker fees yields USD 0.00 checking cost, "
        "yet multi-iteration Gemini Writer + Decomposer calls still account for USD 1.56 per 100 articles (`18,393.6` "
        "total tokens; `6,528.2` decomposer tokens); distilling a lightweight local claim decomposer "
        "{{C:metropolitansky2025claimify}} is therefore key to fully offline deployment."
    )

    mb.add_h2("4.4 Synthesized End-to-End Impact Overview")
    mb.add_body(
        "Before stating our formal conclusions, Figure 15 synthesizes the complete quantitative transformation "
        "achieved across all five research questions, mapping each operational bottleneck uncovered in our initial "
        "production audit directly onto the verified empirical improvements delivered by `Trainable ACV-RAG`."
    )

    mb.add_figure(
        "jfig15_executive_summary_impact.png",
        "End-to-end research impact synthesis bridging operational baselines to verified outcomes: (a) before-versus-"
        "after comparison across six core metrics spanning RQ1, RQ4, and RQ5 and (b) structured takeaway matrix "
        "mapping RQ1–RQ5 directly to verified empirical evidence.",
        width_inches=6.22,
    )
    mb.add_body(
        "Figure 15 consolidates the practical value of the study with explicit reference arms on every row. Panel (a) "
        "shows in-domain false refusals dropping from **24.78% (`B1`) to 0.43% (`B2 Hybrid`)**, retrieval Precision@10 "
        "rising from **50.25% (`B1`) to 91.00% (`B2`)**, matched 4-error-category stress F1 jumping from **69.61% "
        "(zero-shot `mDeBERTa-v3-xnli`) to 88.08% (fine-tuned `mDeBERTa-v3-base`, +18.47 pp)**, held-out Judge 1 "
        "faithfulness climbing from **78.58% (`B2`) to 89.70% (`S3-Surgical-Local`)**, independent non-LLM NLI "
        "entailment rising from **38.38% (`B2`) to 56.08%**, and external checker API cost share falling from "
        "**100.00% to 0.00%**. Panel (b) maps RQ1–RQ5 directly onto their verified empirical outcomes, including the "
        "honest RQ2 null correlation and paired byte-identical `Draft v1` verification under all three judges."
    )

    # =========================================================================
    # 5. CONCLUSION (Strictly Narrative Paragraphs, ZERO Bullets, ZERO Sub-Chapters!)
    # =========================================================================
    mb.add_h1("5. CONCLUSION", track_key="5. CONCLUSION")
    mb.add_body(
        "This research demonstrates that reliable factual generation for long-form Indonesian cultural content cannot "
        "be achieved by stacking unguarded holistic LLM reviewers on top of dense retrieval; instead, trustworthy "
        "grounding requires aligning hybrid retrieval precision, claim-level verification granularity, domain-specific "
        "local encoder training, and regression-safe surgical repair. Answering RQ1, fusing BM25 lexical matching with "
        "dense vectors via Reciprocal Rank Fusion and cross-encoder reranking elevated Precision@10 from 0.5025 to "
        "0.9100 and slashed in-domain false refusals from 24.78% to 0.43%–0.87%. Answering RQ2, our zero-API LOOCV "
        "audit across 228 articles (1,211 paragraphs) characterized 43.42% multi-theme overlap at the ≥15% threshold "
        "(up to 56.14% in Culture); while entropy did not correlate significantly with holistic reviewer errors "
        "(*ρ* = −0.0493, *p* = 0.4588), this structural profile motivates claim-level auditing and our pre-registered "
        "Task C human check. Answering RQ3, blind atomic checking paired with surgical paragraph patching, a "
        "Monotonic VAP Rollback Guard, and a deterministic Footer URL Guard decisively outperformed holistic multi-agent "
        "rewriting (`S3-Prose`), `Self-RAG`, and same-model checking while neutralizing both rewrite regression "
        "(32.5% in Self-RAG) and diagonal self-preference leniency bias."
    )
    mb.add_body(
        "Answering RQ4 and RQ5, constructing the 16,000-row, four-class, zero-leakage `NusantaraClaim-16K v2` corpus "
        "with minimal-pair debiasing lowered claim-only TF-IDF `CULTURAL_OVERGEN` F1 from 0.9150 to 0.4661 and enabled "
        "consumer-GPU encoders (RTX 4070, 8 GB VRAM) to surpass zero-shot NLI by +14.54 pp in 3-class NLI F1 "
        "(`mDeBERTa-v3-base`: 0.6718 four-class Macro-F1, 0.8286 binary Macro-F1, 0.6484 `CULTURAL_OVERGEN` F1) and "
        "by **+18.47 pp** on the matched 200-case stress suite (0.8808 vs. 0.6961), while lifting external `IndoNLI` "
        "transfer to 0.5947 / 0.5320. Deployed in `Trainable ACV-RAG (S3-Surgical-Local)` via controlled paired "
        "branching from byte-identical `Draft v1` (`0.8452`) with validation-frozen `tau_patch = 0.75`, our local "
        "verifier achieved the highest grounding across all three independent judges—0.8970 `gpt-6-luna` (+4.68 pp vs. "
        "API ACV, *p* = 0.00198; **+5.18 pp** pure repair gain vs. API's +0.50 pp), 0.9305 frontier `gpt-6.2-sol` "
        "(+2.51 pp, *p* = 0.00289), and 0.5608 non-LLM NLI (+9.60 pp, *p* = 0.0181)—with **0/37 VAP drops**, **48.59%** "
        "paragraph preservation, minimal length change (`526.4 → 506.1` words), and **USD 0.00** external checker API "
        "fees, transparently trading higher total Writer/Decomposer spend (USD 1.56 vs. USD 0.97 per 100 articles; "
        "`18,393.6` vs. `16,722.4` tokens). Future work prioritizes local claim-decomposer distillation, multi-task "
        "`IndoNLI` joint training, hybrid numeric-span contradiction checkers, and completing our pre-registered "
        "three-task external human evaluation."
    )

    # =========================================================================
    # CONFLICT OF INTEREST (Mandatory JUTIF Section)
    # =========================================================================
    mb.add_h1("CONFLICT OF INTEREST", track_key="CONFLICT OF INTEREST")
    mb.add_body(
        "The authors declare that there is no conflict of interest regarding the publication of this article, nor any "
        "competing financial or personal relationships that could have appeared to influence the work reported herein. "
        "All open-science research artifacts—including `NusantaraFact-250`, the immutable 5,403-chunk snapshot, "
        "`NusantaraClaim-16K` zero-leakage JSONL splits, evaluation scripts, statistical logs, all publication figures, "
        "and pre-registered human validation sheets—are publicly archived at "
        "https://github.com/Farrel4411l/Penelitian-RAG-GenAI-Artikel-Nusantara."
    )

    # =========================================================================
    # ACKNOWLEDGEMENT (Formal Short Acknowledgement to Informatics IBIKKG)
    # =========================================================================
    mb.add_h1("ACKNOWLEDGEMENT", track_key="ACKNOWLEDGEMENT")
    mb.add_body(
        "The authors express their sincere gratitude to the Department of Informatics, Institut Bisnis dan "
        "Informatika Kwik Kian Gie, Jakarta, Indonesia, for its continuous academic support, scholarly guidance, "
        "and institutional research environment throughout the completion of this study. This research received "
        "no external commercial grant funding."
    )

    # =========================================================================
    # REFERENCES (50 Verified Sequential IEEE References)
    # =========================================================================
    mb.add_references_section()

    # =========================================================================
    # OFFICIAL JUTIF 56-ROW SUBMISSION CHECK-LIST (All Verified Items Marked 'X')
    # =========================================================================
    append_jutif_submission_checklist(mb.doc, mb.checklist_tbl_xml)

    return mb


def run_strict_preflight_assertions(docx_path: Path, mb: JUTIFManuscriptBuilder) -> None:
    """Enforces AGENTS.md, PLAYBOOK_DOKUMEN_ILMIAH.md, and JUTIF desk-eval assertions."""
    d = Document(str(docx_path))

    # 1. Body word count (excluding front matter, abstract, and references)
    body_words = sum(v for k, v in mb.section_word_counts.items() if k not in ("FRONT_MATTER", "REFERENCES"))
    assert body_words >= 4000, f"JUTIF body words must be >= 4000, got {body_words}"

    # 2. Check paragraphs & tables for raw markdown, raw math, placeholders, 'dospem', above/below refs
    all_runs_text = []
    for idx, p in enumerate(d.paragraphs):
        t = p.text
        assert not re.search(r"\bdospem\b", t, re.I), f"Forbidden term in p[{idx}]: {t[:80]}"
        assert not re.search(r"\[(co-author|university|email|todo|tbd|name|author|\+62-8xx)\b", t, re.I), f"Placeholder in p[{idx}]: {t[:80]}"
        assert not re.search(r"(Table|Figure|Fig\.|Equation|Eq\.)\s*\d*\s*(above|below)|(above|below)\s+(table|figure|equation)", t, re.I), (
            f"Forbidden above/below reference in p[{idx}]: {t[:120]}"
        )
        for r in p.runs:
            if r.font.name == "Consolas":
                continue
            rt = r.text
            all_runs_text.append(rt)
            assert not any(bad in rt for bad in ("{{", "_{", "^{", "^(", "**", "`")), f"Raw markup/math in p[{idx}]: {rt[:100]}"
            assert "*" not in rt, f"Leaked ASCII '*' in p[{idx}]: {rt[:100]}"
            assert not re.search(r"[₀₁₂₃₄₅₆₇₈₉ₐₑₒₓⱼᵢₘₖₙₜ]", rt), f"Unicode subscript fallback in p[{idx}]: {rt[:100]}"

    for ti, tbl in enumerate(d.tables):
        for ri, row in enumerate(tbl.rows):
            for ci, cell in enumerate(row.cells):
                for cp in cell.paragraphs:
                    for r in cp.runs:
                        if r.font.name == "Consolas":
                            continue
                        rt = r.text
                        assert not any(bad in rt for bad in ("{{", "_{", "^{", "^(", "**", "`")), (
                            f"Raw markup/math in T{ti+1}[{ri},{ci}]: {rt[:100]}"
                        )
                        assert "*" not in rt, f"Leaked ASCII '*' in T{ti+1}[{ri},{ci}]: {rt[:100]}"

    # 3. Verify all 8 Equations (1)..(8) are explicitly cited in body text!
    full_body = "\n".join(p.text for p in d.paragraphs)
    for eq_n in range(1, 9):
        assert f"Equation ({eq_n})" in full_body, f"Equation ({eq_n}) not explicitly cited in prose!"
    for fig_n in range(1, mb.fig_count + 1):
        assert f"Figure {fig_n}" in full_body, f"Figure {fig_n} not cited in prose!"
    for tbl_n in range(1, mb.table_count + 1):
        assert f"Table {tbl_n}" in full_body, f"Table {tbl_n} not cited in prose!"
    assert "Algorithm 1" in full_body, "Algorithm 1 not cited in prose!"

    omml_count = len(d.element.xpath('.//*[local-name()="oMath"]'))
    assert omml_count >= 25, f"Expected >=25 native OMML elements (display+inline), got {omml_count}"

    print("=" * 72)
    print("JUTIF_MANUSCRIPT_GENERATED_AND_VERIFIED_OK")
    print(f"  Abstract Words      : {mb.abstract_wc} (JUTIF target: 150–250)")
    print(f"  Body Words (excl.)  : {body_words} (JUTIF minimum: >=4,000)")
    print(f"  Native OMML <oMath> : {omml_count} (8 display equations + inline symbols)")
    print(f"  Tables / Figures    : {mb.table_count} academic tables + Algorithm 1 + Checklist | {mb.fig_count} figures (300 DPI)")
    print(f"  References (IEEE)   : {len(mb.cites.ordered_keys)}/{len(REFERENCE_CATALOG)} (100% bijective sequential [1]..[{len(REFERENCE_CATALOG)}])")
    print("  Section Proportions :")
    for k, v in mb.section_word_counts.items():
        if k not in ("FRONT_MATTER", "REFERENCES"):
            print(f"    - {k:24s}: {v:5d} words ({v / body_words * 100:5.1f}%)")
    print("=" * 72)


def main() -> None:
    OUT_REPO.parent.mkdir(parents=True, exist_ok=True)
    OUT_DOCS.parent.mkdir(parents=True, exist_ok=True)

    mb = build_manuscript()
    # Save via staging file to avoid Word file-lock issues (PLAYBOOK Sec. 6)
    staging = OUT_REPO.parent / "_staging_jutif_manuscript.docx"
    mb.doc.save(str(staging))
    run_strict_preflight_assertions(staging, mb)

    try:
        shutil.copy2(staging, OUT_REPO)
        print(f"  Saved Copy 1: {OUT_REPO}")
    except PermissionError:
        alt_repo = OUT_REPO.with_name(OUT_REPO.stem + "_FIXED.docx")
        shutil.copy2(staging, alt_repo)
        print(f"  WARNING: {OUT_REPO} is locked by Word! Saved updated Copy 1 to: {alt_repo}")
    try:
        shutil.copy2(staging, OUT_DOCS)
        print(f"  Saved Copy 2: {OUT_DOCS}")
    except PermissionError:
        alt_docs = OUT_DOCS.with_name(OUT_DOCS.stem + "_FIXED.docx")
        shutil.copy2(staging, alt_docs)
        print(f"  WARNING: {OUT_DOCS} is locked by Word! Saved updated Copy 2 to: {alt_docs}")
    staging.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
