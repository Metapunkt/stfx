## Appendix B: Full Source Code with Documentation

Artrhythmetic: A Computational Framework for Yoruba Aesthetic Pattern Generation as derived from Moyo Okediji’s Artrithmetic system described in his book: Infinite Recursive Patterns

Ayodele Arigbabu & Perplexity AI — March 15, 2026

This appendix contains the complete, fully documented Python source code for the Artrhythmetic engine and all three validation examples. The code is self-contained and reproducible. Running the scripts in order will regenerate all three validation images (Figures 1–3) from the main white paper. All code was executed on March 15, 2026 in a Python 3.x environment.

Dependencies: numpy, matplotlib. Install via:

pip install numpy matplotlib

## B.1  Environment and Dependencies

```python

# ============================================================
# Artrhythmetic Engine — Environment Setup
# Python 3.x | numpy >= 1.21 | matplotlib >= 3.4
# ============================================================

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap


```

## B.2  Core Engine: Boolean Tensor Product Function

This is the central algorithmic function. It implements the Boolean Tensor Product described in Section 3.1 of the white paper and formalised in Appendix A. The function takes a binary matrix and a seed matrix, and applies the Kronecker product with Boolean complementarity: where the parent element is 1, the seed is placed; where it is 0, the bitwise inverse of the seed is placed. This encodes Longe's (1998) complementarity theorem and Oyebisi's (2019) quantum entanglement principle simultaneously.

```python

def boolean_tensor_product(matrix, seed):
	"""
	Apply one step of the Boolean Tensor Product (Kronecker expansion).

	This is the core operation of the Artrhythmetic engine. It implements
	Longe's (1998) complementarity principle at the algorithmic level:
	  - Where parent element = 1: place the seed matrix (reflexivity)
	  - Where parent element = 0: place the inverted seed (complementarity)

	This encodes the Yoruba principle of Ibèji (sacred twinning): every
	pattern carries its complement within the same structural fabric.

	Parameters:
	-----------
	matrix : np.ndarray (binary, dtype=int)
		The current generation matrix to be expanded.
		At iteration 0, this is the seed itself.

	seed : np.ndarray (binary, dtype=int)
		The 4x4 Odu seed matrix drawn from Longe's (1998)
		hexadecimal Ifa code table.

	Returns:
	--------
	new_matrix : np.ndarray (binary, dtype=int)
		Expanded matrix of dimensions
		(matrix.shape[0] * seed.shape[0],
		 matrix.shape[1] * seed.shape[1])
	"""
	h, w = matrix.shape
	sh, sw = seed.shape
	new_matrix = np.zeros((h * sh, w * sw), dtype=int)

	for i in range(h):
		for j in range(w):
			if matrix[i, j] == 1:
				# Reflexivity: place the exact seed (Odu preserved)
				new_matrix[i*sh:(i+1)*sh, j*sw:(j+1)*sw] = seed
			else:
				# Complementarity: place the inverted seed (Ibèji twin)
				new_matrix[i*sh:(i+1)*sh, j*sw:(j+1)*sw] = 1 - seed

	return new_matrix


```

## B.3  Rendering Function

This function renders a binary matrix as a high-resolution PNG image using a culturally appropriate two-colour palette. The palette is passed as a parameter so that different Yoruba textile traditions (Adire, Bogolànfini, Aso-Oke) can be represented without modifying the core logic.

