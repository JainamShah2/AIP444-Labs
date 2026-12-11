# Credibility Assessment: "Context rot: the emerging challenge that could hold back LLM progress"

**Source URL:** https://www.understandingai.org/p/context-rot-the-emerging-challenge
**Author (byline):** Timothy B. Lee
**Publication:** Understanding AI (Substack newsletter)
**Published:** November 10, 2025 (post metadata timestamp 2025-11-10T16:33:51Z; last updated 2026-02-20)
**Overall credibility rating:** **High** (as informed secondary analysis; the headline thesis is a forecast, not an established finding)

---

## 1. Source and investigation scope

The source is a paid-subscriber newsletter post arguing that "context rot" — degradation in LLM performance as the number of tokens in the context window grows — is a structural consequence of the transformer attention mechanism, and that it may limit how far progress on long tasks can go without fundamental architectural change.

**Main claims identified in the article:**

1. LLM capability on long tasks has been rising steadily, as measured by METR's March 2025 study of task-completion time horizons.
2. Transformer attention scales poorly: cost per token grows with context length, so a session with 10x more tokens costs roughly 100x more compute.
3. Leading labs have worked around this with engineering (FlashAttention; bigger data centers), extending context windows from ~4,096 tokens (2022) to ~1M tokens (early 2024).
4. Despite those window sizes, current models do not use context uniformly — "context rot" — as shown by needle-in-a-haystack testing (Greg Kamradt, Nov 2023) and by harder benchmarks (Adobe's NoLiMa, Feb 2025), where accuracy collapses as context grows.
5. Context-engineering techniques can mitigate but not fix the underlying problem; the implication is that attention itself may need to be rethought.
6. Supporting asides: Amodei's "100 million words" context comment is an underestimate of what humans process in a lifetime (using a ~15,000-words-per-day speech estimate).

**Scope and limitations of this investigation.** The post is paywalled (`"audience":"only_paid"` in Substack's post API; the page displays a "Paid" marker). Only the free portion — roughly the first half to two-thirds of the article, ending mid-sentence during the section discussing Adobe's research — was retrievable. The reading tool also truncated the fetched body at the same point. **The article's later sections, including whatever discussion of architectural alternatives and its conclusion, could not be read and are not assessed here.** One cited external link (phys.org) was blocked by a CAPTCHA/bot check and could not be read directly. No tool rate-limiting was encountered; Tavily and the reader tool functioned normally.

---

## 2. Author findings

- **Name/identity:** Timothy B. Lee — clear byline, consistent with the rest of the publication's archive (e.g., "Waymo is finally ready for freeway service," Nov 12, 2025, also bylined Timothy B. Lee).
- **Credentials and expertise,** per the publication's About page (https://www.understandingai.org/about) and his public disclosure page (https://timothyblee.com/disclosure-statement/):
  - Master's degree in computer science from Princeton (graduate study 2008–2011; engineering internship at Google in summer 2010).
  - Roughly two decades of technology/economics journalism: Ars Technica (staff 2011–2013 and 2017–2021), The Washington Post (2013–2014), helped launch Vox.com (2014–2017), Forbes blog (2011–2013), National Review/Slate/Techdirt freelancing, Cato Institute writer (2003–2005).
  - Author of widely cited AI explainers, including "Large language models, explained with a minimum of math and jargon" (understandingai.org).
- **Assessment:** Identity and relevant background are independently verifiable, and his formal CS training is directly relevant to a piece on attention's asymptotic behavior. He is a journalist/analyst, not an active ML researcher; the article's forward-looking conclusions are explicitly his judgment ("I suspect," "I bet"), not research output. That framing is transparent and appropriate. No authorship concerns.

**Author credibility concern:** None. The only structural caveat is the standard one for expert commentary by a non-researcher: predictive claims should be weighted as informed opinion.

---

## 3. Publication findings

- **Name:** *Understanding AI*, an independent Substack newsletter launched in March 2023.
- **Size/reputation:** The Substack landing page and profile state roughly 390,000–400,000 subscribers; it markets endorsements from other technology writers (Joseph Politano of *Apricitas Economics*; Andrew McAfee). A third-party interview describes its LLM explainer as "the single most lucid plain-English breakdown you'll find anywhere" (realitystudies.co).
- **Citation footprint:** The piece is cited in subsequent technical writing and scholarship — for example, an arXiv paper (LOCA-bench, https://arxiv.org/html/2602.07962) cites "context rot (Lee, 2025)" — evidence that practitioners treat it as a usable secondary reference.
- **Editorial process:** **Self-published.** There is no external editor, masthead, or peer review; some posts are co-bylined (e.g., with Kai Williams), but the newsletter is fundamentally one journalist's outlet. Readers should treat it as expert commentary rather than institutionally edited journalism or peer-reviewed research.
- **No evidence found** of retractions, corrections controversies, or credibility scandals in searches on the publication and author.

---

## 4. Claim verification (per-claim)

| Claim | Verification | Result |
|---|---|---|
| METR (March 2025) documented steady improvement on tasks requiring significant human time | METR's own post reports time horizons doubling ~every 7 months over 6 years (https://metr.org/blog/2025-03-19-measuring-ai-ability-to-complete-long-tasks/) | **Supported.** Slight simplification: METR's task suite is broader than "software engineering," though software tasks dominate. |
| Anthropic described context as a finite "attention budget" in a September blog post (direct quote) | Quoted sentences appear **verbatim** in Anthropic's "Effective context engineering for AI agents" (Sept 29, 2025; https://www.anthropic.com/research/effective-context-engineering-for-ai-agents) | **Supported.** Quotation is accurate. |
| Dario Amodei said context could reach "100 million words … roughly what a human hears in their lifetime" | Matches the Big Technology podcast transcript (July 30, 2025): "there's no reason we can't make the context length 100 million words today … which is roughly what a human hears in their lifetime" (https://singjupost.com/transcript-anthropic-ceo-dario-amodeis-interview-on-big-technology-podcast) | **Supported; quoted accurately.** |
| Context windows grew from 4,096 tokens (2022) to 1M (Gemini, early 2024) | Google's own Feb 2024 Gemini announcement is linked | **Supported.** |
| Greg Kamradt's NIAH tests on GPT-4 Turbo / Claude 2.1 (Nov 2023) showed degradation, worst in the middle | Original X threads linked; consistent with "Lost in the Middle" (Liu et al., arXiv 2307.03172) | **Supported.** |
| Adobe research: at 32K tokens, GPT-4o 99%→70%, Claude 3.5 Sonnet 88%→30%, Gemini 2.5 Flash 94%→48%, Llama 4 Scout 82%→22% | Adobe's NoLiMa table: 99.3→69.7; 87.6→29.8; 94.4→48.4; 81.7→21.6 (https://github.com/adobe-research/NoLiMa) | **Supported (rounded).** Minor imprecision: the article frames all four as "February 2025" research, but Gemini 2.5 Flash and Llama 4 Scout results were added to the benchmark repo in April–June 2025 — the numbers are correct for NoLiMa, just not from the original Feb 2025 paper. |
| Average adult speaks ~15,000 words/day → ~400M words over a lifetime | Linked phys.org article (Feb 2025) covers the recorded-speech study; the 2025 follow-up (Tidwell et al., 2,197 participants) reports ~13,349 words/day for women and ~11,950 for men, while the 2007 Mehl et al. study reported ~16,000 | **Supported directionally, but the phys.org page itself could not be read (CAPTCHA)**; ~15,000 sits at the high end of the 2025 estimates. This is a secondary, illustrative aside, not load-bearing. |
| "Nobody has found a viable alternative to attention" | Contestable. Hybrid linear-attention/SSM designs already existed and shipped publicly by late 2025 (e.g., Qwen3-Next's Gated DeltaNet + full-attention hybrid, Sept 2025 — https://vllm.ai/blog/2025-09-11-qwen3-next; Jamba; IBM Granite 4.0) | **Arguable overstatement** if read literally, though it may be qualified in the paywalled remainder. It reads as a rhetorical judgment ("no *viable* alternative") rather than a factual error. |

---

## 5. Corroboration and contradiction

**Corroboration (independent):**
- Chroma's July 2025 "Context Rot" study across 18 frontier models found performance "grows increasingly unreliable as input length grows," well before windows are full (https://research.trychroma.com/context-rot).
- Liu et al., "Lost in the Middle" (arXiv 2307.03172) documents position-dependent degradation.
- arXiv 2510.05381, "Context Length Alone Hurts LLM Performance Despite Perfect Retrieval" (Oct 2025): across 5 models on math/QA/coding, performance degrades 13.9%–85% as input length grows **even with perfect retrieval** — a strong independent confirmation of the article's core mechanism claim.
- Anthropic's own engineering post independently states the same architectural reasoning (n² pairwise relationships, training-length distribution effects).

**Contradiction:** No credible source was found that contradicts the phenomenon of long-context degradation or the quadratic cost of full attention. The qualifications that exist concern emphasis rather than refutation: (a) frontier models keep improving absolute long-context scores each generation (e.g., NoLiMa-Hard shows GPT-o3 scoring 58.5 at 32K versus 38.5 for GPT-4o), so the practical severity is a moving target; (b) hybrid architectures are an active, deployed mitigation path; (c) the article's *forecast* that this "could hold back LLM progress" is unfalsifiable-in-advance opinion, not a finding either way.

**Explicit distinction:** the empirical claims (METR trend, NIAH/NoLiMa numbers, quadratic attention cost, the Amodei and Anthropic quotes) are **evidence-backed and verified**. The thesis of the headline — that context rot "could hold back LLM progress" — is a **forecast for which no direct evidence exists in either direction**; it is not contradicted, but it is not established.

---

## 6. Bias indicators

- **Tone:** Measured and analytic; no emotionally charged language. Personal anecdote (the University of Minnesota database-index story) is used as an illustrative device, clearly signposted.
- **Informing vs. persuading:** Primarily explanatory; the argumentative moves are flagged as the author's own ("I suspect," "I don't doubt," "I bet"), which is honest calibration rather than false certainty.
- **Omitted context:** Partially addressed — the article explicitly notes that needle-in-a-haystack performance improved markedly by Claude 3 (March 2024) and that context-engineering techniques help, before arguing those are insufficient. It does **not**, however, in the accessible portion, note that Chroma's July 2025 report coined/popularized "context rot" (the term is attributed to Anthropic's September post, which itself links to Chroma) — a small attribution gap in visible text.
- **Unsupported certainty:** Low. Predictions are hedged; the strongest unhedged generalization ("nobody has found a viable alternative to attention") is the article's most contestable sentence.
- **Counterarguments:** Present but limited to mitigations; the visible text does not engage with hybrid linear-attention architectures (though the paywalled portion may).
- **Selection of evidence:** The article relies heavily on Adobe's NoLiMa, a benchmark whose authors are themselves arguing that attention struggles in long contexts — a source whose framing aligns with Lee's thesis. This is not improper (the numbers check out), but it is corroborating rather than adversarial evidence selection in the visible portion.

---

## 7. Funding and transparency

- **Funding:** Reader subscriptions. The About page states Lee works full-time on the newsletter with "no outside investors or donors." His public disclosure statement (https://timothyblee.com/disclosure-statement/, last updated March 26, 2026) itemizes all income sources back to 2008, including that the newsletter has accounted for >90% of his income since 2024, plus prior/outside items (a 2025 Ride AI summit engagement worth <10% of income; a ~$3,000 Asterisk magazine piece; historically Cato, Mercatus, Templeton, Google internship, etc.). No AI lab, GPU vendor, or think-tank funding of the newsletter was found.
- **Transparency of method:** The article links directly to its primary sources (METR, Anthropic, Google, the FlashAttention arXiv paper, Kamradt's X threads, phys.org, Wikipedia for relational databases) rather than paraphrasing unnamed research. Notation/footnote conventions are used for computational-cost claims.
- **Transparency score: 5/5** — named author, verifiable credentials, linked primary evidence, unusually detailed funding disclosure. The one transparency deduction is the paywall, which prevents readers from auditing the article's concluding argument; the funding disclosure itself is exemplary.

---

## 8. Structured evaluation

| Field | Value |
|---|---|
| Source type | Personal blog / independent newsletter (Substack) |
| Author | Timothy B. Lee — MS in CS (Princeton); ~20 years tech journalism (Ars Technica, Vox, Washington Post) |
| Publication | Understanding AI; ~390–400k subscribers; independent, reader-funded; **self-published** (no external editorial or peer review) |
| Primary vs. secondary | Secondary source (journalistic analysis of primary research) |
| Sources cited | Yes — dense, direct links to primary sources |
| Claims supported by evidence | Yes — all checkable numbers and quotes verified |
| Corroborated by other sources | Yes — Chroma (2025), Liu et al. (2023), arXiv 2510.05381 (2025) |
| Contradicted by other sources | No credible contradiction found (core phenomenon); the forecast element is neither confirmed nor refuted |
| Date published | Nov 10, 2025; accurate for its time, now ~1 year old — specific model figures superseded, structural argument still current |
| Funding | Reader subscriptions; no outside investors/donors; itemized public disclosure |
| Transparency score | 5 / 5 |
| **Overall credibility** | **High** |

---

## 9. Final verdict and reasoning

**Verdict: High credibility.** This is an accurate, well-sourced piece of expert explanatory journalism. Every verifiable claim in the accessible portion — the METR task-horizon trend, the verbatim Anthropic quotation, the Amodei quotation, the FlashAttention/context-window history, Kamradt's needle-in-a-haystack results, and all four Adobe NoLiMa numbers — checked out against the primary sources the article itself links. The core technical claim is independently corroborated by Chroma's 18-model study, "Lost in the Middle," and arXiv 2510.05381's finding of 13.9%–85% degradation even with perfect retrieval. The author is identifiable, appropriately credentialed, and unusually transparent about funding; the publication, while self-published and not peer-reviewed, is widely read and cited in technical literature; and the writing is measured, hedged where it should be, and acknowledges at least some counter-evidence.

**Reasons for caution, not for downgrading:**
1. **The thesis is a forecast.** "Could hold back LLM progress" is a prediction about architecture and economics, not a demonstrated result. Treat it as informed speculation.
2. **The evidence base is partly aligned.** Adobe's NoLiMa (an attention-skeptical benchmark) supplies the headline numbers; the visible text does not bring in adversarial evidence from labs claiming strong long-context performance.
3. **Minor imprecisions:** all four NoLiMa figures are framed as "February 2025" research although two model results were added to that benchmark in April–June 2025; the "15,000 words/day" figure is at the high end of recorded-speech estimates (the phys.org page was CAPTCHA-blocked and could not be verified directly); and "context rot" is attributed to Anthropic's September post rather than to Chroma's July 2025 report, which coined the term.
4. **One contestable generalization:** "nobody has found a viable alternative to attention" is arguable given deployed hybrid linear-attention models (Qwen3-Next, Jamba, Granite 4.0) as of late 2025.
5. **Age and paywall:** the piece is ~1 year old and its model-specific figures are dated; and because it is paid, the concluding architecture discussion could not be read or verified in this review.

**Not established / could not be determined:** the content and evidentiary support of the article's later sections and conclusion; the exact wording of the phys.org article it cites for the speech-rate figure (page blocked); whether the article engages with hybrid-architecture counterexamples (unread paywalled portion).