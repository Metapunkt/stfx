# STFX script grammar: revised draft (grammar only)

STFX (Seed To Field Expansion, formerly Artrhythmetic) draws on Moyo Okediji's *Artrithmetic*. STFX project docs, specs and releases always carry this credit.

Status: working draft. Grammar only; no parser or interpreter. First drafted 15 Dec 2026; **revised 19 Dec 2026 (Europe/Oslo) with Ayodele's settled decisions** (§11). Canon is the doctoral white paper, Appendix E (E-A, E-B, E-C: XNOR-Kronecker with Ìbejì pairing). Where code and spec disagree, the spec wins.

**Sources:** `STFX_LANGUAGE_SHAPE.md`, `examples/v1_adire_d3.stfx` and its log, `DESIGN_PROPOSALS.md`, `OKEDIJI_READING_AND_POLARITY.md`, `LATENT_MAP_MODULE_DESIGN.md`, `HANDOFF.md`, `THREAD_EXCERPTS.md`, `anya-transcript/*.txt`, `stfx_core/kernel.py`.

**Tags.** Untagged: from the sources. **[settled 19 Dec]**: decided by Ayodele on 19 Dec 2026. **[proposal]**: my extension, still unreviewed. **[derived]**: follows from canon by a short argument. **[open]**: see §12.

**Notation.** W3C-style EBNF (`::=`, `|`, `?`, `*`, `+`, `[a-z]`, `#xNN`, `/* */`). Tokens on a line may be separated by horizontal whitespace. `NL` and `IND` are explicit. Keywords are ASCII only **[settled 19 Dec]**.

**Semantics presumed (canon).** Bits map 0→−1, 1→+1; the operation is the ordinary Kronecker product in that encoding. Iteration is linear, M_d = M_{d−1} ⊠ M₀, parent as outer operand (parent 1 places the seed, parent 0 its complement). Depth d means k = d + 1 seed factors; a 4×4 seed gives side 4^(d+1). A field is fully Ìbejì-paired iff its seed is complement-closed. Address digits are read outermost level first.

---

## 1. Lexical rules

```ebnf
NL          ::= #x0A                     /* after normalisation, see §7 fingerprint rule */
IND         ::= (#x20 | #x09)+           /* only at line start: continues the statement above */
Comment     ::= "--" [^#x0A]*            /* not inside a String; "#" is kept for colours */
Ident       ::= IdStart IdCont*          /* [settled 19 Dec] ASCII and Yoruba diacritic spellings */
IdStart     ::= Letter
IdCont      ::= Letter | [0-9] | "_" | Mark
Letter      ::= [A-Za-z] | /* any Unicode letter (L*), e.g. è, ọ, ṣ */
Mark        ::= /* any Unicode combining mark (M*), e.g. U+0300, U+0301, U+0323 */
Int         ::= "0" | [1-9] [0-9]*
Version     ::= Int "." Int
VersionedRef ::= Ident "@" Int           /* no spaces: ifa_odu@1, xnor_kron@1 */
String      ::= '"' [^"#x0A]* '"'        /* no escapes yet [proposal: \" and \\] */
Bits        ::= [01]+
Pm1         ::= "+1" | "-1"
Pm1Row      ::= "[" Pm1 ("," Pm1)* "]"   /* [proposal] a row in ±1 form */
RowBits     ::= Bits | Pm1Row
HexColour   ::= "#" [0-9a-fA-F]{6}
Pair        ::= Int "." Int              /* [proposal] row digit . column digit */
```

Trivia (blank lines, comments) is discarded. Statements start at column 0; continuation lines start with `IND`.

