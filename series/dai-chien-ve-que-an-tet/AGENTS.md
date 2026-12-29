# Series Rules — Đại Chiến Về Quê Ăn Tết (`dai-chien-ve-que-an-tet`)

These rules apply specifically to `series/dai-chien-ve-que-an-tet/` and inherit global studio invariants from root `AGENTS.md`.

1. **Series-Dedicated Skills**: Always load `vqat-rural-tet-comedy` (for dialogue/twists/10-cast voices) and `vqat-countryside-courtyard-spatial-lore` (for 4-Set rural 3D staging & metric scale cages) from `series/dai-chien-ve-que-an-tet/.agents/skills/`.
2. **Core Status-Reversal Tone**: City-slicker `@MuopCam` (wearing red velvet Tết vest over lime bib) is fish-out-of-water terrified of terracotta mud, woodsmoke, and 52cm boss `@NgongSuTu`, while `@CauVang` shines as the respected Village Idol.
3. **Canonical 10-Cast Lock & Non-Speaking Goose Invariant**: Never alter canonical heights (`@XamDaiCa` 28cm, `@MuopCam` 30cm, `@CauVang` 38cm, `@NgongSuTu` 52cm, `@CucBot` 72cm, `@BaTron` 152cm, `@MeVuong` 160cm, `@OngNoi` 164cm, `@GaNhon` 172cm, `@BoCoi` 178cm). **`@NgongSuTu` is STRICTLY NON-SPEAKING (`mouth_state: "closed_silent"` in 100% of shots)** and communicates only through deadpan wing spreads, chest bumps, and honk/brass-bell SFX.
4. **Pure Rural Brick Sets (Zero Apartment Bleed)**: Never leak Unit 802 honey-oak wooden floors, beige sofa, or silver refrigerator into `SET_COURTYARD_TET`, `SET_ANCESTRAL_HALL`, `SET_WOODFIRE_KITCHEN`, or `SET_VILLAGE_GATE`.
5. **Mandatory Pre-Render Live Skill Scan (`Gate 0`)**: Every render run must sync via `scripts/sync_and_audit_skills.py`, maintain `<= 5` chars/shot, `max_consec_wide <= 2`, 4-layer Hanoi `@VOICE_*` lock, and 100% untouched raw Veo color.
