# listing.json reference

One JSON file per property. `scripts/build_deck.py` reads it and computes everything numeric (price per square foot, summary tiles, price scale, net proceeds). Leave out any field you cannot source; the script prints nothing for it instead of a guess.

Length limits are there because each line sits in a fixed box on a printed page. Going over wraps or overflows.

## Top level

| Field | Required | Notes |
|---|---|---|
| `draft` | yes | `true` unless every comparable and subject fact came from the MLS or county record. Adds a draft line to the cover and every footer. |
| `prepared_for` | no | Seller name for the cover. Only when Alfredo supplies it. |
| `prepared_date` | no | Printed as given, e.g. "January 14, 2027". Defaults to today. |
| `data_statement` | yes | One sentence for the back page: where the data came from and the date. |
| `subject` | yes | See below. |
| `market` | no | Omit and the market page is skipped. |
| `sold_lede`, `active_lede` | no | One line under each table title, 110 characters or fewer. |
| `sold_comps`, `active_comps` | yes / no | See below. Omit `active_comps` and that page is skipped. |
| `sold_takeaways`, `active_takeaways` | no | 2 or 3 bullets, each 150 characters or fewer. Shown under the table when there is room. |
| `comps_source`, `active_source` | no | Small italic source line at the foot of the comp pages. |
| `pricing` | yes | See below. |
| `net` | no | Net proceeds settings. See below. |

## subject

| Field | Notes |
|---|---|
| `address`, `city_state_zip` | Required. "7611 Odessa Ct", "Brooksville, FL 34613". |
| `community` | Subdivision name. |
| `beds`, `baths`, `sqft`, `year_built` | Numbers. Used in the comp table and for price per square foot. `baths` may be 2.5. |
| `lede` | One line under the page title, 110 characters or fewer. |
| `facts` | Up to 8 `[label, value]` pairs for the tiles. Values 22 characters or fewer. |
| `highlights` | 3 bullets under "What buyers will notice", each 120 characters or fewer. Features of the home only. |
| `history` | List of `{event, date, price}`. Printed as "Bought new Feb 2024: $358,100". Keep to 3 entries. |
| `comp_note` | Note shown on the subject's row in the sold table, 40 characters or fewer. |
| `photo` | Path to a photo, relative to the json. Used on the cover and page 2. Without it both pages use a navy panel with the compass. |
| `source` | Small source line for page 2. |

## market

| Field | Notes |
|---|---|
| `area`, `as_of` | "ZIP 34613", "November 2026". Shown under the title. |
| `stats` | Up to 4 of `{label, value, note}`. `value` 6 characters or fewer ("$326K", "96.9%", "72"). `note` 45 characters or fewer and should name the area and month. |
| `takeaways` | 3 bullets, each 150 characters or fewer, on what the numbers mean for this seller. |
| `source` | Source line. Name the publisher and month. |

## sold_comps

A list, newest first. Each item:

| Field | Notes |
|---|---|
| `address` | Street address only, 24 characters or fewer. |
| `sold_date` | `YYYY-MM-DD` or `YYYY-MM`. Printed as "Oct 2026". |
| `sold_price` | Number. |
| `list_price` | Number. Used for the sold-to-list tile, shown only when at least two thirds of the comps have one. Use the last list price before contract. |
| `beds`, `baths`, `sqft`, `year_built` | Numbers. |
| `dom` | Days on market. The average tile appears only when at least two thirds of the comps have one. |
| `note` | 40 characters or fewer. |
| `source` | URL or "Stellar MLS W7886209". Not printed; it is the audit trail, and the build warns when it is missing. |

## active_comps

Same shape, with `status` ("Active" or "Pending") and `list_price` in place of the sold fields.

## pricing

| Field | Notes |
|---|---|
| `lede` | One line under the title, 115 characters or fewer. The evidence in a sentence. |
| `options` | Usually three, lowest to highest: `{label, price, points, recommended}`. `label` 16 characters or fewer. `points` is 3 bullets of 42 characters or fewer each. Exactly one has `"recommended": true`. |
| `range_low`, `range_high` | The shaded band on the price scale. |
| `ceiling`, `ceiling_note` | "The number we would not go above" and a reason of 80 characters or fewer. Optional. |
| `rationale` | 3 bullets, each 130 characters or fewer, each citing a comp or a number from the tables. |

## net

All optional. Defaults suit a typical Hernando County resale.

| Field | Default | Notes |
|---|---|---|
| `listing_fee_pct` | from brand.json (2.5) | Change only if Alfredo agreed a different fee for this listing. |
| `seller_pays_title` | `true` | Owner's title insurance at the Florida promulgated rate. Customary for the seller in Hernando County; set `false` if the buyer will pay. |
| `closing_fees` | 1250 | Settlement fee, title search and recording, as one estimate. |
| `other_costs` | none | `[[label, amount], ...]`, e.g. `["HOA estoppel letter (estimate)", 300]`. |
| `mortgage_payoff` | none | When Alfredo has the figure, adds payoff and "Estimated cash to you" rows. |
| `not_included` | built in | Replace the bullets in the "Not in these figures" panel. |
| `skip` | `false` | `true` drops the page. |