**Reading.**
- **Odù names [settled 19 Dec].** Both the ASCII forms (Ogbe, Oyeku, Iwori, Odi, Irosun, Owonrin, Obara, Okanran, Ogunda, Osa, Ika, Oturupon, Otura, Irete, Ose, Ofun) and the Yoruba diacritic forms (Ogbè, Ọ̀yẹ̀kú, Ìwòrì, Òdí, Ìrosùn, Ọ̀wọ́nrín, Ọ̀bàrà, Ọ̀kànràn, Ògúndá, Ọ̀sá, Ìká, Òtúrúpọ̀n, Òtúrá, Ìrẹtẹ̀, Ọ̀ṣẹ́, Òfún) are identifiers. The lexer only tokenises; the **lexicon resolves** a name by NFC-normalising it and matching it against its spelling table, so `Ose` and `Ọ̀ṣẹ́` name the same signature. Diacritics are significant only through the lexicon: two declared names that resolve to the same lexicon entry are the same name.
- **Removed [settled 19 Dec]:** Unicode operator aliases (`⊛`, `¬`, `∀ ∈`, superscripts). The `Num` token went with the Mapper syntax.

---

## 2. File structure

```ebnf
Script     ::= Header Metadata Use* DirectionSetting? SeedDecl+ FieldDecl+ LawDecl*
               RuleDecl* CloseDecl* KeepDecl* RenderDecl*      /* order [proposal], from the example */
Header     ::= "stfx" Version NL
Metadata   ::= TitleDecl? AuthorDecl* CreditDecl* SourceDecl*
TitleDecl  ::= "title"  String NL
AuthorDecl ::= "author" String NL                /* [proposal] */
CreditDecl ::= "credit" String NL                /* optional per script [settled 19 Dec] */
SourceDecl ::= "source" String NL                /* bibliographic note, not the log hash */
Use        ::= "use" "lexicon" VersionedRef NL
```

**Reading.** Header, metadata, lexicon bindings, the optional direction, then seeds, fields, laws, rules, authored closures, trace keeps and optional render, top to bottom. Names are declared before use. A `credit` line is optional on an individual script; project docs, specs and releases always credit Okediji's *Artrithmetic*. There is no script-wide polarity setting (§6).

---

## 3. Declarations

```ebnf
FieldDecl  ::= "field" Ident "=" FieldExpr NL
LawDecl    ::= "law" LawName Ident NL            /* Ìbejì pairing claim */
LawName    ::= Ident                             /* only "ibeji" is defined */

RuleDecl    ::= ExcludeDecl
ExcludeDecl ::= "exclude" Ident String ":" ( Predicate NL | NL IND Predicate NL )
Predicate   ::= "rows" "of" Ident "where" RowTest

RowTest    ::= OrTest                            /* [settled 19 Dec] */
OrTest     ::= AndTest ( "or" AndTest )*
AndTest    ::= NotTest ( "and" NotTest )*
NotTest    ::= "not" NotTest | AtomTest
AtomTest   ::= "constant"                                     /* every digit's seed row is constant */
             | "level" Int "is" Ident                         /* level 1 = outermost */
             | "every" "digit" "in" "{" Ident ("," Ident)* "}"
             | "(" OrTest ")"

CloseDecl  ::= "close" Ident ":" Target NL
Target     ::= RowTarget | CellTarget | TileTarget
RowTarget  ::= "row"  Ident "[" Addr "]"                      /* row F[Iwori, Odi, Ogbe, Oyeku] */
CellTarget ::= "cell" Ident "[" Pair ("," Pair)* "]"          /* [proposal] */
TileTarget ::= "tile" Ident "[" TileAddr "]"                  /* [proposal] address prefix */
Addr       ::= AddrItem ("," AddrItem)*
AddrItem   ::= Ident | Int                                    /* seed-row label or row index */
TileAddr   ::= AddrItem ("," AddrItem)* ("," "*")?            /* [proposal] */

KeepDecl   ::= "keep" KeepItem ("," KeepItem)* NL
KeepItem   ::= "summary" | "twins" "of" Ident

RenderDecl   ::= "render" Ident "as" Ident ":" NL RenderLine+  /* optional */
RenderLine   ::= IND "palette" PaletteEntry ("," PaletteEntry)* NL
PaletteEntry ::= ("0" | "1") "->" HexColour
```

