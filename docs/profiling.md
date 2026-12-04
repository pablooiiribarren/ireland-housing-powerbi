# PPR raw profiling

Generated 2026-12-04T18:39:58 by `script/profile_raw.py` from `PPR-ALL.csv` (820,884 data rows).
Addresses are not reproduced; `row_id` = data-row number in the CSV.


## 1. File, encoding and headers

- Encoding detected: **cp1252** (UTF-8 BOM: False; bytes >= 0x80: 823,532; byte 0x80 = cp1252 euro: 820,885)
- Note: not valid UTF-8 (first error at byte 56)
- Headers in file: ['Date of Sale (dd/mm/yyyy)', 'Address', 'County', 'Eircode', 'Price (€)', 'Not Full Market Price', 'VAT Exclusive', 'Description of Property', 'Property Size Description']
- Mapping: {'Date of Sale (dd/mm/yyyy)': 'date_raw', 'Address': 'address', 'County': 'county', 'Eircode': 'eircode', 'Price (€)': 'price_raw', 'Not Full Market Price': 'nfmp_raw', 'VAT Exclusive': 'vat_excl_raw', 'Description of Property': 'description', 'Property Size Description': 'size_desc'}
- Unmapped headers: none
- Optional columns absent: ['postal_code']


## 2. Date and price formats

- Dates not matching dd/mm/yyyy: **0**
- Sale date range: 2010-01-01 .. 2026-11-27
- Sale dates after profiling date (2026-12-04): 0
- Sale dates before 2010-01-01: 0
- Prices that failed to parse: **0**

Price string formats:

| index | rows |
|---|---|
| €#,###.## (euro sign, thousands comma, 2 decimals) | 820,884 |


## 3. Rows by year and county

### By year
| year | rows |
|---|---|
| 2010 | 21,007 |
| 2011 | 18,446 |
| 2012 | 25,375 |
| 2013 | 30,228 |
| 2014 | 43,676 |
| 2015 | 49,166 |
| 2016 | 49,942 |
| 2017 | 55,025 |
| 2018 | 57,467 |
| 2019 | 59,070 |
| 2020 | 49,561 |
| 2021 | 59,609 |
| 2022 | 62,769 |
| 2023 | 63,392 |
| 2024 | 61,576 |
| 2025 | 62,111 |
| 2026 | 52,464 |

### By county
| county | rows |
|---|---|
| Dublin | 257,243 |
| Cork | 90,892 |
| Kildare | 44,860 |
| Galway | 39,437 |
| Meath | 34,171 |
| Limerick | 30,048 |
| Wexford | 28,717 |
| Wicklow | 27,748 |
| Louth | 23,175 |
| Waterford | 22,475 |
| Kerry | 22,211 |
| Tipperary | 21,914 |
| Donegal | 21,759 |
| Mayo | 19,536 |
| Clare | 18,338 |
| Westmeath | 15,868 |
| Laois | 13,695 |
| Kilkenny | 13,266 |
| Cavan | 12,055 |
| Sligo | 11,944 |
| Roscommon | 11,531 |
| Offaly | 10,529 |
| Carlow | 8,918 |
| Leitrim | 7,189 |
| Longford | 6,896 |
| Monaghan | 6,469 |

