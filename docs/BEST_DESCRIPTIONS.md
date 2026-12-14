# Best descriptions

STFX draws on Moyo Okediji's *Artrithmetic*. This credit stays wherever STFX appears.

Copied verbatim from `LATENT_MAP_MODULE_DESIGN.md` (the STFX latent map module design proposal, a thought experiment), section 14.

---

## 14. Best descriptions (14 Dec 2026, preserve near-verbatim)
- **Panes and labels.** Imagine the plane divided into sixteen squares, like a window with panes. The seed is just a label on each pane, plus or minus. A point falls in one pane and receives that pane's label. A different seed puts different labels on the same panes.
- **Chessboard.** The dots land on squares of a board. The seed says which squares are plus and which are minus. The test checks that every dot got its square's label.
- **Elevator pitch.** STFX is a seed-to-field expansion engine. Tessera draws with it, memory stores it, and the latent mapper addresses model internals with it. Each is an abstraction over the same expansion.
- **Coordinate system.** It works like latitude and longitude, but with axes you defined.
- **Corrected framing.** STFX is the kernel. The latent mapper is one module beside Tessera and memory, not STFX itself.
