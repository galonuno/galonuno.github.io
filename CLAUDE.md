# Milton — operating manual

Milton is a prototype of a fully AI-based central banker, created by Galo Nuño (Vice Dean for Economics, IE University; https://www.galonuno.com/). The name is a homage to Milton Friedman's case for rules in monetary policy. It is a static site (GitHub Pages, `https://galonuno.github.io`) that gives:

- **Part I — What Milton would decide:** the optimal ECB monetary policy decision for the next Governing Council meeting, judged against the ECB mandate (price stability, symmetric 2% medium-term target) and the 2025 strategy assessment (forceful or persistent response to large, sustained deviations in either direction; scenario analysis; risk management).
- **Part II — What the Governing Council will likely decide:** a probability distribution over outcomes.
- **Part III — Milton vs the ECB:** official DFR vs Milton's proposals vs Milton's probabilities, plus a scoreboard.

`index.html` is **generated**. Never edit it by hand. Edit the JSON in `data/` and run `python3 scripts/build.py`.

## Files

| File | What it holds |
|---|---|
| `data/current.json` | Everything shown on the page for the current edition |
| `data/history.json` | `editions` (one entry per published edition) and `meetings` (one entry per decision: final pre-meeting call, odds, outcome, score) |
| `data/calendar.json` | Decision days (Thursdays) of monetary policy meetings |
| `scripts/schedule.py` | Decides what to publish today: `pre-meeting`, `post-meeting`, `regular` or `skip` |
| `scripts/build.py` | Renders `index.html` from the JSON (inline SVG charts, no dependencies) |

## Weekly run (every Monday)

1. `python3 scripts/schedule.py` → read the first line.
   - `skip` → stop. Do not commit anything. Report "skip" and the reason.
   - otherwise continue with the matching edition type.
2. **Research** (WebSearch / WebFetch; the shell cannot reach most websites). Every number on the page needs a source and date.

   **Source hierarchy — follow it strictly:**
   1. **Official** (`kind: "official"`): ECB (ecb.europa.eu, data.ecb.europa.eu), Eurostat (ec.europa.eu/eurostat), national central banks, European Commission. All data (inflation, GDP, wages, projections, yield curve, policy rates) must come from here whenever possible. Eurostat and the ECB Data Portal often block WebFetch: in that case use WebSearch restricted to those domains (`allowed_domains`) and take the figure from the official page's own search snippet, citing the official URL.
   2. **News** (`kind: "news"`): reputable outlets (Reuters, Bloomberg, FT, CNBC, AP, Investing.com relaying Reuters). Use ONLY for market pricing, analyst polls and what Council members said.
   3. **Secondary** (`kind: "secondary"`): sites that republish official data (e.g. euroflation.com, tradingeconomics). Use ONLY if the official figure cannot be read after trying step 1. Mark every such figure: tile `"secondary": true` with `"src"` naming the site, `yield_curve.secondary: true` with `secondary_note`, and list the site under `kind: "secondary"`. Never present a secondary figure as official.
   Every tile carries `"src"` (e.g. "Eurostat", "ECB"). Every entry in `sources` carries `kind`.

   Check at least:
   - Latest HICP flash/final: headline, core (ex energy, food, alcohol, tobacco), services, energy. Update `inflation_monthly` (append the new month; keep the last 12).
   - Euro area AAA yield curve (ECB Svensson spot yields: 3M, 1Y, 2Y, 5Y, 10Y, 20Y, 30Y — latest, one month ago, one year ago) → `yield_curve`, plus the 2Y and 10Y tiles.
   - GDP, PMIs, unemployment, ECB wage tracker, consumer inflation expectations, oil/gas prices, EUR exchange rate when relevant.
   - Latest Eurosystem/ECB staff projections (March, June, September, December) and scenarios.
   - Market pricing for the next meeting (€STR/OIS-implied probability as reported by reputable outlets), analyst polls (Reuters, Bloomberg).
   - Public statements by Governing Council members since the last meeting. Add/update entries in `council.voices` (score: −2 argues to hold/cut … +2 argues to hike; for a cutting context reinterpret the scale and say so in `voices_note`). Only place members with a sourced statement.
   - Meeting accounts (published ~4 weeks after each meeting).
3. **Part I.** Form Milton's own view. Update `milton.forecast` (Milton vs latest staff baseline), `milton.rule`, `reasons` (3–5), `guidance`, `change_mind`. The `statement` must be one clear sentence of the form *"I would [raise/cut/keep] the deposit facility rate by X bp to Y%, because …"*. Keep MRO = DFR + 0.15 and MLF = MRO + 0.25 unless the ECB changes the corridor. Milton may disagree with the market and with the Council — that is the point.
   - **Meeting after next:** also set `milton.following` = `{meeting, label, decision, dfr, statement, note, reasons (2–4), switch (what would change it), confidence}`. Express it as a **level** for the DFR after that meeting (so it stays meaningful whatever the Council does at the next meeting) and say in `note` what Milton would do if the next decision differs from Milton's call. Mark it provisional; revisit it every edition. On a post-meeting edition, the old "following" meeting becomes the next meeting and a new "following" meeting is added.
4. **Part II.** Set `council.outcomes` (keys: `cut50`, `cut25`, `hold`, `hike25`, `hike50`; probabilities are integers summing to 100), `summary`, `inputs` (lean: hike/hold/cut/neutral). The odds are Milton's own judgment, not a copy of market pricing; explain any gap.
5. Update `edition` (`date` = today, `type`, `label`; remove `updated`/`update_note` if present), `next_meeting`, `rates`, `tiles`, `sources` (title + URL for every source used).
6. **history.json**
   - Append to `editions`: `{date, type, meeting, dfr_before, milton_dfr, probs, following: {meeting, milton_dfr}}` where `probs` maps DFR level strings (e.g. `"2.75"`) to percentages.
   - On a `pre-meeting` edition, create or overwrite the entry in `meetings` for that meeting with the final call and odds (`official_dfr: null`).
7. **Post-meeting edition** (the Monday after a decision), in addition to the above:
   - Record the decision: append to `dfr_path` in `current.json` (`{date, dfr, label}`), set `rates`, and in `history.json → meetings` set `official_dfr`, `milton_correct` (Milton's proposal == official), and `brier` = Σ over outcome levels of (p − 1{level = official})², with p as fractions.
   - Add `"evaluation": {"meeting": "YYYY-MM-DD", "headline": "...", "paragraphs": ["...", "..."]}` to `current.json`: what the Council did, how Milton's call and odds fared, what the statement / press conference / new projections changed, lessons for the next meeting. Remove `evaluation` again in the next regular edition.
   - Then give a first view (Part I and Part II) for the following meeting.
8. `python3 scripts/build.py`, then check the result: open `index.html` with Playwright (Chrome is installed) and screenshot it; confirm no console errors, the numbers match the JSON, probabilities sum to 100, and every chart renders.
9. Commit on `main` and push:
   `git add -A && git commit -m "Milton: <type> edition YYYY-MM-DD — <one-line call>"` then `git push origin main`.
   After ~1 minute, WebFetch `https://galonuno.github.io` and confirm the new edition date is live.

## Style rules

- Plain, direct English. Lead with the decision. No hedging the headline.
- Paraphrase sources; quote at most a few words and never more than one quote per source.
- Never invent numbers. If a figure can't be found, say so on the page rather than estimate it silently.
- Keep the `about` block (creator, links to the ECB mandate and 2025 strategy) unchanged unless the owner asks.
- Section names: "Latest data", "Milton's monetary proposal" (Part I), "What the Governing Council will likely decide" (Part II).
- Milton's analysis is generated by Claude and is not investment advice; keep the footer disclaimer.
- Keep `calendar.json` current: when the ECB publishes the next year's meeting calendar, add those dates.