### County x year
| county | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Carlow | 231 | 183 | 266 | 375 | 438 | 529 | 535 | 536 | 685 | 677 | 524 | 714 | 723 | 714 | 666 | 650 | 472 |
| Cavan | 305 | 276 | 331 | 511 | 836 | 811 | 778 | 844 | 853 | 832 | 721 | 905 | 912 | 859 | 830 | 802 | 649 |
| Clare | 507 | 433 | 578 | 642 | 1,048 | 1,195 | 1,184 | 1,302 | 1,249 | 1,242 | 1,103 | 1,402 | 1,400 | 1,338 | 1,268 | 1,322 | 1,125 |
| Cork | 2,272 | 2,108 | 2,764 | 3,255 | 4,678 | 5,433 | 5,670 | 5,897 | 6,106 | 6,578 | 5,505 | 6,473 | 6,654 | 7,163 | 7,071 | 7,216 | 6,049 |
| Donegal | 636 | 534 | 703 | 765 | 1,209 | 1,509 | 1,472 | 1,335 | 1,494 | 1,556 | 1,381 | 1,701 | 1,631 | 1,520 | 1,525 | 1,446 | 1,342 |
| Dublin | 6,943 | 5,907 | 8,926 | 10,520 | 14,182 | 15,443 | 15,814 | 17,996 | 18,704 | 18,463 | 14,791 | 17,099 | 18,493 | 18,923 | 19,315 | 19,245 | 16,479 |
| Galway | 950 | 957 | 1,172 | 1,586 | 2,433 | 2,834 | 2,581 | 2,791 | 2,661 | 2,777 | 2,371 | 2,819 | 2,828 | 2,911 | 2,662 | 2,794 | 2,310 |
| Kerry | 628 | 572 | 762 | 883 | 1,219 | 1,429 | 1,496 | 1,668 | 1,668 | 1,601 | 1,375 | 1,664 | 1,743 | 1,547 | 1,470 | 1,336 | 1,150 |
| Kildare | 1,049 | 798 | 1,063 | 1,332 | 1,884 | 2,303 | 2,331 | 2,855 | 3,119 | 3,500 | 2,850 | 3,508 | 3,960 | 4,208 | 3,387 | 3,576 | 3,137 |
| Kilkenny | 343 | 354 | 464 | 477 | 691 | 780 | 723 | 804 | 874 | 933 | 744 | 968 | 961 | 1,027 | 1,060 | 1,077 | 986 |
| Laois | 331 | 327 | 433 | 423 | 657 | 670 | 783 | 792 | 840 | 912 | 747 | 1,079 | 1,024 | 1,226 | 1,222 | 1,228 | 1,001 |
| Leitrim | 143 | 182 | 206 | 346 | 392 | 486 | 509 | 500 | 495 | 464 | 446 | 559 | 574 | 535 | 494 | 461 | 397 |
| Limerick | 759 | 729 | 841 | 923 | 1,641 | 2,030 | 1,938 | 2,102 | 2,155 | 2,181 | 1,886 | 2,188 | 2,303 | 2,231 | 2,116 | 2,241 | 1,784 |
| Longford | 145 | 142 | 211 | 264 | 450 | 488 | 463 | 411 | 475 | 455 | 400 | 614 | 550 | 495 | 481 | 494 | 358 |
| Louth | 540 | 462 | 669 | 767 | 1,191 | 1,292 | 1,258 | 1,372 | 1,590 | 1,730 | 1,368 | 1,703 | 1,832 | 1,801 | 1,765 | 2,057 | 1,778 |
| Mayo | 424 | 462 | 594 | 618 | 1,068 | 1,317 | 1,229 | 1,292 | 1,289 | 1,319 | 1,249 | 1,580 | 1,565 | 1,503 | 1,414 | 1,438 | 1,175 |
| Meath | 855 | 618 | 810 | 1,005 | 1,649 | 1,661 | 1,725 | 2,359 | 2,599 | 2,701 | 2,307 | 2,611 | 2,827 | 2,772 | 2,603 | 2,860 | 2,209 |
| Monaghan | 221 | 149 | 176 | 243 | 341 | 352 | 413 | 475 | 434 | 391 | 374 | 463 | 549 | 541 | 461 | 470 | 416 |
| Offaly | 244 | 210 | 298 | 327 | 504 | 581 | 622 | 692 | 662 | 706 | 641 | 808 | 932 | 878 | 873 | 788 | 763 |
| Roscommon | 286 | 233 | 361 | 518 | 569 | 723 | 685 | 739 | 879 | 818 | 741 | 935 | 942 | 898 | 803 | 764 | 637 |
| Sligo | 322 | 234 | 376 | 423 | 704 | 671 | 788 | 781 | 952 | 870 | 675 | 954 | 990 | 870 | 749 | 856 | 729 |
| Tipperary | 555 | 498 | 612 | 734 | 961 | 1,282 | 1,394 | 1,585 | 1,608 | 1,666 | 1,415 | 1,651 | 1,740 | 1,719 | 1,596 | 1,557 | 1,341 |
| Waterford | 459 | 507 | 590 | 746 | 1,136 | 1,284 | 1,477 | 1,396 | 1,598 | 1,581 | 1,407 | 1,760 | 1,898 | 1,786 | 1,767 | 1,645 | 1,438 |
| Westmeath | 410 | 369 | 432 | 538 | 952 | 972 | 992 | 998 | 1,036 | 1,185 | 952 | 1,127 | 1,201 | 1,298 | 1,156 | 1,225 | 1,025 |
| Wexford | 731 | 626 | 947 | 1,019 | 1,503 | 1,679 | 1,636 | 1,828 | 1,817 | 1,951 | 1,849 | 2,177 | 2,363 | 2,256 | 2,226 | 2,179 | 1,930 |
| Wicklow | 718 | 576 | 790 | 988 | 1,340 | 1,412 | 1,446 | 1,675 | 1,625 | 1,981 | 1,739 | 2,147 | 2,174 | 2,373 | 2,596 | 2,384 | 1,784 |