**Reading.**
- `law ibeji F` is checked from the seed alone, before anything runs.
- Only exclusions are written for product fields. Predicates are digit predicates, so lookup and counting stay O(k).
- **Precedence [settled 19 Dec]:** `not` binds tightest, then `and`, then `or`; both binary operators are left-associative; parentheses are optional and override. `not constant and level 1 is Odi or level 2 is Ogbe` reads `((not constant) and (level 1 is Odi)) or (level 2 is Ogbe)`. Combinations of digit predicates remain digit predicates.
- `twinned` and `in tile [...]` are dropped from core v0.1 and can be added later if needed.
- `close` is an authored closure; live choices go in the log. `render` sits outside the field's meaning.
- **Reserved, not in v0.1:** `admit`, `rewrite … by rules`, `budget`, `realise`, three-valued seeds, `direction inward`.

---

## 4. Seed types

```ebnf
SeedDecl   ::= "seed" Ident ":" SeedType "=" SeedBody
SeedType   ::= "grid" "<" "bit" ">" "[" Int "," Int "]"       /* [R, C]: general n-column seeds [settled 19 Dec] */
SeedBody   ::= NL SeedRow+ | FamilyRef NL
SeedRow    ::= IND ( Ident RowBits      /* labelled row: Ogbe 0000 */
                   | Ident              /* [proposal] bits from the lexicon */
                   | RowBits ) NL       /* [proposal] anonymous row */
FamilyRef  ::= "family" Ident "of" Ident                     /* [proposal] family primary of ifa_odu */
```

**Reading.**
- A seed is an R×C bit grid. The canon is 4×4, four Odù signatures as rows. Three-column and other n-column binary seeds (the reading of Okediji's triple as seed shape) are now expressible.
- **How non-square seeds expand [derived].** The Kronecker product is defined for any R×C seed. With k = d + 1 factors the field is R^k × C^k. Row addresses have k base-R digits; column addresses (cells) have k base-C digits. A square n×n seed gives an n^k × n^k field with base-n addressing on both axes; 4×4 is the canonical case.
- **Ìbejì [derived].** The criterion is about rows, so it holds unchanged for R×C seeds: the field is fully paired iff the seed's row set is complement-closed (the kernel's proof sketch does not use squareness).
- **Complement-closure annotation:** `law ibeji S` on a seed means its rows are complement-closed **[proposal]**; on a field it means fully paired. Equivalent by canon.
- Seeds from data, anchors or latents are out of core (Mapper, Appendix A).

---

## 5. Operator invocations

```ebnf
FieldExpr  ::= ExpandExpr | MirrorExpr
ExpandExpr ::= "expand" Ident "by" VersionedRef "depth" Int   /* core: XNOR-Kronecker */
MirrorExpr ::= "mirror" Ident                                 /* complement of a field [settled 19 Dec] */
```

**Reading.** `expand S by xnor_kron@1 depth d` is the canon. The operator is pinned by version and defined by the published operator spec. `mirror F` is the field's complement (negation), same size. Its operand is a field, not a seed **[derived]**: negating a seed negates the field only for odd k. `zq_kron@1` and similar are held.

---

## 6. Polarity and direction (independent)

```ebnf
DirectionSetting ::= "direction" "outward" NL       /* optional; default outward [settled 19 Dec] */
/* Polarity is per field: a FieldDecl is original unless its FieldExpr is a MirrorExpr. */
```

