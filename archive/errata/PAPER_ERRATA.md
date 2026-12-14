# STFX white paper: errata (draft for Ayodele's review)

Prepared 27 Nov 2026 (Europe/Oslo, UTC+1). Nothing here has been applied to the paper or posted anywhere.

**Revision 3 (27 Nov 2026, 16:40 Europe/Oslo):** E6 checked against the archival dialogue record Ayodele sent as a Word file (*Artrithmetic → Artrhythmetic: Extended Thinking Traces, Verbatim Analytical Dialogue*; `source/whitepaper_source.docx`, re-extracted to `source/whitepaper_source.extracted.txt`).
- "P0123" or "T20.r3" is a paragraph or table row in that extraction.
- The record does not contain §3.1–3.3, so the formulas still can't be restored. It does show which operation was actually built and validated, and that is the E-B one (see E6, "Revision 3").
- Numbers were checked by `/workspace/stfx-tests/dialogue_record_checks.py` (output in `.out.txt`). Changes are listed under **Revision 3 changes** at the end.

**Revision 2 (27 Nov 2026, 15:40 Europe/Oslo):** checked against the source Markdown Ayodele emailed today, saved in `source/` (see `source/README.md`).
- "md l." means a line number in those files. WP = `Artrhythmetic White Paper.md`; A, B and C are the three appendix files.
- The source copy of WP is cut off at 32 KB, inside §7.1, which is past everything these errata cover.
- What changed is listed under **Revision 2 changes** at the end. In short: E6 is now explained, though not fixed; E4 gains the answer to the B.2 wording question; four small items are added; E1, E2, E3 and E5 are unchanged in substance.

STFX (Seed To Field Expansion, formerly Artrhythmetic) draws on **Moyo Okediji's *Artrithmetic***. Please keep that credit in any corrected text.

**Scope.** The canon is Appendix E and E-A, E-B and E-C of *Forward Remembrance — Appendices Volume*. The canonical operator is E-B `boolean_tensor_product` (E-A §A.2.1): a parent bit of 1 places the seed and a parent bit of 0 places NOT seed (the XNOR-Kronecker product).

**References.** "md l." is a line in the source Markdown (Revision 2). "PDF p." is the page index in `/workspace/stfx-handoff/Forward_Remembrance_Appendices.pdf` (72 pages). "l." is the line number in `/workspace/thesis.txt`. Formulas were read from page renders wherever the text extraction lost them.

**Verification.** Every number below was recomputed today by `/workspace/stfx-tests/paper_errata_checks.py`. Its output is in `paper_errata_checks.out.txt`. That script copies E-B's function verbatim and the §4.1 code with its indentation restored. It touches no repo. Section tags in the script output are given as [T1], [T2] and so on.

**Notation.** k = d + 1 is the number of seed copies in M_d. In the "±1 form", 0 becomes −1 and 1 becomes +1. In that form the E-B operator is exactly ordinary Kronecker multiplication ([K]: 300/300 random pairs). Each row of M_d is then a Kronecker product x₁⊗…⊗x_k of seed rows, and complementing a row means negating it.

**Lemma used below (standard).** For non-zero vectors, x₁⊗…⊗x_k = y₁⊗…⊗y_k exactly when y_t = c_t·x_t with ∏c_t = 1. For ±1 vectors each c_t is ±1.

---

## E1. Theorem 2 (Ìbejì Theorem) is false as stated. It holds exactly when the seed is complement-closed.

**Locations**
- E-A §A.4, PDF p.62, l.3437–3446; source A md l.145–153 (same wording)
- Main paper §3.2, PDF p.49, l.2804–2807; WP md l.289–291. The same claim appears there, with its formulas blank in both the PDF and the source.
- Restated in E-C §C.3 (E3) and §C.7 F2, and in main paper §4.3 Finding 3 (PDF p.55, l.3035–3041).

**Original (E-A, from the page render)**
> Statement: For every row rᵢ in M_d, there exists a row r_j such that rᵢ ⊕ r_j = [1, 1, …, 1].
>
> Proof: The Boolean expansion maps every bit b to the pair [b, NOT b]. This ensures that for every row pattern P generated from a seed, the bitwise complement NOT P is also generated — produced by taking the complementary branch at every recursive step. The Kronecker product propagates this pairing: wherever M₀ appears in a block, NOT M₀ appears in the complementary block. By induction, for every row rᵢ = P in M_d, there exists a row r_j = NOT P such that rᵢ ⊕ r_j = [1, 1, …, 1].

**Why it is wrong**
- **Counterexample.** V2 (Ìrosùn, Ọ̀wọ́nrín, Ọ̀bàrà, Ọ̀kànràn) contains the row 0111 but not 1000, so the statement already fails at d = 0. At d = 3 (256×256), V2 and V3 each have 146 unique rows, of which 16 have no complement [T2, C3]. The rhythmic family (Ògúndá, Ọ̀sá, Ìká, Òtúúrúpọ̀n) has no complementary pair at any depth: 256 unique rows and 0 pairs at d = 3 [T2].
- **The proof's mechanism is absent from the canon.** E-B never applies the [b, NOT b] expansion. *(Revision 2)* The expansion does not ensure twins even where it is used. A 2-bit seed expanded and reshaped to 2×2 has rows [b₁, NOT b₁] and [b₂, NOT b₂]. That matrix is complement-closed only when b₁ ≠ b₂. For the seeds 00 and 11 the 256×256 field has a single distinct row, with no twin, under either operator (`section3_reconstruction_checks.out.txt`). The step "wherever M₀ appears, NOT M₀ appears in the complementary block" shows that complemented *blocks* exist. It does not show that each *row* has its complement.

**Correct criterion, with proof.** Every row of M_d has its complement in M_d if and only if the seed's row set is closed under complement.
- *If.* Take a row x₁⊗…⊗x_k. Replace x₁ by its complement −x₁, which is a seed row by assumption. The result is −(x₁⊗…⊗x_k), the complement.
- *Only if.* Suppose seed row u has no complement in the seed. Consider the row u⊗…⊗u. By the lemma, any field row equal to its negation would have factors ±u with an odd number of minus signs, so some factor would have to be −u. But −u is not a seed row.
- *Numeric check.* 8,000 random (seed, depth) cases of mixed shapes gave 0 mismatches [T2]. 6,000 4×4 cases in `stfx_algebra_checks.py` also gave 0.

**Corrected text (E-A §A.4, ready to paste)**
> **Theorem 2: Complementarity Criterion (Ìbejì Theorem)**
>
> *Statement:* Let M_d be generated from the seed M₀ by the Boolean Tensor Product. Every row of M_d has its bitwise complement in M_d (for all rᵢ there is an r_j with rᵢ ⊕ r_j = [1, 1, …, 1]) **if and only if** every row of M₀ has its bitwise complement in M₀ (M₀ is *complement-closed*). The condition does not depend on d.
>
> *Proof:* Write bits as ±1 (0 → −1, 1 → +1). The Boolean Tensor Product then becomes the ordinary Kronecker product, so each row of M_d is x₁ ⊗ … ⊗ x_{d+1} for seed rows x_t, and its bitwise complement is its negation. If M₀ is complement-closed, replacing x₁ by its complement −x₁ gives the complementary row. Conversely, let u be a seed row whose complement is not in M₀. A Kronecker product of ±1 vectors determines its factors up to signs whose product is +1. So a row equal to −(u ⊗ … ⊗ u) would need some factor equal to −u, which is not available. Hence u ⊗ … ⊗ u has no twin. ∎
>
> *Consequence:* V1 (Ogbè, Ọ̀yẹ̀kú, Ìwòrì, Òdí) is complement-closed and is fully paired at every depth. V2 and V3 each contain one complementary pair and two unpaired rows, so they are never fully paired. Their share of paired unique rows rises 50% → 71% → 83% → 89% → 93% (d = 0…4) towards 100% without reaching it (E2).

**Main paper §3.2, Theorem 2 replacement (one line)**
> Theorem 2 (Complementarity Criterion): every row of M_d has its bitwise complement in M_d if and only if the seed M₀ is complement-closed (see Appendix E-A, Theorem 2).

