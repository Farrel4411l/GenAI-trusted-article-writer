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
        zero Unicode subscript fallbacks, 100% bijective sequential IEEE citations [1]..[45],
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

    def add_body(self, text: str, space_after: float = 5.0, keep_with_next: bool = False) -> None:
        resolved = self._resolve(text)
        self._track_words(resolved)
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.first_line_indent = Cm(1.0)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(space_after)
        p.paragraph_format.keep_with_next = keep_with_next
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

    def add_figure(self, filename: str, caption: str, width_inches: float = 6.10) -> int:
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
        "Multi-agent Retrieval-Augmented Generation (RAG) pipelines that rely on holistic prose rewriting "
        "frequently suffer from hallucination leakage, revision regression, and high verification API costs, "
        "particularly in non-English cultural domains. A retrospective audit of 60 production Indonesian editorial "
        "articles revealed a 50.0% multi-revision rate, 27,441.6 mean tokens per article, and a 10.0% (6/60) "
        "fact-checking failure rate accompanied by 100% editorial gate bypass. This study aims to eliminate "
        "holistic revision failures and external checker API dependency by constructing a trainable Indonesian "
        "claim-verification ecosystem. We introduce NusantaraClaim-16K, a four-class, 100% topic-disjoint corpus "
        "of 16,000 claim–evidence pairs incorporating culturally specific overgeneralization labels, alongside "
        "Trainable ACV-RAG (S3-Surgical-Local), which integrates Hybrid BM25 + Dense Reciprocal Rank Fusion "
        "retrieval, paragraph-indexed atomic claim decomposition, locally fine-tuned encoder verification, "
        "surgical paragraph patching with a Zero-Regression Diff Guard, and a deterministic Footer URL Guard. "
        "A Leave-One-Topic-Out Sub-Genre Purity Audit across 228 articles (1,211 paragraphs) exposed 43.42% "
        "cross-theme overlap, empirically motivating atomic auditing. Fine-tuned on a single consumer RTX 4070 GPU, "
        "mDeBERTa-v3-base achieved 0.8070 four-class Macro-F1 and 0.8934 adversarial stress F1. Deployed end-to-end "
        "on 36 unseen test topics, Trainable ACV-RAG reached 0.9444 faithfulness and 0.6065 non-LLM NLI entailment, "
        "significantly surpassing API-verified ACV (+8.77 pp, Wilcoxon p = 0.000284) and holistic multi-agent review "
        "(+15.98 pp) while eliminating 100% of external checker API costs."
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
        "external evidence passages {{C:es2024ragas,wang2024bestpractices}}, while recent architectures add iterative "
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
        "{{C:tang2024minicheck,budakoglu2025fusion}}, their closed-loop deployment inside a surgical Indonesian RAG "
        "repair pipeline—and their cross-distribution behavior against human-annotated short-sentence NLI benchmarks "
        "such as IndoNLI {{C:mahendra2021indonli}}—remain under-investigated."
    )

    mb.add_h2("1.2 Related Work on Retrieval, Atomic Verification, Multi-Agent Failures, and Indonesian NLP")
    mb.add_body(
        "Downstream RAG faithfulness is bounded tightly by first-stage retrieval precision and reranking quality "
        "{{C:wang2024bestpractices,moreno2025chunking}}. Pure dense bi-encoders frequently suffer lexical mismatch on "
        "rare regional entities, whereas hybrid sparse–dense pipelines fusing BM25 lexical matching with multilingual "
        "embeddings and cross-encoder reranking consistently improve top-k precision {{C:wang2024bestpractices,chen2024m3}}. "
        "Recent 2024–2026 retrieval studies further introduce instruction-tuned unified ranking in RankRAG "
        "{{C:yu2024rankrag}}, complexity-driven query routing in Adaptive-RAG {{C:jeong2024adaptiverag}}, marginal-gain "
        "stopping in U-RAG {{C:yao2026urag}}, lightweight cost-aware routing {{C:arjona2026routing}}, contextual "
        "triplet synthesis in CATS-RAG {{C:chu2026catsrag}}, semantic adaptive context compression in SAC-RAG "
        "{{C:zhang2026sacrag}}, and growing-window semantic chunking {{C:moreno2025chunking}}. Yet even high-precision "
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
        "Conceptual workflow comparison across three RAG paradigms: (a) single-pass Standard or Hybrid RAG (B1/B2), "
        "(b) holistic multi-agent prose review (S2, S3-Prose, Self-RAG) showing observed MAST failure modes, and "
        "(c) proposed Trainable ACV-RAG (S3-Surgical-Local) integrating local 4-class verification and surgical guards.",
        width_inches=6.18,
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
        "ACV-RAG breaks this failure chain in five explicit stages: Hybrid BM25 + Dense RRF retrieval with an honest "
        "abstention gate, paragraph-indexed atomic claim decomposition separated from the reference footer, blind "
        "four-class verification via a locally fine-tuned calibrated encoder at USD 0 checker API cost, localized "
        "surgical patching guarded by a Zero-Regression Diff Guard and deterministic Footer URL Guard, and verified "
        "grounded output achieving 0.9444 held-out faithfulness."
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
        font_size=7.6,
        cell_pad_lr_dxa=55,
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
        "Answering RQ1–RQ5, this paper delivers five contributions: (1) `NusantaraClaim-16K`, a four-class, 100% "
        "topic-disjoint Indonesian RAG claim-verification dataset of 16,000 claim–evidence pairs grounded on an "
        "immutable 5,403-chunk snapshot (`NusantaraFact-250`); (2) a zero-API LOOCV Sub-Genre Purity Audit across "
        "228 articles (1,211 paragraphs); (3) a controlled consumer-GPU benchmark of four calibrated local encoder "
        "verifiers with McNemar testing, a 200-case adversarial stress suite, and transparent external evaluation on "
        "`IndoNLI` {{C:mahendra2021indonli}}; (4) `Trainable ACV-RAG (S3-Surgical-Local)` achieving USD 0 external "
        "checker API cost; and (5) a multi-tier empirical study spanning **1,956 experimental runs** plus **60 "
        "production logs**, triangulated across three independent judges (`gpt-6-luna`, frontier `gpt-6.2-sol`, and "
        "non-LLM `mDeBERTa-v3-xnli`)."
    )

    # =========================================================================
    # 2. METHOD (6-Stage Flowchart Matching 2.1–2.6 1-to-1 + RAG Formulas + Alg 1)
    # =========================================================================
    mb.add_h1("2. METHOD", track_key="2. METHOD")
    mb.add_body(
        "To ensure strict methodological reproducibility and zero data leakage from source acquisition to closed-loop "
        "system deployment, our research methodology is structured into six sequential stages. Figure 2 presents the "
        "master research methodology flowchart, whose six numbered blocks map 1-to-1 onto Sub-sections 2.1 through 2.6."
    )

    mb.add_figure(
        "jfig02_master_methodology_flowchart.png",
        "Master six-stage research methodology flowchart mapping directly 1-to-1 onto Sections 2.1–2.6, from immutable "
        "Indonesian source corpus construction through closed-loop Trainable ACV-RAG deployment and three-judge evaluation.",
        width_inches=6.18,
    )
    mb.add_body(
        "As depicted in Figure 2, the experimental workflow proceeds in a deterministic serpentine progression where "
        "each stage feeds verified artifacts strictly forward. Stage 1 (Section 2.1) freezes an immutable Indonesian "
        "Wikipedia knowledge snapshot (`NusantaraFact-250`) to eliminate live web drift. Stage 2 (Section 2.2) "
        "formalizes the Leave-One-Topic-Out (LOOCV) Sub-Genre Purity Audit using Equation (1) and Equation (2) to "
        "quantify paragraph-level thematic bleed. Stage 3 (Section 2.3) transforms verified claim–evidence traces into "
        "the four-class, zero-leakage `NusantaraClaim-16K` training corpus. Stage 4 (Section 2.4) fine-tunes and "
        "temperature-calibrates four compact encoder backbones on a single consumer RTX 4070 GPU via Equation (3) and "
        "Equation (4). Stage 5 (Section 2.5) formalizes Hybrid RAG retrieval, reranking, generation, and Verified "
        "Assertion Precision in Equation (5) through Equation (8) and integrates the top local encoder into Algorithm 1. "
        "Finally, Stage 6 (Section 2.6) evaluates all eight architectures across five test suites and three independent "
        "judges with formal non-parametric hypothesis testing."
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
        "exclusively from frozen corpus chunks outside topic *t*, as formulated in Equation (1):"
    )
    mb.add_equation("1")
    mb.add_body(
        "In Equation (1), *D*{{sub:g}} denotes the set of frozen corpus chunks belonging to genre *g*, *D*{{sub:t}} "
        "denotes all chunks associated with target topic *t*, and the set difference removes topic *t* entirely so "
        "that lexical overlap from the evaluated article cannot inflate its own similarity score. Each paragraph "
        "{{M:p_j_in_Pa}} is then assigned to its closest out-of-topic genre prototype via {{M:g_hat_pj}}. Defining the "
        "empirical sub-genre share within article *a* as {{M:pi_ag_def}}, we compute four diagnostic metrics: "
        "(i) **Primary Theme Match** {{M:primary_match}}; (ii) **Paragraph Purity** {{M:para_purity}}; "
        "(iii) **Multi-Theme Overlap** {{M:multi_overlap}} (flagging articles where at least 20% of body paragraphs "
        "align with a secondary genre); and (iv) **Normalized Shannon Thematic Entropy**, defined in Equation (2):"
    )
    mb.add_equation("2")
    mb.add_body(
        "In Equation (2), *ε* = 10{{sup:−12}} ensures numerical stability when a genre share equals zero, and dividing "
        "by log{{sub:2}}|*G*| normalizes entropy strictly onto [0, 1]. An article achieving {{M:H_norm_0}} is "
        "thematically pure across all paragraphs, whereas elevated overlap and entropy prove quantitatively that "
        "document-level reviewers must judge heterogeneous factual sub-domains simultaneously, justifying "
        "paragraph-indexed atomic verification."
    )

    mb.add_h2("2.3 Stage 3: Four-Stage Construction of NusantaraClaim-16K")
    mb.add_body(
        "Rather than presenting final dataset proportions abruptly without explaining provenance, Stage 3 constructs "
        "`NusantaraClaim-16K` through a deterministic multi-step curation pipeline engineered to maximize label "
        "fidelity while guaranteeing zero topic leakage between training, validation, and held-out test splits. "
        "Figure 3 illustrates the complete step-by-step dataset construction funnel from the frozen source snapshot "
        "(Step 0) through strict topic-disjoint partitioning (Step 4)."
    )

    mb.add_figure(
        "jfig03_dataset_construction_pipeline.png",
        "End-to-end corpus and dataset construction pipeline transforming the frozen 5,403-chunk NusantaraFact-250 "
        "snapshot (Step 0) through four filtering, deduplication, synthesis, and zero-leakage partitioning stages into "
        "the 16,000-row four-class NusantaraClaim-16K training corpus.",
        width_inches=6.18,
    )
    mb.add_body(
        "Figure 3 details every quantitative transition required to build `NusantaraClaim-16K` cleanly before any "
        "model training occurs. Starting from the verified frozen Wikipedia snapshot (Step 0: 250 topics, 5,403 chunks, "
        "Gate 1 100% verified), **Step 1 (Natural Claim Extraction & Conflict Filtering)** harvested **48,741** raw "
        "claim–evidence evaluations from multi-arm Tier 1, Tier 2, and cross-model `gpt-6-luna` judge traces, then "
        "applied exact-string normalization and purged 20 label-conflicting duplicates to retain **40,302** clean "
        "unique claims. **Step 2 (Semantic Near-Duplicate Pruning)** embedded all claims within each topic using "
        "`paraphrase-multilingual-MiniLM-L12-v2` and greedily pruned near-paraphrases exceeding cosine similarity "
        "**0.88**, yielding **27,282** semantically distinct claims (18,914 supported positives and 8,368 natural "
        "hallucinations) to prevent cross-split memorization. **Step 3 (Four-Class Schema 2 Refinement & Targeted "
        "Hard-Negative Synthesis)** mapped every pair into four explicit grounding classes—`0: SUPPORTED`, "
        "`1: UNSUPPORTED` (extrinsic unverified detail), `2: CONTRADICTED` (direct numeric, temporal, geographic, or "
        "entity contradiction), and `3: CULTURAL_OVERGEN` (unwarranted provincial/ethnic overgeneralization)—and "
        "synthesized **2,140** targeted hard negatives strictly conditioned on disjoint topics (including a "
        "deterministic synchronous recovery pass using `reasoning_effort=\"none\"` that recovered **914/914 [100%]** "
        "empty batch completions for USD 0.296). Finally, **Step 4 (Strict Topic-Disjoint Partitioning)** split all "
        "230 in-domain topics *prior* to instance sampling into 166 training, 28 validation, and 36 held-out test "
        "topics—enforcing {{M:topic_disjoint}} via automated assertions—while preserving deterministic projections to "
        "3-class NLI and balanced binary grounding (8,000 supported vs. 8,000 hallucinated). The resulting per-split "
        "distribution is reported in Section 3.1 (Table 2)."
    )

    mb.add_h2("2.4 Stage 4: Four-Backbone Local Verifier Fine-Tuning and Calibration")
    mb.add_body(
        "To test architectural sensitivity across monolingual Indonesian and multilingual pretrained encoders under "
        "accessible academic hardware, Stage 4 fine-tuned four distinct encoder backbones on a single consumer laptop "
        "GPU (`NVIDIA GeForce RTX 4070`, 8 GB VRAM): (1) `indobenchmark/indobert-base-p1` (~124M parameters) "
        "{{C:wilie2020indonlu}}, (2) `indobenchmark/indobert-large-p1` (~335M parameters) {{C:wilie2020indonlu}}, "
        "(3) `FacebookAI/xlm-roberta-base` (~278M parameters), and (4) `microsoft/mdeberta-v3-base` (~278M parameters) "
        "{{C:he2023debertav3}}. Each evidence–claim pair (*E*{{sub:i}}, *c*{{sub:i}}) is encoded as "
        "`[CLS]` *E*{{sub:i}} `[SEP]` *c*{{sub:i}} `[SEP]` (max length 512 tokens, truncating evidence first so the "
        "full atomic claim is never clipped) and optimized for 4 epochs using AdamW (10% linear warmup, weight decay "
        "0.01, effective batch size 32 via gradient accumulation, random seed 42). Because minority error classes "
        "(`CONTRADICTED` and `CULTURAL_OVERGEN`) occur less frequently than `SUPPORTED`, training minimizes the "
        "inverse-frequency class-weighted cross-entropy objective formalized in Equation (3):"
    )
    mb.add_equation("3")
    mb.add_body(
        "In Equation (3), *N* denotes the number of training pairs, *N*{{sub:k}} denotes the training count of class "
        "*k* ∈ {0, 1, 2, 3}, *w*{{sub:k}} up-weights underrepresented hallucination classes inversely to their frequency, "
        "and *f*{{sub:θ}}(*E*{{sub:i}}, *c*{{sub:i}}) outputs four-class logits. Two engineering safeguards ensured "
        "stable consumer-GPU convergence: `indobert-large-p1` enabled gradient checkpointing with micro-batch size 4 "
        "and learning rate 1.5×10{{sup:−5}} (versus 2×10{{sup:−5}} for base models), while `microsoft/mdeberta-v3-base` "
        "(whose Hugging Face checkpoint stores `float16` weights that triggered step-1 `NaN` gradient underflow under "
        "`transformers 5.25.0`) was loaded with `torch.float32` master weights under `bfloat16` autocast. After "
        "checkpoint selection by validation four-class Macro-F1, we applied post-hoc Temperature Scaling on validation "
        "logits *z*{{sub:i}} to calibrate verifier probabilities and reduce Expected Calibration Error (ECE), as "
        "expressed in Equation (4):"
    )
    mb.add_equation("4")
    mb.add_body(
        "In Equation (4), the optimal scalar temperature {{M:T_star}} minimizes negative log-likelihood over the "
        "disjoint validation set (`Val`, *N* = 2,000) without altering class argmax rankings, yielding well-calibrated "
        "confidence estimates suitable for thresholded production deployment."
    )

    mb.add_h2("2.5 Stage 5: Hybrid RAG Formulation and Trainable ACV-RAG Architecture")
    mb.add_body(
        "To formally define the end-to-end RAG mechanism inside our proposed `Trainable ACV-RAG (S3-Surgical-Local)` "
        "pipeline, Stage 5 decomposes retrieval, abstention gating, generation, and atomic verification into four "
        "explicit mathematical operations. Given a topic query *q* and the immutable chunk corpus *D*, first-stage "
        "hybrid retrieval ranks candidate passages *d* ∈ *D* by fusing sparse lexical rank {{M:r_bm25}} (BM25) and "
        "dense semantic cosine rank {{M:r_dense}} (`paraphrase-multilingual-MiniLM-L12-v2`) through Reciprocal Rank "
        "Fusion (RRF) with smoothing constant {{M:k_rrf_60}}, as formalized in Equation (5):"
    )
    mb.add_equation("5")
    mb.add_body(
        "In Equation (5), reciprocal rank fusion balances exact lexical matching of rare Indonesian proper nouns "
        "(via BM25) against paraphrase-level semantic matching (via dense vectors), preventing either modality from "
        "dominating due to unnormalized score scales. The top-ranked RRF candidates are then rescored by a "
        "multilingual cross-encoder (`ms-marco-MiniLM-L-6-v2` / multilingual reranker) producing pairwise relevance "
        "score {{M:s_ce}}, and filtered through an explicit Out-of-Context abstention gate with threshold {{M:tau_ooc}} "
        "as defined in Equation (6):"
    )
    mb.add_equation("6")
    mb.add_body(
        "In Equation (6), Top{{sub:k}}(*q*) denotes the top-*k* (*k* = 10) cross-encoder reranked passages; if the "
        "filtered evidence set {{M:E_k}}(*q*) is empty (all relevance scores fall below {{M:tau_ooc}}), the pipeline "
        "triggers immediate honest abstention rather than fabricating ungrounded prose. When sufficient evidence "
        "passes Equation (6), the Writer LLM (`gemini-3.5-flash-lite`) generates an initial Indonesian editorial draft "
        "*y* = (*y*{{sub:1}}, …, *y*{{sub:L}}) with inline source markers `[SUMBER i]` conditioned strictly on *q* and "
        "{{M:E_k}}, following the autoregressive RAG generation distribution in Equation (7):"
    )
    mb.add_equation("7")
    mb.add_body(
        "In Equation (7), each output token {{M:y_t}} is conditioned jointly on prior generated tokens {{M:y_lt_t}}, "
        "query *q*, and the verified top-*k* context {{M:E_k}}. Because even grounded autoregressive generation still "
        "commits localized hallucinations, Stage 5 separates body paragraphs from the reference footer, decomposes the "
        "body into paragraph-indexed atomic claims {{M:claims_set}}, and evaluates every evidence–claim pair "
        "{{M:E_sj_cj}} blindly using our locally fine-tuned calibrated `mDeBERTa-v3-base` verifier (USD 0 external "
        "checker API cost). Internal factual coverage of the draft is quantified by Verified Assertion Precision (VAP) "
        "in Equation (8):"
    )
    mb.add_equation("8")
    mb.add_body(
        "In Equation (8), |*C*| is the total count of extracted atomic claims and the indicator function equals 1 only "
        "when the local verifier predicts `SUPPORTED` for claim *c*{{sub:j}} against its cited evidence chunk "
        "*E*(*s*{{sub:j}}). Whenever VAP < 1.0, the architecture isolates strictly the failing paragraph subset "
        "{{M:P_fail_def}}, locks all clean paragraphs {{M:P_clean}} verbatim, applies surgical paragraph patching, "
        "enforces a Zero-Regression Diff Guard, and validates every reference URL deterministically. Algorithm 1 "
        "formalizes the complete closed-loop execution procedure."
    )

    add_algorithm_box(
        mb.doc,
        "Algorithm 1: Trainable ACV-RAG (S3-Surgical-Local) — Local Verification and Surgical Paragraph Repair",
        [
            "Input : Topic query q, frozen corpus D, calibrated local verifier V_theta (T*), max iterations R_max = 3",
            "Output: Grounded article A_final with verified inline citations and deterministic reference footer",
            " 1: E_k <- HybridRetrieveRRF_CrossEncoder(q, D, top_k=10)         // Eq. (5)–(6): BM25 + Dense RRF + Reranker",
            " 2: if E_k = empty (max s_ce(q, d) < tau_OOC) then return HonestAbstention(q)",
            " 3: A^(0) <- WriterLLM(q, E_k)                                    // Eq. (7): Draft with inline [SUMBER i] tags",
            " 4: for r = 1 to R_max do",
            " 5:     (Body, Footer) <- SplitBodyAndFooter(A^(r-1))",
            " 6:     C <- DecomposeAtomicClaims(Body)                          // {(claim c_j, para idx p_j, src s_j)}",
            " 7:     for each (c_j, p_j, s_j) in C in GPU batch do",
            " 8:         p_j_probs <- softmax(V_theta(E_k[s_j], c_j) / T*)     // USD 0 local 4-class inference (Eq. 4)",
            " 9:         y_hat_j <- argmax(p_j_probs) in {SUP, UNSUP, CONTRA, CULT_OVERGEN}",
            "10:     end for",
            "11:     VAP_r <- |{j : y_hat_j = SUPPORTED}| / |C|                // Eq. (8): Verified Assertion Precision",
            "12:     P_fail <- {p_j : y_hat_j != SUPPORTED}; URL_err <- ValidateFooterURLs(Footer, E_k) // USD 0 guard",
            "13:     if P_fail = empty and URL_err = empty then return A^(r-1) // Converged cleanly with 0 detected defects",
            "14:     A_cand <- SurgicalPatch(Body, P_fail, FailedClaims, E_k)  // Clean paragraphs locked verbatim",
            "15:     A_cand <- RepairFooterURLs(A_cand, E_k)                   // Enforce retrieved URL whitelist",
            "16:     if ZeroRegressionDiffGuard(A_cand, A^(r-1), V_theta) passes then A^(r) <- A_cand else break",
            "17: end for",
            "18: return A^(r)",
        ],
    )
    mb.add_body(
        "Algorithm 1 explicitly connects every mathematical component of Stage 5 into a deterministic, regression-safe "
        "execution loop. Lines 1–2 execute Hybrid RRF retrieval (Equation (5)) and cross-encoder OOC abstention "
        "(Equation (6)), immediately returning an honest refusal when the topic lacks corpus evidence. Line 3 invokes "
        "the Writer LLM (Equation (7)) to draft the initial article with inline `[SUMBER i]` source indices. Inside "
        "the bounded repair loop (Lines 4–17, capped at *R*{{sub:max}} = 3), Line 5 decouples body prose from the "
        "reference footer so citation links can be audited independently, and Line 6 extracts paragraph-indexed atomic "
        "claims. Lines 7–10 run batched GPU inference on the calibrated local verifier (`mDeBERTa-v3-base`, Equation "
        "(4)), classifying each claim blindly—without exposing surrounding fluent prose—at USD 0 external checker API "
        "cost. Lines 11–13 compute VAP (Equation (8)), collect failing paragraph indices, run the deterministic USD 0 "
        "`ValidateFooterURLs` whitelist check, and exit immediately if zero claim or URL errors remain. Otherwise, "
        "Lines 14–15 surgically rewrite only the failing paragraphs while locking all clean paragraphs verbatim and "
        "repairing tampered URLs. Finally, Line 16 applies the `ZeroRegressionDiffGuard`, which re-scores candidate "
        "edits and rolls back any rewrite that degrades verified claim precision, guaranteeing monotonic or safe "
        "termination by Line 18."
    )

    mb.add_h2("2.6 Stage 6: Experimental Setup, System Arms, and Three-Judge Evaluation Protocol")
    mb.add_body(
        "To isolate the causal contribution of every architectural component without silent provider failovers "
        "(`strict_model=True`), Stage 6 evaluates eight controlled system arms under identical prompt seeds and frozen "
        "evidence: (1) **B0 (No-RAG Parametric Baseline)** generating directly from `gemini-3.5-flash-lite` without "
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
        "Local Verifier benchmark against zero-shot `mDeBERTa-v3-xnli` on `NusantaraClaim-16K` Held-Out Test *N* = "
        "2,000, external human-annotated `IndoNLI` {{C:mahendra2021indonli}} `test_lay` *N* = 2,201 and `test_expert` "
        "*N* = 2,984, and a 200-case adversarial stress suite); and **Suite 5** (End-to-End Held-Out Evaluation of "
        "`S3-Surgical-Local` strictly on all 36 unseen test topics)."
    )
    mb.add_body(
        "To prevent single-judge bias and circular LLM-judging-LLM evaluation {{C:godbole2025verify,tan2025judgebench,ye2025justice}}, "
        "outputs are triangulated across three independent judges: **Judge 1** (`gpt-6-luna` Batch/Sync, >2,969 "
        "requests at 0.00% HTTP/JSON error and total OpenAI spend < USD 2.85), **Judge 2** (frontier `gpt-6.2-sol` "
        "on a stratified *N* = 60 calibration subset), and **Judge 3** (zero-cost non-LLM `mDeBERTa-v3-xnli` local NLI "
        "entailment judge across 1,000 Tier 1 runs, 240 Tier 2 runs, and all 36 held-out local runs). Statistical "
        "significance is evaluated via the omnibus Friedman test, paired Wilcoxon signed-rank tests with "
        "Holm–Bonferroni correction, Cliff's *δ* effect sizes, McNemar's test for paired verifier classification, "
        "and 10,000-resample Bootstrap 95% confidence intervals (Python 3.13, PyTorch 2.14.1+cu126, `transformers "
        "5.25.0`, NVIDIA RTX 4070 8 GB)."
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
        width_inches=6.12,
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
        "Applying the four-stage extraction, near-duplicate pruning, hard-negative synthesis, and topic-disjoint "
        "splitting pipeline of Figure 3 yielded the finalized `NusantaraClaim-16K` training corpus. Table 2 details "
        "the exact row counts, topic allocations, class distributions, and natural-versus-synthetic provenance across "
        "all three splits."
    )

    mb.add_table(
        caption="Final split distribution and provenance of NusantaraClaim-16K produced by Stage 3 (zero topic leakage across splits).",
        headers=[
            "Split",
            "Total Rows",
            "Unique Topics",
            "SUPPORTED (0)",
            "UNSUPPORTED (1)",
            "CONTRADICTED (2)",
            "Cult. Overgen (3)",
            "Natural / Hard-Neg.",
        ],
        rows=[
            ["Train", "12,000", "166", "6,000 (50.0%)", "4,159 (34.7%)", "1,207 (10.1%)", "634 (5.3%)", "10,472 / 1,528"],
            ["Validation", "2,000", "28", "1,000 (50.0%)", "674 (33.7%)", "219 (11.0%)", "107 (5.4%)", "1,724 / 276"],
            ["Held-Out Test", "2,000", "36", "1,000 (50.0%)", "546 (27.3%)", "303 (15.2%)", "151 (7.6%)", "1,664 / 336"],
            ["Total Corpus", "16,000", "230 (0 leak)", "8,000 (50.0%)", "5,379 (33.6%)", "1,729 (10.8%)", "892 (5.6%)", "13,860 / 2,140"],
        ],
        col_widths_dxa=[1060, 820, 880, 1280, 1360, 1350, 1240, 1080],
        note_text=(
            "Abbreviations: Cult. Overgen = CULTURAL_OVERGEN (class 3); Hard-Neg. = Targeted synthesized hard negatives "
            "conditioned strictly on split-disjoint topics. Percentages denote within-split class shares; automated "
            "partitioning verified 0 overlapping topics across Train, Validation, and Held-Out Test."
        ),
        align_right_from=1,
        font_size=7.7,
        cell_pad_lr_dxa=52,
        bold_last_row=True,
    )
    mb.add_body(
        "Table 2 demonstrates three essential properties of `NusantaraClaim-16K` that directly underpin reliable "
        "local verifier training. First, binary balance is preserved strictly at **50.0% Supported (8,000 rows)** "
        "versus **50.0% Hallucinated (8,000 rows)** across every split, preventing majority-class collapse during "
        "fine-tuning. Second, **86.6% (13,860/16,000)** of rows originate from genuine multi-arm RAG traces rather than "
        "synthetic templates, while the remaining **13.4% (2,140 rows)** supply focused decision boundaries for the "
        "rarer `CONTRADICTED` (1,729 rows, 10.8%) and `CULTURAL_OVERGEN` (892 rows, 5.6%) error classes—with "
        "deliberately richer hard-negative density in the Held-Out Test split (15.2% Contradicted, 7.6% Cultural "
        "Overgeneralization) to stress-test generalization rigorously. Third, the 166 / 28 / 36 topic partition "
        "guarantees that all 36 Held-Out Test topics (2,000 claims) remain completely unseen during model training "
        "and calibration."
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
        font_size=8.0,
        cell_pad_lr_dxa=60,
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
        width_inches=5.40,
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
            "theme matches official genre; Multi-Theme Overlap = Share of articles with >=20% paragraphs aligned to a "
            "secondary genre; Norm. Entropy = Normalized Shannon Entropy Eq. (2); T = Tourism, Cu = Culinary, H = History, "
            "Cl = Culture. Bold row summarizes corpus-wide totals and means."
        ),
        align_right_from=1,
        font_size=7.9,
        cell_pad_lr_dxa=55,
        bold_last_row=True,
    )
    mb.add_body(
        "Table 4 provides quantitative validation of a key structural hypothesis raised during editorial review: "
        "although articles maintain high macro-level coherence (**95.61%** primary theme match overall, peaking at "
        "**100.00%** in Culinary and **98.25%** in History, with **85.37%** mean paragraph purity), exactly **43.42%** "
        "of all articles exhibit substantial multi-theme overlap (at least one-fifth of body paragraphs carrying "
        "semantics from a secondary genre). Thematic bleed is highest in **Culture (56.14% overlap, entropy 0.2598)**, "
        "where **16.39%** of paragraphs embed historical narratives, followed by **Tourism (51.72% overlap)** with "
        "**11.04%** historical sub-paragraphs and **Culinary (39.29% overlap)** with **7.31%** cultural heritage "
        "paragraphs. Figure 6 visualizes the full 4×4 confusion matrix alongside per-genre adherence versus overlap."
    )

    mb.add_figure(
        "jfig06_genre_subtopic_purity.png",
        "LOOCV Sub-Genre Purity Audit across 228 articles (1,211 paragraphs): (a) 4×4 official genre versus detected "
        "paragraph sub-topic matrix (paragraph share %) and (b) primary theme match versus multi-theme overlap rates.",
        width_inches=6.15,
    )
    mb.add_body(
        "Figure 6 makes the operational implication of RQ2 immediately visible. While the dark diagonal in Panel (a) "
        "confirms that articles genuinely center on their assigned editorial genres (79.6%–90.8% on-diagonal paragraph "
        "mass), the off-diagonal cells (16.4% History inside Culture, 11.0% History inside Tourism, 7.3% Culture "
        "inside Culinary) and the orange overlap bars in Panel (b) prove that Indonesian informational prose is "
        "intrinsically multi-thematic at the paragraph level. Consequently, holistic document-level reviewers "
        "evaluating an article under a single genre rubric cannot reliably isolate localized historical dates, "
        "culinary origins, or regional attributions—providing direct empirical justification for decomposing drafts "
        "into paragraph-indexed atomic claims."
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
            ["B0 No-RAG", "—", "—", "—", "0.0000 [0.000–0.000]", "p < 10{{sup:−10}} (δ = 1.000)", "1,008.8"],
            ["B1 Dense MiniLM", "0.8196 [0.800–0.838]∗", "0.7393 (n=173)", "0.3526", "0.8309 [0.803–0.859]", "p = 0.000945 (δ = 0.243)", "3,476.8"],
            ["B2 Hybrid+Rerank", "0.7941 [0.781–0.807]", "0.7764 (n=229)", "0.3328", "0.8093 [0.787–0.832]", "p = 10{{sup:−6}} (δ = 0.437)", "3,529.2"],
            ["B3 Self-RAG {{C:asai2024selfrag}}", "—", "—", "—", "0.8122 (Δ −0.0059)", "p = 10{{sup:−6}} (δ = 0.416)", "14,115.0"],
            ["S2 Same-Model", "—", "—", "—", "0.8065 [0.781–0.831]", "p < 10{{sup:−10}} (δ = 0.425)", "9,045.3"],
            ["S3-Prose Rewrite", "0.8074 [0.795–0.820]", "0.7898 (n=229)", "0.3397", "0.8232 [0.802–0.845]", "p = 10{{sup:−6}} (δ = 0.396)", "9,341.5"],
            ["S3-Surgical (ACV API)", "0.8597 [0.849–0.870]", "0.8467 (n=228)", "0.4842", "0.8782 [0.860–0.896]", "PROPOSED API BASELINE", "13,779.2"],
        ],
        col_widths_dxa=[1450, 1420, 1200, 1040, 1400, 1540, 1020],
        note_text=(
            "Abbreviations: Faith. = Claim-level faithfulness (gpt-6-luna); CI = 10,000-resample Bootstrap 95% confidence "
            "interval; Non-Ref. = Filtered strictly to substantive non-refusal in-domain articles; NLI = Zero-cost "
            "mDeBERTa-v3-xnli entailment ratio; *p*{{sub:holm}} = Holm–Bonferroni corrected paired Wilcoxon p-value vs. S3-Surgical. "
            "∗B1 all-topic mean is artificially inflated by 57/230 in-domain false refusals scored 1.0 under abstention rules."
        ),
        align_right_from=1,
        font_size=7.4,
        cell_pad_lr_dxa=52,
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
        width_inches=6.15,
    )
    mb.add_body(
        "Figure 7 illustrates why evaluating factual grounding across multiple orthogonal metrics is essential. While "
        "parametric `B0` maintains fluent Answer Relevance (0.807) despite zero factual grounding (0.000 faithfulness "
        "and 0.000 NLI), and `B1` suffers an Answer Relevance drop to 0.665 caused by retrieval-induced false refusals, "
        "`S3-Surgical` simultaneously attains the highest LLM Faithfulness (0.860) and by far the highest non-LLM NLI "
        "entailment (0.528 across all topics; 0.484 non-refusal) without sacrificing Answer Relevance (0.845). To "
        "examine how iterative revision affects draft trajectories and adversarial safety, Figure 8 contrasts draft-to-"
        "final self-correction deltas alongside Counterfactual Adherence Rate (CAR) and OOC refusal reliability."
    )

    mb.add_figure(
        "jfig08_surgical_efficacy_and_safety.png",
        "Iterative correction and safety guardrail evaluation across compared architectures: (a) mean faithfulness "
        "trajectory from initial draft (v1) to final post-verification draft and (b) Counterfactual Adherence Rate "
        "(CAR %) versus adversarial Out-of-Context (OOC) honest refusal compliance (%).",
        width_inches=6.15,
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
        width_inches=6.15,
    )
    mb.add_body(
        "Figure 9 explains *where* atomic surgical verification yields its greatest marginal gains. Panel (a) shows "
        "that `S3-Surgical` dominates every non-trivial stratum, leading `S3-Prose` by **+7.83 pp** on Counterfactual "
        "Conflict (**0.8767** vs. 0.7984) and **+6.06 pp** on Multi-Hop synthesis (**0.8570** vs. 0.7964), where "
        "holistic prose reviewers struggle to reconcile multi-document facts or resist entrenched parametric priors. "
        "Panel (b) maps mean token budget against faithfulness, proving that `S3-Surgical` occupies the upper-right "
        "Pareto optimum—strictly dominating `B3 Self-RAG` with higher faithfulness (+6.60 pp) at lower token cost "
        "(13.8k vs. 14.1k tokens)—while motivating our subsequent local encoder replacement to strip away external "
        "checker API fees entirely."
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
        font_size=8.0,
        cell_pad_lr_dxa=65,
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
        width_inches=6.15,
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
        width_inches=6.15,
    )
    mb.add_body(
        "Figure 11 reveals a critical engineering discovery alongside the operational motivation for this study. "
        "In Panel (a), the blind body-only ACV checker dramatically outperformed the holistic `S3-Prose` reviewer on "
        "subtle semantic perturbations—detecting **90.0% vs. 65.0% (+25.0 pp)** of `entity_swap` errors and **85.0% "
        "vs. 70.0% (+15.0 pp)** of `cultural_overgeneralization` errors (93.8% vs. 83.8% across four content classes; "
        "100% on both `numeric_shift` and `fabricated_claim`). Crucially, however, Panel (a) exposed an architectural "
        "blind spot: stripping footers prior to claim decomposition left body-only ACV catching only **50.0% (10/20)** "
        "of `citation_tamper` injections. Adding our deterministic USD 0 `ValidateFooterURLs` whitelist guard "
        "(Algorithm 1, Line 12) immediately raised `citation_tamper` recall to **100.0% (18/18 evaluated cases before "
        "reaching the isolated USD 9.00 OpenRouter budget cap)**. Panel (b) contextualizes these gains against the "
        "60-day production audit, where 40.0% (24/60) required multi-loop revision and 10.0% (6/60) failed fact-checking "
        "yet still passed editorial gates. Finally, Figure 12 summarizes the unified MAST failure taxonomy and "
        "Three-Judge calibration agreement."
    )

    mb.add_figure(
        "jfig12_mast_and_3judge_calibration.png",
        "Operational failure diagnosis and evaluator triangulation: (a) MAST failure incidence rates across production "
        "(N = 60) and experimental pipelines and (b) Three-Judge score agreement across Judge 1 (gpt-6-luna), "
        "frontier Judge 2 (gpt-6.2-sol, N = 60 matched), and non-LLM Judge 3 (mDeBERTa-v3 NLI, USD 0).",
        width_inches=6.18,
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
        "To answer RQ4, all four local encoder backbones were fine-tuned on `NusantaraClaim-16K` on a single RTX 4070 "
        "laptop GPU within **11–43 minutes** (`indobert-base-p1` 660.5 s, best epoch 4, val Macro-F1 0.7972; "
        "`xlm-roberta-base` 800.7 s, best epoch 2, val Macro-F1 0.8009; `mdeberta-v3-base` 2,151.3 s, best epoch 4, "
        "val Macro-F1 **0.8248**; `indobert-large-p1` 2,610.0 s, best epoch 2, val Macro-F1 0.8084). Post-hoc "
        "Temperature Scaling (Equation (4)) dramatically improved probability calibration on every backbone, lowering "
        "validation ECE from 0.0848 → **0.0189** (`indobert-base-p1`, {{M:T_star}} = 1.5011), 0.0322 → **0.0218** "
        "(`indobert-large-p1`, {{M:T_star}} = 1.0891), 0.0480 → **0.0215** (`xlm-roberta-base`, {{M:T_star}} = 1.1907), "
        "and 0.0574 → **0.0235** (`mdeberta-v3-base`, {{M:T_star}} = 1.3005). Table 7 reports complete benchmark "
        "results across Held-Out Test (*N* = 2,000), external human-annotated `IndoNLI`, and the 200-case stress suite."
    )

    mb.add_table(
        caption="Comprehensive benchmark of four locally fine-tuned encoder backbones versus zero-shot mDeBERTa-v3-xnli across NusantaraClaim-16K Held-Out Test (N = 2,000), External IndoNLI (test_lay N = 2,201; test_expert N = 2,984), and 200-Case Stress Suite.",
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
            ["Zero-Shot mDeBERTa-XNLI", "—", "—", "0.7217", "0.5826", "—", "— / 15.09", "**0.8094 / 0.7752**", "—"],
            ["`indobert-base-p1` (124M)", "0.7880", "0.7732 [0.753–0.792]", "0.8310", "0.7694", "0.9338", "0.0402 / **3.42**", "0.3576 / 0.3767", "0.8788"],
            ["`xlm-roberta-base` (278M)", "0.7965", "0.7794 [0.759–0.798]", "0.8360", "0.7797", "0.9320", "0.0471 / 3.75", "0.3414 / 0.3510", "0.8400"],
            ["`indobert-large-p1` (335M)", "0.8005", "0.7809 [0.761–0.800]", "0.8348", "0.7793", "**0.9502**", "0.0455 / 9.64", "0.3296 / 0.3865", "0.8673"],
            ["`mdeberta-v3-base` (278M)", "**0.8230**", "**0.8070 [0.789–0.825]**", "**0.8635**", "**0.8036**", "0.9408", "0.0474 / 14.81", "0.4617 / 0.4417", "**0.8934**"],
        ],
        col_widths_dxa=[1560, 740, 1290, 840, 810, 920, 970, 1130, 810],
        note_text=(
            "Abbreviations: Acc = Accuracy; CI = 10,000-resample Bootstrap 95% confidence interval; Cult. Overgen = "
            "CULTURAL_OVERGEN class F1; ECE = Expected Calibration Error after Temperature Scaling; ms = mean GPU "
            "inference latency per claim in milliseconds on RTX 4070; Lay / Exp = IndoNLI test_lay and test_expert "
            "3-class Macro-F1; Stress N=200 = 5-class adversarial injection + Footer URL Guard suite. Bold indicates best value."
        ),
        align_right_from=1,
        font_size=7.0,
        cell_pad_lr_dxa=44,
        bold_last_row=True,
    )
    mb.add_body(
        "Table 7 yields three decisive findings answering RQ4. First, **domain-specific fine-tuning on "
        "`NusantaraClaim-16K` produces massive, statistically overwhelming gains over zero-shot multilingual NLI**: "
        "every trained encoder surpassed zero-shot `mDeBERTa-v3-xnli` on paired McNemar tests (*p* < 10{{sup:−16}}). "
        "`mDeBERTa-v3-base` ranked first across four-class accuracy (**0.8230**), four-class Macro-F1 (**0.8070**, "
        "95% CI [0.7888, 0.8251]), three-class NLI projection (**0.8036**, **+22.10 pp** over zero-shot's 0.5826), "
        "and binary Macro-F1 (**0.8635**, fixing **398** zero-shot errors versus 115 regressions). Per-class F1 on "
        "`mDeBERTa-v3-base` reached **0.8656** (`SUPPORTED`), **0.8100** (`UNSUPPORTED`), **0.6114** (`CONTRADICTED`, "
        "precision 0.7598, recall 0.5116), and **0.9408** (`CULTURAL_OVERGEN`), while `indobert-base-p1` established "
        "a compelling ultra-low-latency frontier (**3.42 ms/claim**, 4.3× faster than `mDeBERTa-v3-base`) at 0.7732 "
        "four-class Macro-F1. Second, on the 200-case adversarial injection + Footer URL Guard suite, `mDeBERTa-v3-base` "
        "again led with **F1 = 0.8934** (Accuracy 0.8950, Precision 0.9072, Recall 0.8800, Specificity **0.9100**, "
        "14.48 ms/case), catching **100%** of `cultural_overgeneralization` (25/25) and `citation_tamper` (25/25), "
        "**88%** of `unsupported_detail` (22/25), and **64%** of `entity_or_numeric_contradicted` (16/25)—exceeding "
        "even the external API `S3-Prose` LLM reviewer's 0.8286 F1 and 0.7700 specificity at USD 0 checker API cost. "
        "Third, external evaluation on human-annotated `IndoNLI` {{C:mahendra2021indonli}} revealed a sharp "
        "RAG-versus-NLI distribution shift: whereas zero-shot `mDeBERTa-v3-xnli` (pretrained on millions of short NLI "
        "pairs) scored 0.8094 / 0.7752, our RAG-specialized models dropped to 0.4617 / 0.4417 (`mDeBERTa-v3-base`) "
        "and 0.3296–0.3865 across the other backbones (McNemar *p* < 10{{sup:−16}}). Figure 13 visually contrasts "
        "these opposite in-domain RAG gains and external short-sentence NLI patterns."
    )

    mb.add_figure(
        "jfig13_4backbone_and_indonli.png",
        "Local verifier generalization contrast: (a) Held-Out NusantaraClaim-16K binary and four-class Macro-F1 "
        "(N = 2,000, zero topic leakage) versus (b) external zero-shot transfer on human-annotated short-sentence "
        "CSUI IndoNLI (test_lay N = 2,201; test_expert N = 2,984).",
        width_inches=6.15,
    )
    mb.add_body(
        "Figure 13 visually illustrates a crucial scientific insight that directly replicates the English finding of "
        "MiniCheck {{C:tang2024minicheck}}: long-document RAG grounding (Panel (a), where models must locate atomic "
        "facts inside multi-sentence Wikipedia chunks and reject subtle extrinsic embellishments) and short-sentence "
        "commonsense NLI (Panel (b), where premise–hypothesis pairs share tight lexical overlap) occupy structurally "
        "distinct input distributions. Because all four trained encoders achieved massive +10.9 to +14.2 pp binary F1 "
        "gains on completely unseen held-out RAG topics in Panel (a), the drop in Panel (b) reflects task "
        "specialization rather than topic memorization, while showing that `mDeBERTa-v3-base` retains the highest "
        "cross-domain resilience among all fine-tuned architectures."
    )

    mb.add_h2("3.5 End-to-End Held-Out Trainable ACV-RAG Evaluation (RQ5)")
    mb.add_body(
        "Closing the loop for RQ5, we embedded our top calibrated local verifier (`mDeBERTa-v3-base`) directly into "
        "Algorithm 1 (`S3-Surgical-Local`) and evaluated it end-to-end strictly on all **36 unseen held-out test "
        "topics** never touched during training or validation. Table 8 compares `S3-Surgical-Local` head-to-head "
        "against `S3-Surgical` (API `gpt-oss-120b`), `S3-Prose`, `B2`, and `B1` on the exact same 36 topics."
    )

    mb.add_table(
        caption="End-to-end held-out evaluation on all N = 36 unseen test topics comparing proposed S3-Surgical-Local (mDeBERTa-v3-base, USD 0 Checker API) against retrieval, holistic prose-rewrite, and API-verified baselines.",
        headers=[
            "System Arm (N=36 Held-Out)",
            "Faithfulness (gpt-6-luna)",
            "Local NLI Judge (mDeBERTa)",
            "Answer Relevance",
            "CAR (CF)",
            "Verif. Tokens (Checker API)",
            "Total Tokens / Lat. (s)",
            "Wilcoxon p vs. Local",
        ],
        rows=[
            ["B1 Dense MiniLM", "0.7662 (0.7370 non-ref)", "0.4167", "0.7381", "**100.0%**", "0 (None)", "3,516 / 7.2", "p = 0.000024 (+17.82 pp)"],
            ["B2 Hybrid+Rerank", "0.7640", "0.3222", "0.8644", "75.0%", "0 (None)", "3,532 / 7.7", "p < 10{{sup:−6}} (+18.04 pp)"],
            ["S3-Prose Rewrite", "0.7845", "0.3833", "**0.8692**", "75.0%", "4,090.3 (Prose API)", "9,285 / 8.9", "p = 7.5×10{{sup:−7}} (+15.98 pp)"],
            ["S3-Surgical (API)", "0.8567 (v1 0.8539)", "0.4944", "0.8131", "25.0%", "9,974.4 (API Check)", "16,916 / 23.0", "p = 0.000284 (+8.77 pp)"],
            ["S3-Surgical-Local (USD 0)", "**0.9444 (v1 0.8984)**", "**0.6065**", "0.7775", "50.0%", "**6,826.1 (USD 0 Check)**", "20,258 / 24.9", "PROPOSED LOCAL"],
        ],
        col_widths_dxa=[1480, 1260, 970, 890, 760, 1240, 1130, 1340],
        note_text=(
            "Abbreviations: non-ref = Substantive non-refusal articles; CAR (CF) = Counterfactual Adherence Rate on "
            "held-out counterfactual topics; Verif. Tokens = Mean tokens consumed in decomposition/verification stages "
            "(6,826.1 in Local represents decomposer-only tokens with 0 external checker API calls); Lat. = Mean wall-"
            "clock latency in seconds. Bold values highlight best performance per metric."
        ),
        align_right_from=1,
        font_size=7.3,
        cell_pad_lr_dxa=48,
        bold_last_row=True,
    )
    mb.add_body(
        "Table 8 demonstrates that substituting the external LLM API checker with our locally fine-tuned "
        "`mDeBERTa-v3-base` verifier establishes a new factual grounding ceiling on unseen Indonesian topics while "
        "eliminating 100% of external checker API fees. Under Judge 1 (`gpt-6-luna`), `S3-Surgical-Local` surged to "
        "**0.9444 final faithfulness** (+4.60 pp over its own v1 draft at 0.8984), significantly outperforming "
        "API-based `S3-Surgical` (**0.8567**, **+8.77 pp**, Wilcoxon stat = 102.0, *p* = 0.000284), `S3-Prose` "
        "(**0.7845**, **+15.98 pp**, *p* = 7.5×10{{sup:−7}}), `B1` (**0.7662**, **+17.82 pp**, *p* = 0.000024), and "
        "`B2` (**0.7640**, **+18.04 pp**, *p* < 10{{sup:−6}}). Crucially, the independent non-LLM Local NLI Judge "
        "(`mDeBERTa-v3-xnli`) corroborated this exact ranking: `S3-Surgical-Local` reached **0.6065** (mean entailment "
        "probability 0.5879), surpassing `S3-Surgical` API (**0.4944**, **+11.20 pp**), `B1` (0.4167), `S3-Prose` "
        "(0.3833), and `B2` (0.3222). Counterfactual Adherence Rate doubled from **25.0%** (API ACV) to **50.0%**, "
        "while verification-stage API tokens dropped by **−31.6%** (6,826.1 decomposer-only tokens vs. 9,974.4 "
        "decomposer + checker tokens in API ACV). At the same time, Table 8 exposes a transparent strictness–preservation "
        "trade-off: because the domain-trained local encoder enforces tighter grounding boundaries (raising internal "
        "VAP from 0.6889 at v1 to 0.7776 at final), it triggered more frequent patching turns—lowering paragraph "
        "preservation from 0.9380 to **0.3259**, nudging total Writer tokens from 16,916 to **20,258** (latency 24.9 s "
        "vs. 23.0 s), slightly trading down Answer Relevance (0.7775 vs. 0.8131 as unsupported stylistic embellishments "
        "were pruned), and raising internal regression rate to 0.2073 (vs. 0.0094 in API ACV). Figure 14 visually "
        "contrasts these draft-to-final faithfulness trajectories and verification token savings."
    )

    mb.add_figure(
        "jfig14_trainable_acv_comparison.png",
        "End-to-end held-out evaluation on all N = 36 unseen test topics: (a) initial draft (v1) versus final "
        "post-verification faithfulness across five architectures and (b) verification/decomposer API token overhead "
        "versus final faithfulness showing S3-Surgical-Local achieving the highest grounding at USD 0 checker API cost.",
        width_inches=6.15,
    )
    mb.add_body(
        "Figure 14 visually confirms why `S3-Surgical-Local` resolves both the accuracy and cost bottlenecks of "
        "modern RAG verification. Panel (a) highlights the clear jump from initial draft (0.898) to final verified "
        "output (0.944) exclusively under the local discriminative verifier, whereas holistic `S3-Prose` stagnates "
        "(0.785 → 0.784) and API `S3-Surgical` gains only +0.003 (0.854 → 0.857). Panel (b) locates `S3-Surgical-Local` "
        "decisively above and to the left of API `S3-Surgical`, proving that eliminating external checker API tokens "
        "(−31.6% verification tokens, 100% checker fee removal) simultaneously unlocks +8.77 pp higher factual "
        "grounding—conclusively answering RQ5."
    )

    # =========================================================================
    # 4. DISCUSSIONS (Includes Comparison with Prior Work + Executive Visual Figure 15!)
    # =========================================================================
    mb.add_h1("4. DISCUSSIONS", track_key="4. DISCUSSIONS")

    mb.add_h2("4.1 Mechanistic Synthesis and Comparison with Prior Studies")
    mb.add_body(
        "Synthesizing all five experimental suites clarifies *why* holistic multi-agent RAG fails in Indonesian "
        "editorial publishing and *how* trainable local atomic verification overcomes those structural bottlenecks. "
        "First, our LOOCV Sub-Genre Purity Audit (43.42% multi-theme overlap across 1,211 paragraphs) provides "
        "empirical grounding for the claim-decomposition philosophy pioneered by FActScore {{C:min2023factscore}} "
        "and Claimify {{C:metropolitansky2025claimify}}: when a single Indonesian tourism or cultural article "
        "interleaves historical dates, culinary origins, and provincial customs, holistic prose reviewers miss "
        "35% of entity swaps and 30% of cultural overgeneralizations. Second, our 3×3 Cross-Model Matrix directly "
        "corroborates recent findings on LLM self-preference bias {{C:panickssery2024selfpref,ye2025justice}} and "
        "MAST multi-agent verification breakdowns {{C:cemri2025mast}}: when generative models review their own prose, "
        "stylistic familiarity overrides factual rigor, and full-document rewrites trigger 31.1%–32.5% faithfulness "
        "regression—mirroring the theoretical self-correction limits documented by Huang et al. "
        "{{C:huang2024selfcorrect}} and Kamoi et al. {{C:kamoi2024selfcorrect}}. Third, whereas RAGTruth "
        "{{C:niu2024ragtruth}} and MiniCheck {{C:tang2024minicheck}} demonstrated compact local checkers primarily "
        "for offline English detection, our closed-loop integration proves that a 278M-parameter Indonesian-adapted "
        "encoder (`mDeBERTa-v3-base`) not only surpasses a 120B-class external generative API checker (`gpt-oss-120b`) "
        "by +8.77 pp in end-to-end faithfulness, but also eliminates external checker API cost entirely."
    )

    mb.add_h2("4.2 Interpreting the IndoNLI Distribution Shift and Strictness–Preservation Trade-Offs")
    mb.add_body(
        "Reporting the `IndoNLI` transfer drop (0.4617 vs. 0.8094 zero-shot) alongside the +22.10 pp jump on "
        "unseen long-context RAG claims carries practical lessons for NLP engineering. Fine-tuning exclusively on "
        "multi-sentence Wikipedia retrieval chunks specializes encoder attention toward span localization and strict "
        "extrinsic-detail rejection rather than short-sentence lexical inference—precisely reproducing the domain-"
        "asymmetry phenomenon reported in MiniCheck {{C:tang2024minicheck}}. Multi-task joint training combining "
        "`NusantaraClaim-16K` with `IndoNLI` {{C:mahendra2021indonli}} therefore offers a principled path toward "
        "unifying both inference regimes. Equally practical is managing the strictness–preservation trade-off observed "
        "in `S3-Surgical-Local` (0.3259 paragraph preservation vs. 0.9444 faithfulness): because all four local "
        "verifiers are post-hoc temperature-calibrated (validation ECE 0.0189–0.0235 via Equation (4)), production "
        "engineers can introduce a severity-aware patching threshold {{M:tau_patch}}—triggering surgical paragraph "
        "edits only when {{M:p_patch_cond}} rather than rewriting minor `UNSUPPORTED` stylistic transitions—thereby "
        "steering cleanly along the faithfulness–preservation Pareto frontier."
    )

    mb.add_h2("4.3 Limitations, Threats to Validity, and Pre-Registered Human Validation Protocol")
    mb.add_body(
        "To uphold rigorous scientific transparency, we note four boundary conditions of the present study: "
        "(1) **Corpus Scope:** Evidence chunks derive from a frozen Indonesian Wikipedia snapshot across four cultural "
        "domains; extending `NusantaraClaim-16K` to legal, biomedical, and breaking news domains remains future work. "
        "(2) **Residual Contradiction Recall:** Although `mDeBERTa-v3-base` achieved 0.9408 F1 on `CULTURAL_OVERGEN` "
        "and 0.8656 on `SUPPORTED`, held-out recall on subtle numeric/temporal `CONTRADICTED` claims remained more "
        "modest (0.5116 held-out; 0.6400 stress test), reflecting numerical reasoning ceilings of 278M-parameter "
        "encoders. (3) **Multi-Judge Triangulation vs. Independent Human Raters:** All primary evaluations rely on "
        "three diverse automated judges (`gpt-6-luna`, frontier `gpt-6.2-sol`, and non-LLM `mDeBERTa-v3-xnli`) plus "
        "external cross-evaluation on human-annotated `IndoNLI` {{C:mahendra2021indonli}}, with zero fabricated human "
        "scores. While multi-judge triangulation mitigates single-evaluator bias {{C:godbole2025verify,tan2025judgebench}}, "
        "subtle editorial fluency and cultural nuance ultimately benefit from human adjudication; accordingly, we "
        "have pre-registered and released a complete Three-Task Human Validation Protocol in our public repository "
        "(Task A: 420 four-class claim–evidence pairs; Task B: 24 blind pairwise article comparisons; Task C: 48 blind "
        "sub-genre purity samples, targeting Cohen's/Fleiss' *κ* ≥ 0.70 with answer keys strictly withheld offline). "
        "(4) **Decomposer API Dependency:** While external checker API calls are reduced by 100%, Stage 3 atomic "
        "claim decomposition still invokes `gemini-3.5-flash-lite` (6,826.1 mean tokens); distilling a lightweight "
        "local claim decomposer {{C:metropolitansky2025claimify}} will enable a completely offline verification loop."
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
        width_inches=6.20,
    )
    mb.add_body(
        "Figure 15 consolidates the practical value of the entire study into a single visual reference. Panel (a) "
        "contrasts baseline failure rates against our proposed closed-loop framework across six decisive operational "
        "indicators: in-domain false refusals plunge from **24.78% to 0.43%**, retrieval Precision@10 climbs from "
        "**50.25% to 91.00%**, adversarial 5-class detection F1 advances from **82.86% (API prose reviewer) to "
        "89.34% (local encoder + URL guard)**, held-out article faithfulness jumps from **76.40% (Hybrid RAG) to "
        "94.44%**, independent non-LLM NLI entailment nearly doubles from **32.22% to 60.65%**, and external checker "
        "API cost share drops from **100.00% to 0.00%**. Panel (b) ties these quantitative milestones directly to "
        "RQ1 through RQ5, showing clearly how hybrid retrieval, sub-genre purity auditing, surgical paragraph "
        "patching, domain-trained local encoders, and zero-API verification reinforce one another into a coherent, "
        "production-ready factual generation architecture."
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
        "audit across 228 articles (1,211 paragraphs) established that 43.42% of single-genre Indonesian articles "
        "embed substantial cross-genre sub-themes (up to 56.14% in Culture), proving empirically that factual auditing "
        "must operate at the paragraph-indexed atomic claim level rather than the document level. Answering RQ3, "
        "blind atomic checking paired with surgical paragraph patching, a Zero-Regression Diff Guard, and a "
        "deterministic Footer URL Guard decisively outperformed holistic multi-agent rewriting (`S3-Prose`), "
        "`Self-RAG`, and same-model checking while neutralizing both rewrite regression (32.5% in Self-RAG) and "
        "diagonal self-preference leniency bias."
    )
    mb.add_body(
        "Answering RQ4 and RQ5, constructing the 16,000-row, four-class, 100% topic-disjoint `NusantaraClaim-16K` "
        "training corpus enabled compact consumer-GPU encoders (RTX 4070, 8 GB VRAM) to surpass zero-shot NLI by "
        "+22.10 pp in three-class NLI F1 (`mDeBERTa-v3-base`: 0.8070 four-class Macro-F1, 0.9408 `CULTURAL_OVERGEN` "
        "F1, and 0.8934 adversarial stress F1) while exposing a genuine RAG-versus-short-sentence NLI distribution "
        "shift on `IndoNLI`. When embedded closed-loop inside `Trainable ACV-RAG (S3-Surgical-Local)` on 36 completely "
        "unseen test topics, the locally calibrated `mDeBERTa-v3-base` verifier established the highest factual "
        "grounding across both independent judges (0.9444 `gpt-6-luna` faithfulness, +8.77 pp over API ACV at "
        "*p* = 0.000284; 0.6065 non-LLM Local NLI, +11.20 pp) while cutting verification-stage tokens by 31.6% and "
        "eliminating external checker API fees completely. Future research will investigate multi-task joint training "
        "unifying `NusantaraClaim-16K` with `IndoNLI`, severity-calibrated patching thresholds to balance faithfulness "
        "with paragraph preservation, lightweight local claim-decomposer distillation for fully offline execution, "
        "and campus execution of our pre-registered three-task human adjudication protocol."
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
    # REFERENCES (45 Verified Sequential IEEE References)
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
    print(f"  References (IEEE)   : {len(mb.cites.ordered_keys)}/{len(REFERENCE_CATALOG)} (100% bijective sequential [1]..[45])")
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

    shutil.copy2(staging, OUT_REPO)
    print(f"  Saved Copy 1: {OUT_REPO}")
    try:
        shutil.copy2(staging, OUT_DOCS)
        print(f"  Saved Copy 2: {OUT_DOCS}")
    except PermissionError:
        alt_docs = OUT_DOCS.with_name(OUT_DOCS.stem + "_UPDATED.docx")
        shutil.copy2(staging, alt_docs)
        print(f"  WARNING: {OUT_DOCS} is locked by Word! Saved updated Copy 2 to: {alt_docs}")
    staging.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