**Reading.** Polarity and direction remain independent concepts (canon, Okediji note §4).
- **Polarity [settled 19 Dec]** lives only on the field expression. `field F = expand …` is original; `field G = mirror F` is its mirror. There is no script-wide `polarity` setting, so there is no double-flip ambiguity. `mirror (mirror F)` is not expressible directly; a chain `G = mirror F`, `H = mirror G` gives back F's cells, by definition.
- **Direction [settled 19 Dec]** is optional and defaults to `outward` (adding seed factors). `inward` stays reserved and excluded: inward depth is an open thought experiment.
- There is no orientation setting: sideways orientation means negation only, which is polarity.

---

## 7. Log entries (`.stfxl`, JSON Lines inside)

> **File name [settled 19 Dec 2026]:** the log for `<stem>.stfx` is `<stem>.stfxl`. Its content is standard JSON Lines. This supersedes the 27 Nov decision (`.jsonl`, `.stfxl` only if a special need arose) and the earlier `<stem>.log.jsonl` naming.

> **Fingerprint rule [settled 19 Dec 2026]:** `decl.source` is `sha256:` + the SHA-256 of the script as **normalised UTF-8 text with Unix line endings**: decode as UTF-8, replace every `\r\n` and then every remaining `\r` with `\n`, encode as UTF-8, hash. So a script saved on Windows or classic Mac hashes the same as on Linux, and `.stfxl` logs stay portable. Entry `id`s hash the entry's RFC 8785 canonical JSON without `id`.

Each line is one canonical-JSON object, ended by LF, never edited. Keys appear in sorted order as shown.

```ebnf
LogFile    ::= FirstLine EntryLine*
FirstLine  ::= ( Genesis | Branch ) NL
EntryLine  ::= ( Close | Supersede | Annotate | Realise | Checkpoint ) NL
Head       ::= '"at":' Time "," '"by":' By ","
Time       ::= '"' RFC3339-date-time-with-numeric-offset '"'
Hash       ::= '"sha256:' HexLower64 '"'
JString    ::= /* a JSON string, RFC 8259 */

Genesis    ::= "{" Head '"decl":' Decl "," '"id":' Hash "," ( '"lineage":' JString "," )?
                   '"op":"genesis"' "," '"seq":0' "," '"stfx_log":' JString "}"           /* no "prev" */
Branch     ::= "{" Head '"decl":' Decl "," '"from":' Hash "," '"id":' Hash ","
                   '"op":"branch"' "," '"seq":0' "," '"stfx_log":' JString "}"            /* [proposal] shape */
Decl       ::= "{" '"file":' JString "," ( '"meaning":' Hash "," )? ( '"modules":' ModuleList "," )? '"source":' Hash "}"   /* meaning reserved; modules v0.2 only */
ModuleList ::= "[" ModuleRef ("," ModuleRef)* "]"
ModuleRef  ::= "{" '"name":' JString ( "," '"package_version":' JString )? "," '"version":' Int "}"

Close      ::= "{" Head '"choice":' Choice "," '"id":' Hash "," '"op":"close"' "," '"prev":' Hash ","
                   '"seq":' Int "," '"stfx_log":' JString ( "," '"why":' JString )? "}"
Choice     ::= "{" '"address":' "[" (JString | Int) ("," (JString | Int))* "]" "," '"field":' JString ","
                   '"name":' JString "," '"target":' ( '"row"' | '"cell"' | '"tile"' ) "}"
Supersede  ::= "{" Head '"id":' Hash "," '"op":"supersede"' "," '"prev":' Hash "," '"seq":' Int ","
                   '"stfx_log":' JString "," '"target":' Hash ( "," '"why":' JString )? "," '"with":' Choice "}"
Checkpoint ::= "{" Head '"covers_through":' Hash "," '"engine":' JString "," '"id":' Hash "," '"op":"checkpoint"' ","
                   '"prev":' Hash "," '"seq":' Int "," ( '"snapshot":' JString "," )? '"state":' Hash ","
                   '"stfx_log":' JString "}"                                               /* advisory */
Annotate   ::= "{" Head '"id":' Hash "," '"note":' JString "," '"op":"annotate"' "," '"prev":' Hash ","
                   '"seq":' Int "," '"stfx_log":' JString "}"                              /* [proposal] payload */
Realise    ::= "{" Head '"id":' Hash "," '"input_sha256":' Hash "," '"map_trace_sha256":' Hash ","
                   '"module":' JString "," '"op":"realise"' "," '"operation":' JString ","
                   ( '"output_sha256":' Hash "," )? '"params":' JObject "," '"prev":' Hash ","
                   '"seq":' Int "," '"stfx_log":' JString "}"                              /* v0.2 mapper ops; never raw tensors */

By         ::= PersonBy | ModelBy | ExternalBy
PersonBy   ::= "{" '"kind":"person"' "," '"name":' JString ( "," '"person_id":' JString )? "}"
ModelBy    ::= "{" '"input_hash":' Hash "," '"invoked_by":' JString "," '"kind":"model"' "," '"model":' JString ","
                   '"output":' JString "," '"version":' JString "}"                        /* [proposal] names */
ExternalBy ::= "{" '"event_id":' JString "," '"kind":"external"' "," ( '"payload":' JString "," )?
                   '"payload_hash":' Hash "," '"source":' JString "}"                      /* [proposal] names */
```

