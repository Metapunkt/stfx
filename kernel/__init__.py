"""stfx_core: canonical STFX (Seed To Field Expansion) kernel.
"""

from . import kernel
from .kernel import (
    CDCPState, ClosureRecord, IFA_ODU, Lexicon, Seed,
    address_to_index, bits_to_pm1, boolean_tensor_product, cell_at, cell_at_address,
    complement, complementarity_report, expand_seed_matrix, index_to_address,
    LineageEntry, lineage_at, lineage_at_address, matrix_to_payload, pm1_to_bits, row_at, row_at_address, seed_complement_closed,
)

__version__ = "0.1.0"

__all__ = [
    "kernel", "__version__",
    "CDCPState", "ClosureRecord", "IFA_ODU", "Lexicon", "Seed",
    "address_to_index", "bits_to_pm1", "boolean_tensor_product", "cell_at", "cell_at_address",
    "complement", "complementarity_report", "expand_seed_matrix", "index_to_address",
    "LineageEntry", "lineage_at", "lineage_at_address", "matrix_to_payload", "pm1_to_bits", "row_at", "row_at_address", "seed_complement_closed",
]