Documentary stamps on the deed are always included at $0.70 per $100, the Florida rate outside Miami-Dade.

## Example

A fictional property, to show the shape. Do not reuse its numbers.

```json
{
  "draft": false,
  "prepared_for": "Dana and Chris Example",
  "prepared_date": "March 3, 2027",
  "data_statement": "Comparable data from Stellar MLS and Hernando County records as of March 2, 2027.",
  "subject": {
    "address": "123 Sample Ln",
    "city_state_zip": "Spring Hill, FL 34609",
    "community": "Sample Oaks",
    "beds": 3, "baths": 2, "sqft": 1750, "year_built": 2006,
    "lede": "A well kept three bedroom pool home on a corner lot in Sample Oaks.",
    "facts": [["Bedrooms", "3"], ["Bathrooms", "2"], ["Living area", "1,750 sq ft"], ["Year built", "2006"],
              ["Lot", "0.25 acre"], ["Garage", "2 car"], ["Pool", "Screened, heated"], ["Roof", "2021"]],
    "highlights": ["Screened and heated pool, resurfaced in 2024.", "Roof replaced in 2021, which matters to insurers and buyers.", "Corner lot with a side-entry garage."],
    "history": [{"event": "Bought", "date": "2015-06-12", "price": 162000}],
    "comp_note": "Pool, 2021 roof",
    "photo": "front.jpg",
    "source": "Sources: Stellar MLS and Hernando County Property Appraiser."
  },
  "market": {
    "area": "ZIP 34609", "as_of": "February 2027",
    "stats": [{"label": "Median sale price", "value": "$318K", "note": "ZIP 34609, February 2027"},
              {"label": "Median days on market", "value": "48", "note": "ZIP 34609, February 2027"},
              {"label": "Sold vs. list price", "value": "97.4%", "note": "ZIP 34609, February 2027"},
              {"label": "Months of supply", "value": "4.2", "note": "Hernando County, February 2027"}],
    "takeaways": ["Homes priced at the market are going under contract in about seven weeks.", "Sellers are giving up 2% to 3% from list on average.", "Pool homes are a small share of what is for sale right now."],
    "source": "Source: Stellar MLS, single family, February 2027."
  },
  "sold_lede": "Sample Oaks pool homes closed in the last six months.",
  "comps_source": "Source: Stellar MLS as of March 2, 2027.",
  "sold_comps": [
    {"address": "140 Sample Ln", "sold_date": "2027-01-22", "sold_price": 342000, "list_price": 349900, "beds": 3, "baths": 2, "sqft": 1802, "year_built": 2007, "dom": 31, "note": "Pool, original roof", "source": "Stellar MLS W0000001"},
    {"address": "88 Example Ct", "sold_date": "2026-12-05", "sold_price": 335000, "list_price": 339000, "beds": 3, "baths": 2, "sqft": 1710, "year_built": 2005, "dom": 22, "note": "Pool, 2022 roof", "source": "Stellar MLS W0000002"},
    {"address": "9 Placeholder Dr", "sold_date": "2026-10-18", "sold_price": 319000, "list_price": 329000, "beds": 3, "baths": 2, "sqft": 1766, "year_built": 2006, "dom": 54, "note": "No pool", "source": "Stellar MLS W0000003"}
  ],
  "sold_takeaways": ["Pool homes in Sample Oaks have closed between $335,000 and $342,000.", "The one sale without a pool closed about $20,000 lower."],
  "active_lede": "What a buyer can tour in Sample Oaks today.",
  "active_comps": [
    {"address": "61 Sample Ln", "status": "Active", "list_price": 354900, "beds": 3, "baths": 2, "sqft": 1790, "year_built": 2007, "dom": 67, "note": "Pool. One price cut", "source": "Stellar MLS W0000004"}
  ],
  "active_takeaways": ["The only competing pool home has sat for 67 days at $354,900."],
  "pricing": {
    "lede": "Pool homes here have closed from $335,000 to $342,000. The one asking more has not sold.",
    "range_low": 339000, "range_high": 345000,
    "ceiling": 349900, "ceiling_note": "The last sale started here and closed at $342,000.",
    "options": [
      {"label": "Price to move", "price": 334900, "points": ["Under every recent pool sale", "Likely multiple showings week one", "Least room to negotiate"]},
      {"label": "Market position", "price": 342000, "recommended": true, "points": ["Matches the best recent sale", "$13,000 under the one competitor", "Your newer roof supports it"]},
      {"label": "Test the market", "price": 349900, "points": ["Top of what the comps defend", "Same start as 140 Sample Ln", "Expect a longer marketing time"]}
    ],
    "rationale": ["140 Sample Ln, the closest match, closed at $342,000 in January with an original roof.", "Your 2021 roof is worth more to a buyer than that home's, which supports the top of the range.", "61 Sample Ln has not sold at $354,900 in 67 days, so the market has already said no above $350,000."]
  },
  "net": {"other_costs": [["HOA estoppel letter (estimate)", 300]], "mortgage_payoff": 118500}
}
```