**Append-only constraints.**
1. `seq` runs 0, 1, 2… without gaps; `prev` of entry n is the `id` of entry n−1; genesis has no `prev`.
2. `id` equals the recomputed hash; `decl.source` equals the fingerprint (rule above) of the named script.
3. Entries are never edited, reordered or deleted. Corrections are `supersede` entries; replay uses the latest non-superseded choice per closure name.
4. A `close` may not target an excluded address and must name a field the declaration defines.
5. Model and external choices are logged as the choice made; replay never re-calls the model.
6. Checkpoints are advisory. `branch` starts a lineage from an existing entry.
7. `at` is informational; order is `seq` and the hash chain. The chain shows tampering, not authorship.

---

## 8. Static semantic constraints

1. **Seed shape.** R ≥ 1 and C ≥ 1; every row has exactly C entries and there are exactly R rows. The canon is R = C = 4. A labelled row must match its lexicon signature, which also forces C to equal the lexicon's signature length (4 for `ifa_odu@1`) **[proposal: mismatch is an error]**.
2. **Expand.** Any R×C seed may be expanded; the field is R^k × C^k with k = depth + 1. Square n×n seeds give n^k × n^k with base-n addressing on both axes. Depth ≥ 0.
3. **Addresses.** A row address has exactly k items, each a seed-row label or an index 0…R−1. A cell `Pair` is row digit 0…R−1 . column digit 0…C−1. A tile address has at most k items. `level N` needs 1 ≤ N ≤ k, and its Ident must be a seed row label. Labels in `every digit in {…}` must be seed row labels.
4. **Ìbejì claim.** `law ibeji X` is checked from seed row complement-closure and refused if false (V2, V3). It is invariant under `mirror` **[derived]**.
5. **Names.** Declare before use; ids unique after lexicon resolution of Odù spellings; refs resolve at the pinned version.
6. **Closures.** A `close` must not hit an excluded row; the error names the rule.
7. **Mirror.** The operand of `mirror` is a declared field.
8. **Direction.** At most one `direction` line; default `outward`.
9. **Render.** Palette covers 0 and 1; render never changes field identity.
10. **Encoding.** UTF-8. Line endings are normalised to LF before lexing and fingerprinting.

---

## 9. The existing example against the revised grammar

`examples/v1_adire_d3.stfx`:

