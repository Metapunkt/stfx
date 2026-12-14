# Uses of the latent map module

STFX draws on Moyo Okediji's *Artrithmetic*. This credit stays wherever STFX appears.

Copied verbatim from `LATENT_MAP_MODULE_DESIGN.md` (the STFX latent map module design proposal, a thought experiment), section 13. Its tagging is unchanged: these are possible uses, not tested, and they are extensions, not canon.

---

## 13. Uses (14 Dec 2026)
In plain terms, the module can be used for the following. These are possible uses, not tested. **[extension]**
- **Latent space.** Mask, sample or compare latent points by their STFX address.
- **Language models.** Sort token embeddings into the same addressed cells, so two models can be compared cell by cell.
- **Audio.** Mask frequency bands of a spectrogram by address.
- **Reinforcement learning.** Treat each cell as a cluster of moves in an action space.
