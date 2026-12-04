# House prices in Ireland: Dublin against the rest, 2015–2025 (Power BI)

**English** · [Español](README.es.md)

## Requirements

- **Windows** (tested on Windows 11).
- **Power BI Desktop** with support for Power BI projects (PBIP) (tested with 2.160.1151.0, Microsoft Store version).
- **Python 3.11** (tested with 3.11.9) and **Git**.
- **Internet connection** to get the packages and download the data.
- **Disk space:** about 350 MB in total: some 165 MB of downloaded data, 165 MB of Python virtual environment and 12 MB of Power BI data cache.
- **ADOMD.NET**, only for `script/verify.py compare` (see [Check the figures](#check-the-figures)). The script uses the copy that ships inside Power BI Desktop, so there is nothing else to install.

Step-by-step instructions are in [Open and reproduce](#open-and-reproduce).

## About

An independent Power BI project built on open data about house sales and house prices in Ireland. It is not an official publication and is not endorsed by the Property Services Regulatory Authority, the Central Statistics Office or any other public body. The figures are own calculations, not official statistics. The report is in English.

**Use of AI:** the technical work was done by Claude Code, Anthropic's coding agent, and the judgement calls were made by Claude by delegation from the author, Pablo, who chose the licence and how the data are published. It is all recorded in `docs/estado_proyecto.md` (in Spanish).

## The question

> How much have house prices risen in Dublin compared with the rest of Ireland since 2015, and how much of the rise in the median is down to what is sold and where?

Three measures of the rise are set side by side:

| Measure | What it is |
|---|---|
| Raw median | Median price of the sales included in the year, from the register |
| Mix-adjusted (stratified) index | Built here: holds the 2015 mix of county and new or second-hand fixed |
| RPPI | The CSO's official Residential Property Price Index |

Sales that look like bulk purchases can be handled in three ways: no rule, the rule used here (R5b: 3 or more sales with the same date, price and county) or a stricter one (R5: 2 or more). A statement is made here only if it holds under all three.

## Short answer

- Between 2015 and 2025 **prices rose much less in Dublin than in the rest of Ireland**. This holds for the raw median and for the mix-adjusted index under each of the three rules, and for the CSO's index.
- **Outside Dublin, part of the rise in the median is mix:** the mix-adjusted index rose less than the raw median under all three rules, with VAT added to new homes and with the strata weighted by value. The direction holds in those checks; the size does not ([how far it holds](#how-far-the-mix-effect-holds)).
- **In Dublin no direction is claimed:** with register prices the index rose slightly more than the median, but adding VAT to new homes turns that round. There the adjustment can only hold the new and second-hand mix, because Dublin is a single county.
- **No difference between the mix-adjusted index and the RPPI is claimed:** which of the two is higher depends on the bulk-sale rule.

Rises are those of the rule used (R5b), with the range over the three rules in brackets. The last two rows give the range only. All use register prices, which record new homes without VAT.

<!-- figures:results -->
|  | Dublin | Rest of Ireland |
| --- | --- | --- |
| Median price, 2025 (R5b) | €483,000 | €320,503 |
| Raw median rise, 2015–2025 | +63.7% (+62.9% to +72.7%) | +137.4% (+135.6% to +146.2%) |
| Mix-adjusted (stratified) rise | +65.6% (+64.6% to +74.1%) | +123.9% (+122.2% to +128.6%) |
| CSO RPPI rise | +70.5% | +125.3% |
| Mix-adjusted against raw median (points) | 1.4 to 1.8 above | 13.4 to 17.6 below |
| Mix-adjusted against RPPI (points) | 6.0 below to 3.5 above | 3.1 below to 3.3 above |
<!-- /figures:results -->

### Counties

<!-- figures:counties -->
In the 2025 stratified index (2015 = 100), over the three bulk-sale rules, Dublin stands between 164.6 and 174.1, rank 26 of 26 counties under each; the median of the counties runs from 231.9 to 237.6.
In Leitrim, Longford, Monaghan, Offaly new and second-hand sales are pooled (too few sales of one type in some year); they are among the 6 counties with the fewest included sales in 2025 (405 to 732). Do not read their rank as a finding, including Longford's first place under R5b.
<!-- /figures:counties -->

### How far the mix effect holds

The gap between the mix-adjusted index and the raw median depends on how it is built. These checks are not used elsewhere in the report; the last two rows show how much more of the new homes than of the second-hand ones the bulk-sale rule leaves out.

<!-- figures:robustness -->
|  | Dublin | Rest of Ireland |
| --- | --- | --- |
| Mix-adjusted against raw median, register prices (points, three rules) | 1.4 to 1.8 above | 13.4 to 17.6 below |
| The same with 13.5% VAT added to new homes (three rules) | 0.3 to 4.3 below | 18.7 to 25.3 below |
| The same with strata weighted by value, register prices (R5b) | 1.7 above | 21.4 below |
| Raw median rise with VAT added (R5b) | +65.8% | +146.0% |
| Mix-adjusted rise with value weights (R5b) | +65.4% | +116.0% |
| Share of new homes that R5b leaves out, 2015–2025 | 14.6% | 8.6% |
| Share of second-hand homes that R5b leaves out, 2015–2025 | 7.3% | 2.8% |
<!-- /figures:robustness -->

### Under each bulk-sale rule

<!-- figures:sensitivity -->
| Area | Rule | Raw median, 2015–2025 | Mix-adjusted |
| --- | --- | --- | --- |
| Dublin | No bulk-sale rule | +72.7% | +74.1% |
| Dublin | R5b (used) | +63.7% | +65.6% |
| Dublin | R5 | +62.9% | +64.6% |
| Rest of Ireland | No bulk-sale rule | +146.2% | +128.6% |
| Rest of Ireland | R5b (used) | +137.4% | +123.9% |
| Rest of Ireland | R5 | +135.6% | +122.2% |

The stratified index uses 48 strata: 2 in Dublin and 46 in the rest.
In Dublin the medians under the three bulk-sale rules differ by at most 9.8%, in 2015: €275,000 with no rule, €295,000 with R5b and €302,000 with R5.
<!-- /figures:sensitivity -->

## Report pages

The numbers in the visuals follow the regional format of whoever opens the report (Windows settings in Power BI Desktop). The screenshots were taken with an English-style format. The sentences that the model writes are always in Irish English. Every page ends with the same footer: sources, licences and download date, changes made to the data and the absence of endorsement.

### 1. Dublin vs rest of Ireland

Median price in 2025 and mix-adjusted rise since 2015 for Dublin and for the rest, and the yearly mix-adjusted index against the CSO index.

![Dublin vs rest of Ireland page](docs/img/page1-dublin-vs-rest.png)

### 2. How much is mix

For each area, the raw median, the mix-adjusted index and the CSO index; a table with the rises and, as ranges over the three rules, the differences between them; and what these can and cannot show.

![How much is mix page](docs/img/page2-mix.png)

### 3. Counties

Counties ranked by their mix-adjusted index in 2025, with a note on the four counties whose new and second-hand sales are pooled.

![Counties page](docs/img/page3-counties.png)

### 4. Data, rules and limits

Sources with licence and download date, records by exclusion reason, the Dublin median each year under each bulk-sale rule, the rises under each rule and the limits.

![Data, rules and limits page](docs/img/page4-data-rules-limits.png)

## Data sources and attribution

| Data | Publisher | Licence or reuse terms |
|---|---|---|
| Residential Property Price Register (PPR): every residential sale declared since 2010, [register website](https://www.propertypriceregister.ie/website/npsra/pprweb.nsf/page/ppr-home-en) | © Property Services Regulatory Authority (PSRA) | [PSRA re-use terms](https://www.psr.ie/re-use-of-public-sector-information/); no open licence is named |
| Residential Property Price Index (table HPM09) and residential dwelling transactions (table HPA02) | Central Statistics Office (CSO), © Government of Ireland | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) ([CSO copyright policy](https://www.cso.ie/en/aboutus/whoweare/copyrightpolicy/)) |
| CSO tables HPM02, HPQ01 and HPM05, downloaded while exploring; HPM02 is used only to check against official figures and no figure here uses the other two | Central Statistics Office (CSO), © Government of Ireland | CC BY 4.0 |

The PSRA allows free re-use of the register in any format under five conditions:

1. acknowledge the source and the PSRA's copyright when giving the information to others;
2. reproduce the information accurately;
3. do not use it in a misleading way;
4. do not use it for the principal purpose of advertising or promoting a product or service;
5. do not use it for, or in support of, illegal, immoral, fraudulent or dishonest purposes.

The PSRA accepts no liability for re-use and does not certify that the information is up to date or free from errors. It also states that the register is not a property price index. The data have been transformed by this project; neither institution endorses it.

**Changes made to the original data:**

- Duplicate records removed: rows identical in every column, and rows with the same date, county, price and normalised address.
- Sales marked Not Full Market Price, probable bulk sales and prices below €25,000 are kept as records but left out of the price measures.
- Description of property, written in English or Irish, mapped to new or second-hand.
- Prices used as registered: no VAT is added.
- Address and Eircode are used only by the duplicate and bulk-sale rules; the model does not load them.
- Medians, the mix-adjusted index and rises computed by this project.
- CSO tables converted from JSON-stat to tidy CSV without filtering (`data/ref/rppi_hpm09.csv`, `data/ref/cso_hpa02.csv`); monthly index values averaged by year; in the model, HPA02 limited to executed transactions of all buyer types by county.

**The register is not in this repository, and neither is any address or Eircode.** What is published is the manifest, `data/manifest.json`, with the address, size, sha256 and download date of every file used (see [Download the data](#3-download-the-data)).

## Data model

A star schema in Import mode. All relationships are many-to-one with single-direction filtering.

```mermaid
erDiagram
    dim_date ||--o{ fact_sale : sale_date
    dim_geography ||--o{ fact_sale : county
    dim_property ||--o{ fact_sale : dwelling_status
    dim_date ||--o{ fact_rppi : month_start
    dim_rppi_series ||--o{ fact_rppi : series_code
    dim_date ||--o{ fact_cso_transactions : year_start
    dim_geography ||--o{ fact_cso_transactions : county
    dim_source
```

<!-- figures:tables -->
| Table | Rows | Content |
| --- | --- | --- |
| `fact_sale` | 819,668 | One register record after the two duplicate rules, with its exclusion reason |
| `fact_rppi` | 4,560 | Monthly CSO price index values by series |
| `fact_cso_transactions` | 3,744 | CSO transactions by year, county, dwelling status and type of sale |
| `dim_date` | 8,035 | Calendar |
| `dim_geography` | 26 | County and area (Dublin or the rest) |
| `dim_property` | 2 | New or second-hand |
| `dim_rppi_series` | 20 | Series of the price index |
| `dim_source` | 3 | Sources, licences and download dates, read from the manifest |

The model has 75 DAX measures.
<!-- /figures:tables -->

The data are transformed in Power Query. `dim_source` has no relationships. Prices are only exposed through measures.

## Key decisions

### Cleaning and exclusion rules

<!-- figures:records -->
- 820,884 rows in the downloaded register file
- 1,216 duplicate rows removed (R3 and R3b)
- 819,668 records in the model
- 732,622 of them enter the price measures (all years)
- 628,926 records dated 2015–2025
- 560,815 of them enter the price measures
<!-- /figures:records -->

<!-- figures:rules -->
| Rule | Criterion | Rows (applied in this order) |
| --- | --- | --- |
| R3 | Identical in every column: one kept | 1,093 |
| R3b | Same date, county, price and normalised address: one kept | 123 |
| R4 | Marked Not Full Market Price | 41,503 |
| R5b | Same date, price and county in groups of 3 or more rows with different addresses | 40,647 |
| R6c | Price below €25,000 | 4,896 |
<!-- /figures:rules -->

- R3 and R3b remove rows from the model. R4, R5b and R6c keep the record, with its reason, but leave it out of the price measures. Sales counts include it.
- The floor in R6c is the CSO's minimum price for a market sale ([RPPI technical paper](https://www.cso.ie/en/media/csoie/methods/residentialpropertypriceindex/RPPI_Technical_Paper.pdf), table 2).
- High prices are not excluded. Near-duplicates that differ in date or price have no rule.
- Only the complete years 2015–2025 are compared. 2026 is partial and is left out.
- Geography is the county.

### Bulk sales

- R5b leaves out groups of sales with the same date, price and county, on the judgement that many are bulk purchases where the register may show a total or an apportioned price on each address. This is not verified: the register does not mark bulk sales and no sample was checked by hand. Most rows it leaves out are second-hand at prices a single dwelling could have, so some ordinary coincidences are left out too.
- **Why R5b and not R5.** The stricter rule R5 also leaves out groups of exactly 2. Chance alone would produce most of them (table below), above all at round prices, so we infer that R5 would remove mostly ordinary sales. R5b removes only groups of 3 or more, and most of their rows are more than chance gives. We take those groups to be mainly portfolios bought by companies, funds or public bodies. The CSO index covers household purchases only, so such purchases are outside it.
- **How far that reason goes.** The last step is a judgement, not something the register shows: it does not say who bought. A purchase of several homes by a household does count in the CSO index. Many groups of exactly 3 could be coincidences, and some groups may be new homes sold to households at the same price on the same day. R5b also weighs more on new homes than on second-hand ones ([table](#how-far-the-mix-effect-holds)).
- **Evidence against.** Pairs where neither price is round look different: with the groups of 3 or more left out of the shuffle, chance explains only a small part of them, which argues that many are not coincidences. R5b keeps them.
- **About the estimate.** It assumes that, within a county, month and dwelling status, which price falls on which day is arbitrary. The ranges below run over two ways of doing it: shuffling every sale, or leaving out first the sales in groups of 3 or more. The first lets large groups feed chance and so overstates it, in some rows beyond what is observed.
- Because the choice is not settled by the data, differences with the raw median and with the RPPI are published only as ranges over the three rules.

<!-- figures:chance -->
| Same date, price and county | In the data | Expected by chance |
| --- | --- | --- |
| Groups of exactly 2, both prices round | 28,921 | 84% to 98% |
| Groups of exactly 2, neither price round | 2,900 | 20% to 103% |
| Groups of exactly 2 | 33,043 | 79% to 99% |
| Groups of exactly 3 | 4,524 | 49% to 93% |
| Rows in groups of 3 or more | 46,440 | 17% to 47% |
<!-- /figures:chance -->

### Mix-adjusted (stratified) index

For each stratum (county × new or second-hand) and year, the median of the included sales is taken. The index of a year is the weighted average of each stratum's median divided by its median in 2015, with the number of included sales in 2015 as fixed weights, times 100. If a county has fewer than 30 included sales of new or of second-hand homes in any year, its two strata are pooled in all years.

### Comparison with the official index

The RPPI series used are "Dublin - all residential properties" and "National excluding Dublin - all residential properties" (table HPM09). The annual value is the mean of the twelve monthly values. The CSO's base is 2015 = 100 and the series are not rebased.

- **Mix-adjusted against raw median** is how far the median moves differently once county and new or second-hand mix is held fixed with this method. It is not a unique measure of the effect of mix: the size changes with the weights and with VAT.
- **Mix-adjusted against RPPI** is what is left: things the register does not record, differences in scope and method, and the handling of bulk sales.

Register counts and medians were also checked against the CSO transaction tables. The tables are in `docs/contrast.md`; which explanations hold is discussed in `docs/estado_proyecto.md` (in Spanish). Blocks A to E of that file only remove exact duplicates and Not Full Market Price rows; block F applies the rules above and sets the medians under the three rules beside the CSO's, for all buyers and for households. It does not settle which rule is right.

## Limitations

What can be said: how the median of included sales changed in Dublin, in the rest of the country and in each county; how the official RPPI changed in Dublin and in the country without Dublin; and that outside Dublin the median rose more than it did with the county and new or second-hand mix held fixed.

What cannot be said: whether the mix-adjusted index rose more or less than the RPPI; the size of the effect of mix as a single figure, or its direction in Dublin; that the difference with the RPPI is a composition effect, since size, dwelling type, energy rating, type of buyer and the CSO's method also differ; why prices rose; or anything about price per square metre or areas smaller than a county.

- The register does not distinguish houses from apartments and has no usable floor area.
- It does not say who bought (household, company or public body). The RPPI covers household purchases at market price only.
- Prices of new homes are meant to exclude VAT, with exceptions in the data, and are used as registered. CSO price levels include VAT, so they are not comparable for new homes.
- The share of new homes grew, most outside Dublin, and almost all are recorded without VAT. This changes the raw median rise and its gap to the mix-adjusted index.
- Eircode is missing for most of the period and addresses are free text.
- In Dublin the index only holds the new and second-hand mix fixed; in the counties with pooled strata that mix is not held fixed.
- The bulk-sale rule is an unverified judgement and the size of the headline figures depends on it.
- The index weights strata by their number of sales in 2015. Weighting them by value gives a smaller rise outside Dublin and so a larger effect of mix.
- The calendar of the model ends on 31 December 2026: to use later sales it has to be extended in `dim_date` and in `script/verify.py`.
- The automatic check of the README figures looks at the figure blocks and at digits elsewhere; it does not check numbers written in words or whether a sentence follows from its figures.
- Some possible duplicates cannot be resolved and are kept. No sample was checked by hand.
- The latest months of the register are incomplete because sales are declared after closing.
- The report was checked with queries and screenshots; interactive use was not tested by hand.
- Separate Claude agents, without the context of the work, reviewed the repository twice; the findings of the second review and what was done about each are in `docs/estado_proyecto.md`. This is not a review by a person.

## Open and reproduce

Steps 1 to 3 and the calculation of the expected values were reproduced from a fresh clone on 4 December 2026. Steps 4 and 5 and the comparison with the model were done from a fresh clone the same day with an earlier version of the report, and have not been repeated from a clone since. What else was not tried is marked as such. All commands are for PowerShell.

### 1. Clone

Choose a short path, because the report has long file names.

```powershell
git clone https://github.com/pablooiiribarren/ireland-housing-powerbi.git
cd ireland-housing-powerbi
```

Run every command below from this folder (the repository root).

### 2. Python environment

```powershell
py -3.11 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

If `pip` fails with `CERTIFICATE_VERIFY_FAILED` (seen with pip 24.0 when an antivirus or proxy inspects HTTPS), run `.venv\Scripts\python -m pip install --use-feature=truststore -r requirements.txt`.

### 3. Download the data

```powershell
.venv\Scripts\python script\download_data.py   # register -> data/raw/, CSO tables -> data/ref/
.venv\Scripts\python script\prepare_ref.py     # CSO tables as CSV -> data/ref/
```

If the register website returns a web page instead of the zip file (not seen in the tests), download `PPR-ALL.zip` by hand and run `.venv\Scripts\python script\download_data.py --ppr-file <path to the zip>` (not tried against the website).

The download took less than a minute in the test.

**Check that you got the same data.** The script records in `data/manifest.json` what it downloaded: a file identical to the published one keeps its published entry, and a different one gets its new sha256 and your download date. If everything is the same, `git status` shows nothing. To see it file by file:

```powershell
$published = (git show HEAD:data/manifest.json | Out-String | ConvertFrom-Json).files
foreach ($f in (Get-Content data\manifest.json -Raw -Encoding UTF8 | ConvertFrom-Json).files) {
  $same = ($published | Where-Object path -eq $f.path).sha256 -eq $f.sha256
  "{0}: {1}" -f $f.path, $(if ($same) { "same" } else { "DIFFERENT" })
}
```

The published files are these:

<!-- figures:sources -->
| File | From | Licence | Downloaded | sha256 |
| --- | --- | --- | --- | --- |
| PPR-ALL.zip | [link](https://www.propertypriceregister.ie/website/npsra/ppr/npsra-ppr.nsf/Downloads/PPR-ALL.zip/%24FILE/PPR-ALL.zip) | PSRA re-use terms | 2026-12-04 | `b6e16779f3d0e309951a9ee1bbd1cb83da0525c9d901e816e21bd28d099b3b08` |
| PPR-ALL.csv | inside PPR-ALL.zip | PSRA re-use terms | 2026-12-04 | `965fe29ddd7a4d86c16aa9cbf14f933250ac28146da33b6d3f187cd9531b4ca1` |
| CSO HPM09 | [link](https://ws.cso.ie/public/api.restful/PxStat.Data.Cube_API.ReadDataset/HPM09/JSON-stat/2.0/en) | CC BY 4.0 | 2026-12-04 | `d130557c03cf73fb0af48e69a5a64d8668d4e8c88491b96a43f9e46e75236dda` |
| CSO HPQ01 | [link](https://ws.cso.ie/public/api.restful/PxStat.Data.Cube_API.ReadDataset/HPQ01/JSON-stat/2.0/en) | CC BY 4.0 | 2026-12-04 | `cc0b8265ea78955d94127c3b60fe4ab6c63024bf15b7aa82af068c17feb9b3e6` |
| CSO HPM02 | [link](https://ws.cso.ie/public/api.restful/PxStat.Data.Cube_API.ReadDataset/HPM02/JSON-stat/2.0/en) | CC BY 4.0 | 2026-12-04 | `e85f4755b5497e2a6c4dbbcff5741c33e9d09f039e86489e4cfb0e31eb40f064` |
| CSO HPA02 | [link](https://ws.cso.ie/public/api.restful/PxStat.Data.Cube_API.ReadDataset/HPA02/JSON-stat/2.0/en) | CC BY 4.0 | 2026-12-04 | `2aeb302b2c58aadd3b0e8a4b4ff0f3f8c00db6b2350b80025a0edb282358905f` |
| CSO HPM05 | [link](https://ws.cso.ie/public/api.restful/PxStat.Data.Cube_API.ReadDataset/HPM05/JSON-stat/2.0/en) | CC BY 4.0 | 2026-12-04 | `03b8896049b057a4d9ed074bc0ce4511fbb9dff6b0a2698ef16b12bf2906da42` |
<!-- /figures:sources -->

- **The PSRA updates the register every week.** A download made later will not match `PPR-ALL.csv`, **and the figures may then differ from the ones published here.** Previous versions are not offered by the PSRA as far as this project knows.
- The CSO revises its tables too. A different sha256 means the publisher revised or added data.
- The report footer carries the download date of the published files as fixed text. With newer data, the table on page 4 shows your date and the footer does not.
- With files other than the published ones, `verify.py report` and `verify.py readme` fail, because the footer and the figures of the READMEs belong to those files.

### 4. Point the model to your copy of the data

Open `powerbi\ireland-housing.pbip` in Power BI Desktop. The visuals are empty, because imported data are not stored in the repository.

The Power Query parameter `DataFolder` holds the absolute path of the `data` folder and ships with the author's location. Change it: *Home → Transform data* (the arrow under the button) *→ Edit parameters*, and put the full path of the `data` folder of your clone, without a trailing backslash (for example `C:\work\ireland-housing-powerbi\data`). Press *OK* and apply the change.

### 5. Refresh the whole model

Press **Home → Refresh** and wait until it finishes; it reads the whole register.

- **Applying the new parameter is not enough.** It may leave the date, county and property-type tables empty and the visuals blank.
- To check that everything loaded, open the table view and compare the row counts with [Data model](#data-model) (with the published files).
- You do not need to save. Saving from Power BI Desktop rewrites some project files, and Git will show them as changed.

## Check the figures

Result figures are computed twice: by the DAX measures of the model and by `script/verify.py`, which uses only the Python standard library, shares no code with the model or the other scripts and reads the price index from the original JSON file.

```powershell
.venv\Scripts\python script\verify.py expected   # from the raw files -> docs/expected_metrics.json
git diff --stat docs/expected_metrics.json       # no output: identical to the published values
.venv\Scripts\python script\verify.py compare    # the model against those values
.venv\Scripts\python script\verify.py report     # footer and fixed texts of the report
.venv\Scripts\python script\verify.py readme     # figures of both READMEs
```

- `compare` needs the project open in Power BI Desktop and **fully refreshed** (step 5), and it must be the only Power BI Desktop window. It reads the model through the ADOMD.NET library that ships with Power BI Desktop (`script/export_measures.ps1`), tested with the Microsoft Store version only. It rewrites `docs/model_export.json`.
- `report` checks that every page has the same footer, with the download dates of the manifest, and that no result figure is typed by hand in the report.
- `readme` checks the figures of both READMEs against the expected values and the manifest, and that the two have the same structure.
- It does not check drawing (colours, layout, truncated labels): that was done by looking at screenshots.

<!-- figures:validation -->
`verify.py compare` compares 2,235 values from the model with the ones computed from the raw data (0 differences in the last export, `docs/model_export.json`) and checks that it detects 22 errors injected on purpose.
<!-- /figures:validation -->

- `readme` also checks that the counts per cleaning rule, the chance estimate and the checks on the mix effect come out the same in a second script, `script/profile_raw.py`, and that the model definition is the one of the last export.
- The rows removed by R3 and R3b separately are only checked between the two scripts, because the model receives the data after both rules.
- Tests of the scripts use synthetic data: `.venv\Scripts\python script\tests\test_pipeline.py` and `.venv\Scripts\python script\tests\test_verify.py`.

Two limits of this check: both implementations were written by the same AI agent from the same definitions, so a mistake in a definition would appear in both; and agreement says nothing about whether a method is the right one.

## Licence

The code, the Power BI semantic model and report definitions, and the documentation written for this project are released under the [MIT licence](LICENSE).

The MIT licence does **not** cover third-party material, which keeps its own terms (see [Data sources and attribution](#data-sources-and-attribution)):

- the data, and everything derived from them: the tables in `data/ref/`, the figures in the documentation, the report and `docs/expected_metrics.json` and `docs/model_export.json`, and the screenshots in `docs/img/`. Register data stay under the PSRA re-use terms; CSO data are CC BY 4.0;
- the texts of the PSRA and the CSO quoted in the documentation;
- the base theme file shipped by Power BI Desktop under `powerbi/ireland-housing.Report/StaticResources/SharedResources/`, which belongs to Microsoft.

## Repository layout

| Path | Content |
|---|---|
| `powerbi/` | Power BI project: semantic model (TMDL) and report (PBIR) |
| `script/` | Download, preparation, profiling and verification scripts, DAX queries and tests |
| `data/` | Download manifest and CSO reference tables (`ref/`); the register (`raw/`) is not versioned |
| `requirements.txt` | Python dependencies of the scripts |
| `LICENSE` | MIT licence for the code (data keep their own terms) |
| `CLAUDE.md` | Working rules given to the AI agent (Spanish) |
| `docs/estado_proyecto.md` | Project log with decisions and validations (Spanish) |
| `docs/brief_informe.md` | Report design brief (Spanish) |
| `docs/` | Profiling, contrast with official figures and expected values |
| `docs/img/` | Report screenshots |