| Line | Production | Result |
|---|---|---|
| `stfx 0.1` | Header | parses |
| `title`, `credit`, `source` | Title, Credit, Source | parse (credit now optional, present here) |
| `use lexicon ifa_odu@1` | Use | parses |
| no `direction` line | DirectionSetting? | absent → default `outward` |
| `seed V1 : grid<bit>[4,4] =` + 4 rows | SeedDecl, labelled SeedRows | parses; R = C = 4, labels match, complement-closed |
| `field F = expand V1 by xnor_kron@1 depth 3` | ExpandExpr | parses; 256×256, original polarity |
| `law ibeji F` | LawDecl | parses; true |
| `exclude X1 "…" :` + `rows of F where constant` | ExcludeDecl, AtomTest `constant` | parses |
| `close C1 : row F[Iwori, Odi, Ogbe, Oyeku]` | RowTarget | parses; k = 4 items, row 177, not excluded |
| `keep summary, twins of C1` | KeepDecl | parses |
| `render C1 as tapestry :` + palette line | RenderDecl | parses |

**Result: it still parses cleanly.** It used none of the removed constructs (no script polarity, aliases, Mapper or `twinned`). Its file is already UTF-8 with LF only, so its fingerprint under the 19 Dec rule is unchanged (`sha256:12ab4b7f…664f`), matching `decl.source` in its log.

**One naming divergence:** the example log is named `v1_adire_d3.log.jsonl`. Under the 19 Dec decision it would be `v1_adire_d3.stfxl`. Its two lines still parse as Genesis then Close. The original example files are left as they are; renaming them is a separate step.

---

## 10. Minimal canonical example

```
stfx 0.1
title  "Minimal canonical example"
credit "STFX draws on Moyo Okediji's Artrithmetic."

use lexicon ifa_odu@1

seed V1 : grid<bit>[4,4] =
  Ogbè    0000
  Ọ̀yẹ̀kú   1111
  Ìwòrì   1001
  Òdí     0110

field F = expand V1 by xnor_kron@1 depth 2    -- 64 x 64; k = 3
field G = mirror F                            -- the Ìbejì mirror of F

law ibeji F

exclude X1 "flat rows, or Odi leading" :
  rows of F where constant or (level 1 is Odi and not every digit in {Ogbe, Oyeku})

close C1 : row F[Iwori, Odi, Ogbe]

keep summary, twins of C1
```

Direction is omitted (default `outward`). Diacritic labels in the seed and ASCII names in the rule resolve to the same lexicon entries. The log would be `minimal.stfxl`.

---

## Appendix A. Mapper module extension (`stfx 0.2`, `use module mapper@1`)

STFX Mapper remains a separate optional module beside core `.stfx` v0.1 **[settled 19 Dec]**. Scripts with header `stfx 0.1` reject `use module` and mapper statements. Scripts with header `stfx 0.2` may opt into `use module mapper@1` alongside `use lexicon`; `stfx-lang` keeps its lexer, parser, AST, validator, and v0.1 interpreter free of any dependency on `stfx_mapper`, importing `stfx_mapper` lazily only when executing a script that declares `use module mapper@1`.

### A.1 Grammar (`stfx 0.2`)

```ebnf
Use         ::= "use" ( "lexicon" | "module" ) VersionedRef NL
Sha256Hash  ::= "sha256:" [0-9a-fA-F]{64}
Float       ::= Int "." [0-9]+ | Int

MapperStmt  ::= LatentDecl | MaskDecl | ApplyDecl | ReadDecl
LatentDecl  ::= "latent" Ident "=" String Sha256Hash NL
MaskDecl    ::= "mask" Ident "=" "mask_from_field" Ident
                ( "size" Int )? ( "resample" ResampleMode )? NL
ResampleMode ::= "exact" | "block_repeat" | "pool_sign"
ApplyDecl   ::= "apply" Ident "to" Ident ( "with" Ident )? "mode" ApplyMode
                ( "strength" Float )? ( "out" String )? NL
ApplyMode   ::= "flip" | "blend" | "gate"
ReadDecl    ::= "read" Ident "at" "depth" Int ( "base" Int )? NL
```

Mapper statements appear in the optional mapper section after `render` (declare-before-use).

