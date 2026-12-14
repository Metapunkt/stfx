# White paper §3.1–§3.3: canon-aligned revision (27 Nov 2026)

Revised copy of the proposed replacement in PAPER_ERRATA.md E6. It aligns the main paper's §3.1–§3.3 with Appendix E-B (the canon): the Boolean Tensor Product, linear tensor iteration M_d = M_{d−1} ⊠ M₀, and the 0 → −1 / 1 → +1 mapping under which XNOR-Kronecker is the ordinary Kronecker product. The original white paper is not modified. Credit: Moyo Okediji's *Artrithmetic*.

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