```python

def render_tapestry(matrix, palette, bg_color, filename, dpi=300):
	"""
	Render an Artrhythmetic binary matrix as a visual tapestry image.

	Maps the binary values of the matrix to a two-colour palette
	drawn from Yoruba textile traditions, then saves as PNG.

	Parameters:
	-----------
	matrix : np.ndarray (binary)
		The Artrhythmetic matrix to render (output of
		boolean_tensor_product after N iterations).

	palette : list of two hex colour strings
		[colour_for_0, colour_for_1]
		Examples:
		  Adire:       ['#11182b', '#f2eee9']  (Indigo, Cream)
		  Bogolànfini: ['#3b2f2f', '#e9c496']  (Charcoal, Terracotta)
		  Aso-Oke:     ['#8b0000', '#ffd700']  (Crimson, Gold)

	bg_color : str
		Hex background colour for the figure canvas.

	filename : str
		Output filename (e.g., 'Artrhythmetic_Tapestry.png').

	dpi : int
		Resolution of output image. Default 300 (print quality).
	"""
	cmap = ListedColormap(palette)
	fig, ax = plt.subplots(figsize=(10, 10), facecolor=bg_color)
	ax.imshow(matrix, cmap=cmap, interpolation='nearest')
	ax.axis('off')
	plt.tight_layout(pad=0)
	plt.savefig(filename, dpi=dpi, bbox_inches='tight',
	            facecolor=bg_color)
	plt.close()
	print(f"Saved: {filename}  |  Matrix shape: {matrix.shape}")


```

## B.4  Validation 1 — Primary Quaternary (Odù 1–4)

Seed: The first four major Odù from Longe's (1998) hexadecimal table. Ogbè (0000), Ọ̀yẹ̀kú (1111), Ìwòrì (1001), Òdí (0110). These represent the foundational poles of the Ifá system: total closure, total openness, and the two palindromic reflexive states. Palette: Àdìrẹ (traditional indigo-resist-dye cloth). Output: Figure 1 — Artrhythmetic_Tapestry.png

```python

# ============================================================
# VALIDATION 1: Primary Quaternary — Odu 1-4
# Seed: Ogbe, Oyeku, Iwori, Odi
# Palette: Adire (Indigo / Cream)
# Output: Figure 1 — Artrhythmetic_Tapestry.png
# ============================================================

# Seed matrix: 4 primary Odu from Longe (1998) Table, p.27
# Each row is the 4-bit Ifa-Hex signature of one major Odu
seed_v1 = np.array([
	[0, 0, 0, 0],   # Row 1: Ogbe  — Hex 0x00 — "Life"
	[1, 1, 1, 1],   # Row 2: Oyeku — Hex 0xFF — "Death"
	[1, 0, 0, 1],   # Row 3: Iwori — Hex 0x99 — "Impetus"
	[0, 1, 1, 0]    # Row 4: Odi   — Hex 0x66 — "Containment"
])

# Recursive Boolean Tensor Product: 3 iterations
# Gen 0:  4x4   (seed)
# Gen 1: 16x16  (Longe's complete Ifa matrix — 256 Odu)
# Gen 2: 64x64  (first post-classical expansion)
# Gen 3: 256x256 (Okediji's "beyond-256" continuum)
tapestry_v1 = seed_v1
for iteration in range(3):
	tapestry_v1 = boolean_tensor_product(tapestry_v1, seed_v1)

# Render in Adire palette
# Colour rationale: deep indigo (#11182b) is the traditional
# colour of Yoruba resist-dyed adire cloth. Cream (#f2eee9)
# represents undyed cotton — the binary opposition of cloth and void.
render_tapestry(
	matrix=tapestry_v1,
	palette=['#11182b', '#f2eee9'],   # [0=Indigo, 1=Cream]
	bg_color='#eaddcf',
	filename='Artrhythmetic_Tapestry.png'
)


```

## B.5  Validation 2 — Transitional Set (Odù 5–8)

Seed: Odù 5–8: Ìròsùn (0011), Ọ̀wọ́nrín (1100), Ọ̀bàrà (0111), Ọ̀kànràn (1110). Note that Ìròsùn and Ọ̀wọ́nrín are perfect Boolean complements — a pairing Longe (1998) identifies explicitly in his complementarity and reflexivity groupings table. This binary "friction" between complements produces the angular, crystalline output. Palette: Bògòlánfini (West African mud cloth). Output: Figure 2 — Artrhythmetic_Verification_2.png