### Last 15 whole calendar months by sale month (filing lag: recent months fill in over time)
| sale_date | rows |
|---|---|
| 2025-09 | 5,628 |
| 2025-10 | 5,880 |
| 2025-11 | 5,251 |
| 2025-12 | 7,565 |
| 2026-01 | 3,597 |
| 2026-02 | 4,110 |
| 2026-03 | 4,860 |
| 2026-04 | 4,530 |
| 2026-05 | 4,881 |
| 2026-06 | 5,111 |
| 2026-07 | 5,774 |
| 2026-08 | 4,905 |
| 2026-09 | 5,539 |
| 2026-10 | 5,758 |
| 2026-11 | 3,399 |


## 4. Categorical values (incl. possible Irish-language text)

### `county` (26 distinct)

| index | rows | non_ascii | irish_hint |
|---|---|---|---|
| 'Dublin' | 257,243 | False | False |
| 'Cork' | 90,892 | False | False |
| 'Kildare' | 44,860 | False | False |
| 'Galway' | 39,437 | False | False |
| 'Meath' | 34,171 | False | False |
| 'Limerick' | 30,048 | False | False |
| 'Wexford' | 28,717 | False | False |
| 'Wicklow' | 27,748 | False | False |
| 'Louth' | 23,175 | False | False |
| 'Waterford' | 22,475 | False | False |
| 'Kerry' | 22,211 | False | False |
| 'Tipperary' | 21,914 | False | False |
| 'Donegal' | 21,759 | False | False |
| 'Mayo' | 19,536 | False | False |
| 'Clare' | 18,338 | False | False |
| 'Westmeath' | 15,868 | False | False |
| 'Laois' | 13,695 | False | False |
| 'Kilkenny' | 13,266 | False | False |
| 'Cavan' | 12,055 | False | False |
| 'Sligo' | 11,944 | False | False |
| 'Roscommon' | 11,531 | False | False |
| 'Offaly' | 10,529 | False | False |
| 'Carlow' | 8,918 | False | False |
| 'Leitrim' | 7,189 | False | False |
| 'Longford' | 6,896 | False | False |
| 'Monaghan' | 6,469 | False | False |

### `nfmp_raw` (2 distinct)

| index | rows | non_ascii | irish_hint |
|---|---|---|---|
| 'No' | 779,125 | False | False |
| 'Yes' | 41,759 | False | False |

### `vat_excl_raw` (2 distinct)

| index | rows | non_ascii | irish_hint |
|---|---|---|---|
| 'No' | 675,494 | False | False |
| 'Yes' | 145,390 | False | False |

### `description` (5 distinct)

| index | rows | non_ascii | irish_hint |
|---|---|---|---|
| 'Second-Hand Dwelling house /Apartment' | 673,050 | False | False |
| 'New Dwelling house /Apartment' | 147,785 | False | False |
| 'Teach/Árasán Cónaithe Atháimhe' | 45 | True | True |
| 'Teach/Árasán Cónaithe Nua' | 3 | True | True |
| 'Teach/?ras?n C?naithe Nua' | 1 | False | True |

### `size_desc` (7 distinct)

| index | rows | non_ascii | irish_hint |
|---|---|---|---|
| '' | 768,036 | False | False |
| 'greater than or equal to 38 sq metres and less than 125 sq metres' | 38,107 | False | False |
| 'greater than 125 sq metres' | 6,846 | False | False |
| 'greater than or equal to 125 sq metres' | 4,625 | False | False |
| 'less than 38 sq metres' | 3,267 | False | False |
| 'níos mó ná nó cothrom le 38 méadar cearnach agus níos lú ná 125 méadar cearnach' | 2 | True | True |
| 'n?os l? n? 38 m?adar cearnach' | 1 | False | True |

### `description` x year

| index | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 'New Dwelling house /Apartment' | 5,314 | 2,955 | 3,174 | 3,893 | 5,422 | 6,242 | 6,877 | 9,357 | 11,107 | 11,359 | 9,446 | 9,572 | 11,005 | 12,111 | 12,946 | 14,480 | 12,525 |
| 'Second-Hand Dwelling house /Apartment' | 15,689 | 15,488 | 22,195 | 26,332 | 38,251 | 42,921 | 43,062 | 45,666 | 46,358 | 47,708 | 40,113 | 50,034 | 51,762 | 51,279 | 48,626 | 47,628 | 39,938 |
| 'Teach/?ras?n C?naithe Nua' | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 'Teach/Árasán Cónaithe Atháimhe' | 3 | 3 | 5 | 3 | 2 | 3 | 3 | 2 | 2 | 3 | 2 | 2 | 2 | 2 | 4 | 3 | 1 |
| 'Teach/Árasán Cónaithe Nua' | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |


## 5. Coverage of Postal Code / Eircode / Property Size Description by year

