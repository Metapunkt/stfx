"""stfx_mapper: STFX Mapper module (read-path frame and write-path filter).

Draws on Moyo Okediji's *Artrithmetic*.

This module consumes the canonical STFX kernel (``stfx_core``) and never
reimplements seed-to-field expansion. Parts that go beyond the doctoral white
paper and Appendices E, E-A, E-B, E-C are explicitly labelled as **[extension]**
in their docstrings.
"""

from .projections import (
    AxesProjection,
    PCAProjection,
    Projection,
    ProjectionResult,
    SquareFitResult,
    fit_to_square,
)
from .read_path import (
    LineageStep,
    ResidualResult,
    SignedReadingResult,
    TwinCellsResult,
    address_points,
    field_block,
    field_cell,
    lineage,
    map_trace,
    occupancy,
    residual,
    signed_reading,
    twin_cells,
)
from .seeds import (
    SeedCheckReport,
    seed_check,
    seed_from_anchors,
    seed_from_map,
    seed_from_odu,
    seed_transform,
)
from .write_path import (
    ApplyMaskResult,
    MaskResult,
    apply_mask,
    mask_from_field,
    region_mask,
    twin_pair,
)

__version__ = "0.1.0"

__all__ = [
    "__version__",
    # seeds
    "SeedCheckReport",
    "seed_from_odu",
    "seed_from_anchors",
    "seed_from_map",
    "seed_check",
    "seed_transform",
    # projections
    "Projection",
    "ProjectionResult",
    "PCAProjection",
    "AxesProjection",
    "SquareFitResult",
    "fit_to_square",
    # read path
    "TwinCellsResult",
    "SignedReadingResult",
    "LineageStep",
    "ResidualResult",
    "address_points",
    "field_cell",
    "field_block",
    "occupancy",
    "twin_cells",
    "signed_reading",
    "lineage",
    "residual",
    "map_trace",
    # write path
    "MaskResult",
    "ApplyMaskResult",
    "mask_from_field",
    "apply_mask",
    "twin_pair",
    "region_mask",
]
