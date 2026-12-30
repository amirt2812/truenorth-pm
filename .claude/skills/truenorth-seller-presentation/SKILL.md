---
name: truenorth-seller-presentation
description: Build a TrueNorth Brokerage Group seller (listing) presentation for a specific property, as a branded, print-ready PowerPoint and PDF. It covers the home at a glance, a market snapshot, a comparative market analysis (CMA) with sold and active comparables, a pricing strategy with a recommended list price, estimated net proceeds, the benefits of listing with TrueNorth, the selling process, and next steps. Use this whenever Alfredo asks for a seller presentation, listing presentation, listing appointment packet or folder, CMA, comps, a pricing strategy, or "what should we list it at" for a property address, and when he wants an existing one updated with new comps or a new price, even if he does not say the word "presentation".
---

# TrueNorth seller presentation

Alfredo Mirt, broker-owner of TrueNorth Brokerage Group (the sales side of TrueNorth Property Management, Hernando County, FL), prints this deck and hands it to a homeowner in a folder at the listing appointment. The reader is a seller deciding two things: what to list for, and whether to list with TrueNorth. Every page serves one of those two decisions. It should feel like the work of a careful local broker: few words, real numbers, no hype.

The deck is 10 pages, US Letter landscape, built by a script from one data file. Your job is the part the script cannot do: finding and judging the comparables, forming the pricing recommendation, and writing the short lines of copy that explain it.

| Page | What it does |
|---|---|
| 1 Cover | Address, prepared for and by, date |
| 2 Your home at a glance | Facts, what buyers will notice, sale history |
| 3 The market you are selling into | Four stats and what they mean for this sale |
| 4 What homes like yours have sold for | Sold comparables table and summary |
| 5 What buyers will compare you against | Active and pending competition |
| 6 Pricing strategy | Price scale, three options, the recommendation and why |
| 7 What you take home | Estimated net proceeds at each price |
| 8 Why TrueNorth | The listing fee and everything included in it |
| 9 What selling with us looks like | Six steps |
| 10 Next steps | Three steps, broker contact, disclosures |

Pages 8 to 10 and all branding come from `assets/brand.json`. Pages 1 to 7 come from the data file you write.

## Workflow

### 1. Pin down the subject and check its listing status

Get the full address and, if Alfredo has it, the seller's name for the cover. Then find out whether the home is currently listed for sale.

If it is listed with another brokerage, stop and tell Alfredo before building anything for the seller. Soliciting a listing that is under an exclusive agreement with another broker is a Code of Ethics problem (Article 16), and he needs to know the status, list price, days on market and price cuts either way, because they are the strongest pricing evidence there is. He decides how to proceed. A practice run or an expired listing is fine.

### 2. Gather the data

Best sources, in order:

1. **What Alfredo gives you.** A Stellar MLS or Hernando County MLS export, CMA report, or pasted listing sheets. This is the only source good enough to print without a draft mark.
2. **County records.** Hernando County Property Appraiser for living area, lot, year built and recorded sales.
3. **Public web research.** Listing portals and brokerage sites. These are often stale and sometimes mix up addresses on shared pages, so treat every line as a lead, not a fact.

Rules that protect Alfredo's license and the seller's trust:

- Never invent or estimate a comparable, a price, a date or a statistic. If you cannot find a figure, leave the field out. The script prints nothing for a missing value instead of a guess.
- Record a `source` for every comparable. When sources disagree, use the more authoritative one (MLS, then county, then portals) and tell Alfredo about the conflict.
- Only attach a fact to a property when the page is clearly about that exact address.
- If any comparable or subject fact did not come from the MLS or county record, set `"draft": true`. The deck then carries a draft line on the cover and in every footer until Alfredo verifies it. Do not remove the flag yourself; he confirms the data, then you rebuild.
- Do not put an owner's name from public records on the deck. Use `prepared_for` only when Alfredo supplies the name.

If web access is blocked in the session, say so and ask Alfredo for an MLS export instead of working from memory.

### 3. Choose the comparables

A seller will test every comp against their own home, so each one needs an obvious reason to be there.

- **Sold:** 4 to 8 closings. Start in the same subdivision and widen only as needed. Prefer the last 6 months, accept 12, and say so in the lede if you went further. Keep within about 20% of the subject's living area, similar age, same property type.
- **Active and pending:** 3 to 6 homes a buyer would tour the same afternoon. Include builder inventory in new communities; it is real competition.
- Separate builder closings from resales in the note. A new-construction sale usually sets a ceiling for a resale, not a target.
- Use the note column (40 characters or fewer) for the one thing that matters about that comp: "Resale on your street", "Pool", "Three price cuts first".
- Keep the ones that cut against the price the seller hopes for. Leaving them out is the fastest way to lose the listing later.

### 4. Form the pricing strategy

Give three options and mark exactly one as recommended:

- **Price to move:** just under the nearest competing listing or resale.
- **Market position:** where the sold comparables say the home sells in a normal marketing period. Usually the recommendation.
- **Test the market:** the highest price the evidence can defend at all.

Also set the recommended range (`range_low`, `range_high`), the ceiling ("the number we would not go above") with a one-line reason, and three rationale bullets that each cite a specific comp or number from pages 4 and 5.

How to reason about it:

- Weight recent resales in the same subdivision most. Actives show what has not worked yet; a home sitting unsold at a price is evidence against that price.
- Larger homes sell for less per square foot. Do not multiply the subject's square footage by a comp's price per square foot unless the sizes are close.
- Look at search brackets. $329,900 appears in searches capped at $330,000; $331,000 does not.
- If the subject has already been on the market, its own price history and days on market outrank everything else.
- This is Alfredo's opinion of value going out under his license. Present your recommendation to him as a draft with the reasoning, and expect him to adjust it.

### 5. Write the data file

Create a working folder and write `listing.json` in it. Read `references/data-schema.md` first: it documents every field, the length limits that keep text inside its box, and a complete example.

Where the working folder goes: in the truenorth-pm repo use `listing-presentations/<address-slug>/` at the repo root. That folder is git-ignored on purpose, because the repo is public and a client's CMA should not be. Anywhere else, use any folder that is not published.

The script computes price per square foot, the summary tiles, the price scale and the net proceeds. Do not type computed numbers into the data file, with one exception: numbers you quote inside sentences. Check those against the rendered pages.

### 6. Build

```bash
python3 scripts/build_deck.py <folder>/listing.json
python3 scripts/render_pdf.py <folder>/<slug>-seller-presentation.pptx --images <folder>/qa
```

The first command writes the .pptx and prints warnings for missing data. The second installs the bundled brand fonts if needed, writes the print PDF, and saves a JPEG of each page. It needs LibreOffice. If LibreOffice is not available, deliver the .pptx and tell Alfredo to export the PDF from PowerPoint.

Requires `python-pptx` and `Pillow` (`pip install python-pptx pillow` if missing).

### 7. Check every page

Look at each page image. You wrote the copy, so the usual failures are yours to catch:

- Text running past the bottom of a card or wrapping where one line was intended. Fix by cutting words, not by shrinking type.
- A sentence that quotes a number different from the table on the same page.
- A page with a missing section because a field was left out.
- A claim the data does not support, such as "sold in a week" when days on market is blank.

Rebuild after each fix. The deck is done when nothing overflows and every number in a sentence matches a number in a table.

### 8. Hand it over

Give Alfredo the .pptx and the PDF, then tell him, briefly:

- the recommended price and the one or two comps it rests on
- anything unverified or in conflict, and that the draft mark stays until he confirms it against the MLS
- anything he must decide or supply: seller name, a photo, mortgage payoff, a comp he knows better than the data does

## Writing the copy

The data file holds about 25 short lines of copy. They carry the whole argument, so write them the way Alfredo talks to a seller: plainly, in the second person, with the number in the sentence.

- "Two homes with your floor plan have sat unsold since May at $349,900 and $358,500." Not "The market has softened for comparable inventory."
- One idea per bullet. No bullet over two printed lines.
- No superlatives, no exclamation marks, no "dream home". The site's voice is direct and a little dry: "If the market says the price is wrong, you hear it from us early, not at day 60."
- Say the uncomfortable thing when the data says it. The promise on the website is an honest valuation with "the number we would not go above".
- Titles do not end in a period.

## Compliance that must survive every edit

These are on the deck by default. Do not remove or soften them.

- **Not an appraisal.** A CMA by a Florida licensee may not be called or presented as an appraisal. The back page says so. Never use "appraised value" or "appraisal" for this analysis anywhere.
- **Licensed name and numbers.** The back page carries the licensed brokerage name and both license numbers, as Florida advertising rules require. The sales side trades as TrueNorth Brokerage Group, so the deck uses the Brokerage Group logo and never the Property Management one.
- **Commissions.** The 2.5% listing fee always travels with the line that commissions are not set by law and are negotiable. Buyer-agent compensation is the seller's separate choice. Never present it as standard, required or customary, and never bake a buyer-agent percentage into the net sheet unless Alfredo asks for a specific scenario.
- **Fair housing.** Describe the home and the market, never the people. No comments on who lives in a neighborhood, on schools as a proxy for it, on safety, or on any protected class.
- **Net proceeds are estimates.** The disclaimer under the table stays.

## Brand

Everything is in `assets/brand.json`: colors (navy 0F2742, gold C29A4A, sand F6F1E7), fonts (Fraunces for display, Plus Jakarta Sans for text), contact details, license numbers, the 2.5% listing fee, the included marketing package and the process steps. They mirror the website repo (`src/lib/site.ts`, `src/lib/brokerage.ts`, `tailwind.config.ts`). If Alfredo changes an offer or a phone number, change it in `brand.json` so every future deck picks it up; when working inside the truenorth-pm repo, check that the two still agree and mention any mismatch.

Design choices worth keeping when you edit the script:

- Print first. Letter landscape, white content pages, navy only on the cover, the back page and a few cards. Body type is 9.5 to 12 point because this is read on paper at arm's length, not projected.
- The compass ring and the small gold diamond are the brand motifs. No stripes, no underlines beneath titles, no drop shadows.
- One recommended option, shown as the single navy card on the pricing page.

## Printing

Print the PDF, not the .pptx, at actual size on US Letter, landscape. Heavier paper (32 lb) suits a folder. The cover and back page are solid navy, so an office printer leaves a thin white edge unless it prints borderless; a print shop can trim to the edge. To edit the .pptx in PowerPoint with the right fonts, install the eight .ttf files in `assets/fonts` first (double-click each, then Install); without them PowerPoint substitutes a font and the text reflows.