| year | rows | eircode_filled_% | size_desc_filled_% |
|---|---|---|---|
| 2010 | 21,007 | 0.0 | 25.3 |
| 2011 | 18,446 | 0.0 | 16.0 |
| 2012 | 25,375 | 0.0 | 12.5 |
| 2013 | 30,228 | 0.1 | 12.9 |
| 2014 | 43,676 | 0.1 | 12.4 |
| 2015 | 49,166 | 0.1 | 12.7 |
| 2016 | 49,942 | 0.2 | 13.8 |
| 2017 | 55,025 | 0.2 | 17.0 |
| 2018 | 57,467 | 0.2 | 16.5 |
| 2019 | 59,070 | 0.3 | 0.2 |
| 2020 | 49,561 | 0.8 | 0.0 |
| 2021 | 59,609 | 51.4 | 0.0 |
| 2022 | 62,769 | 76.9 | 0.0 |
| 2023 | 63,392 | 76.3 | 0.0 |
| 2024 | 61,576 | 75.2 | 0.0 |
| 2025 | 62,111 | 74.1 | 0.0 |
| 2026 | 52,464 | 76.6 | 0.0 |


## 6. Not Full Market Price and VAT Exclusive by year

| year | rows | nfmp_yes_% | nfmp_unexpected | vat_excl_yes_% | vat_excl_unexpected |
|---|---|---|---|---|---|
| 2010 | 21,007 | 5.2 | 0 | 24.8 | 0 |
| 2011 | 18,446 | 5.9 | 0 | 15.4 | 0 |
| 2012 | 25,375 | 6.7 | 0 | 11.9 | 0 |
| 2013 | 30,228 | 5.7 | 0 | 12.5 | 0 |
| 2014 | 43,676 | 2.6 | 0 | 12.1 | 0 |
| 2015 | 49,166 | 3.4 | 0 | 12.4 | 0 |
| 2016 | 49,942 | 3.9 | 0 | 13.5 | 0 |
| 2017 | 55,025 | 4.9 | 0 | 16.7 | 0 |
| 2018 | 57,467 | 5.8 | 0 | 18.9 | 0 |
| 2019 | 59,070 | 6.4 | 0 | 19.0 | 0 |
| 2020 | 49,561 | 5.4 | 0 | 18.7 | 0 |
| 2021 | 59,609 | 4.4 | 0 | 15.8 | 0 |
| 2022 | 62,769 | 4.6 | 0 | 17.3 | 0 |
| 2023 | 63,392 | 5.7 | 0 | 18.9 | 0 |
| 2024 | 61,576 | 6.6 | 0 | 20.7 | 0 |
| 2025 | 62,111 | 5.3 | 0 | 23.1 | 0 |
| 2026 | 52,464 | 4.6 | 0 | 23.7 | 0 |

### Description of property x VAT Exclusive

| index | No | Yes |
|---|---|---|
| 'New Dwelling house /Apartment' | 2,399 | 145,386 |
| 'Second-Hand Dwelling house /Apartment' | 673,050 | 0 |
| 'Teach/?ras?n C?naithe Nua' | 0 | 1 |
| 'Teach/Árasán Cónaithe Atháimhe' | 45 | 0 |
| 'Teach/Árasán Cónaithe Nua' | 0 | 3 |


## 7. Duplicates (exact and near)

| Check | Result |
|---|---|
| Exact duplicates: rows in duplicate groups (all raw columns identical) | 2,068 |
| Exact duplicates: excess rows (would be removed keeping one) | 1,093 |
| Near-dup A: same date, county, price, normalised address; raw text differs: rows | 228 |
| Near-dup A: excess rows | 123 |
| Near-dup B: same normalised address and price, dates 1-30 days apart: pairs | 203 |
| Near-dup C: same normalised address and date, different prices: groups | 822 |

Normalised address = upper case, non-alphanumerics to spaces, whitespace collapsed. B and C are candidates for amended returns or data-entry errors; they need manual review before any rule is applied.


## 8. Possible bulk (multi-unit) sales

Definition: same sale date, same price and same county, with **at least 2 distinct normalised addresses**. Groups: **41,990**; rows involved: **112,891** (13.75% of all rows).

Caveat: two unrelated homes can sell for the same round price on the same day in a big county (e.g. Dublin at €350,000). Groups of 2 are therefore weak evidence; groups of 3+ and high prices are stronger evidence of a single multi-unit transaction.

### By group size
| group size | groups | rows |
|---|---|---|
| 2 | 32,972 | 65,944 |
| 3-5 | 6,990 | 24,086 |
| 6-10 | 1,426 | 10,614 |
| 11-50 | 579 | 10,216 |
| >50 | 23 | 2,031 |

