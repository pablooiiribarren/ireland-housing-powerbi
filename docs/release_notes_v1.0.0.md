# v1.0.0

Power BI report (PBIP) on house prices in Dublin and in the rest of Ireland, 2015–2025, built on the Residential Property Price Register and set against the CSO Residential Property Price Index. Own calculations, not official statistics.

## What this release contains

- The source of the repository at this tag: scripts, semantic model, report, tests and documentation.
- `PPR-ALL-no-addresses.zip`: the version of the register used for every published figure, **without addresses or Eircodes**.

## The data file

| | |
| --- | --- |
| File | `PPR-ALL-no-addresses.zip` (68,749,268 bytes) |
| sha256 of the zip | `1d0318b288186e2cf42df5d645301db9b53dbca2d0669e5ce46e05e791f1ea46` |
| sha256 of the CSV inside | `637883d117511cee8cb938d7e7f11db4c10bce2b9d496bfe9b4ad6906d7b9742` |
| Rows | 820,884 |
| Made from | `PPR-ALL.zip` downloaded from the PSRA on 2026-12-04, sha256 `b6e16779f3d0e309951a9ee1bbd1cb83da0525c9d901e816e21bd28d099b3b08` |
| Made by | `script/make_release_data.py` |

It is a **changed version** of the register:

- Kept as registered: date of sale, county, price, Not Full Market Price, VAT Exclusive, description of property, property size description. Rows keep their order.
- Removed: address and Eircode.
- Added: a SHA-256 hash of the address and Eircode as written, and a SHA-256 hash of the normalised address. They let the duplicate and bulk-sale rules give the same results.

This reduces the personal data passed on. It does not anonymise it: the register is public, so a row can be matched back to it, and anyone who has an address can compute its hash.

## Source, copyright and conditions

Source: Residential Property Price Register, © Property Services Regulatory Authority (PSRA), downloaded on 2026-12-04 from https://www.propertypriceregister.ie.

The PSRA allows free re-use under its terms (https://www.psr.ie/re-use-of-public-sector-information/): acknowledge the source and the PSRA's copyright, reproduce the information accurately, do not use it in a misleading way, do not use it mainly to advertise or promote a product or service, and do not use it for or in support of illegal, immoral, fraudulent or dishonest purposes. The PSRA accepts no liability for re-use, does not certify that the information is up to date or free of errors, and states that the register is not a property price index. Anyone who re-uses this file takes on the same conditions.

CSO tables in the repository: Central Statistics Office, © Government of Ireland, CC BY 4.0.

The code is under the MIT licence (`LICENSE`). The licence does not cover the data.

## Reproducing the figures

Follow "Reproduce from a clean clone" in `README.md`. The register file on the PSRA website changes every week, so only the file attached here gives the published figures.