---

## E2. Theorem 3 (Exponential Growth of Unique Patterns) is false. It counts rows, not distinct rows, and its "Consequence" line is off by one depth.

**Locations**
- E-A §A.4, PDF p.62, l.3451–3472; source A md l.155–171 (same wording, including the "Consequence" line)
- Main paper §3.2, PDF p.49, l.2809–2811; WP md l.293–295 ("$4^{d+1}$" is the only LaTeX in the main paper's source)
- Referenced by E-C §C.1 (PDF p.70, l.3864–3882; C md l.9–21) and C.7 F1 (C md l.89)

**Original (E-A, from the page render)**
> Statement: The number of distinct row patterns in M_d grows as 4^{d+1} after d iterations of Kronecker self-multiplication on a 4 × 4 seed.
>
> … Since each row is a distinct binary pattern generated deterministically from the seed and the Boolean complementarity rule ensures no two rows are identical (each is either a unique combination or the complement of another), the number of unique row patterns equals the number of rows = 4^{d+1}.
>
> Consequence: Classical Ifá (d=1) yields 16 rows; Longe's complete matrix (d=2) yields 256 rows; d=3 yields 1024 rows; d=4 yields 4096 rows — transcending classical 8-bit limits as Okediji (2026) predicts philosophically.

**Main paper version (PDF p.49):**
> Proof: Each iteration doubles the row/column dimensions. Starting from seed matrix, after d iterations we have 4^{d+1} rows.

**Why it is wrong**
1. **Distinct rows are far fewer than rows** [T3]. At d = 3 there are 256 rows, but V1 has 32 distinct rows, and V2 and V3 have 146 each. E-C's own table C.2 reports 32 and 146, which contradicts this theorem. The claim that "no two rows are identical" fails at d = 1 for V1: 16 rows, 8 of them distinct.
2. **The "Consequence" line contradicts the statement.** 4^{d+1} gives 16, 64, 256 and 1,024 rows for d = 1…4, not 16, 256, 1,024 and 4,096. The paper's own E-C §C.1 table (d=1 is 16×16, d=3 is 256×256) agrees with 4^{d+1}. The figure 256 for Longe's matrix counts the cells of the 16×16 matrix, not its rows.
3. **Wrong growth factor in the main paper.** Each iteration multiplies the side by 4, the seed side, not by 2 [T3: shapes 4, 16, 64, 256, 1024].

**Correct count, with proof.** Group the seed's distinct rows into classes up to complement:
- p classes in which both the row and its complement occur
- q classes in which only one of them occurs

Then M_d has the following, with k = d + 1:
- **unique rows = 2·((p+q)^k − q^k) + q^k**
- **rows without a twin = q^k**

*Proof:* By the lemma, a row is determined by its sequence of classes together with an overall sign. If the sequence contains a both-signs class, both overall signs occur. Otherwise only one occurs. There are (p+q)^k sequences in all and q^k without a both-signs class.

*Numeric check:* 4,500 random cases, 0 mismatches [T3].

| Seed | p | q | Unique rows | Unpaired | Values k = 1…5 |
|---|---|---|---|---|---|
| V1 | 2 | 0 | 2^{k+1} | 0 | 4, 8, 16, 32, 64 |
| V2, V3 | 1 | 2 | 2·3^k − 2^k | 2^k | 4, 14, 46, 146, 454 (16 unpaired at k = 4) |
| Rhythmic | 0 | 4 | 4^k | 4^k | 4, 16, 64, 256, 1,024 |

**Derived observation (worth Ayodele's attention).** For an n×n seed with distinct rows, the maximum n^{d+1} distinct rows is reached only when p = 0, that is, when no seed row has its complement. For d ≥ 1, full Ìbejì pairing and maximal pattern growth therefore exclude each other.

**Corrected text (E-A §A.4, ready to paste)**
> **Theorem 3: Growth of Rows and of Unique Patterns**
>
> *Statement:* For an n × n seed, M_d has n^{d+1} × n^{d+1} entries (4^{d+1} × 4^{d+1} for the 4 × 4 Odù seeds). Let p be the number of complementary pairs among the seed's distinct rows and q the number of seed rows whose complement is absent. Then the number of distinct rows of M_d is 2·((p+q)^{d+1} − q^{d+1}) + q^{d+1}, of which q^{d+1} have no complement. For d ≥ 1, the number of distinct rows equals the number of rows only when the seed rows are distinct and none has its complement (p = 0).
>
> *Proof:* Dimensions follow by induction from M_d = M_{d−1} ⊗ M₀. In the ±1 form each row is x₁ ⊗ … ⊗ x_{d+1} of seed rows, and two such products are equal exactly when their factors agree up to signs whose product is +1. So a row is fixed by its sequence of complement classes and an overall sign. Both signs occur exactly when the sequence contains a class with both members present. ∎
>
> *Consequence:* For the 4 × 4 seeds, M₁ is 16 × 16, M₂ is 64 × 64, M₃ is 256 × 256 and M₄ is 1,024 × 1,024. At d = 3, V1 has 32 distinct rows (all paired), V2 and V3 have 146 each (130 paired, 16 unpaired), and the rhythmic seed has 256 (none paired).

**Main paper §3.2, Theorem 3 replacement**
> Theorem 3 (Growth): after d iterations on an n × n seed the matrix has n^{d+1} rows; the number of *distinct* rows is 2((p+q)^{d+1} − q^{d+1}) + q^{d+1} (Appendix E-A, Theorem 3), which for d ≥ 1 equals n^{d+1} only for seeds with distinct rows and no complementary rows. Proof: each iteration multiplies each side by n (by 4 for the Odù seeds), not by 2.

---

## E3. E-C §C.3 marks Theorem 2 "YES ✓" for V2 and V3 at 146 rows and 65 pairs

**Locations**
- E-C §C.3, PDF pp.70–71, l.3899–3913 (table on p.71); C md l.33–43 (same table)
- Repeated in §C.7 F2, PDF p.72, l.3987; C md l.90

**Original**
> Theorem 2 (Appendix A) — the Ìbejì Theorem — states that for every row in a generated matrix, its bitwise complement also exists in the matrix. The following table confirms this holds for all three validations:
>
> | Validation | Total Unique Rows | Complementary Pairs Found | Theorem 2 Holds? |
> |---|---|---|---|
> | V1 | 32 | 16 | YES ✓ |
> | V2 | 146 | 65 | YES ✓ |
> | V3 | 146 | 65 | YES ✓ |
>
> This confirms that the Boolean expansion encoding correctly implements Longe's (1998) complementarity principle at scale: every Odù pattern exists alongside its twin, operationalising the Yoruba principle of Ìbejì across the full 256×256 matrix.

**C.7 F2**
> Theorem 2 (Ìbejì) is confirmed in all three matrices. Every row has its Boolean complement present.

**Why it is wrong.** The counts are correct, but the verdict does not follow from them. 65 pairs cover 130 rows, so 146 − 130 = 16 rows have no twin [C3]. For "every row has its twin", the pairs would have to number exactly half the unique rows (V1: 16 = 32 / 2). The numbers in the table itself show the claim fails for V2 and V3. The closing sentence also credits "the Boolean expansion encoding", which E-B does not use.

**Corrected text (ready to paste)**
> Theorem 2 (Appendix A, as corrected) states that every row of a generated matrix has its bitwise complement in the matrix exactly when the seed's rows are closed under complement. The table reports the 256 × 256 (d = 3) matrices.
>
> | Validation | Total Unique Rows | Complementary Pairs | Rows with Twin | Rows without Twin | Paired Share | Seed Complement-Closed? | Every Row Paired? |
> |---|---|---|---|---|---|---|---|
> | V1 | 32 | 16 | 32 | 0 | 100.0% | Yes | Yes |
> | V2 | 146 | 65 | 130 | 16 | 89.0% | No (0111, 1110 unpaired) | No |
> | V3 | 146 | 65 | 130 | 16 | 89.0% | No (0100, 0010 unpaired) | No |
>
> V1 realises Ìbejì fully at every depth. V2 and V3 each contain one complementary pair (Ìrosùn/Ọ̀wọ́nrín; Ọ̀ṣẹ́/Òfún) and two unpaired Odù, so expansion raises their paired share (50% → 71% → 83% → 89% → 93% for d = 0…4) without ever completing it. In general a partly paired seed with p pairs and q unpaired rows yields 2·3^{d+1} − 2^{d+1} unique rows (for p = 1, q = 2), of which 2^{d+1} remain unpaired.

**C.7 F2 replacement**
> Complementarity: Theorem 2 (Ìbejì) holds in full for V1 (every row paired). V2 and V3 are 89.0% paired at 256 × 256 (16 of 146 unique rows lack a twin), as predicted by their non-complement-closed seeds.

---

## E4. Main paper §4.1: the "exact 16×16" `np.kron` snippet is not the canonical operator. The `boolean_expand` path yields 216×216.

**Locations**
- Main paper §4.1, PDF pp.49–52, l.2823–2904 (snippet on p.52, l.2898–2904); WP md l.305–388 (snippet md l.382–388, docstring md l.336)
- Related: §3.1 Process (PDF p.48, l.2783–2788); the E-B §B.2 lead-in (PDF p.63, l.3534); the E-A §A.2.1 wording (PDF p.61, l.3359–3375)

**Original (exact 16×16 path, p.52)**
```python
# For exact 16×16 (256 Odù), use pre-shaped 4×4 seed
seed_4x4 = np.array([[0,0,0,0], [1,1,1,1], [1,0,0,1], [0,1,1,0]])
gen_1 = np.kron(seed_4x4, seed_4x4) # 16×16 matrix
print(f"Ifá matrix: {gen_1.shape}") # Output: (16, 16) - Longe's 256 Odù
```

**Original (`boolean_expand` path, pp.49–52)** The indentation is missing in the source Markdown too: there each statement is its own paragraph, WP md l.309–360. So the code was unformatted at source, not broken in PDF rendering. The only difference is that the source keeps the `# Step 1/2/3` comment markers, which the PDF shows as plain text.
```python
def boolean_expand(seed):
    """Expand each bit into [bit, NOT bit] pair"""
    ...
def artrhythmetic_matrix(seed, iterations):
    """... Returns: matrix: square binary matrix of dimension 2^(2^(iterations+1))"""
    expanded = boolean_expand(seed)
    size = int(np.ceil(np.sqrt(len(expanded))))
    padded = np.pad(expanded, (0, size**2 - len(expanded)))
    matrix = padded.reshape(size, size)
    result = matrix
    for i in range(iterations):
        result = np.kron(result, matrix) # tensor product: A \otimes A
    return result
...
# After boolean_expand: 32 bits
# Reshaped to 6×6 matrix (padded), then tensor-multiplied
ifa_matrix = artrhythmetic_matrix(seed_longe, iterations=2)
print(f"Matrix dimensions: {ifa_matrix.shape}") # Output: (varying based on padding)
```

**Why it is wrong** (all from [K])
1. **Plain `np.kron` on 0/1 is AND, not the canonical operator.** A parent bit of 0 gives a zero block, not NOT seed. For V1, `np.kron(seed_4x4, seed_4x4)` differs from E-B `boolean_tensor_product(seed_4x4, seed_4x4)` in 64 of 256 cells. Its density is 0.25 instead of 0.50, and it has 10 unique rows of which 6 have a twin, against E-B's 8 unique rows, all paired. Iterated to 256×256, the AND version gives:

   | Seed | Unique rows | With twin | Density |
   |---|---|---|---|
   | V1 | 82 | 10 | 0.0625 |
   | V2 | 256 | 0 | 0.153 |
   | V3 | 256 | 0 | 0.020 |

   None of these match E-B or E-C, so the main paper's validation snippet does not implement Ìbejì pairing.
2. **The `boolean_expand` path is a third operation, unused by E-B.** It expands seed_longe to 32 bits, pads with 4 zeros to a 6×6 matrix (which cuts across the Odù boundaries), and AND-Kroneckers that matrix. Two iterations give **216×216**, not 256×256. The docstring's "2^(2^(iterations+1))" would be 256. The 216×216 result has 125 unique rows, none with a twin, and density 0.088.
3. **"16×16 … Longe's 256 Odù" conflates 256 cells with 256 patterns.** A 16×16 matrix has 16 rows (see E2).
4. **The canon's operator is defined inconsistently.**
   - E-B §B.2 says the function "implements the Boolean Tensor Product described in Section 3.1" (B md l.31). **Resolved (Revision 2), see E6.** §3.1 (WP md l.259–281) never names the Boolean Tensor Product or the place-NOT-seed rule. Its surviving words and numbers describe Boolean expansion, reshaping to a square, then repeated Kronecker squaring of a 2×2 matrix. That is a different construction from E-B's. In the main paper the term first appears in §4.2 (WP md l.406, l.427: "Boolean tensor product applied recursively 3 times", 4×4 → 256×256), which does match E-B. The rule itself is defined only in Appendix A §A.2.1 (A md l.76–82).
   - E-A §A.2.1 presents the place-B / place-NOT-B rule as what the Kronecker product "simplifies to" on binary matrices. On {0,1} the Kronecker product places a zero block for a 0. The rule is the Kronecker product on {−1, +1}, written back in bits, which is XNOR-Kronecker [K].

**Corrected §4.1 text (ready to paste; replaces from "The implementation consists of three core functions" to the end of §4.1)**
> The implementation centres on one function, the Boolean Tensor Product (Appendix E-B, §B.2). Where a parent bit is 1 the seed is placed, and where it is 0 the bitwise complement of the seed is placed. Writing bits as ±1, this is exactly the Kronecker product, so it is associative and the order of expansion does not matter.
>
> ```python
> import numpy as np
>
> def boolean_tensor_product(matrix, seed):
>     """Place seed where the parent bit is 1 and NOT seed where it is 0."""
>     h, w = matrix.shape
>     sh, sw = seed.shape
>     new_matrix = np.zeros((h * sh, w * sw), dtype=int)
>     for i in range(h):
>         for j in range(w):
>             block = seed if matrix[i, j] == 1 else 1 - seed
>             new_matrix[i*sh:(i+1)*sh, j*sw:(j+1)*sw] = block
>     return new_matrix
>
> def expand(seed, depth):
>     """Apply the Boolean Tensor Product depth times: side = n**(depth+1)."""
>     m = seed
>     for _ in range(depth):
>         m = boolean_tensor_product(m, seed)
>     return m
>
> # Validation Example 1: the four primary Odù (Ogbè, Ọ̀yẹ̀kú, Ìwòrì, Òdí)
> seed_4x4 = np.array([[0,0,0,0], [1,1,1,1], [1,0,0,1], [0,1,1,0]])
> gen_1 = expand(seed_4x4, 1)
> print(gen_1.shape)   # (16, 16): 256 cells, 16 rows, 8 of them distinct
> ```
>
> Equivalently, `np.kron(2*A - 1, 2*B - 1)` computes the same product in ±1 form. A plain `np.kron` on 0/1 matrices does **not**, because it places a zero block for each 0.

**Note to add if the Boolean-expansion passage (§2.3 and §3.1) is kept**
> The [bit, NOT bit] expansion described in §2.3 was an earlier route to complementarity and is not used by the engine. Applied to the 16-bit primary seed it yields 32 bits, which must be zero-padded to 6 × 6; with ordinary Kronecker products this gives a 216 × 216 matrix whose rows have no complements. The engine instead builds complementarity into the product itself (Appendix E-B).

**E-B §B.2 lead-in fix (B md l.31; PDF p.63, l.3534):** change "described in Section 3.1 of the white paper" to "defined in Appendix E-A §A.2.1 and used in Section 4.2 of the white paper". This holds whether or not §3.1 is rewritten. If §3.1 is rewritten to the E-B construction, as proposed in E6, the original reference to §3.1 becomes correct.

**E-A §A.2.1 fix (A md l.76; PDF p.61):** replace "In binary matrices … this simplifies to:" with:
> In Artrhythmetic the binary entries are read as ±1 (0 → −1, 1 → +1), for which the Kronecker product becomes the following rule (with an ordinary 0/1 Kronecker product a 0 would instead place a zero block):

**Decision for Ayodele:** keep `boolean_expand` as a documented earlier route (the note above), or remove it from §4.1 entirely.

---

## E5. E-C (and main paper §4.3): V2 and V3 do not give distinct aesthetic families. The V3 field is the V2 field permuted, complemented when the number of seed copies is odd.

**Locations**
- Main paper §4.3 Finding 1, PDF p.55, l.3014–3023; WP md l.493–501
- E-C §C.4 Finding, PDF p.71, l.3930–3934; C md l.55
- E-C §C.6 Finding, PDF p.72, l.3976–3978; C md l.83
- E-C §C.7 F4 and F5, PDF p.72, l.3991–3993; C md l.92–93

**Original (E-C §C.6)**
> Finding: The three validation seeds were not selected arbitrarily. They were chosen specifically to represent Longe's three structural groups, and the visual outputs empirically confirm that each group produces a distinctly different aesthetic register.

**Original (E-C §C.4)**
> Seeds with grouped complementary pairs (V2) produce angular tension. Seeds with alternating patterns (V3, density 0.375) produce the tightest, most regular grid structures — directly analogous to the warp-and-weft counting logic of Àṣọ òkè strip-weaving.

**Original (main paper §4.3 Finding 1)**
> The three validations demonstrate that different Odù combinations produce distinctly different visual aesthetics: … Complementary pairs (Ìròsùn/Ọ̀wọ́nrín) → Angular, crystalline, geometric (Bògòlánfini-like); Alternating patterns (Ọ̀ṣẹ́/Òfún) → Woven, grid-like, textile (Àṣọ òkè-like). This proves the system is not generating random noise but deterministic aesthetic expressions of the seed matrix's mathematical properties.

**Why it is wrong**
- The V3 seed is the bitwise complement of the V2 seed with rows reordered (2,3,0,1) and columns reordered (2,0,3,1) [V3].
- In ±1 form, reordering rows and columns commutes with the Kronecker product: (PAQ)⊗(PBQ) = (P⊗P)(A⊗B)(Q⊗Q). Complementing each of the k factors multiplies the product by (−1)^k.
- So V3's field at depth d is V2's field with rows and columns reordered digit by digit, complemented when k = d + 1 is odd. Checked for d = 0…4: complemented at k = 1, 3, 5 and not at k = 2, 4 [V3].
- At d = 3 (k = 4) the two published 256×256 matrices contain identical rows and columns in a different order. That is why E-C finds identical counts (146 unique, 65 pairs) and identical density (0.5020).
- The seed densities 0.625 and 0.375 are complements of each other (1 − 0.625), and the complement cancels at even k.
- Whatever visual difference Figures 2 and 3 show comes from the ordering of rows and columns and from the palettes. It does not come from different pattern content or from distinct "Longe groups".

**Corrected text (E-C §C.6 Finding, ready to paste)**
> Finding: V2 and V3 are not structurally independent. The V3 seed (Òtúrá, Ìrẹtẹ̀, Ọ̀ṣẹ́, Òfún) is the bitwise complement of the V2 seed (Ìrosùn, Ọ̀wọ́nrín, Ọ̀bàrà, Ọ̀kànràn) with its rows and columns reordered. Because the Boolean Tensor Product commutes with such reorderings, and complementing every seed copy cancels in pairs, the V3 matrix at depth d is the V2 matrix with rows and columns reordered, complemented when d + 1 is odd. At d = 3 the two 256 × 256 matrices contain exactly the same rows and columns in a different order (same density, 146 unique rows, 65 complementary pairs). The differences between Figures 2 and 3 therefore come from the arrangement and the palette, not from different pattern content. V1 is genuinely distinct: it is the only one of the three seeds that is complement-closed.

**Matching edits**
- C.4: delete "Seeds with grouped complementary pairs (V2) produce angular tension. Seeds with alternating patterns (V3, density 0.375) produce …" or replace it with a cross-reference to the corrected C.6 finding.
- Main paper §4.3 Finding 1: replace the three-way list with "V1 (complement-closed) and V2/V3 (one complementary pair; V3 a reordered complement of V2) give two structurally distinct families, rendered in three palettes".
- C.7 F4 and F5: qualify them the same way.

**Decision for Ayodele:** the visual and aesthetic readings (Bògòlánfini versus Àṣọ òkè) are interpretive and his to keep, reframe or drop. The erratum only removes the claim that the two seeds produce different structure.

---

## E6. Main paper §3.1–§3.3: the formulas are missing from the source and from the dialogue record as well as the PDF. What survives defines a different construction from E-B. *(Rewritten in Revision 2; Revision 3 adds the dialogue record.)*

**Locations:** §3.1 Core Algorithm (PDF p.48, l.2774–2796; WP md l.259–281), §3.2 Theorems 1–3 (PDF p.49, l.2797–2811; WP md l.283–295), §3.3 (PDF p.49, l.2813–2818; WP md l.297–301).

**What the source shows (quoted exactly; the double spaces are in the source)**
> * Seed vector  where
> * Iteration depth
>
> 1. Boolean Expansion: Transform seed  into expanded vector  via complementary pairing:
> 2. Matrix Formation: Convert  into square matrix  (dimensions )
> 3. Tensor Iteration: Recursively apply Kronecker product:
> 4. Pattern Extraction: Each row of  represents a unique aesthetic pattern
>
> * :  (4 elements)
> * :  (16 elements)
> * :  (256 elements) — Ifá's complete matrix
> * :  (65,536 elements)
> * :  elements
>
> Theorem 1 (Self-Similarity): Each sub-block of  is a scaled replica of .
> Theorem 2 (Complementarity Preservation): For any row  in , there exists a complementary row  such that  XOR .
> Theorem 3 (Exponential Growth): The number of unique patterns grows as .
> Proof: Each iteration doubles the row/column dimensions. Starting from seed matrix, after d iterations we have $4^{d+1}$ rows.
>
> Longe's 16×16 Ifá matrix corresponds precisely to  in the Artrhythmetic system. Starting from a 2×2 seed:
>
> Each row of  corresponds to one of the 256 Odù.

**Finding: the formulas cannot be recovered from the source.**
- The PDF renders this Markdown faithfully. The gaps were already in the Markdown Ayodele sent.
- In the whole main-paper source the only LaTeX left is `$4^{d+1}$` (WP md l.295). The same inline-math gaps appear elsewhere in it: §2.2 (WP md l.134, l.146, l.160), §2.3 (l.176), §4.3 Finding 3 (l.517), and §5.1–5.3 (l.529, l.537, l.541–543).
- The three appendix files keep their LaTeX in full.
- So the math was dropped from the main paper's Markdown when that file was produced, before the PDF. I can't tell from the files how that happened.
- Restoring the exact formulas needs an earlier copy: the original dialogue or a draft made before export. **Revision 3:** the archival dialogue record does not have them either (next block). A pre-export draft of the main paper is now the only remaining place they could be.


**Revision 3: what the dialogue record says (quoted exactly; paragraph ids from `source/whitepaper_source.extracted.txt`)**

*The record has no §3.1 text.* I searched the whole extraction, including tables, the one footnote and the header and footer. It has no comments, endnotes, text boxes or equation objects.
- None of these appear: "seed vector", "Boolean Expansion", "expanded vector", "Matrix Formation", "square matrix", "Pattern Extraction", "dimensional scaling", "2×2 seed".
- Theorems 1–3 are never stated. The only theorem mentions are "Exact match to `NOT M₂` (Theorem 1 ✓)" in T20.r2–r4 and "a tighter, falsifiable confirmation of Theorem 1 (geometric self-similarity preserved under polarity inversion)" in T21.r1.
- **So the §3.1–3.3 formulas cannot be recovered from the record.**

*What the record does specify.* Part I is the verbatim thread and Part II is the synthesis.

1. **The 1D rule is "bit → [bit, NOT bit]".** This is the origin of §3.1 step 1 and of §4.1's `boolean_expand`.
   > "The Rule: Every time you pick up a "bead" (a bit), you concatenate it with its mirror twin (`NOT` bead) to weave the next row. / If the bead is `1`, it becomes `[1, 0]`. / If the bead is `0`, it becomes `[0, 1]`." (P0227–P0229)

   It is applied **recursively** to the whole string ("We apply this rule recursively to the entire string", P0231; code in T13.r1, `next_thread.append(mark)` / `next_thread.append(mirror_mark)`). That is the Thue–Morse morphism (P0237), and it gives lengths 4, 8, 16, 32 [L1]. §3.1, by contrast, applies the expansion once and then reshapes to a square, and nothing in the record describes that step.
2. **The 2D step is called the "Kronecker Product (Tensor Multiplication)", and Part I never states the cell rule.**
   > "If you wanted to recreate the literal layouts seen in the book (matrices of symbols), you would upgrade this 1D string replacement into a 2D Kronecker Product." (P0241)

   > "The Rule: We use the Kronecker Product (Tensor Multiplication) instead of string concatenation. If you multiply a 4 × 2 Odù by itself, it generates a 16 × 4 fractal matrix. The "pixels" of the new grid are identical to the parent Odù." (P0265)

   Part I has no code for the 2D step and never says "AND", "np.kron" or "place NOT seed under 0". Ọrun is handled "by using negative tensor products (multiplying the matrix by -1)" (P0276), which is not NOT on 0/1 bits. The bit convention in force is "Single Mark … = `1`", "Double Mark … = `0`" (P0222–P0223).
3. **The rule that was built and validated is E-B's (parent 0 places NOT seed).** Part II says so, though it names the rule "XOR Kronecker".
   > "three 4 × 4 binary seed matrices drawn directly from Longe's 1983 hexadecimal Odù encodings were expanded recursively via Boolean Tensor Product (XOR Kronecker expansion) across 3 iterations to 256 × 256 grids (65,536 cells)" (P0403)

   > "because the top-left entry `(0,0)` of every seed matrix is `0`, the Boolean Tensor Product places the bitwise complement (`NOT M₂`) in that block under the Ìbejì complementarity rule. Testing against `NOT M₂` confirmed a 100% exact match across all three runs" (T21.r1)

   Checked [K4]: for V1, V2 and V3, the top-left 64×64 block of M₃ equals NOT M₂ (all True) and does not equal M₂ (all False). Under plain AND a 0 parent places a zero block, so that block would be all zeros, not NOT M₂.

   On the name: E-B's rule equals the cellwise **XNOR** in 200 of 200 random cases and NOT(cellwise XOR) in 200 of 200. It matches ordinary `np.kron` (AND) in 0 of 200 [K3]. "XOR Kronecker" is the complement of the canonical operator, so "XNOR-Kronecker" or "Boolean Tensor Product" is the correct name.
4. **Iteration multiplies by the seed (linear). The record never squares.**
   > "crossing a 2 × 4 matrix of Ogbè with a 2 × 4 matrix of Ìwòrì), you generate a 4 × 16 grid, then an 8 × 64 grid" (P0242)

   This is linear: 4×16 then 8×64, where squaring would give 16×256 [K1]. In P0403, "3 iterations to 256 × 256" from a 4×4 seed is also linear (sides 16, 64, 256; squaring gives 16, 256, 65,536) [K2]. Longe's matrix is "multiply a 4 × 4 matrix by another 4 × 4 matrix, you get a 16 × 16 matrix" (P0388), a single step, which both readings share.
   - No 2×2 seed appears anywhere in the record.
   - Neither do the element counts 4 / 16 / 256 / 65,536 / 2^(2^(d+1)) that §3.1 and the §4.1 docstring rely on.

**Revision 3 verdict on E6**
- **Recoverable?** No. The dialogue never stated the §3.1–3.3 formulas.
- **Which operation does the record specify?**
  - In Part I: the 1D rule b → [b, NOT b], applied recursively. The 2D "Kronecker product" is named but its 0/1 cell rule is not given.
  - In Part II, which describes what was run: the E-B rule, with NOT seed under 0. The record mislabels it "XOR". It is XNOR.
  - **Iteration:** multiply by the seed (linear), never squaring.
- **What this means for §3.1:**
  - The squaring and the 2×2 expand-and-reshape seed have no source in the record. They appear to have been introduced when the main paper was drafted. That is an inference from their absence, not a recovered fact.
  - The record supports the proposed replacement below, which follows E-B. Decision (a) is now backed by the record as well as by the canon.

**What the surviving text does determine** (an inference from the words and numbers, not a recovered formula):

| Evidence (source line) | What it fixes |
|---|---|
| §3.1 steps 1–3 (md l.270–272): expand → square matrix → "Recursively apply Kronecker product" | The same pipeline as the §4.1 code (`boolean_expand` → pad/reshape → `np.kron`, md l.309–360) |
| §3.1 element counts 4, 16, 256, 65,536, … (md l.277–281) | A 2×2 matrix **squared** at each step, M_{t+1} = M_t ⊗ M_t (sides 2, 4, 16, 256). Linear iteration by a 2×2 seed gives 4, 16, 64, 256. E-B's 4×4 linear iteration gives 16, 256, 4,096, 65,536 |
| §4.1 docstring "dimension 2^(2^(iterations+1))" (md l.336) | Exactly the element count of a squared 2×2 matrix: 4, 16, 256, 65,536, … |
| §3.3 "Starting from a 2×2 seed" with the 16×16 Ifá matrix (md l.299) | 2 → 4 → 16 after two squarings |
| §5.3 "256 … 65,536 … over 4 billion patterns" (md l.541) | 16², 256², 65,536² cells under further squaring |
| A 2-bit seed expanded gives 4 bits = a 2×2 matrix | Fits steps 1–2 with no padding. The 2×2 "identity-like" seed of E-A §A.2.2 is the expansion of [1, 0] |
| §2.2 "each element … is replaced by the entire matrix scaled by" (md l.134, l.160) | The main paper's own definition of the Kronecker product is the ordinary one (a 0 places a zero block). The NOT-seed rule appears only in Appendix A §A.2.1 |

Two statements inside the main paper contradict this reading:
- §2.2's "4 elements → 16 → 64 → 256" (md l.148) describes linear growth.
- Theorem 3's "doubles … 4^{d+1} rows" (md l.295) mixes a 2×2 growth factor with a 4×4 count.

**Does §3.1 agree with E-B `boolean_tensor_product`? No, on two definite counts and probably a third.** Checked in `/workspace/stfx-tests/section3_reconstruction_checks.py` (output in `.out.txt`).
1. **Seed.** §3.1 builds the matrix by expanding and reshaping a vector. E-B takes the 4×4 Odù matrix directly.
2. **Iteration.** §3.1 squares, so the side is 2^{2^t}. E-B multiplies by the seed at every step: M_d = M_{d−1} ⊗ M₀, side 4^{d+1}.
3. **Cell rule (probable, since the formula is lost).** §3.1 says "Kronecker product", which §2.2 defines as ordinary multiplication (AND on 0/1). E-B places NOT seed under a 0.

**Numeric checks**
- With E-B's rule, squaring only re-indexes depth. For V1, V2 and V3, squaring once equals E-B at d = 1, and squaring twice equals E-B at d = 3 (all True), because the product is associative.
- With plain Kronecker (AND), squaring never equals E-B (all False).
- For the four expanded 2-bit seeds at 256×256:
  - Under AND, no row of any field has a twin (density 0.004).
  - Under E-B's rule, seeds 01 and 10 are fully paired (2 unique rows, both paired) and 00 and 11 are not (1 unique row).
- So §3.1 as worded does not give Ìbejì even for its own seeds. With E-B's rule it gives Ìbejì exactly when the reshaped matrix is complement-closed, as corrected Theorem 2 says.

**Proposed replacement for §3.1–§3.3 (ready to paste; it makes the main paper match E-B, which is the canon)**
> **3.1 The Artrhythmetic Engine: Core Algorithm**
>
> *Input:* a seed matrix M₀ ∈ {0,1}^{n×n} whose rows are Odù signatures (for the validations, n = 4: four 4-bit Odù), and an iteration depth d ≥ 0.
>
> *Process:*
> 1. **Boolean Tensor Product.** For binary matrices A (m × m′) and B (p × p′), A ⊠ B is the (mp × m′p′) block matrix whose block (i, j) is B where a_{ij} = 1 and NOT B where a_{ij} = 0 (Appendix A §A.2.1). Writing bits as ±1 (0 → −1, 1 → +1), A ⊠ B is exactly the Kronecker product A ⊗ B; the operation is therefore associative.
> 2. **Tensor Iteration.** M_d = M_{d−1} ⊠ M₀, so M_d is the (d+1)-fold product M₀ ⊠ M₀ ⊠ … ⊠ M₀.
> 3. **Pattern Extraction.** Each row of M_d is a pattern; its rows are the (d+1)-fold products of seed rows.
>
> *Dimensional Scaling (n = 4):* M₀: 4 × 4 (16 elements); M₁: 16 × 16 (256 elements); M₂: 64 × 64 (4,096); M₃: 256 × 256 (65,536); M_d: 4^{d+1} × 4^{d+1} (16^{d+1} elements).
>
> **3.2 Mathematical Properties** (proofs in Appendix A §A.4, as corrected)
>
> Theorem 1 (Self-Similarity): M_d is a 4 × 4 grid of blocks, each equal to M_{d−1} or its bitwise complement, according to the corresponding bit of M₀.
>
> Theorem 2 (Complementarity Criterion, Ìbejì): every row of M_d has its bitwise complement in M_d if and only if the rows of M₀ are closed under complement.
>
> Theorem 3 (Growth): M_d has n^{d+1} rows; the number of distinct rows is 2((p+q)^{d+1} − q^{d+1}) + q^{d+1}, where p counts complementary pairs among the seed's distinct rows and q the seed rows without a complement.
>
> **3.3 Connection to Longe's Ifá Matrix**
>
> One iteration of a 4 × 4 seed of four principal Odù gives the 16 × 16 matrix M₁, whose 256 cells are indexed, like Longe's table, by an ordered pair of parent positions. M₁ is a 16 × 16 matrix of single bits, not a table of 256 eight-bit Odù; the correspondence with Longe's patronage structure is one of indexing (row parent × column parent), not of identity.

**Decision for Ayodele:**
- (a) Adopt the replacement above, which makes the main paper's framework the E-B construction, the canon.
- (b) Or keep the original Boolean-expansion-and-squaring framework as a documented earlier route (see the E4 note). **Revision 3:** the dialogue record does not contain those formulas, and it never squares, so (b) would need a pre-export draft of the main paper. Without one, the formulas would have to be reconstructed, not restored.
- The §3.3 wording is my proposal. The point it rests on is in `thesis_notes.md` §2.2–3.3: a 16×16 bit matrix is not Longe's table of 256 Odù.

## E7. Appendix E §2.1: Algorithm 1 is not a faithful implementation of Okediji's procedure. *(Added 27 Nov 2026, Revision 4.)*

**Text.** §2.1 is headed "Initial Exploration: Faithful Implementation of Okediji's Proposal" and presents Algorithm 1 (seed [2, 1, 2], cyclic neighbour sums, mod 10: [3,3,4] → [6,7,7] → [13,14,13] → [3,4,3] → [7,7,6]). The abstract calls it "Okediji's base-10 addition concept".

**Check.** The arithmetic is correct. But Okediji's own procedure (photographed pp. 36–41, Méjì/Mẹ́ta pp. 257–276) is beading: for each line, the mark count in each column plus the line number, summed, then concatenated as digits and totalled. The addends have distinct roles (mark counts vs line number); there are no neighbour sums, no fixed three-entry list and no mod 10. Algorithm 1 does not appear on any page we have. Ayodele's independent Perplexity check (email, 27 Nov 2026 20:43) reached the same conclusion.

**Fix.** Rename §2.1 "Initial Exploration: A Base-10 Experiment Inspired by Okediji" and describe Algorithm 1 as the project's own first computational reading and point of departure, not a reproduction. Its rejection (no binary opposition, linear rather than fractal scaling) then concerns that reading, not Okediji's procedure. Optionally cite his beading as his actual method, and adjust the abstract's "Okediji's base-10 addition concept" to match. See OKEDIJI_READING_AND_POLARITY.md.

## Smaller consequential items (verified; not in the original list)

**C.7 F3** (PDF p.72, l.3989)
- Says "top-left sub-blocks are identical to independently generated d=2 matrices". §C.5 itself, correctly, says they are the *complement* [T1: True].
- Fix: "…are the bitwise complements of the independently generated d = 2 matrices (each seed's top-left bit is 0), as Theorem 1 predicts."

**Theorem 1 wording** (E-A p.62 and main paper p.49)
- "scaled replica" should read "an exact copy or its bitwise complement". The proof already says this. Verified for all four families, d = 1…3 [T1].

**Main paper §4.3 Finding 3** (PDF p.55, l.3035–3041)
- "In every generated matrix, complementary row pairs exist … This confirms the Boolean expansion successfully encoded Ìbejì" is true only as *existence of some pair*, and E-B does not use Boolean expansion.
- Fix: point to the corrected Theorem 2.

**New in Revision 2 (from the source Markdown; each is also in the PDF unless stated otherwise)**
- **Inconsistent Longe group labels for Ìrosùn/Ọ̀wọ́nrín.** E-B §B.5's code comment calls them "Longe's Group II pairwise complementary pair" (B md l.190; PDF l.3691). E-C §C.6 puts them in Group III, with Ọ̀ṣẹ́/Òfún as Group II (C md l.79–81; PDF l.3969–3972). One of the two is wrong. I have not checked which against Longe's Table 6.
  - **Revision 3:** the dialogue record does not mention Longe's groups or Table 6, so it can't settle this.
  - Its definition of reflexivity is "some Odù are palindromic or self-reflexive, meaning their "mirror image" is themselves (e.g., Òdí `0110` and Ìwòrì `1001`)" (P0382). Under that definition the bits make the C.6 labels hard to sustain [G1]:
    - Ọ̀ṣẹ́ 0101 and Òfún 1010 are not palindromes, yet C.6 calls them "self-reflexive".
    - For both Ìròsùn/Ọ̀wọ́nrín (0011/1100) and Ọ̀ṣẹ́/Òfún, reversal equals complement, so the bits do not separate C.6's Group II from its Group III.
    - Ogbè/Ọ̀yẹ̀kú are complements *of each other*, as P0381 says: "exact mirror opposites of each other". C.6's "each is its own complement" is wrong.
  - Longe's Table 6 is still needed to fix the labels.
  - **Revision 5 (27 Nov 2026, Table 6 photographed by Ayodele from Longe, *Ifá Divination and Computer Science*): resolved.** Table 6 columns are + (OR), ⊕ (XOR), & (AND), Complementarity, Pairwise reflexive, Self reflexive, Group. Its groups:
    - **Group I** (complementary; each member self-reflexive, i.e. a palindrome; not pairwise reflexive): Ogbè/Ọ̀yẹ̀kú (0000/1111) **and** Ìwòrì/Òdí (1001/0110).
    - **Group II** (complementary and pairwise reflexive, i.e. one reversed is the other; not self-reflexive): Ìrosùn/Ọ̀wọ́nrín (0011/1100) **and** Ọ̀ṣẹ́/Òfún (0101/1010).
    - **Group III** (not complementary; pairwise reflexive): Ọ̀bàrà/Ọ̀kànràn (0111/1110), Ògúndá/Ọ̀sá (0001/1000), Ìká/Òtúúrúpọ̀n (1011/1101), Òtúrá/Ìrẹtẹ̀ (0100/0010).
    - Every row's bits check against these definitions.
    - So E-B §B.5 (Ìrosùn/Ọ̀wọ́nrín = Group II) is right, and E-C §C.6 is wrong in four places: Group I omits Ìwòrì/Òdí and says "each is its own complement" (they are each other's complement and each its own mirror); Ọ̀ṣẹ́/Òfún are called self-reflexive (they are pairwise reflexive); Ìrosùn/Ọ̀wọ́nrín are put in Group III; and Group III is described as "complementary", contradicting its own label.
    - **Consequence for the C.6 Finding (corrected in Revision 6).** The seeds are four consecutive principal Odù (E-B §§B.4–B.6): V1 = Odù 1–4 (both Group I pairs), V2 = Odù 5–8 (Ìrosùn/Ọ̀wọ́nrín, Group II, plus Ọ̀bàrà/Ọ̀kànràn, Group III), V3 = Odù 13–16 (Òtúrá/Ìrẹtẹ̀, Group III, plus Ọ̀ṣẹ́/Òfún, Group II). So V2 and V3 each mix Groups II and III, and no seed is Group III alone. "Chosen to represent Longe's three groups" is false. V2/V3 sameness is E5, not group membership. The Group III-only test (Ọ̀bàrà/Ọ̀kànràn + Ìká/Òtúúrúpọ̀n) is in /workspace/stfx-tests/group3/: 256 unique rows, 0 paired, density 0.53125, not a rearrangement of V1–V3.
    - **Revision 6 (27 Nov 2026, 21:55 CET, Europe/Oslo).** A paste-ready rewrite of §C.6, folding in a Group III validation at depth 3, is in `C6_REWRITE_DRAFT.md`. The official Group III seed is Ọ̀bàrà, Ọ̀kànràn, Ìká and Òtúúrúpọ̀n (the named pair plus an independent Group III pair, so the 4×4 is not complement-closed). At *d* = 3 it has 256 unique rows, none paired, density 0.53125, and is not a permutation or complement of V1, V2 or V3. A Group III pair is not complementary, so a four-row seed that does not also include the pair of their complements is not complement-closed and, by the corrected Theorem 2, is not fully paired. (If the complements *are* included — Ọ̀bàrà/Ọ̀kànràn with Ògúndá/Ọ̀sá — the seed is complement-closed and fully paired, with V1-like counts, but is still not a rearrangement of V1–V3.) Script and figures: `/workspace/stfx-tests/group3/`. The paper itself is unchanged.
    - **Revision 7 (27 Nov 2026, 23:26 CET, Europe/Oslo).** The §C.6 draft in `C6_REWRITE_DRAFT.md` was revised after review. V2 and V3 are equivalent under the E5 row-and-column permutation; they do not have the same 146 unique rows in a different order (the row-tuple sets are disjoint). The featured seed is named “a Group III-only test seed.” G3C is in the main section as the complement-closed Group III control. Field-level checks (`field_equivalence_check.py`) show that G3C is not equivalent to V1 under row permutation, column permutation or whole-field complement (16 versus 31 distinct columns; different row-weight multisets), and that the featured seed is not equivalent to G3A (density 0.53125 versus 0.5000; different row-weight multisets). Distinct-row count already separates the featured seed from V1 and from V2/V3. The paper itself is unchanged.
    - **Revision 8 (27 Nov 2026, 23:38 CET, Europe/Oslo).** Second-review wording in `C6_REWRITE_DRAFT.md`: row-set disjointness is a reported check, not a consequence of column permutation; the featured seed is a targeted comparison, not a “sharpest contrast”; G3C ≠ V1 is established by the distinct-column count alone (16 versus 31); polarity is an observation about panel (a). The Finding is unchanged. The paper itself is unchanged.
  - **Longe's hex matrix ("The Ifá Matrix and Ifá Families").** Each principal Odù has a hex digit (Ogbè 0, Ọ̀yẹ̀kú F, Ìwòrì 9, Òdí 6, Ìrosùn 3, Ọ̀wọ́nrín C, Ọ̀bàrà 7, Ọ̀kànràn E, Ògúndá 1, Ọ̀sá 8, Ìká B, Òtúúrúpọ̀n D, Òtúrá 4, Ìrẹtẹ̀ 2, Ọ̀ṣẹ́ 5, Òfún A), matching Table 6's codes, and each of the 256 cells is the two digits side by side (e.g. Ọ̀yẹ̀kú row, Ogbè column = F0). The matrix is indexing by concatenation, one byte per Odù, not a matrix product. That supports the proposed §3.3 wording (correspondence of indexing, not identity) and corrects the record's "multiply a 4 × 4 matrix by another 4 × 4 matrix" (P0388).
- **"XOR Kronecker" naming (Revision 3; affects the record, not the paper).**
  - The dialogue record's synthesis calls the operator "XOR Kronecker expansion" (P0403) and "Kronecker/XOR tensor iterations" (P0400). The canonical rule is cellwise **XNOR** [K3].
  - The paper and appendix sources don't use "XOR Kronecker" as far as I can find (searched for "XOR"). They use "XOR" only for the complement test (0000 XOR 1111 = 1111, WP md l.68, l.176; A md l.29), and that use is correct.
  - So nothing in the paper needs changing. If any part of the record's Part II is reused, write "XNOR-Kronecker" or "Boolean Tensor Product".
- **Longe 1983 vs 1998 (Revision 3; not an error).**
  - The record's verified reference is "Longe, O. (1998). Ifá divination and computer science [Inaugural lecture, University of Ibadan, December 22, 1983]. University of Ibadan." (P0413). That matches the paper (l.3251).
  - Its prose uses "1983" for the lecture (P0013 "Longe (1983/1998)", P0371–P0391) and "Longe (1998)" for the citation (P0398).
  - The paper uses the same scheme ("In his 1983 inaugural lecture … Longe (1998)", l.2534). It's consistent, so no change is needed.
  - One caution: the record's page-locator audit (T22) covers only Okediji p. 9 and Oyebisi pp. 106–107. E-B's "Longe (1998) Table, p.27" (B md l.143) and C.6's "Table 6" are **not** among the audited locators.
- **E-A §A.2.1 typo.** "(where $a_{ij}$ \otimes {0,1})" should read "(where $a_{ij}$ ∈ {0,1})" (A md l.76; it appears literally on PDF p.61).
- **E-A §A.5.2 Bell-state label.** The source formula is "$\lvert\Phi^+\rangle = \frac{1}{\sqrt{2}}(\lvert0, 1\rangle + \lvert1, 0\rangle)$" (A md l.189). That state is conventionally named |Ψ⁺⟩; |Φ⁺⟩ is (|00⟩ + |11⟩)/√2. Rename it to |Ψ⁺⟩. The separate point stands (thesis_notes): the code represents a deterministic pair (b, NOT b), which is classically correlated, not this superposition.
- **E-B §B.8 notes are complete in the source and cut off at the right margin in the PDF** (PDF p.69, l.3835–3843; B md l.331–340). The source note 4 adds "Memory requirements scale as O(16^(d+1))". That is correct: it is the number of elements of M_d. To fix the PDF, re-render with wrapped lines.
- **Presentation only.** The appendix source files are titled "Appendix A/B/C" and carry the subtitle "Artrhythmetic: A Computational Framework for Yoruba Aesthetic Pattern Generation as derived from Moyo Okediji's Artrithmetic system described in his book: Infinite Recursive Patterns" (A, B, C md l.3). The PDF renames them E-A/E-B/E-C and drops the subtitle, but cross-references inside them still say "Appendix A/B/C". The main source has the "Ayodele Arigbabu" and "NTNU" lines (WP md l.3–5) that the PDF's E title block omits. Figure image paths (WP md l.425, l.455, l.485) are in the source only. Yoruba diacritics are intact in the source; the spaced "Ọ̀ yẹ̀kú" forms are artefacts of PDF text extraction.

## Not checked (flagged, not asserted)

- **E-C §C.6 Longe group labels.** Examples: Ogbè/Ọ̀yẹ̀kú "each is its own complement"; Ọ̀ṣẹ́/Òfún as Group II. Ogbè and Ọ̀yẹ̀kú are complements *of each other*, but I have not checked the labels against Longe's Table 6.
- **The rhythmic family is not in the paper.** It comes from Synesyn's lexicon (Ògúndá 0001, Ọ̀sá 1000, Ìká 1101, Òtúúrúpọ̀n 1011) and is used here only as a test seed.

---

## Revision 2 changes (27 Nov 2026, from the emailed source Markdown)

Word-level diff of the source against `thesis.txt`: `/workspace/stfx-tests/source_vs_pdf_diff.py` (output in `.out.txt`).
- **WP:** 98.3% identical. The differences are the title and author lines, image links, the one `$4^{d+1}$`, spacing around diacritics, and the truncation.
- **A:** the differences are only the LaTeX that `pdftotext` dropped. The PDF pages render it.
- **B:** 96.9% identical. The difference is the §B.8 lines that the PDF cuts off.
- **C:** 98.4% identical. The difference is the subtitle.
- No wording, code, table or number in any theorem differs between the source and the PDF.

Effect on each erratum:
- **E1 (Theorem 2):** unchanged in substance. Source lines added. A new point strengthens it: Boolean expansion does not guarantee twins even for 2-bit seeds.
- **E2 (Theorem 3):** unchanged. The source has the same statement and the same off-by-one-depth "Consequence" line.
- **E3 (C.3 "YES ✓"):** unchanged. The source table is identical.
- **E4 (§4.1):** substance unchanged. The source confirms that the code was unindented at source, not lost in rendering. The B.2 "implements §3.1" question is answered: §3.1 describes a different construction (see E6), and the corrected wording is updated.
- **E5 (V2/V3):** unchanged. Source lines added.
- **E6 (§3.1–3.3 blanks):** rewritten. The formulas are absent from the source too, so they can't be restored from it. The surviving text defines Boolean expansion, reshaping to 2×2, then repeated Kronecker squaring, which differs from E-B in seed, iteration and (probably) cell rule; checked numerically. A full replacement for §3.1–3.3 is proposed.
- **Smaller items:** four added (the Group II/III label clash, the A.2.1 `\otimes` typo, the A.5.2 Bell-state label, the B.8 truncation in the PDF) plus presentation notes.

## Revision 3 changes (27 Nov 2026, from the dialogue record)

Source: `source/whitepaper_source.docx`, re-extracted with paragraphs, tables, lists, code runs and notes by `/workspace/stfx-tests/extract_docx.py` into `source/whitepaper_source.extracted.txt`. It has 425 paragraphs and 22 tables, 1 footnote, no comments, no endnotes and no equation objects. Checks are in `/workspace/stfx-tests/dialogue_record_checks.py` (tags [O1]–[G1]).
- **E6:** the record does not contain §3.1–3.3, so the formulas are still not recoverable. The record shows what was actually run:
  - in Part I, the 1D rule b → [b, NOT b] applied recursively;
  - in Part II, the E-B NOT-under-0 rule (T21.r1), mislabelled "XOR";
  - linear iteration throughout (P0242, P0403), never squaring and never a 2×2 seed.

  The replacement text is unchanged. Option (b) now needs a pre-export draft.
- **Smaller items:**
  - The Group II/III item gains the record's reflexivity definition and a bit-level check. It is still unresolved without Longe's Table 6.
  - New: a note on the "XOR Kronecker" name. It is in the record only; the paper needs no change.
  - New: Longe 1983 and 1998 are consistent, but the Table 6 and p. 27 locators were not part of the record's citation audit.
- **E1–E5:** no change. The record restates V1–V3 as all passing Theorem 1 (T20), which is consistent with E1–E5 because Theorem 1 holds for every seed. It never claims that Theorem 2 holds for V2 or V3.

## Revision 4 changes (27 Nov 2026, evening)

- Added E7: Algorithm 1 (§2.1) is an inspired experiment, not a faithful implementation of Okediji's beading.

## Revision 5 changes (27 Nov 2026, Longe's Table 6 and hex matrix)

- Resolved the Group II/III label clash from Table 6; E-C §C.6 corrected in four places; the C.6 "three groups" Finding is false (V2 and V3 are both Group II).
- Longe's matrix is concatenation of two hex codes, supporting the §3.3 wording.

## Revision 6 changes (27 Nov 2026, 21:55 CET, Europe/Oslo — Group III validation and §C.6 rewrite)

- Draft rewrite of E-C §C.6 around Longe's three groups, with the Group III validation folded in: `C6_REWRITE_DRAFT.md`. The rewrite does not claim that shared Group II membership causes the V2/V3 sameness; that identity remains E5.
- Validation (notes and scratch only; no kernel or repo changes): `/workspace/stfx-tests/group3/group3_validation.py`, output in `group3_validation.out.txt`. Official G3 seed: Ọ̀bàrà, Ọ̀kànràn, Ìká, Òtúúrúpọ̀n. At depth 3: 256 unique rows, 0 paired, density 0.53125; genuinely different from V1–V3. Comparison figure: `comparison_v1_v2_v3_group3.png`.

## Revision 7 changes (27 Nov 2026, 23:26 CET, Europe/Oslo — field-level equivalence and §C.6 wording)

- Updated the paste-ready rewrite in `C6_REWRITE_DRAFT.md` after review. V2 and V3 are described as equivalent under the E5 row-and-column permutation (complemented when *d* + 1 is odd); the stronger claim of literal row-set equality is withdrawn. At depth 3 the two 146-row sets are disjoint, and V3 is not a row permutation of V2 alone.
- The featured seed is called “a Group III-only test seed” (Ọ̀bàrà, Ọ̀kànràn, Ìká, Òtúúrúpọ̀n), chosen because it keeps V2's Ọ̀bàrà/Ọ̀kànràn pair and replaces the Group II pair. G3A (Odù 9–12) is noted as the consecutive-quartet follow-up. G3C is in the main section as the key control: all four rows are Group III, the quartet is complement-closed, and the field has 32 distinct rows, all paired.
- Field-level checks (notes only): `/workspace/stfx-tests/group3/field_equivalence_check.py`, output in `field_equivalence_check.out.txt`. G3C is not equivalent to V1 under row permutation, column permutation or whole-field complement (first invariant: distinct-column count, 31 versus 16; row-weight multisets also differ). The featured seed is not equivalent to G3A (first invariant: number of ones / density; row-weight multisets also differ). Distinct-row count already separates the featured seed (256) from V1 (32) and V2/V3 (146). The paper, kernel and repo are unchanged.

## Revision 8 changes (27 Nov 2026, 23:38 CET, Europe/Oslo)

- Second-review wording in `C6_REWRITE_DRAFT.md`: row-set disjointness is a reported check, not a consequence of column permutation; the featured seed is a targeted comparison, not a “sharpest contrast”; G3C ≠ V1 is established by the distinct-column count alone (16 versus 31); polarity is an observation about panel (a). The Finding is unchanged. The paper itself is unchanged.

## Revision 9 changes (27 Nov 2026, 23:48 CET, Europe/Oslo)

- The approved §C.6 paste (with Figure C.1, `figures/c6_group_comparison.png`) is in a revised copy of Appendix E-C; the original source Markdown is unchanged: `Artrhythmetic_Appendix_C_Pattern_Analysis_C6rev.md`, `.docx` and `.pdf` in `/workspace/stfx-notes/`.

## Revision 10 changes (27 Nov 2026, 23:59 CET, Europe/Oslo)

- Remaining E-C slips outside §C.6 (E2/C.1 and F1, E3/C.3 and F2, E5/C.4 and F4–F5, C.7 F3, C.5 Theorem 1 wording and M₃) are applied only in the revised copies `Artrhythmetic_Appendix_C_Pattern_Analysis_C6rev.md`, `.docx` and `.pdf`; the approved §C.6 Finding and the original source Markdown are unchanged.

## Revision 11 changes (28 Nov 2026, 00:15 CET, Europe/Oslo)

- Revised E-C copies only (`Artrhythmetic_Appendix_C_Pattern_Analysis_C6rev.md`, `.docx`, `.pdf`): C.5 drops the informal “Ìbejì encoding” for Theorem 1’s block-complement rule; inflated claims in the appendix intro and C.7 closer (and a short hype scan) are restated as what was checked and what held or failed; running header is “Revised copy”; Markdown title is Appendix E-C; d=3 paired share is 89.04% throughout, with rounding stated for the depth path. The approved §C.6 Finding and the C.4 textile table are unchanged (a C.4 table revision is proposed, not applied). Original source Markdown unchanged.
