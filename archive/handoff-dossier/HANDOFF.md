# STFX handoff for stfx_bot

Prepared 27 November 2026, Europe/Oslo (UTC+1), by an executor subagent of Anya (id `b0ff27d0-dbcc-4d4a-b6ba-e2413f1107e2`), after Ayodele asked that stfx_bot become the STFX specialist and continue the conversation there.

This dossier is at `/workspace/stfx-handoff/` on the shared box. The box is shared by all of Ayodele's agents; they do not share desktops. Paths below are on this machine. Copies and symlinks of the larger trees were not made; point at the originals. The test script, its confirmed output, and the thesis PDF (needed to check formulas that `pdftotext` lost) are copied here for convenience.

**Do not message other agents or post anything unless Ayodele explicitly asks.** No ADRs or code without his go-ahead. Talk him through anything significant before it runs.

---

## 1. What STFX is

**STFX** is Seed To Field Expansion. It was renamed from **Artrhythmetic** on 14 November 2026 (conversation date recorded in Anya's memory; Synesyn ADR 0032 is dated 1 November 2026) to avoid confusion with **Moyo Okediji's Artrithmetic**. Always keep an explicit credit to Okediji's Artrithmetic wherever STFX appears.

The two names are not spellings of each other:

- **Artrithmetic** is Okediji's original published work (2026). It appears only in credit/attribution.
- **Artrhythmetic** was Ayodele's (and later Synesyn's) working name. It was renamed to STFX. It was not a typo for Artrithmetic. Treating it as one, as happened briefly in Synesyn fork PR #6, wrongly attributes Synesyn's own subsystems to Okediji. Ayodele corrected this in the Synes-bot-dev chat (verbatim in `THREAD_EXCERPTS.md`).

Ayodele's core statement: **"The system operates from a seed, a compact initial state, which expands into a field of possible outcomes based on its declared rules."**