```python

# ============================================================
# VALIDATION 2: Transitional Set — Odu 5-8
# Seed: Irosun, Owonrin, Obara, Okanran
# Palette: Bogolànfini (Charcoal / Terracotta)
# Output: Figure 2 — Artrhythmetic_Verification_2.png
# ============================================================

# Seed matrix: Odu 5-8 from Longe (1998)
# Note: Irosun (0011) and Owonrin (1100) are exact Boolean
# complements — Longe's Group II pairwise complementary pair.
# This tension between mirror-opposites drives the angular
# aesthetic in the output.
seed_v2 = np.array([
	[0, 0, 1, 1],   # Row 1: Irosun  — Hex 0x33 — "Disease"
	[1, 1, 0, 0],   # Row 2: Owonrin — Hex 0xCC — "Deception-Anxiety"
	[0, 1, 1, 1],   # Row 3: Obara  — Hex 0x77 — "Plenitude, Proliferation"
	[1, 1, 1, 0]    # Row 4: Okanran — Hex 0xEE — "Male Aggressiveness"
])

# 3 iterations of Boolean Tensor Product
tapestry_v2 = seed_v2
for iteration in range(3):
	tapestry_v2 = boolean_tensor_product(tapestry_v2, seed_v2)

# Render in Bogolànfini palette
# Colour rationale: Malian mud cloth (bogolànfini) uses
# fermented mud applied to hand-woven cotton. Charcoal and
# terracotta are its signature tones. The angular output
# of this seed closely matches geometric bogolànfini patterns.
render_tapestry(
	matrix=tapestry_v2,
	palette=['#3b2f2f', '#e9c496'],   # [0=Charcoal, 1=Terracotta]
	bg_color='#d4a373',
	filename='Artrhythmetic_Verification_2.png'
)


```

## B.6  Validation 3 — Alternating Set (Odù 13–16)

Seed: Odù 13–16: Òtúá (0100), Ìrẹtẹ̀ (0010), Ọ̀ṣẹ́ (0101), Òfún (1010). Ọ̀ṣẹ́ and Òfún are the canonical alternating binary patterns — the mathematical equivalent of a loom's warp-and-weft structure. Their presence in the seed propagates a grid-locked, weave-like aesthetic through all iterations. Palette: Àṣọ òkè (Yoruba royal strip-weave cloth). Output: Figure 3 — Artrhythmetic_Verification_3.png

```python

# ============================================================
# VALIDATION 3: Alternating Set — Odu 13-16
# Seed: Otua, Irete, Ose, Ofun
# Palette: Aso-Oke (Crimson / Gold)
# Output: Figure 3 — Artrhythmetic_Verification_3.png
# ============================================================

# Seed matrix: Odu 13-16 from Longe (1998)
# Note: Ose (0101) and Ofun (1010) are perfect alternating
# patterns — the binary equivalent of a loom's warp and weft.
# Their interplay generates the textile-like grid structure
# visible in the output.
seed_v3 = np.array([
	[0, 1, 0, 0],   # Row 1: Otua  — Hex 0x44 — "Word, Chance"
	[0, 0, 1, 0],   # Row 2: Irete — Hex 0x22 — "Earth, Fate, Violation"
	[0, 1, 0, 1],   # Row 3: Ose   — Hex 0x55 — "Sacrifice"
	[1, 0, 1, 0]    # Row 4: Ofun  — Hex 0xAA — "Purification, Transcendence"
])

# 3 iterations of Boolean Tensor Product
tapestry_v3 = seed_v3
for iteration in range(3):
	tapestry_v3 = boolean_tensor_product(tapestry_v3, seed_v3)

# Render in Aso-Oke palette
# Colour rationale: Aso-oke is the prestige strip-woven cloth
# of the Yoruba, worn at royal and ceremonial occasions.
# Deep crimson (alaari) and gold (aso-ofi) are its most
# prestigious colour combinations. The woven, grid-like output
# of this seed directly mirrors Aso-oke's warp-and-weft structure.
render_tapestry(
	matrix=tapestry_v3,
	palette=['#8b0000', '#ffd700'],   # [0=Crimson, 1=Gold]
	bg_color='#2b0f0f',
	filename='Artrhythmetic_Verification_3.png'
)


B.7  Complete Self-Contained Runner Script
```

