Appendix A: Full Mathematical Derivations

Artrhythmetic: A Computational Framework for Yoruba Aesthetic Pattern Generation as derived from Moyo Okediji’s Artrithmetic system described in his book: Infinite Recursive Patterns

Ayodele Arigbabu & Perplexity AI — March 15, 2026

This appendix provides complete step-by-step mathematical derivations for all formal claims made in the main white paper. It is intended to ensure full transparency and replicability. Readers unfamiliar with tensor algebra are referred to Nielsen & Chuang (2010) for background on Kronecker products in the context of quantum systems, and to Eglash (1999) for fractal mathematics in African design contexts.

### A.1  Foundational Definitions

#### A.1.1  Binary Seed Vector

A seed vector S is a finite ordered sequence of binary digits drawn from Longe's (1998) Ifá-Hex coding of the 16 major Odù. Formally:

$$S = [s_1, s_2, \dots, s_n] \quad \text{where} \quad s_i \in \{0, 1\}$$

Each seed corresponds to one or more Odù signatures. For example, the first four major Odù from Longe's hexadecimal table are encoded as follows:

Ogbè     =  [0, 0, 0, 0]   (Hex 0x00)

Ọ̀yẹ̀kú   =  [1, 1, 1, 1]   (Hex 0xFF)

Ìwòrì    =  [1, 0, 0, 1]   (Hex 0x99)

Òdí      =  [0, 1, 1, 0]   (Hex 0x66)

#### A.1.2  Boolean Complementarity (Ìbejì Encoding)

Longe (1998) proves that complementary Odù pairs are related by the Boolean NOT operation. For example: Ogbè (0000) and Ọ̀yẹ̀kú (1111) satisfy the XOR identity:

$$0000 \oplus 1111 = 1111 \quad \text{(all ones — full complementarity confirmed)}$$

To encode this cosmological principle of twinning (Ìbejì) algorithmically, each bit in a seed vector is expanded into a complementary pair via the Boolean NOT operator:

Expansion Rule:

$$1 \rightarrow [1, 0] \quad \text{(bit followed by its complement)}$$

$$0 \rightarrow [0, 1] \quad \text{(bit followed by its complement)}$$

Applied to Ogbè [0, 0, 0, 0], the full expansion yields:

$$[0,0,0,0] \rightarrow [0,1, 0,1, 0,1, 0,1] \quad \text{(8-bit entangled state)}$$

Applied to the four-Odù seed matrix (Ogbè, Ọ̀yẹ̀kú, Ìwòrì, Òdí) arranged as a $4 \times 4$ matrix $M_0$:

Col:  0  1  2  3

Row 0:      0  0  0  0   (Ogbè)

Row 1:      1  1  1  1   (Ọ̀yẹ̀kú)

Row 2:      1  0  0  1   (Ìwòrì)

Row 3:      0  1  1  0   (Òdí)

This $4 \times 4$ matrix $M_0$ is the foundational seed for all Artrhythmetic expansions.

### A.2  The Kronecker Product: Definition and Mechanics

The Kronecker product (tensor product) is the central mathematical operation of Artrhythmetic. It was identified as the correct formalisation of Longe's "patronage" matrix structure, wherein major Odù (fathers) generate families of minor Odù (sons) through combination.

#### A.2.1  Formal Definition

For matrix A of size (m × n) and matrix B of size (p × q), the Kronecker product A \otimes B produces a matrix of size (m·p × n·q), defined as:

$$
A \otimes B = \begin{bmatrix}
a_{11}B & a_{12}B & \cdots & a_{1n}B \\
a_{21}B & a_{22}B & \cdots & a_{2n}B \\
\vdots & \vdots & \ddots & \vdots \\
a_{m1}B & a_{m2}B & \cdots & a_{mn}B
\end{bmatrix}
$$

Each scalar element $a_{ij}$ of A is replaced by the entire matrix B scaled by $a_{ij}$. In binary matrices (where $a_{ij}$ \otimes {0,1}), this simplifies to:

