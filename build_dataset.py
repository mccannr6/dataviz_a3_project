import pandas as pd

co = pd.read_csv("data/co-emissions-by-sector.csv")
pop = pd.read_csv("data/population.csv")
gdp = pd.read_csv("data/gdp-per-capita-worldbank.csv")

# checks before cleaning
for name, d in [("population", pop), ("gdp", gdp)]:
    print(f"\n{name}:")
    print("missing values per column:")
    print(d.isna().sum())
    print("rows with no Code:", d[d.Code.isna()].Entity.unique())

# co2 countries missing from pop/gdp entirely
countries = co[~co.Code.str.startswith("OWID_")][["Code", "Entity"]].drop_duplicates()
print("\nco2 countries not in population data:")
print(countries[~countries.Code.isin(pop.Code)].to_string(index=False))
print("\nco2 countries not in gdp data:")
print(countries[~countries.Code.isin(gdp.Code)].to_string(index=False))

# cleaning
# drop aggregates
co = co[~co.Code.str.startswith("OWID_")]

# merge
df = co.merge(pop[["Code", "Year", "Population"]], on=["Code", "Year"], how="left")
df = df.merge(gdp[["Code", "Year", "GDP per capita"]], on=["Code", "Year"], how="left")

# region
# look up by Code only, gdp is missing some years
region = gdp.groupby("Code")["World region according to OWID"].first()

# manually fix 9 countries absent from the gdp file
manual_region = {
    "COK": "Oceania",
    "CUB": "North America",
    "ERI": "Africa",
    "LIE": "Europe",
    "NIU": "Oceania",
    "PRK": "Asia",
    "SSD": "Africa",
    "VEN": "South America",
    "YEM": "Asia",
}
region = pd.concat([region, pd.Series(manual_region)])
region = region[~region.index.duplicated(keep="first")]  # gdp file wins if both
df["Region"] = df.Code.map(region)

# derived attributes
# Fossil emissions = sum of the 8 non land use sectors in tonnes c02
SECTORS = ["Buildings", "Industry", "Other fuel combustion", "Transport", "Manufacturing and construction", "Fugitive emissions", "Electricity and heat", "Aviation and shipping"]
df["Fossil emissions"] = df[SECTORS].sum(axis=1, min_count=1)

# Fossil emissions per capita = tonnes cO2 per person
df["Fossil emissions per capita"] = df["Fossil emissions"] / df.Population

# save
df.to_csv("data/co2_pop_gdp.csv", index=False)