It goes beyond Ìbejì pairing; Okediji moved to a triple to show infinite recursion. (Anya's notes place this remark around 26 October 2026 in her own chat; this subagent could not re-read that transcript — see §8 and `THREAD_EXCERPTS.md`.)

Credit line already used in Synesyn fork docs (PR #6): "STFX (Seed To Field Expansion) draws on Moyo Okediji's *Artrithmetic*."

---

## 2. Canon vs test

**Canon** is the white paper in the doctoral appendices: Appendix E *Artrhythmetic: A Tensor Algebra Extension of Moyo Okediji's Artrithmetic Framework*, plus E-A (derivations), E-B (source code, `boolean_tensor_product`), and E-C (pattern analysis). The generative operation in E-A §A.2.1 and E-B is **XNOR-Kronecker** (parent 1 places seed B; parent 0 places NOT B), and **Ìbejì pairing** (complement-closed rows) is central.

`/workspace/stfx` is **only a test harness** of the general seed / declared rules / field / closure / trace machinery, in the toy domain of noughts and crosses. Ayodele corrected Anya on 27 November 2026: noughts and crosses is not canon, and STFX has not drifted from the paper. That package does not implement XNOR-Kronecker.

Do not promote the noughts-and-crosses rules (R1–R3, X0–X3), the 5,478 positions, or the 255,168 games into the canon. They are a check that seed, rules, field, closure, and an auditable exclusion trace can be made precise in one finite domain.

**Important clarification the noughts-and-crosses discussion understated:** Synesyn's hub kernel already implements the paper's operator. `services/synesyn_hub/app/stfx_core/kernel.py` defines `boolean_tensor_product` as the twinning-preserving (XNOR) variant, plus `expand_seed_matrix`, `complementarity_report` (Ìbejì row statistics), collapse, `verify_theorems`, and a pluggable `IFA_ODU` lexicon. Today's standalone test in `/workspace/stfx-tests/xnor_kron_ibeji.py` reimplements the same operator independently; it is not yet wired into the `/workspace/stfx` package.

---

## 3. Corrected note on XNOR and the main paper

The thesis **does** use XNOR-Kronecker with Ìbejì pairing: E-A §A.2.1, E-B `boolean_tensor_product`, and the rendered validation images (`/workspace/artrun/`). The main paper's narrative also builds to complementary pairing as Ìbejì.

The inconsistency is narrower than Anya first put it (Ayodele was right to push back):

- One snippet in the main paper §4.1, the "exact 16×16" path, calls plain `np.kron`. That is ordinary multiplication (AND). That snippet does not apply Ìbejì pairing, and its numbers would not match E-B.
- The main text's "Boolean expansion" (`[bit, NOT bit]`) is a third variant, unused by E-B.
- Anya's review also found that `boolean_expand` on the 16-bit `seed_longe`, padded and squared, yields 216×216, not a clean 256×256.
- The PDF-to-text conversion lost some formulas and Python indentation in §4.1. **Verify §4.1 against the PDF**, copied here as `Forward_Remembrance_Appendices.pdf` (original also at Anya's attachment path in the file map).

Suggested fix, not yet done, and not to be made without Ayodele's go-ahead: swap the §4.1 snippet for E-B's `boolean_tensor_product`.

---

## 4. Today's Ìbejì test (confirmed 27 Nov 2026, Europe/Oslo)

Script: `/workspace/stfx-tests/xnor_kron_ibeji.py` (copy in this folder). It expands each of the paper's three Odù seeds three times with XNOR-Kronecker, 4×4 → 16×16 → 64×64 → 256×256, and checks row twinning, block self-similarity, associativity, and the squaring route versus the step-by-step route.

Rerun on 27 Nov 2026 confirmed the earlier result. Full output is in `xnor_kron_ibeji.out.txt`. Summary:

- **V1** (Àdìrẹ: Ogbè 0000, Ọ̀yẹ̀kú 1111, Ìwòrì 1001, Òdí 0110) is fully paired from the start. Every unique row has its complementary twin at every generation (4, 8, 16, then 32 unique rows), density exactly 0.500.
- **V2** (Bògòlánfini: Ìrosùn 0011, Ọ̀wọ́nrín 1100, Ọ̀bàrà 0111, Ọ̀kànràn 1110) and **V3** (Àṣọ òkè: Òtúrá 0100, Ìrẹtẹ̀ 0010, Ọ̀ṣẹ́ 0101, Òfún 1010) each start with one twinned pair (50%). The share of twinned unique rows climbs 50% → 71% → 83% → 89% (at 256×256: 146 unique rows, 130 with twins). Density moves toward 0.50. Expansion pulls a partly paired seed toward Ìbejì without completing it.
- Every block of every later generation is an exact copy of the previous field or its complement (self-similarity holds).
- The operation is associative, so the paper's squaring route and the linear route agree at 256×256.
- V2 and V3 produced identical twinning counts at every step (densities differ at gen0 and gen2: V2 0.625 / 0.508, V3 0.375 / 0.492, then both 0.502 at 256). This is consistent with Anya's earlier finding that V3 is the bitwise complement of V2 under a row and column permutation (rows (2,3,0,1), cols (2,0,3,1)), so the 256×256 fields are the same pattern reordered. That undercuts E-C's claim that the two seeds produce two distinct aesthetic families.

---

## 5. STFX as a language, and Prolog

On 27 November 2026 Ayodele asked rando to ask Anya whether a programming language could be built on top of STFX, then had Anya reproduce that answer in her own chat, and followed up: why would it lose to Prolog, and why can't it be both?

Anya's take (full verbatim in `THREAD_EXCERPTS.md`, taken from the rando/stfx_bot transcript):

- Feasible as a **domain-specific language**: a nondeterministic rewriting system with provenance. Relatives: L-systems, Prolog, Datalog, graph rewriting, cellular automata.
- What would be new: every run yields a field, a closed path, and an auditable trace; exclusion is first-class.
- Hard parts: generalising seeds beyond the board; combinatorial explosion (needs lazy expansion and a choice of how much of the field to keep); cycles from remembrance (fixpoint semantics); notation; the audit not being an independent proof; purpose.
- Head-on, a general-purpose STFX language would lose to Prolog. Ayodele asked why it can't be both, and whether building on a logic engine would become an advantage. Anya agreed it can be both: use a logic engine and add the visible field, closure, and kept exclusion traces. The real risk is the cost of keeping branches.

Open offer, not started: Kronecker as one seed type in that language; a tiny rule notation that compiles to the existing module, with seed types beyond the board. No code without his go-ahead.

---

## 6. Relation to Latent SEEDS, Open Closure, and Synesyn

- **Latent SEEDS** (Structured Encoding and Evaluative Dimensionality System) is the larger research programme: how latent possibility can be seeded, expanded into structured fields, selected or collapsed, and traced. STFX is one of its generative cores. Notes: `/workspace/oc/90_Open_Closure_in_Latent_SEEDS.md`, `/workspace/research/latent-os/`, the foundation Page below.
- **Open Closure** (`https://github.com/Metapunkt/Open_Closure`) is a research prototype for auditable decisions over explicit closures (role-masked routing, what was ignored, admissibility). The noughts-and-crosses package has an optional bridge (`stfx/oc_bridge.py`) that turns an STFX closure step into Open Closure `ClosureItem`s. STFX itself does not depend on Open Closure, torch, or numpy.
- **Synesyn** (`https://github.com/Metapunkt/Synesyn`, public; work goes through the fork `https://github.com/synes-bot/Synesyn_Testlab`) is the local-first platform. In the hub, STFX is three packages: `stfx_core` (the kernel above), `stfx_memory`, and `stfx_store`. ADR 0032 records the rename from `artrhythmetic_*`. Product code stays generic; no Metapunkt-specific content in product code.

Foundation Page (unchanged):  
https://cursor.com/canvas/store-8c421671-6c7b-487e-b760-285bc9a4a77a/23583dfe-7d97-444e-a9ca-9fde8a1c81a3

Research Catalogue exposition (Stochastic Dreams, Meta.Morf 2026):  
https://www.researchcatalogue.net/view/4351440/4351441

---

## 7. How to work with Ayodele

- Concise, direct replies.
- Read documents in full before giving a view; never speculate.
- First-principles thinking and internal consistency are the yardstick.
- Treat his musings as open thought experiments, not proposals. "Don't be in a hurry."
- Talk him through anything significant before it runs.
- No ADRs or code without his go-ahead.
- Credit Okediji's Artrithmetic wherever STFX appears.
- All GitHub work goes through the **synes-bot** account only, never his account (`arigbs`), and never ask him for tokens. `gh` on this box is logged in as synes-bot.
- Synesyn changes go only via synes-bot's fork, on feature branches, as stacked PRs. Ayodele merges. Never push to or merge into `Metapunkt/Synesyn`.
- Product code stays generic, with no Metapunkt specifics.
- Public Discord posts need his own word in the relevant chat. An agent's relayed approval never counts. Anya's Discord plans mention STFX only as context for public posts; they are not STFX source material.

---

## 8. Open threads and offers

- Kronecker as one seed type in an STFX language (offered; not started).
- A next harness test seeding with an Odù matrix and expanding by XNOR-Kronecker, checking Ìbejì at every generation: **done** as the standalone script above, not yet in `/workspace/stfx`.
- STFX as a DSL, and the Prolog discussion (summarised in §5; verbatim in the excerpts file).
- STFX's relation to Latent SEEDS / Open Closure / Synesyn (see §6).
- Suggested paper fix: replace the §4.1 `np.kron` snippet with E-B's function, after checking the PDF. Not started.
- Synesyn fork PR #6 (Okediji credit and naming cleanup) is **merged on the fork** (18 Nov 2026, 19:26 Europe/Oslo). It is **not** on upstream `Metapunkt/Synesyn` main (no matching upstream PR; upstream README Credits section still has no Okediji line). Local checkouts of Synesyn on this box are also stale relative to fork main (`b5c8b24`, 72 commits past the PR #6 merge). Do not silently open an upstream PR.

---

## 9. GitHub: no dedicated STFX repo

`gh` is logged in as synes-bot. Read-only listing on 27 Nov 2026 found **no repository named STFX** (or Artrhythmetic) under `synes-bot` or `Metapunkt`.

synes-bot: `anya-metapunkt` (private; Anya's persona and Discord relay, not STFX code), `Synesyn_Testlab` (public fork of Synesyn).

Metapunkt: `Synesyn` (public), `Open_Closure` (public), `lumur` (public), `FR-Foresight-Course` (private), `anya-openclaw-deployment` (private).

STFX code on GitHub lives **inside Synesyn** (`stfx_core`, `stfx_memory`, `stfx_store`, ADR 0032, `docs/implementation_docs/STFX_Memory_Capability_Spec.md`). The local noughts-and-crosses package `/workspace/stfx` is **not a git repo** and has no remote.

---

## 10. File map

Paths checked 27 Nov 2026. Many mtimes show 24 Nov 07:16, which is a box-restore timestamp, not necessarily the original write time. The thesis PDF copy in this folder retains its original mtime of 26 Oct 2026, 13:08 Europe/Oslo.

### This folder

- `/workspace/stfx-handoff/HANDOFF.md` — this brief.
- `/workspace/stfx-handoff/THREAD_EXCERPTS.md` — STFX-related messages, with a documented gap in Anya's own main-chat transcript.
- `/workspace/stfx-handoff/xnor_kron_ibeji.py` — copy of today's Ìbejì test.
- `/workspace/stfx-handoff/xnor_kron_ibeji.out.txt` — confirmed rerun output.
- `/workspace/stfx-handoff/Forward_Remembrance_Appendices.pdf` — copy of the May 2026 doctoral appendices PDF (2.4 MB), for checking §4.1 against the printed formulas.

### Canon (paper, review, original renders)

- `/workspace/thesis.txt` — `pdftotext` of the appendices (4,006 lines). Appendix E starts around line 2436; E-A 3288; E-B 3503; E-C 3853. Formulas and some §4.1 indentation were lost.
- `/workspace/stfx-handoff/Forward_Remembrance_Appendices.pdf` — the PDF to trust for formulas. Original attachment: `/cursor/stores/store-3534016e-d2c1-4ebd-97b7-843a39e36566/grok-bot/agents/b0ff27d0-dbcc-4d4a-b6ba-e2413f1107e2/attachments/01M5W1SCA5FKDM5BM1BGXVE5TX.pdf` (Anya's store; stfx_bot may not see that path).
- `/workspace/thesis_notes.md` — Anya's review of the white paper (E, E-A, E-B, E-C), including the XNOR / `np.kron` inconsistency, the Ìbejì theorem notes, the V2/V3 permutation finding, and a hedging list. Read in full before taking a view of the paper.
- `/workspace/art_check.py` — Anya's earlier checker: E-B XNOR vs main-paper `np.kron` (AND) vs `boolean_expand`+`np.kron`. Not a git repo file; standalone script.
- `/workspace/artrun/` — not a git repo. `runner.py` is E-B's validation runner (XNOR-Kronecker, three seeds, three iterations) plus the three rendered PNGs: `Artrhythmetic_Tapestry.png` (V1), `Artrhythmetic_Verification_2.png` (V2), `Artrhythmetic_Verification_3.png` (V3).

### Noughts-and-crosses test harness (not canon)

- `/workspace/stfx` — local package, **not a git repo**, no remote. README, `pyproject.toml`, `demo.py`, `demo_trace.json`, package `stfx/` (`board.py`, `rules.py`, `field.py`, `closure.py`, `audit.py`, `oc_bridge.py`, `__init__.py`), `tests/test_stfx.py`. Standard library only (the Open Closure bridge needs torch if used). Tests confirm 5,478 positions and 255,168 complete games under FORWARD rules.
- `/workspace/stfx.zip` — zip of that package (21,684 bytes).
- `/workspace/stfx-tests/` — not a git repo. Currently only `xnor_kron_ibeji.py` (today's Odù/XNOR/Ìbejì script).
- `/workspace/seed_recursion/` — not a git repo. Earlier visual/graph explorations of the noughts-and-crosses field (`games.py`, several `render_*.py`, many large PNGs, `final/`…`final4/` including later `stfx_v3_*` and `stfx_v4_*` renders and weave scripts). Precursor imagery, not the paper's Kronecker path.

### Open Closure

- `/workspace/oc` — git repo, remotes `origin https://github.com/Metapunkt/Open_Closure`, on `main` at `f9fbdc0` ("Refine public Open Closure docs"), clean working tree. Includes `90_Open_Closure_in_Latent_SEEDS.md`, `88b_Consolidated_Summary.md`, `closure_router/`, learning material, experiments, validation reports.
- `/workspace/oc_exp` — same remote and commit as `/workspace/oc`, but **dirty**: three `validation_reports/bse_*.md` files modified, and an extra `closure_router/synesyn_demo_out`. Treat `/workspace/oc` as the clean tree.
- `/workspace/readme.md` — a copy of the Open Closure README (same size as `/workspace/oc/README.md`), sitting at the workspace root; not a second project.

### Latent SEEDS, Research Catalogue, latent-os

- `/workspace/research/stochastic_dreams_rc.md` — captured Research Catalogue text for Stochastic Dreams (exposition https://www.researchcatalogue.net/view/4351440/4351441).
- `/workspace/rcp/` — not a git repo. Local HTML/text captures of Research Catalogue exposition pages (`index`, `about`, `built`, `ifa`, `ireti-okan`, `kernel`, `research`, `uwp`, `world`). `built.txt` and `ifa.txt` still describe the pattern system under the older name Artrhythmetic, credited to Okediji and extended with Kronecker products.
- `/workspace/research/latent-os/` — notes toward a Latent OS / foundation document: `agreed-consolidation.md` (Anya's 20 Nov replies; mentions that the work is close to what SynAxes and STFX already do), `thread-2.md`, `thread-2-analysis.md` (STFX as a possible scaling grammar for an Association layer), `perplexity-thread.md`, `round2-lumur_bot.md`.

### Synesyn (product STFX: kernel, memory, store)

- `/workspace/synesyn` — git repo, `origin https://github.com/Metapunkt/Synesyn`, `main` at `d1c5230` (0.1.0 initial public release). **Stale relative to current remotes.** Contains `services/synesyn_hub/app/stfx_core/` (XNOR-Kronecker kernel; see §2), `stfx_memory/`, `stfx_store/`, tests, `docs/architectural-decisions/0032-stfx-naming-for-kernel-memory-and-store.md` (accepted, dated 1 Nov 2026), `docs/implementation_docs/STFX_Memory_Capability_Spec.md`. Upstream README Credits section has no Okediji line yet.
- `/workspace/syn` — another checkout of `Metapunkt/Synesyn` at the same `d1c5230`.
- `/workspace/scensyn-main` — checkout of fork `synes-bot/Synesyn_Testlab` (upstream `Metapunkt/Synesyn`), detached at `d1c5230`, dirty (translation files and many LimboAI `.svg.import` files). Has the same STFX docs/packages.
- `/workspace/synesyn-test` — fork checkout, detached near older history (`69c364d` locally; GitHub fork main is now `b5c8b24`). Has remotes for both fork and upstream, including branch `origin/cursor/docs-stfx-credit-cleanup`.
- `/workspace/scensyn-pr` — fork checkout, detached at `dca6167`, dirty. Another working copy.
- `/workspace/review/Synesyn` — fork checkout, detached at `e7bc214`. Same remotes.

Prefer reading STFX kernel/docs from `/workspace/synesyn` or `/workspace/synesyn-test` as they stand, but if you need the merged Okediji-credit docs, fetch fork main (`synes-bot/Synesyn_Testlab`, commit `b5c8b24` as of this writing) rather than assuming a local tree is current. Do not push.

### Anya / Discord context only (not STFX source)

- `/workspace/plan.md` and `/workspace/anya-discord/plan/` (`content_plan_2026-11.md`, `posted.tsv`) plus `/workspace/anya-discord/drafts/`, `/workspace/discord/`, `/workspace/anya-repo-seed/discord/` — Metapunkt Discord content plans. STFX explainers were planned for `#forward_remembrance`, with the Okediji credit. Public posts still need Ayodele's own word.
- `synes-bot/anya-metapunkt` — Anya's persona/relay repo, not STFX code.

### Other workspace copies

Several further Synesyn trees exist (`/workspace/synesyn-test`, `/workspace/scensyn-pr`, `/workspace/review/Synesyn`, `/workspace/syn`) and repeat the same STFX packages. They are working copies at different commits, some dirty. Do not treat them as additional canons.

---

## 11. Transcript gap (please fill from Anya's session)

SearchTranscripts / ReadTranscript from this subagent **cannot read Anya's own main chat**. Passing Anya's agent id `b0ff27d0-dbcc-4d4a-b6ba-e2413f1107e2` resolves to this empty subagent session. Other teammates' chats (Synes-bot-dev, the bot now labelled stfx_bot) were readable.

Known important positions in Anya's chat, which Anya should re-read and append to `THREAD_EXCERPTS.md`:

- around 16–23 (26 Oct 2026: Open_Closure, Latent SEEDS, naming, "it goes beyond Ìbejì pairing", noughts and crosses as a latent seed)
- the 14 Nov 2026 renaming
- 358 (Synes-bot-dev / Anya on STFX as a nudge with a goal — also partly visible in Synes-bot-dev at later positions)
- 422–429 (STFX as a programming language, Prolog, "why can't it be both")
- 432–443 (Kronecker affordances, Ayodele's XNOR challenge and canon correction, the test run, V1/V2/V3)

`THREAD_EXCERPTS.md` already has verbatim: Ayodele's 27 Nov messages t102u–t105u and Anya's replies as supplied in the parent brief; the full programming-language answer as sent to rando; and Ayodele's Artrithmetic / Artrhythmetic correction in the Synes-bot-dev chat.
