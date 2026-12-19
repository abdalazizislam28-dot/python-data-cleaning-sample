# World Bank health data: cleaning and analysis

A practice sample built from public World Bank data. Not client work, and not a
tutorial reproduction: the code cleans a real export and answers real questions
from it.

**Data:** World Bank, World Development Indicators, pulled in December 2026
through the World Bank Data360 API (`data360api.worldbank.org`).

| Indicator | Code | What it is |
| --- | --- | --- |
| DTP3 immunization | `SH.IMM.IDPT` | % of children aged 12-23 months who received three doses of diphtheria-tetanus-pertussis vaccine (WHO/UNICEF estimates) |
| Measles immunization | `SH.IMM.MEAS` | % of children aged 12-23 months who received one measles dose (WHO/UNICEF estimates) |
| Under-5 mortality | `SH.DYN.MORT` | Deaths before age 5 per 1,000 live births (UN Inter-agency Group for Child Mortality Estimation) |

Coverage: 195 countries, 2000-2024, one row per country-year.

**About the raw file:** the values in it are real World Bank figures. The file
itself is a reconstruction, not a byte-for-byte download from the API: the mess
it shows (percent signs in the measles column, `..` for missing values, aggregate
rows mixed in with countries, stray spaces, a source line under the table,
duplicated rows) was reproduced on purpose, so that the cleaning steps have real
data to work on. Treat it as a realistic messy export, not as an untouched
download.

## What the script does

`clean_wb_data.py` runs in four steps, and prints what it did at each one:

1. **Loads the raw export** (`data/wb_raw_export.csv`), in the state this kind of
   file usually arrives in (the values are real; the mess was reproduced, as the
   note above says): World Bank aggregate rows mixed in with countries,
   the measles column stored as text with a percent sign (`"91%"`), `".."` where
   the World Bank has no value, country names with leading or trailing spaces,
   one year with a trailing space, a source line under the table, and nine
   duplicated rows.
2. **Cleans it, one fix at a time** - ten numbered fixes, each with a comment
   saying why it matters. No value is invented: missing numbers stay missing.
3. **Answers four questions** with `groupby` and simple aggregation.
4. **Saves three charts** to `charts/`.

The region for each country comes from `data/country_regions.csv` (ISO3 to UN
M49 region), joined on the country code.

## The four questions, and the answers

**1. How did immunization coverage move between 2000 and 2024, and did it recover
after 2020?**

Average DTP3 coverage across countries rose from 81.7% in 2000 to 88.6% in 2019,
fell to 85.3% in 2021, and reached 86.6% in 2024. Measles coverage followed the
same shape: 81.0% in 2000, 87.5% in 2019, 83.3% in 2021, 85.8% in 2024. So
coverage grew over 24 years, but it has not returned to its 2019 level.

**2. Which regions are furthest behind in 2024?**

Median under-5 mortality in 2024, by region:

| Region | Countries | Mean DTP3 (%) | Median under-5 mortality |
| --- | --- | --- | --- |
| Africa | 54 | 80.4 | 48.6 |
| Oceania | 14 | 86.1 | 19.6 |
| Americas | 34 | 86.3 | 13.6 |
| Asia | 48 | 88.7 | 13.4 |
| Europe | 42 | 92.4 | 3.7 |

Africa is last on both measures, and the distance is large: its median under-5
mortality is about thirteen times Europe's.

**3. Do countries with at least 90% DTP3 coverage have lower under-5 mortality?**

| Coverage in 2024 | Countries | Median under-5 mortality | Mean under-5 mortality |
| --- | --- | --- | --- |
| 90% and above | 109 | 9.5 | 15.5 |
| Below 90% | 83 | 29.4 | 36.4 |

The median is about three times higher in the lower-coverage group. This is an
association, not proof that coverage causes the difference: income, health-system
capacity and geography all move with both.

**4. Which countries moved the most between 2000 and 2024?**

Each country is compared with itself, by joining the 2000 rows to the 2024 rows
on the country code, so a change in the set of reporting countries cannot
distort the answer.

- Largest gains: Nauru +55 points, Niger +52, Sierra Leone +47, Marshall Islands
  +46, Burkina Faso +46.
- Largest falls: Lebanon -34 points, Yemen -32, Panama -26, Azerbaijan -25,
  Sudan -23.

Small states with a short series (Nauru, Marshall Islands) sit next to large
countries in that list because the ranking is on percentage points. Lebanon and
Yemen are the two cases where a health system under strain shows up plainly.

## Files

```
clean_wb_data.py                    the script
README.md                           this file
data/wb_raw_export.csv              the raw export, mess included (5,210 rows)
data/country_regions.csv            ISO3 to region lookup (249 rows)
data/wb_clean.csv                   the cleaned output (4,875 rows, 195 countries)
charts/chart_1_coverage_trend.png   coverage over time
charts/chart_2_mortality_by_region.png
charts/chart_3_coverage_vs_mortality.png
```

## How to run it

```
pip install pandas matplotlib
python clean_wb_data.py
```

It reads the two files in `data/`, prints every cleaning step and every answer to
the console, and writes `data/wb_clean.csv` plus the three charts.

## What the cleaning removed

- 300 aggregate rows (World, regions, income groups). They sit in the same file as
  the countries and would pull every average towards them if left in.
- 9 duplicated rows.
- 25 rows for Kosovo, which has World Bank data but no row in the region lookup,
  so it cannot be grouped by region. It is dropped rather than guessed at.
- 1 source note under the table, which is not data.

## Notes and limits

- Averages are unweighted across countries, so they differ slightly from the World
  Bank's published global aggregates, which are population-weighted.
- Missing values are left missing. Nothing is imputed.
- Latest-year comparisons use only the 192 countries that report all three
  measures in 2024, so the regions are compared on the same basis.
- Medians and means are rounded to one decimal in the printed output.
- Descriptive only: no causal claim is made anywhere in this analysis.
