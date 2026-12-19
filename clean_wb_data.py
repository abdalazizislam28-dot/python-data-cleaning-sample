"""
World Bank health data: cleaning and analysis
=============================================

Practice sample built from public World Bank data. Not client work.
The values in the raw file are real World Bank figures; its messy state
was reproduced for this exercise, so it is not a byte-for-byte download
(see the README).

What this script does
---------------------
1. Loads a raw country-year export from the World Bank World Development
   Indicators, in the state that export usually arrives in: aggregate rows
   mixed in with countries, the measles column stored as text with a
   percent sign, ".." for missing values, country names with stray spaces,
   a source line under the table and a few duplicated rows.
2. Cleans it one fix at a time, printing what changed at each step.
3. Answers four questions with groupby and simple aggregation.
4. Saves three charts.

Run it with:  python clean_wb_data.py
Needs pandas and matplotlib.
"""

import os

import matplotlib.pyplot as plt
import pandas as pd

RAW_FILE = "data/wb_raw_export.csv"
REGION_FILE = "data/country_regions.csv"
CLEAN_FILE = "data/wb_clean.csv"
CHART_DIR = "charts"

# Rows in the export that are groups of countries, not countries.
# They must not be averaged together with the countries.
AGGREGATE_CODES = ["WLD", "SSA", "EAP", "ECA", "LAC", "MNA", "SAS", "ARB",
                   "HIC", "LIC", "LMC", "UMC"]

DTP3_COLOR = "#1F3A5F"
MCV1_COLOR = "#2E7D8F"
BAR_COLOR = "#C4633B"


# ---------------------------------------------------------------------------
# 1. Load the raw file
# ---------------------------------------------------------------------------
raw = pd.read_csv(RAW_FILE)
print("Raw rows:", len(raw))
print(raw.head(3).to_string())
print()

# ---------------------------------------------------------------------------
# 2. Clean it, one fix at a time
# ---------------------------------------------------------------------------
df = raw.copy()

# Fix 1: the headers arrive with trailing spaces and long labels.
# Renaming them by position is the shortest safe way to get usable names.
df.columns = ["country", "iso3", "year", "dtp3", "mcv1", "u5mr"]

# Fix 2: the last line of the file is a source note, not data.
# It has no country code, so it is easy to spot and drop.
df = df[df["iso3"].notna()]

# Fix 3: some country names carry leading or trailing spaces,
# which would split one country into two different groups later.
df["country"] = df["country"].str.strip()

# Fix 4: one year came through as text with a trailing space.
# to_numeric turns "2015 " into 2015 and anything unreadable into NaN.
df["year"] = pd.to_numeric(df["year"], errors="coerce")
df = df[df["year"].notna()]
df["year"] = df["year"].astype(int)

# Fix 5: the measles column was exported as text, like "91%".
# Remove the sign, then convert to a number.
df["mcv1"] = df["mcv1"].astype(str).str.replace("%", "", regex=False)
df["mcv1"] = pd.to_numeric(df["mcv1"], errors="coerce")

# Fix 6: the other two measures contain ".." where the World Bank has no value.
# to_numeric turns those into NaN instead of failing.
df["dtp3"] = pd.to_numeric(df["dtp3"], errors="coerce")
df["u5mr"] = pd.to_numeric(df["u5mr"], errors="coerce")

# Fix 7: remove the aggregate rows (World, regions, income groups).
# If they stay in, "World" is counted as if it were a country and every
# average is pulled towards it.
before = len(df)
df = df[~df["iso3"].isin(AGGREGATE_CODES)]
print("Aggregate rows removed:", before - len(df))

# Fix 8: remove duplicated rows left by a copy and paste.
before = len(df)
df = df.drop_duplicates()
print("Duplicate rows removed:", before - len(df))

# Fix 9: bring in the region for each country from a lookup file,
# so the analysis can group countries by region.
regions = pd.read_csv(REGION_FILE)
before = len(df)
df = df.merge(regions, on="iso3", how="inner")
print("Rows dropped for having no region (non-country economies):", before - len(df))

