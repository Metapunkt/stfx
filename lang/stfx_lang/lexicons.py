"""Built-in STFX lexicons and operator registry.

STFX (Seed To Field Expansion) draws on Moyo Okediji's *Artrithmetic*.

Lexicons map cultural/domain symbol spellings onto canonical bit signatures.
The canonical Ifá/Odù lexicon (ifa_odu@1) uses Longe (1998) 4-bit codings
and accepts both ASCII and Yoruba diacritic spellings via NFC normalisation.
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass, field
from typing import Dict, Optional, Tuple


def _strip_diacritics(text: str) -> str:
    """Remove Unicode combining marks after NFD decomposition."""
    decomposed = unicodedata.normalize("NFD", text)
    stripped = "".join(
        ch for ch in decomposed if unicodedata.category(ch) != "Mn"
    )
    return unicodedata.normalize("NFC", stripped)


@dataclass(frozen=True)
class Lexicon:
    """Versioned symbol-to-signature binding."""

    name: str
    version: int
    signature_length: int
    signatures: Dict[str, Tuple[int, ...]]
    families: Dict[str, Tuple[str, ...]]
    aliases: Dict[str, str] = field(default_factory=dict)
    notes: str = ""

    @property
    def ref(self) -> str:
        return f"{self.name}@{self.version}"

    def resolve_name(self, spelling: str) -> Optional[str]:
        """Resolve an ASCII or diacritic spelling to its canonical symbol name."""
        norm = unicodedata.normalize("NFC", spelling)
        if norm in self.signatures:
            return norm
        if norm in self.aliases:
            return self.aliases[norm]
        stripped = _strip_diacritics(norm)
        if stripped in self.signatures:
            return stripped
        if stripped in self.aliases:
            return self.aliases[stripped]
        return None

    def resolve_signature(self, spelling: str) -> Optional[Tuple[int, ...]]:
        """Resolve a symbol spelling to its canonical bit signature tuple."""
        canonical = self.resolve_name(spelling)
        if canonical is None:
            return None
        return self.signatures[canonical]


_IFA_ODU_SIGNATURES: Dict[str, Tuple[int, ...]] = {
    "Ogbe": (0, 0, 0, 0),
    "Oyeku": (1, 1, 1, 1),
    "Iwori": (1, 0, 0, 1),
    "Odi": (0, 1, 1, 0),
    "Irosun": (0, 0, 1, 1),
    "Owonrin": (1, 1, 0, 0),
    "Obara": (0, 1, 1, 1),
    "Okanran": (1, 1, 1, 0),
    "Ogunda": (0, 0, 0, 1),
    "Osa": (1, 0, 0, 0),
    "Ika": (1, 1, 0, 1),
    "Oturupon": (1, 0, 1, 1),
    "Otura": (0, 1, 0, 0),
    "Irete": (0, 0, 1, 0),
    "Ose": (0, 1, 0, 1),
    "Ofun": (1, 0, 1, 0),
}

_IFA_ODU_DIACRITIC_ALIASES: Dict[str, str] = {
    unicodedata.normalize("NFC", k): v
    for k, v in {
        "Ogbè": "Ogbe",
        "Ọ̀yẹ̀kú": "Oyeku",
        "Ìwòrì": "Iwori",
        "Òdí": "Odi",
        "Ìrosùn": "Irosun",
        "Ọ̀wọ́nrín": "Owonrin",
        "Ọ̀bàrà": "Obara",
        "Ọ̀kànràn": "Okanran",
        "Ògúndá": "Ogunda",
        "Ọ̀sá": "Osa",
        "Ìká": "Ika",
        "Òtúrúpọ̀n": "Oturupon",
        "Òtúrá": "Otura",
        "Ìrẹtẹ̀": "Irete",
        "Ọ̀ṣẹ́": "Ose",
        "Òfún": "Ofun",
    }.items()
}

_IFA_ODU_FAMILIES: Dict[str, Tuple[str, ...]] = {
    "primary": ("Ogbe", "Oyeku", "Iwori", "Odi"),
    "transitional": ("Irosun", "Owonrin", "Obara", "Okanran"),
    "rhythmic": ("Ogunda", "Osa", "Ika", "Oturupon"),
    "alternating": ("Otura", "Irete", "Ose", "Ofun"),
}

IFA_ODU_V1 = Lexicon(
    name="ifa_odu",
    version=1,
    signature_length=4,
    signatures=_IFA_ODU_SIGNATURES,
    families=_IFA_ODU_FAMILIES,
    aliases=_IFA_ODU_DIACRITIC_ALIASES,
    notes="Longe (1998) 4-bit Odu codings; one binding among many possible.",
)

BUILTIN_LEXICONS: Dict[str, Lexicon] = {
    IFA_ODU_V1.ref: IFA_ODU_V1,
}

BUILTIN_OPERATORS: Tuple[str, ...] = ("xnor_kron@1",)


def get_lexicon(ref: str) -> Optional[Lexicon]:
    """Look up a built-in lexicon by versioned reference (e.g. 'ifa_odu@1')."""
    return BUILTIN_LEXICONS.get(ref)
