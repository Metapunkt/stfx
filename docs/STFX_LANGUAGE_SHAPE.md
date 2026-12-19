# STFX as a language: shape of the thing (living doc)

STFX (Seed To Field Expansion) draws on Moyo Okediji's *Artrithmetic*. This credit stays wherever STFX appears.

Status: open thought experiment, not a proposal. No code or ADRs without Ayodele's go-ahead.
Started 27 Nov 2026 (Europe/Oslo). Last updated 14 Dec 2026 (section 12 and decisions log).

## 1. Canon and premise
- Canon is the doctoral white paper: Appendix E, E-A, E-B and E-C (XNOR-Kronecker with Ìbejì pairing).
- The noughts-and-crosses package is only a test harness, not canon. It now lives in [Metapunkt/stfx-studies](https://github.com/Metapunkt/stfx-studies).
- Core statement: "The system operates from a seed, a compact initial state, which expands into a field of possible outcomes based on its declared rules."

## 2. Verdict so far (27 Nov)
- The operator alone does not justify a language. In ±1 form, XNOR-Kronecker is ordinary Kronecker multiplication (verified).
- STFX earns the name "language" as a small declarative notation for the whole cycle: seed, declared rules, field, closure, and a kept trace of exclusions.
- It's a focused research instrument, not a general-purpose language. It can sit on a logic engine and still be its own thing (from the Prolog discussion).

## 3. Affordances
Internal:
- Ground truth for Latent SEEDS. Declared rules supply admissibility, which Open Closure can't infer from content alone.
- Laws checkable before running. Ìbejì holds exactly when every seed row's complement is in the seed.
- Connects Synesyn's kernel, which generates the field, to the store, which keeps the traces.
- Goes beyond pairing. Okediji's triple is a three-column seed shape, already expressible, and needs no new operator. A three-valued (mod 3) version that closes into triplets remains our own generalisation, held until after the first notation pass. See `OKEDIJI_READING_AND_POLARITY.md`.
- Notation as artistic material.
- Polarity (a field or its mirror) as a setting independent of direction (outward generation or an inward reading).

Wider:
- Reproducible pattern and textile recipes.
- Teaching. Odù seeds, Hadamard matrices and Thue–Morse belong to one family.
- Weakest case: auditable decision-making, which logic programming with provenance already covers.

## 4. The script as the artwork (27 Nov)
- An art piece can be shared as an STFX script. Expansion is deterministic, so the script regenerates the exact field, like a score or a LeWitt instruction.
- The script can also carry its exclusions and trace, so a viewer can check what was made, what was ruled out and why.
- Open decision: do rendering choices (colour, scale, material) live in the script or stay with the artist?

## 5. Tractability of an endlessly expanding field (27 Nov)
- Never materialise the field. The script is the compressed field; compute only what is viewed or queried.
- Canonical operator: in ±1 form, cell (i, j) of a field built from k seed factors (paper depth d = k − 1) is the product of k seed entries, one chosen by each base-4 digit of i and j. That is O(k) per cell. Render as tiles by zoom, like a map.
- Ìbejì and density are known from the seed alone. Density is (1 + m^k)/2, where m is the seed's mean in ±1 form and k the number of seed copies.
- Keep the exclusion rules, not the excluded branches. Replay any branch's trace on demand. Store the script, the closure choices and the traces of paths taken.
- Hard case: history-dependent branching rules, like the harness. There, closing is search: lazy expansion, pruning by exclusion rules, depth caps, and merging recurring positions, with fixpoint handling for remembrance loops. A script declares its search budget as part of the work.

## 6. Architecture (27 Nov)
- The script is a standalone text file belonging to the work, independent of Synesyn.
- It is compiled against a published operator specification, not one kernel's code, so scripts stay valid if the kernel changes and an independent checker can be built.
- Three layers:
  1. The notation and its specification.
  2. A reference compiler or interpreter that validates the script (seed validity, Ìbejì law) and lowers it to operator calls.
  3. The Synesyn hub kernel (`stfx_core`) as the reference engine.
- Prerequisite: fix the kernel's verification. At the moment `complementarity_verified = pairs > 0` (kernel.py lines 93–94).

## 7. Prerequisites and known errors to fix first
- Paper: Theorems 2 and 3 (PDF p.62), the §4.1 `np.kron` snippet, E-C's "YES ✓" with 65 pairs out of 146 rows, and V2 being V3 reordered.
- Kernel: the Ìbejì "verified" flag (`pairs > 0`) marks the transitional and alternating seeds (89% pairing) as verified. Correction 27 Nov: the rhythmic seed was already reported false; only a ScenSyn doc example showed it as true. Local fix on branch `fix/stfx-ibeji-verification` (not pushed).

## 8. Verified findings
Script: `/workspace/stfx-tests/stfx_algebra_checks.py`, with output in `.out.txt`.
- ±1 equivalence and associativity.
- Density formula (1 + m^k)/2.
- Ìbejì holds exactly when the seed is complement-closed.
- V2/V3 have 2·3^k − 2^k unique rows, of which 2^k never get a twin. Pairing reaches 93% at 1024×1024 and approaches 100% without reaching it (the earlier "levels off at 89%" was wrong).
- Three-valued version: the forward law holds; the converse fails in 13 of 3,000 cases. This is our generalisation, not a reading of Okediji.

Okediji's pages (27 Nov, evening), checked in `okediji_bead_checks.py`; reading in `OKEDIJI_READING_AND_POLARITY.md`:
- His triple is three columns of single and double marks. Majors have identical columns; Hybrids can differ. No third value appears.
- Printed beads and totals on the pages in hand all check, except entry 276, where the printed beads for lines 3–4 and the total 55625 do not match the figure (the figure totals 64524).
- In ±1 encoding, his minus sign (Ọrun / Ibeji-Twinning) is the same operation as the canon's Ìbejì complement: a mirror at every scale, not a change of depth.

## 9. Open questions
- Okediji's triple is now read as seed shape; the mod-3 version remains our own work, held until after the first notation pass.
- Inward (negative) depth, as a thought experiment distinct from polarity: lineage, latent opening, and especially seed recovery. See `OKEDIJI_READING_AND_POLARITY.md` §5. A parallel with the Closure Map is noted, for later, in `CLOSURE_MAP_CONNECTION.md`.
- Whether his bead totals belong in the notation as an optional reading.
- Rendering in the script, or with the artist?
- Concrete syntax, and how it connects to mathematical notation as artistic material.
- Which seed types come after Kronecker matrices (graphs, symbols, latent vectors)?
- How closure chosen live is authored and attributed in the log (person, model, external event).

## 10. Closure choices and trace (27 Nov, accepted)
- Closure choices are authored decisions, so they go in the `.stfx` script.
- The trace is engine output in a standard format (e.g. JSON). It is never hand-edited, can always be regenerated, and records a fingerprint (hash) of the exact script that produced it.
- Rationale: the script stays short and authored; the trace stays verifiable and can be checked by an independent engine; drift between the two is detectable.
- Live closure is resolved by the declaration plus log model in section 11.

## 11. Live updates: declaration plus append-only log (27 Nov, agreed in principle)
- Regular updates are the normal case, not static pieces (Ayodele).
- The `.stfx` file is the declaration: seed, rules, fixed closure choices.
- Live choices (person, model, external event) are appended to a log, with source, time and the state they applied to. Entries are never edited; corrections supersede earlier entries.
- Current state = replay of the declaration plus the log up to an entry. Each entry fingerprints everything before it.
- Model choices are logged as the choice made, so replay stays deterministic.
- Branching: two lineages can continue from the same entry.
- Optional checkpoints (snapshots) speed up replay but never replace the log.
- Proposed: the log is a separate file alongside the `.stfx` declaration; its first entry fingerprints the exact declaration. Share both, or bundle them.
- Decided (Ayodele, 27 Nov): the log uses standard JSON (JSON Lines, `.jsonl`). `.stfxl` only if a later need for something special arises.

## 12. Latent space: frame and filter (14 Dec, agreed)
- STFX cannot describe latent geometry itself. It is a **frame** when reading latent space and a **filter** when writing back.
- **Frame (reading):** a self-similar square grid with base-4 hierarchical addresses. Operations: Ìbejì twin (negation; in Gaussian latents the antipode z / −z), seed-level rotation, reflection and transpose, and moving up and down levels.
- **Filter (writing):** a field used as a mask gates, sign-flips or blends latents cell by cell. A depth-2 field is 64×64, the spatial size of an SD1.x latent (4 × 64 × 64).
- **The projection is the cartography.** It maps latent points to grid cells and decides what the map shows. STFX does not supply it; choosing it is an artistic and research decision. The map is not the territory: a partial map is enough if the projection is chosen deliberately and its losses are stated.
- Polarity (mirror, negation) stays distinct from direction (outward generation versus inward depth).
- The map is generated the way STFX works (seed, XNOR-Kronecker to depth d, Ìbejì twinning, seed symmetries, depth), not on the model of any existing node pack. Design proposal: LATENT_MAP_MODULE_DESIGN.md. Notes only; no code without Ayodele's go-ahead.
- **Module name (settled 14 Dec 2026):** STFX Mapper. This replaces the earlier working titles ("latent map module", "latent mapper") and the suggested candidates stfx_graticule, stfx_atlas, stfx_ona, stfx_sieve and stfx_meridian. Where the module lives is still open.

### 12.1 How a seed relates to latent data, in plain words (14 Dec 2026)
**Short version.** Imagine the plane divided into sixteen squares, like a window with panes. The seed is just a label on each pane, plus or minus. A point falls in one pane and receives that pane's label. A different seed puts different labels on the same panes.

**Fuller version.** Your images become dots on a flat sheet through encoding and PCA. That sheet is divided into a four-by-four grid of squares. The seed is just a label on each square, plus or minus. A dot landing in a plus square gets tagged plus; a dot in a minus square gets tagged minus. Which seed you use changes which squares are plus and which are minus, so the same dots get tagged differently. You're not discovering the seed in the data. You're choosing the labelling and checking that the dots obey it.

## Terminology
- Depth follows the paper and kernel: depth d means d + 1 seed factors (V1 at depth 3 is 256×256). k denotes the number of factors.
- Design proposals for open items: `DESIGN_PROPOSALS.md` (27 Nov), examples in `examples/`.

## 13. Decisions log
- 27 Nov: one file type, `.stfx`, for scripts; no double extensions.
- 27 Nov: authored closure choices live in the script; the trace is engine output that fingerprints its script.
- 27 Nov: live updates are the normal case; a separate append-only log in JSON Lines (`.jsonl`) sits alongside the `.stfx` declaration and fingerprints it. `.stfxl` only if a special need arises.
- 27 Nov, evening: Okediji's notation is semiotic, not mathematical arithmetic; we do not use his derivations wholesale. The Kronecker formalism is our reading of the recursion he alludes to. His triple is a column-count (seed shape); the mod-3 operator is dropped as a reading of his work. Polarity (mirror / minus sign / complement) is not direction (outward generation vs inward depth); they are independent settings. Sideways orientation on the Ọrun pages indicates negation only. Inward depth remains an open thought experiment. Details in `OKEDIJI_READING_AND_POLARITY.md`.
- 14 Dec: frame/filter framing for latent space preserved (section 12). STFX is a frame when reading latent space and a filter when writing back; the projection from latent points to grid cells is the cartography and is not supplied by STFX. A latent-map module is to be designed as an STFX field (seed, expansion, Ìbejì twins, seed symmetries, depth), not modelled on an existing node pack. Design draft only: LATENT_MAP_MODULE_DESIGN.md.
- 14 Dec: the latent-space mapping module is named **STFX Mapper**, replacing the working titles and the candidates stfx_graticule, stfx_atlas, stfx_ona, stfx_sieve and stfx_meridian.