# Fix 10: drop rows where none of the three measures has a value.
df = df.dropna(subset=["dtp3", "mcv1", "u5mr"], how="all")

df = df.sort_values(["country", "year"]).reset_index(drop=True)
df = df[["iso3", "country", "region", "year", "dtp3", "mcv1", "u5mr"]]

print("Clean rows:", len(df))
print("Countries:", df["iso3"].nunique())
print("Years:", df["year"].min(), "to", df["year"].max())
print()

df.to_csv(CLEAN_FILE, index=False)
print("Saved", CLEAN_FILE)
print()

# ---------------------------------------------------------------------------
# 3. Answer four questions
# ---------------------------------------------------------------------------

# Question 1: how did coverage move over time, and did it recover after 2020?
# The mean is taken across the countries that report in each year.
by_year = df.groupby("year")[["dtp3", "mcv1"]].mean().round(1)
print("Q1. Average coverage by year (%)")
print(by_year.loc[[2000, 2019, 2020, 2021, 2022, 2023, 2024]].to_string())
print()

# Question 2: which regions are furthest behind in the latest year?
latest = df["year"].max()
this_year = df[df["year"] == latest]
# For the latest-year comparisons, keep only the countries that report all
# three measures, so every region is compared on the same basis.
this_year = this_year.dropna(subset=["dtp3", "mcv1", "u5mr"])
print("Countries with all three measures in", latest, ":", len(this_year))
print()
by_region = this_year.groupby("region").agg(
    countries=("iso3", "count"),
    mean_dtp3=("dtp3", "mean"),
    median_u5mr=("u5mr", "median"),
).round(1)
by_region = by_region.sort_values("median_u5mr")
print("Q2. Regions in", latest)
print(by_region.to_string())
print()

# Question 3: do countries with at least 90% DTP3 coverage have lower
# under-5 mortality? Countries with no DTP3 value cannot be placed in a
# group, so they are left out of this question only.
band_data = this_year.copy()
band_data["coverage_band"] = "below 90%"
band_data.loc[band_data["dtp3"] >= 90, "coverage_band"] = "90% and above"
by_band = band_data.groupby("coverage_band").agg(
    countries=("iso3", "count"),
    median_u5mr=("u5mr", "median"),
    mean_u5mr=("u5mr", "mean"),
).round(1)
print("Q3. Coverage and under-5 mortality in", latest)
print(by_band.to_string())
print()

# Question 4: which countries moved the most between 2000 and 2024?
# Both years are taken from the same table and joined on the country code,
# so each country is compared with itself, not with a different set of
# countries.
first = df[df["year"] == 2000][["iso3", "country", "region", "dtp3"]]
first = first.rename(columns={"dtp3": "dtp3_2000"})
last = df[df["year"] == 2024][["iso3", "dtp3"]]
last = last.rename(columns={"dtp3": "dtp3_2024"})
change = first.merge(last, on="iso3", how="inner")
change = change.dropna(subset=["dtp3_2000", "dtp3_2024"])
change["change"] = (change["dtp3_2024"] - change["dtp3_2000"]).round(1)
change = change.sort_values("change", ascending=False)
print("Q4. Biggest gains in DTP3 coverage, 2000 to 2024")
print(change.head(5)[["country", "dtp3_2000", "dtp3_2024", "change"]].to_string(index=False))
print()
print("Q4. Biggest falls in DTP3 coverage, 2000 to 2024")
print(change.tail(5)[["country", "dtp3_2000", "dtp3_2024", "change"]].to_string(index=False))
print()

# ---------------------------------------------------------------------------
# 4. Charts
# ---------------------------------------------------------------------------
os.makedirs(CHART_DIR, exist_ok=True)