### Rows in candidate groups by year
| year | rows |
|---|---|
| 2010 | 1,733 |
| 2011 | 1,629 |
| 2012 | 2,742 |
| 2013 | 3,637 |
| 2014 | 7,248 |
| 2015 | 8,503 |
| 2016 | 7,809 |
| 2017 | 8,285 |
| 2018 | 8,786 |
| 2019 | 9,406 |
| 2020 | 6,655 |
| 2021 | 7,999 |
| 2022 | 8,108 |
| 2023 | 8,878 |
| 2024 | 8,096 |
| 2025 | 7,531 |
| 2026 | 5,846 |

### 15 largest groups
| sale_date | price | county | rows | addrs | nfmp | first_row |
|---|---|---|---|---|---|---|
| 2013-12-20 | 8,000 | Dublin | 268 | 139 | 0 | 93,482 |
| 2014-10-06 | 194,086 | Dublin | 164 | 164 | 0 | 123,340 |
| 2015-01-28 | 252,313 | Dublin | 138 | 138 | 0 | 141,148 |
| 2016-12-19 | 191,000 | Dublin | 135 | 135 | 0 | 235,395 |
| 2014-10-07 | 288,528 | Dublin | 121 | 121 | 0 | 123,704 |
| 2019-07-02 | 117,294 | Westmeath | 109 | 109 | 0 | 376,190 |
| 2015-04-28 | 147,132 | Dublin | 93 | 93 | 0 | 152,518 |
| 2015-04-15 | 268,329 | Dublin | 90 | 90 | 0 | 150,876 |
| 2015-05-01 | 132,787 | Dublin | 88 | 87 | 0 | 153,201 |
| 2022-02-28 | 345,764 | Dublin | 83 | 82 | 83 | 526,479 |
| 2022-02-28 | 584,886 | Dublin | 65 | 65 | 65 | 526,590 |
| 2015-01-28 | 251,754 | Dublin | 64 | 64 | 0 | 141,157 |
| 2012-03-05 | 220,264 | Dublin | 64 | 64 | 0 | 42,351 |
| 2017-12-14 | 302,095 | Dublin | 61 | 60 | 0 | 289,464 |
| 2014-01-31 | 20,507 | Cavan | 58 | 58 | 0 | 96,883 |


## 8b. Bulk-sale diagnostics

Round price: second-hand = multiple of €1,000; new (recorded without VAT) = price × 1.135 within €1 of a multiple of €1,000. The factor is applied to every new dwelling, including those flagged VAT Exclusive = No and apartments sold from 8 October 2025, when their VAT rate fell to 9%.

### Round prices by dwelling status (all rows)
| status | rows | multiple of €1,000 as recorded % | round price % |
|---|---|---|---|
| second-hand | 673,095 | 88.2 | 88.2 |
| new | 147,789 | 15.3 | 53.1 |

### By group size
| group size | groups | rows | new dwelling % | round price % | NFMP % |
|---|---|---|---|---|---|
| 2 | 32,972 | 65,944 | 14.0 | 89.4 | 6.0 |
| 3-5 | 6,990 | 24,086 | 28.9 | 68.6 | 11.9 |
| 6-10 | 1,426 | 10,614 | 51.6 | 34.5 | 15.9 |
| 11-50 | 579 | 10,216 | 53.1 | 25.7 | 11.0 |
| >50 | 23 | 2,031 | 42.0 | 12.4 | 9.9 |

Descriptions not mapped to new / second-hand: 0 rows.

### Control: same county and price
Pairs of rows with different normalised addresses, exact duplicates removed. A single transaction cannot span two dates, so pairs 7 days apart (same weekday) are coincidences. By chance alone, same-day pairs should number about **half** the 7-day pairs, not the same: n sales on one day give n(n−1)/2 pairs, n sales on each of two days give n². Large groups dominate these totals.

| dates | pairs |
|---|---|
| same day | 291,184 |
| exactly 7 days apart | 74,414 |

### Control restricted to exactly 2 rows
Same day: county, price and date with exactly 2 rows. 7 days apart: one row on a date and one 7 days later, each the only row of its county, price and date. Different addresses, exact duplicates removed; mixed = one price round and the other not. The chance reference assumes independent sales at the same rate on both dates, so it is approximate: daily volume varies, which raises same-day pairs, so the reference is likely too low and the ratio too high.

| price class | same day | 7 days apart | chance reference (7 days / 2) | same day / reference |
|---|---|---|---|---|
| round | 28,915 | 36,024 | 18,012 | 1.6 |
| not round | 2,898 | 592 | 296 | 9.8 |
| mixed | 1,222 | 1,732 | 866 | 1.4 |

### Sensitivity of annual median price (€) to the bulk rule
Rows excluded in all three columns: exact duplicates (R3), NFMP (R4) and price < €25,000 (R6c). Bulk groups are those of section 8. Max diff % = highest of the three medians over the lowest, minus 1.