The following script consolidates all three validations into a single executable file. Running this file from the command line will regenerate all three tapestry images. No modifications are required. Execution time is approximately 15–45 seconds depending on hardware.

```python

# ============================================================
# Artrhythmetic_Runner.py
# Complete self-contained script to regenerate all 3 figures.
# Run: python Artrhythmetic_Runner.py
# ============================================================

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap

def boolean_tensor_product(matrix, seed):
	h, w = matrix.shape
	sh, sw = seed.shape
	new_matrix = np.zeros((h * sh, w * sw), dtype=int)
	for i in range(h):
		for j in range(w):
			if matrix[i, j] == 1:
				new_matrix[i*sh:(i+1)*sh, j*sw:(j+1)*sw] = seed
			else:
				new_matrix[i*sh:(i+1)*sh, j*sw:(j+1)*sw] = 1 - seed
	return new_matrix

def render_tapestry(matrix, palette, bg_color, filename, dpi=300):
	cmap = ListedColormap(palette)
	fig, ax = plt.subplots(figsize=(10, 10), facecolor=bg_color)
	ax.imshow(matrix, cmap=cmap, interpolation='nearest')
	ax.axis('off')
	plt.tight_layout(pad=0)
	plt.savefig(filename, dpi=dpi, bbox_inches='tight',
	            facecolor=bg_color)
	plt.close()
	print(f"Saved: {filename}  |  Shape: {matrix.shape}")

# --- Validation 1: Primary Quaternary (Odu 1-4) ---
seed_v1 = np.array([
	[0,0,0,0], [1,1,1,1], [1,0,0,1], [0,1,1,0]])
t = seed_v1
for _ in range(3): t = boolean_tensor_product(t, seed_v1)
render_tapestry(t, ['#11182b','#f2eee9'], '#eaddcf',
	'Artrhythmetic_Tapestry.png')

# --- Validation 2: Transitional Set (Odu 5-8) ---
seed_v2 = np.array([
	[0,0,1,1], [1,1,0,0], [0,1,1,1], [1,1,1,0]])
t = seed_v2
for _ in range(3): t = boolean_tensor_product(t, seed_v2)
render_tapestry(t, ['#3b2f2f','#e9c496'], '#d4a373',
	'Artrhythmetic_Verification_2.png')

# --- Validation 3: Alternating Set (Odu 13-16) ---
seed_v3 = np.array([
	[0,1,0,0], [0,0,1,0], [0,1,0,1], [1,0,1,0]])
t = seed_v3
for _ in range(3): t = boolean_tensor_product(t, seed_v3)
render_tapestry(t, ['#8b0000','#ffd700'], '#2b0f0f',
	'Artrhythmetic_Verification_3.png')

print("All three Artrhythmetic tapestries generated successfully.")


B.8  Notes on Reproducibility
1. The boolean_tensor_product function is deterministic. Given identical seed matrices and iteration depth, it will always produce identical output matrices.

2. No random number generation is used at any point. The system is purely deterministic, grounded entirely in Longe's (1998) Ifa-Hex binary codings.

3. The rendering colour palettes are cosmetically distinct but mathematically interchangeable. Changing palette colours does not affect the underlying binary matrix or its mathematical properties.

4. Iteration depth can be increased beyond 3 to generate larger matrices. Depth 4 produces a 1024×1024 matrix (1,048,576 elements). Memory requirements scale as O(16^(d+1)).

5. The code was executed on March 15, 2026 and all three output images were verified visually before inclusion in the main white paper as Figures 1, 2, and 3.

---
```

Appendix B of 3. See Appendix A for full mathematical derivations and Appendix C for extended pattern analysis.
