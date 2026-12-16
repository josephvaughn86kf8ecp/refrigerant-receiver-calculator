# Refrigerant Receiver Charge Calculator

Free public-use calculator based on the DuPont Suva Refrigerant Piping Handbook
(Section 1, Refrigerant Receivers): R-22 capacities at 90°F and 90% full,
density 72.71 lb/ft³, converted to alternate refrigerants with DuPont's
published factors.

**Inputs:** refrigerant type, receiver diameter (in), height/length (in), fill %.
**Output:** calculated charge in lbs.

Verified against the handbook table and worked example
(12¾" × 72" R-407C: 285 lbs calculated vs 283 lbs in the book).

API: `/api/calculate?refrigerant=R-407C&diameter_in=12.75&length_in=72`

Built and hosted by [FullSite Solutions](https://fullsitesolutions.com).
Free for public use.