#### National
| year | no bulk rule | R5b (>=3) | R5 (>=2) | max diff % |
|---|---|---|---|---|
| 2010 | 210,000 | 209,500 | 207,000 | 1.4 |
| 2011 | 176,211 | 179,000 | 176,211 | 1.6 |
| 2012 | 155,000 | 155,000 | 155,000 | 0.0 |
| 2013 | 148,000 | 150,000 | 150,000 | 1.4 |
| 2014 | 154,890 | 156,000 | 156,000 | 0.7 |
| 2015 | 168,500 | 170,375 | 170,000 | 1.1 |
| 2016 | 190,000 | 192,000 | 190,000 | 1.1 |
| 2017 | 216,989 | 220,000 | 219,872 | 1.4 |
| 2018 | 235,000 | 235,682 | 235,000 | 0.3 |
| 2019 | 243,000 | 245,000 | 242,300 | 1.1 |
| 2020 | 247,500 | 247,000 | 245,000 | 1.0 |
| 2021 | 263,436 | 264,000 | 260,000 | 1.5 |
| 2022 | 290,000 | 290,000 | 288,000 | 0.7 |
| 2023 | 310,000 | 310,000 | 308,370 | 0.5 |
| 2024 | 335,000 | 335,000 | 332,500 | 0.8 |
| 2025 | 361,233 | 361,233 | 360,000 | 0.3 |
| 2026 | 379,000 | 380,000 | 376,000 | 1.1 |

Largest max diff, National: 1.6%

#### Dublin
| year | no bulk rule | R5b (>=3) | R5 (>=2) | max diff % |
|---|---|---|---|---|
| 2010 | 271,500 | 275,000 | 276,000 | 1.7 |
| 2011 | 245,000 | 250,000 | 254,342 | 3.8 |
| 2012 | 215,000 | 220,000 | 226,000 | 5.1 |
| 2013 | 233,490 | 240,000 | 246,697 | 5.7 |
| 2014 | 257,500 | 275,484 | 281,188 | 9.2 |
| 2015 | 275,000 | 295,000 | 302,000 | 9.8 |
| 2016 | 300,000 | 314,971 | 322,000 | 7.3 |
| 2017 | 328,000 | 338,000 | 345,000 | 5.2 |
| 2018 | 344,328 | 350,000 | 360,000 | 4.6 |
| 2019 | 345,000 | 352,423 | 362,500 | 5.1 |
| 2020 | 360,000 | 365,638 | 372,500 | 3.5 |
| 2021 | 380,000 | 387,665 | 399,000 | 5.0 |
| 2022 | 405,235 | 415,000 | 425,000 | 4.9 |
| 2023 | 420,000 | 427,312 | 440,485 | 4.9 |
| 2024 | 447,000 | 452,500 | 463,312 | 3.6 |
| 2025 | 475,000 | 483,000 | 492,000 | 3.6 |
| 2026 | 480,000 | 485,000 | 495,000 | 3.1 |

Largest max diff, Dublin: 9.8%

### Groups expected by chance
Records after R3 and R3b. Groups: same date, price and county with different addresses. Prices are shuffled among the records of the same county, month and dwelling status (mean of 20 shuffles). This assumes that, within a county, month and status, which price falls on which day is arbitrary.

|  | observed | by chance, all rows shuffled | by chance, groups of 3+ left out |
|---|---|---|---|
| groups of exactly 2, both prices round | 28,921 | 28,358 | 24,325 |
| groups of exactly 2, neither price round | 2,900 | 3,008 | 574 |
| groups of exactly 2 | 33,043 | 32,813 | 26,054 |
| groups of exactly 3 | 4,524 | 4,214 | 2,206 |
| rows in groups of 3 or more | 46,440 | 21,766 | 7,661 |


## 9. Extreme prices (both tails)