### A.2 Semantics & SHA-256 fail-hard rule

1. **Module guard:** Any `latent`, `mask`, `apply`, or `read` statement requires `use module mapper@1`.
2. **External reference & fail-hard integrity:** `latent` references an external `.npy` tensor by filesystem path or `file://` URI together with a required 64-hex-digit `sha256:` digest. Before loading any array, the interpreter hashes the raw file bytes and **fails hard** on a missing file or SHA-256 mismatch (never warn-and-continue). Scripts never embed tensor data.
3. **Fixed verbs:**
   - `mask_from_field` delegates to `stfx_mapper.mask_from_field`, negating the mask when the source field has `mirror` polarity.
   - `apply` delegates to `stfx_mapper.apply_mask` in `flip`, `blend` (energy-preserving `alpha = sqrt(1 - strength)`, `beta = sqrt(strength)`; defaults to antipodal `-latent` when `with <LATENT_B>` is omitted), or `gate` (`fill = strength`, default `0.0`). When `out "<path>"` is provided, the resulting array is saved as `.npy`.
   - `read` delegates to `stfx_mapper`'s read path (`address_points`, `occupancy`, `signed_reading`, projecting via odd `PCAProjection(center=False)` + `fit_to_square` when input is not already unit-square coordinates).
4. **Audit logging (`.stfxl`):**
   - Genesis `decl.modules` records `[{"name": "mapper", "version": 1, "package_version": ...}]` when modules are declared (omitted when unused for v0.1 backward compatibility).
   - Each `mask`, `apply`, and `read` emits a chained `op: "realise"` entry recording `module`, `operation`, `params`, `input_sha256`, `output_sha256`, and `map_trace_sha256` — never raw tensor values.

---

## 11. Decisions and proposals

**Settled 19 Dec 2026 (Ayodele):**
1. Log extension `.stfxl`, JSON Lines inside, `<stem>.stfxl`; supersedes 27 Nov `.jsonl`.
2. `direction outward` optional, default `outward`; `inward` reserved.
3. Polarity per field only (`mirror F`); no script-wide polarity.
4. General R×C / n-column bit seeds.
5. ASCII and Yoruba diacritic Odù spellings, resolved by the lexicon.
6. `RowTest`: `constant`, `level N is X`, `every digit in {…}`, with `not` > `and` > `or` and parentheses; `twinned` and `in tile` dropped from v0.1.
7. Mapper out of core; future extension references latents by path/URI + SHA-256.
8. `credit` optional per script; project docs, specs and releases always credit Okediji's *Artrithmetic*.
9. `decl.source` hashes normalised UTF-8 text with `\n` line endings.
10. ASCII keywords only; Unicode aliases removed.

**Still [proposal] (not yet reviewed):** section order; `author`; `cell` / `tile` targets, `Pair`, `*` in tiles; label-only, anonymous and ±1 seed rows, `family … of …`, `law ibeji` on a seed; String escapes; log `branch` shape, `annotate` payload, `checkpoint` keys, model/external `by` field names, `person_id`; lexicon-mismatch error.

## 12. Remaining open questions

1. **Render.** Does a `render` block bind every realisation or only advise? (Orientation was left out of render, since sideways means negation only.)
2. **`source` naming.** Rename the script's bibliographic `source` or the log's `decl.source` hash to avoid the overlap?
3. **Meaning fingerprint.** When does `decl.meaning` (hash of the compiler's canonical form) arrive, and how is it defined?
4. **Unpaired seeds.** Is omitting `law ibeji` enough for a deliberately unpaired seed (V2, V3), or should a script be able to state it?
5. **Rewrite fields.** `admit`, `rewrite`, `budget` (harness family): reserved for now; core later, separate module, or never?
6. **Log details.** `attempt` entries for refused choices; `annotate` / `realise` payloads; model and external field names; signatures; entry shape when a declaration is revised.