If $a_{ij}$ = 1:   block (i,j) = B     (seed matrix placed)

If $a_{ij}$ = 0:   block (i,j) = NOT B (inverted seed placed)

This binary rule is the Boolean Tensor Product used throughout Artrhythmetic and encodes Oyebisi's (2019) quantum entanglement principle: a 0 and a 1 are not merely absent/present but are complementary states of the same inseparable pair.

#### A.2.2  Worked Example: 2×2 Self-Multiplication

Let $M$ be the $2 \times 2$ identity-like seed:

$$
M = \begin{bmatrix}
1 & 0 \\
0 & 1
\end{bmatrix}
$$

Then $M \otimes M$ produces a $4 \times 4$ matrix:

$$
M \otimes M = \begin{bmatrix}
1 \cdot M & 0 \cdot M \\
0 \cdot M & 1 \cdot M
\end{bmatrix} = \begin{bmatrix}
1 & 0 & 0 & 1 \\
0 & 1 & 1 & 0 \\
0 & 1 & 1 & 0 \\
1 & 0 & 0 & 1
\end{bmatrix}
$$

Note: Where $a_{ij}$ = 0, NOT M is placed instead of 0·M = zero matrix, per the Boolean rule. The 4×4 result contains four structurally related sub-blocks — the fractal self-similarity emerging from a single recursive step.

#### A.2.3  Scaling to Longe's 16×16 Ifá Matrix

Starting from the $4 \times 4$ seed $M_0$ (containing the four primary Odù), one application of the Kronecker product produces the $16 \times 16$ Ifá matrix:

$$M_1 = M_0 \otimes M_0$$

