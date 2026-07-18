# Demo Script (60 seconds)

**Opening line:**
> "Most medical evidence says 'human.' HER Evidence asks whether it
> actually says 'woman,' and whether hormonal context was reported."

## Beats

1. **(0:00-0:10) Landing → search.** Open the landing page, point at the
   disclaimer ("Evidence completeness — not medical advice"), type
   "PCOS" into search.

2. **(0:10-0:20) Explore → pick a study.** Show the condition filter chips
   (Type 2 Diabetes / PCOS / Menopause). Click a Metformin + PCOS study
   card — point out the score pill on the card is already visible before
   opening it.

3. **(0:20-0:35) Evidence Profile → score breakdown.** On the profile
   page: point at the score gauge and its dimension breakdown bars. Say:
   "This is a completeness score — how much was reported, not whether the
   drug is safe." Point at document coverage and extraction confidence
   shown separately from the score.

4. **(0:35-0:45) Evidence Drawer → cited span.** Click "View evidence" on
   a `PRESENT` hormonal-context field (e.g. contraceptive use). Show the
   quoted span, source link to ClinicalTrials.gov, and retrieval date.
   Then click one that's `NOT_REPORTED` or `UNAVAILABLE` and point out the
   visibly different badge color and the explanatory note — "this is a gap,
   not a 'no'."

5. **(0:45-0:55) Gap Map.** Switch to the Gap Map page. Point at a red/low
   cell (e.g. sex-disaggregated outcomes across all three conditions,
   which is 0% in this snapshot because results sections weren't
   ingested) — "this is the actual gap the field faces today, not a demo
   artifact."

6. **(0:55-1:00) Closing line:**
> "We do not tell women what to take. We show researchers what they still
> do not know."

## Fully offline fallback
If Wi-Fi/API access fails during the live demo: the app already runs
entirely from the checked-in snapshot (`data/snapshots/snapshot_v1.jsonl`)
with zero network calls after `npm run dev` / `uvicorn` are started — no
fallback mode switch is needed, it's the default mode.

## Three prepared examples
- Metformin — Polycystic Ovary Syndrome (`/explore?condition=Polycystic%20Ovary%20Syndrome&q=Metformin`)
- Estrogen — Menopause (`/explore?condition=Menopause&q=Estrogen`)
- Semaglutide — Type 2 Diabetes (`/explore?condition=Type%202%20Diabetes&q=Semaglutide`)