### Percentiles by year (€)
| year | P0.1 | P1 | P50 | P99 | P99.9 | min | max |
|---|---|---|---|---|---|---|---|
| 2010 | 6,985 | 23,000 | 202,000 | 954,856 | 2,499,640 | 5,250 | 7,729,048 |
| 2011 | 7,579 | 20,000 | 170,000 | 942,750 | 2,455,525 | 5,200 | 11,315,000 |
| 2012 | 5,963 | 17,500 | 150,000 | 900,000 | 2,715,650 | 5,079 | 27,000,000 |
| 2013 | 8,000 | 8,455 | 138,000 | 1,000,000 | 4,174,325 | 5,280 | 71,950,000 |
| 2014 | 9,160 | 19,000 | 150,000 | 1,076,250 | 4,007,944 | 5,079 | 86,365,000 |
| 2015 | 6,847 | 16,640 | 162,500 | 1,050,000 | 2,920,875 | 5,179 | 52,000,000 |
| 2016 | 8,250 | 20,000 | 183,000 | 1,150,000 | 3,436,012 | 5,260 | 69,208,163 |
| 2017 | 8,891 | 23,000 | 210,000 | 1,260,000 | 3,524,981 | 5,250 | 33,538,000 |
| 2018 | 10,000 | 25,000 | 226,000 | 1,275,000 | 4,100,000 | 5,080 | 139,165,000 |
| 2019 | 10,000 | 25,000 | 235,000 | 1,300,000 | 6,249,752 | 5,031 | 142,256,576 |
| 2020 | 10,000 | 25,000 | 240,000 | 1,321,586 | 7,405,286 | 5,252 | 182,378,855 |
| 2021 | 10,000 | 30,000 | 256,000 | 1,515,000 | 7,082,995 | 5,250 | 170,142,820 |
| 2022 | 10,000 | 35,000 | 284,500 | 1,650,000 | 9,403,663 | 5,180 | 135,859,819 |
| 2023 | 10,000 | 39,648 | 302,000 | 1,650,000 | 9,208,799 | 5,001 | 225,000,000 |
| 2024 | 12,500 | 40,000 | 327,000 | 1,750,000 | 10,252,005 | 5,500 | 387,665,198 |
| 2025 | 12,500 | 40,000 | 352,423 | 1,797,120 | 12,628,666 | 5,300 | 169,325,000 |
| 2026 | 10,278 | 45,000 | 374,449 | 1,860,000 | 11,958,678 | 5,030 | 251,769,370 |

### Rows beyond thresholds by year
| year | < €1,000 | < €10,000 | < €25,000 | < €30,000 | < €50,000 | > €2,000,000 | > €5,000,000 | > €10,000,000 |
|---|---|---|---|---|---|---|---|---|
| 2010 | 0 | 39 | 222 | 281 | 624 | 40 | 9 | 0 |
| 2011 | 0 | 40 | 247 | 346 | 997 | 30 | 4 | 1 |
| 2012 | 0 | 82 | 492 | 725 | 2,349 | 56 | 8 | 2 |
| 2013 | 0 | 321 | 1,013 | 1,393 | 3,697 | 81 | 20 | 11 |
| 2014 | 0 | 49 | 907 | 1,417 | 4,450 | 122 | 31 | 11 |
| 2015 | 0 | 141 | 1,045 | 1,475 | 4,327 | 101 | 22 | 8 |
| 2016 | 0 | 59 | 734 | 1,118 | 3,620 | 144 | 31 | 11 |
| 2017 | 0 | 69 | 594 | 887 | 2,901 | 193 | 28 | 10 |
| 2018 | 0 | 53 | 538 | 804 | 2,392 | 226 | 47 | 25 |
| 2019 | 0 | 37 | 480 | 707 | 1,976 | 258 | 79 | 38 |
| 2020 | 0 | 33 | 409 | 595 | 1,664 | 253 | 85 | 36 |
| 2021 | 0 | 40 | 404 | 596 | 1,661 | 352 | 85 | 46 |
| 2022 | 0 | 31 | 320 | 422 | 1,128 | 433 | 119 | 59 |
| 2023 | 0 | 43 | 279 | 381 | 959 | 444 | 122 | 55 |
| 2024 | 0 | 30 | 228 | 312 | 815 | 479 | 139 | 66 |
| 2025 | 0 | 20 | 237 | 306 | 785 | 493 | 140 | 81 |
| 2026 | 0 | 18 | 174 | 221 | 574 | 451 | 109 | 59 |

Share of rows under €10,000 flagged Not Full Market Price: 16.4%

### 15 lowest prices
| row_id | sale_date | county | price | description | nfmp_raw | bulk_candidate |
|---|---|---|---|---|---|---|
| 581,880 | 2023-01-10 | Mayo | 5,001 | Second-Hand Dwelling house /Apartment | Yes | False |
| 819,631 | 2026-11-16 | Dublin | 5,030 | Second-Hand Dwelling house /Apartment | No | False |
| 359,215 | 2019-03-11 | Cork | 5,031 | Second-Hand Dwelling house /Apartment | No | False |
| 39,780 | 2012-01-11 | Donegal | 5,079 | Second-Hand Dwelling house /Apartment | Yes | False |
| 113,820 | 2014-07-18 | Donegal | 5,079 | Second-Hand Dwelling house /Apartment | No | False |
| 328,370 | 2018-09-04 | Tipperary | 5,080 | Second-Hand Dwelling house /Apartment | No | False |
| 104,727 | 2014-05-01 | Sligo | 5,177 | Second-Hand Dwelling house /Apartment | Yes | False |
| 155,636 | 2015-05-22 | Roscommon | 5,179 | New Dwelling house /Apartment | No | True |
| 155,639 | 2015-05-22 | Roscommon | 5,179 | New Dwelling house /Apartment | No | True |
| 155,647 | 2015-05-22 | Roscommon | 5,179 | New Dwelling house /Apartment | No | True |
| 155,659 | 2015-05-22 | Roscommon | 5,179 | New Dwelling house /Apartment | No | True |
| 155,665 | 2015-05-22 | Roscommon | 5,179 | New Dwelling house /Apartment | No | True |
| 155,669 | 2015-05-22 | Roscommon | 5,179 | New Dwelling house /Apartment | No | True |
| 155,675 | 2015-05-22 | Roscommon | 5,179 | New Dwelling house /Apartment | No | True |
| 155,682 | 2015-05-22 | Roscommon | 5,179 | New Dwelling house /Apartment | No | True |