# Chart 1: coverage over time
fig, ax = plt.subplots(figsize=(8, 4.5))
ax.plot(by_year.index, by_year["dtp3"], color=DTP3_COLOR, linewidth=2.2, label="DTP3 (3 doses)")
ax.plot(by_year.index, by_year["mcv1"], color=MCV1_COLOR, linewidth=1.9,
        linestyle="--", label="Measles (MCV1)")
ax.axvspan(2020, 2021.99, color="#E8EDF1", zorder=0)
ax.text(2021, ax.get_ylim()[0] + 0.25, "COVID-19", ha="center", fontsize=8, color="#5A6B7B")
ax.set_title("Average immunization coverage across countries, 2000-2024", loc="left",
             fontsize=11, fontweight="bold", color="#1B2733")
ax.set_ylabel("% of children aged 12-23 months")
ax.set_xlabel("")
ax.legend(frameon=False, loc="upper left")
ax.grid(axis="y", color="#DDE4EA", linewidth=0.7)
ax.set_axisbelow(True)
for side in ["top", "right"]:
    ax.spines[side].set_visible(False)
fig.tight_layout()
fig.savefig(os.path.join(CHART_DIR, "chart_1_coverage_trend.png"), dpi=200)
plt.close(fig)

# Chart 2: under-5 mortality by region in the latest year
plot_data = by_region.sort_values("median_u5mr", ascending=True)
fig, ax = plt.subplots(figsize=(8, 4.5))
ax.barh(plot_data.index, plot_data["median_u5mr"], color=BAR_COLOR, height=0.6)
for i, value in enumerate(plot_data["median_u5mr"]):
    ax.text(value + 1, i, "%.1f" % value, va="center", fontsize=9, color="#1B2733")
ax.set_title("Median under-5 mortality by region, %d" % latest, loc="left",
             fontsize=11, fontweight="bold", color="#1B2733")
ax.set_xlabel("Deaths before age 5 per 1,000 live births")
ax.set_xlim(0, plot_data["median_u5mr"].max() * 1.18)
ax.grid(axis="x", color="#DDE4EA", linewidth=0.7)
ax.set_axisbelow(True)
for side in ["top", "right", "left"]:
    ax.spines[side].set_visible(False)
fig.tight_layout()
fig.savefig(os.path.join(CHART_DIR, "chart_2_mortality_by_region.png"), dpi=200)
plt.close(fig)

# Chart 3: coverage against mortality, one dot per country
fig, ax = plt.subplots(figsize=(8, 4.5))
scatter_data = this_year.dropna(subset=["dtp3", "u5mr"])
ax.scatter(scatter_data["dtp3"], scatter_data["u5mr"], s=16, color=DTP3_COLOR, alpha=0.7,
           linewidths=0)
ax.set_yscale("log")
ax.set_xlim(30, 102)
ax.set_yticks([2, 5, 10, 20, 50, 100, 200])
ax.set_yticklabels(["2", "5", "10", "20", "50", "100", "200"])
ax.yaxis.set_minor_locator(plt.NullLocator())
ax.axvline(90, color="#5A6B7B", linewidth=0.9, linestyle="--")
ax.text(88.6, 30, "90% coverage", rotation=90, va="center", ha="right",
        fontsize=8, color="#5A6B7B")
ax.set_title("DTP3 coverage and under-5 mortality, %d (each dot is a country)" % latest,
             loc="left", fontsize=11, fontweight="bold", color="#1B2733")
ax.set_xlabel("DTP3 coverage (% of children aged 12-23 months)")
ax.set_ylabel("Under-5 deaths per 1,000 live births (log scale)")
ax.grid(color="#DDE4EA", linewidth=0.7)
ax.set_axisbelow(True)
for side in ["top", "right"]:
    ax.spines[side].set_visible(False)
fig.tight_layout()
fig.savefig(os.path.join(CHART_DIR, "chart_3_coverage_vs_mortality.png"), dpi=200)
plt.close(fig)

print("Charts saved in", CHART_DIR)