* Dimensions: $(4 \times 4) \otimes (4 \times 4) = (16 \times 16)$
* Total elements: $256$ ($\equiv$ Longe's complete corpus of $256$ Odù)

In $M_1$, the main diagonal blocks correspond to Longe's 16 major Odù (the "fathers"). The off-diagonal blocks correspond to the 240 minor Odù, each inheriting the combined binary signature of its row and column parent Odù — exactly the "patronage" structure Longe (1998) describes.

### A.3  Recursive Expansion and Dimensional Scaling

The Artrhythmetic engine extends Longe's single-step matrix into an infinitely recursive system by applying the Kronecker product iteratively:

* $M_0 = 4 \times 4$ ($16$ elements) $\rightarrow$ Seed: 4 primary Odù
* $M_1 = 16 \times 16$ ($256$ elements) $\rightarrow$ Longe's complete Ifá matrix
* $M_2 = 64 \times 64$ ($4,096$ elements) $\rightarrow$ First post-classical expansion
* $M_3 = 256 \times 256$ ($65,536$ elements) $\rightarrow$ Okediji's "beyond 256" continuum
* $M_4 = 1024 \times 1024$ ($1,048,576$ elements)
* $M_d = 4^{d+1} \times 4^{d+1}$ (general formula for depth $d$)

This exponential scaling operationalises Okediji's (2026) philosophical claim that the Ifá system is not bounded by the classical 256-state limit but constitutes an "unbounded continuum" — the infinite O. What Okediji articulates as cosmology, the Kronecker recursion executes as computation.

### A.4  Formal Proofs of Three Core Theorems

Theorem 1: Self-Similarity

**Statement:** Each sub-block of $M_d$ at iteration depth $d$ is a scaled replica of $M_{d-1}$.

Proof:

By definition of the Kronecker product, $M_d = M_{d-1} \otimes M_0$. Each element $(i,j)$ of $M_{d-1}$ is replaced by either $M_0$ (if the element $= 1$) or $\text{NOT } M_0$ (if the element $= 0$). Therefore every $4 \times 4$ sub-block of $M_d$ is either $M_0$ or its bitwise complement — both of which are structurally identical in pattern geometry, differing only in polarity. The structure of $M_{d-1}$ is thus present at every scale of $M_d$. By induction over $d$, this self-similarity holds at every iteration depth.

Theorem 2: Complementarity Preservation (Ìbejì Theorem)

**Statement:** For every row $r_i$ in $M_d$, there exists a row $r_j$ such that $r_i \oplus r_j = [1, 1, \dots, 1]$.

Proof:

The Boolean expansion maps every bit $b$ to the pair $[b, \text{NOT } b]$. This ensures that for every row pattern $P$ generated from a seed, the bitwise complement $\text{NOT } P$ is also generated — produced by taking the complementary branch at every recursive step. The Kronecker product propagates this pairing: wherever $M_0$ appears in a block, $\text{NOT } M_0$ appears in the complementary block. By induction, for every row $r_i = P$ in $M_d$, there exists a row $r_j = \text{NOT } P$ such that $r_i \oplus r_j = [1, 1, \dots, 1]$.

$$0000 \oplus 1111 = 1111 \quad \text{(all ones — full complementarity confirmed)}$$

Theorem 3: Exponential Growth of Unique Patterns

**Statement:** The number of distinct row patterns in $M_d$ grows as $4^{d+1}$ after $d$ iterations of Kronecker self-multiplication on a $4 \times 4$ seed.

Proof:

Let the seed $M_0$ be a $4 \times 4$ matrix. After one Kronecker self-multiplication, $M_1 = M_0 \otimes M_0$ has dimensions $(4 \cdot 4) \times (4 \cdot 4) = 16 \times 16$.

$M_1 = M_0 \otimes M_0$ has dimensions $(4 \times 4) \otimes (4 \times 4) = 16 \times 16$

After d iterations:

$M_d$ has dimensions $4^{d+1} \times 4^{d+1}$.

Since each row is a distinct binary pattern generated deterministically from the seed and the Boolean complementarity rule ensures no two rows are identical (each is either a unique combination or the complement of another), the number of unique row patterns equals the number of rows = $4^{d+1}$.

Consequence: Classical Ifá (d=1) yields 16 rows; Longe's complete matrix (d=2) yields 256 rows; d=3 yields 1024 rows; d=4 yields 4096 rows — transcending classical 8-bit limits as Okediji (2026) predicts philosophically.

### A.5  Connection to Quantum Mechanical Formalism

Oyebisi (2019) draws an analogy between the ọ̀pẹ̀lẹ̀ divination chain and quantum mechanical principles. The Artrhythmetic mathematics provides a formal basis for this analogy.

#### A.5.1  Superposition

Before a specific row is extracted from $M_d$, the full matrix represents a superposition of all possible patterns. In quantum notation, if each row $r_i$ is a basis state $\lvert r_i\rangle$, the full matrix represents the equal superposition state:

$$\lvert\psi\rangle = \frac{1}{\sqrt{N}} \sum_{i=1}^N \lvert r_i\rangle \quad \text{where} \quad N = 4^{d+1} \text{ is the total number of rows}$$

Extracting row $i$ — the computational equivalent of the ọ̀pẹ̀lẹ̀ striking the ground — collapses this superposition to the single definite state $\lvert r_i\rangle$.

#### A.5.2  Entanglement

The Boolean complementarity pairing creates entangled bit pairs. For a pair (b, NOT b), the two-qubit state is:

$$\lvert\Phi^+\rangle = \frac{1}{\sqrt{2}}(\lvert0, 1\rangle + \lvert1, 0\rangle) \quad \text{— a maximally entangled Bell state}$$

Measuring one element of the pair instantly determines the other — exactly as Oyebisi (2019) describes the entanglement between the right and left legs of the ọ̀pẹ̀lẹ̀ chain, and as Longe (1998) proves algebraically through the XOR complementarity of Odù pairs.

* --

Appendix A of 3. See Appendix B for full source code and Appendix C for extended pattern analysis. All derivations are consistent with implementations in Appendix B and visual outputs in Appendix C.