### 15 highest prices
| row_id | sale_date | county | price | description | nfmp_raw | bulk_candidate |
|---|---|---|---|---|---|---|
| 690,784 | 2024-10-17 | Wicklow | 387,665,198 | New Dwelling house /Apartment | No | False |
| 806,939 | 2026-09-03 | Dublin | 251,769,370 | New Dwelling house /Apartment | No | False |
| 586,472 | 2023-02-10 | Dublin | 225,000,000 | New Dwelling house /Apartment | Yes | False |
| 771,188 | 2026-01-27 | Dublin | 225,000,000 | New Dwelling house /Apartment | Yes | False |
| 706,247 | 2024-12-23 | Dublin | 221,942,731 | New Dwelling house /Apartment | No | False |
| 797,996 | 2026-07-15 | Dublin | 217,488,769 | Second-Hand Dwelling house /Apartment | No | False |
| 780,940 | 2026-03-31 | Dublin | 189,392,526 | Second-Hand Dwelling house /Apartment | No | False |
| 797,997 | 2026-07-15 | Dublin | 186,544,903 | Second-Hand Dwelling house /Apartment | No | False |
| 431,262 | 2020-07-17 | Dublin | 182,378,855 | New Dwelling house /Apartment | No | False |
| 809,629 | 2026-09-18 | Dublin | 177,056,937 | Second-Hand Dwelling house /Apartment | No | False |
| 473,434 | 2021-04-15 | Dublin | 170,142,820 | New Dwelling house /Apartment | No | False |
| 749,671 | 2025-09-30 | Dublin | 169,325,000 | New Dwelling house /Apartment | No | False |
| 705,422 | 2024-12-19 | Dublin | 142,337,000 | Second-Hand Dwelling house /Apartment | No | False |
| 409,269 | 2019-12-23 | Dublin | 142,256,576 | New Dwelling house /Apartment | No | False |
| 818,664 | 2026-11-09 | Dublin | 141,919,661 | New Dwelling house /Apartment | No | False |


## 10. Impact of cleaning rules

Rows each candidate rule would touch (rules overlap; nothing is applied here):

| index | rows | % of all |
|---|---|---|
| R1 unparseable date or price | 0 | 0.00 |
| R2 sale date before 2010 or after profiling date | 0 | 0.00 |
| R3 exact duplicate (excess copies) | 1,093 | 0.13 |
| R3b near-duplicate A: same date, county, price, normalised address (excess) | 123 | 0.01 |
| R4 Not Full Market Price = Yes | 41,759 | 5.09 |
| R5 bulk candidate (same date+price+county, >=2 addresses) | 112,891 | 13.75 |
| R5b bulk candidate, group size >= 3 | 46,947 | 5.72 |
| R6 price < €10,000 | 1,105 | 0.13 |
| R6b price < €30,000 | 11,986 | 1.46 |
| R6c price < €25,000 (CSO market-sale floor) | 8,323 | 1.01 |
| R7 price > €5,000,000 | 1,078 | 0.13 |
| R8 sale in the latest 2 months of data (incomplete, filing lag) | 9,157 | 1.12 |
| R9 unexpected NFMP/VAT flag value | 0 | 0.00 |

Approved rules applied in sequence (R1, R2, R3, R3b, R4, R5b, R6c). In this table the R5b groups are formed after R3 and R3b (the table above forms them on all rows):

| rule (applied in order) | rows removed at this step |
|---|---|
| R1 unparseable date or price | 0 |
| R2 sale date before 2010 or after profiling date | 0 |
| R3 exact duplicate (excess copies) | 1,093 |
| R3b near-duplicate A: same date, county, price, normalised address (excess) | 123 |
| R4 Not Full Market Price = Yes | 41,503 |
| R5b bulk candidate, group size >= 3 | 40,647 |
| R6c price < €25,000 (CSO market-sale floor) | 4,896 |

Rows remaining for price measures: **732,622** of 820,884. R8 cutoff: sales on or after 2026-10-01.

R7 (not excluded): 991 of the remaining rows have price > €5,000,000.
