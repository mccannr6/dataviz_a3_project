import altair as alt
import pandas as pd

# dataset is over altairs 5000 row default
alt.data_transformers.disable_max_rows()

df = pd.read_csv("data/co2_pop_gdp.csv")

# cleaning
# drop rows with no gdp or zero emissions per person
df = df[df["GDP per capita"].notna() & (df["Fossil emissions per capita"] > 0)]

# only keep what the panels use
df = df[["Entity", "Year", "Region", "Population", "GDP per capita", "Fossil emissions", "Fossil emissions per capita"]]

# shorter usa label for the chart
df["Entity"] = df["Entity"].replace({"United States": "USA"})


# style
COLOURS = ["#257de0", "#f2a600", "#008a17", "#ee7fac", "#ec4647", "#6a4ce2", "#00b894", "#f47230"]
EXTRA = "#555555"  # 9th selection onwards
GREY = "#b0b0b0"
INK = "#191919"
MUTED = "#666666"

# panel size on the A4 page
WIDTH = 470
HEIGHT = 300

# bubble scale total fossil co2 in tonnes (china peaks at 11.9 billion)
MAX_CO2 = 1.2e10
MIN_SIZE = 12
MAX_SIZE = 1400

# large polluters selected on load
START = ["China", "USA", "India", "Russia", "Japan"]

# shared controls
year = alt.param(name="year_shown", value=int(df.Year.max()), bind=alt.binding_range(min=int(df.Year.min()), max=int(df.Year.max()), step=1, name="Year "))

# search box
search = alt.param(name="search", value="", bind=alt.binding(input="search", placeholder="Full country name", name="Find country "))

# other names people might type such as old names, abbreviations etc...
OTHER_NAMES = {
    "bosnia and herzegovina": ["bosnia", "bosnia & herzegovina", "bih"],
    "cape verde": ["cabo verde"],
    "central african republic": ["car"],
    "congo": ["republic of the congo", "republic of congo"],
    "cote d'ivoire": ["côte d'ivoire", "ivory coast"],
    "czechia": ["czech republic"],
    "democratic republic of congo": ["democratic republic of the congo", "drc", "dr congo", "zaire"],
    "east timor": ["timor-leste", "timor leste"],
    "eswatini": ["swaziland"],
    "gambia": ["the gambia"],
    "ireland": ["republic of ireland"],
    "micronesia (country)": ["micronesia"],
    "myanmar": ["burma"],
    "netherlands": ["the netherlands", "holland"],
    "new zealand": ["nz"],
    "north macedonia": ["macedonia"],
    "papua new guinea": ["png"],
    "saint kitts and nevis": ["st kitts and nevis", "st kitts"],
    "saint lucia": ["st lucia"],
    "saint vincent and the grenadines": ["st vincent and the grenadines", "st vincent"],
    "saudi arabia": ["ksa"],
    "south africa": ["rsa"],
    "south korea": ["korea"],
    "trinidad and tobago": ["trinidad", "trinidad & tobago"],
    "turkey": ["türkiye", "turkiye"],
    "united arab emirates": ["uae"],
    "united kingdom": ["uk", "u.k.", "great britain", "britain", "gb"],
    "usa": ["united states", "united states of america", "us", "u.s.", "u.s.a.", "america"],
}
ALIASES = {alias: country for country, aliases in OTHER_NAMES.items() for alias in aliases}
query = "lower(trim(search))"
found = f"lower(datum.Entity) === ({ALIASES}[{query}] || {query})"

# cmd/ctrl click adds
selected = alt.selection_point(name="selected", fields=["Entity"], toggle="event.metaKey || event.ctrlKey", empty=False, value=[{"Entity": c} for c in START])

# colour from position in the selection, shared by all panels
colour = alt.value(alt.expr(f"{COLOURS}[indexof(selected.Entity, datum.Entity)] || '{EXTRA}'"))


# gdp vs fossil co2 per person
x = alt.X("GDP per capita:Q", title="GDP per person (int-$, log scale)").scale(type="log", domain=[500, 150000], nice=False).axis(values=[1000, 10000, 100000], format="~s")

# clamp pins the 11 values under 0.02 to the bottom 
y = alt.Y("Fossil emissions per capita:Q", title="Fossil CO₂ per person (tonnes, log scale)").scale(type="log", domain=[0.02, 60], nice=False, clamp=True).axis(values=[0.1, 1, 10], format="~g")

size = alt.Size("Fossil emissions:Q", title="Total fossil CO₂ (tonnes)").scale(type="sqrt", domain=[0, MAX_CO2], range=[MIN_SIZE, MAX_SIZE]).legend(orient="bottom-right", values=[1e8, 1e9, 1e10], labelExpr="datum.value >= 1e9 ? datum.value / 1e9 + ' billion' : datum.value / 1e6 + ' million'", symbolFillColor=GREY, symbolStrokeColor="white")

base = alt.Chart(df).transform_filter(year == alt.datum.Year)

points = base.mark_circle(stroke="white", strokeWidth=0.7, cursor="pointer").encode(
    x=x,
    y=y,
    size=size,
    # draw small emitters last so they stay clickable
    order=alt.Order("Fossil emissions:Q", sort="descending"),
    color=alt.when(selected).then(colour).otherwise(alt.value(GREY)),
    opacity=alt.when(selected).then(alt.value(0.85)).otherwise(alt.value(0.55)),
    tooltip=[
        alt.Tooltip("Entity:N", title="Country"),
        alt.Tooltip("Region:N"),
        alt.Tooltip("Year:Q"),
        alt.Tooltip("GDP per capita:Q", title="GDP per person (int-$)", format=",.0f"),
        alt.Tooltip("Fossil emissions per capita:Q", title="CO₂ per person (t)", format=",.3~f"),
        alt.Tooltip("Fossil emissions:Q", title="Total fossil CO₂ (t)", format=",.0f"),
        alt.Tooltip("Population:Q", format=",.0f"),
    ],
).add_params(selected)

# dark ring around the searched country
ring = base.transform_filter(found).mark_circle(fillOpacity=0, stroke=INK, strokeWidth=2.5, strokeOpacity=1, opacity=1).encode(x=x, y=y, size=size)

# labels for selected and searched countries only
offset = alt.expr(f"-sqrt({MIN_SIZE} + {MAX_SIZE - MIN_SIZE} * sqrt(datum['Fossil emissions'] / {MAX_CO2})) / 2 - 7")
labels = base.transform_filter({"or": [{"param": "selected", "empty": False}, found]}).mark_text(dy=offset, fontSize=11, fontWeight="bold", color=INK, stroke="white", strokeWidth=3, strokeJoin="round").encode(x=x, y=y, text="Entity:N")
labels = labels + labels.mark_text(dy=offset, fontSize=11, fontWeight="bold", color=INK)

# footnote
footnote = alt.Chart(alt.InlineData(values=[{}])).mark_text(align="left", fontSize=10, color=MUTED).encode(
    x=alt.value(0),
    y=alt.value(HEIGHT + 46),
    text=alt.value("11 country-years below 0.02 tonnes (Mali and Laos in the 1990s) are drawn at the bottom edge."),
)

scatter = (points + ring + labels + footnote).add_params(year, search).properties(
    width=WIDTH,
    height=HEIGHT,
    title=alt.Title(alt.expr("'Income and fossil CO₂ per person, ' + year_shown"), subtitle="Click a country to select it, cmd/ctrl + click to add more"),
)

# save
chart = scatter.configure(font="system-ui, sans-serif").configure_view(stroke=None).configure_title(anchor="start", fontSize=15, color=INK, subtitleColor=MUTED, subtitleFontSize=11).configure_axis(gridColor="#e7e7e7", domainColor="#c2c2c2", tickColor="#c2c2c2", labelColor=MUTED, titleColor=MUTED, titleFontWeight="normal").configure_legend(labelColor=MUTED, titleColor=MUTED, titleFontWeight="normal")
html = chart.to_html(embed_options={"actions": False})
# css puts the slider under the chart with the search box to its right
html = html.replace("</head>", "<style>body { font: 13px system-ui, sans-serif; } #vis.vega-embed { display: block; } .vega-bindings { display: flex; align-items: center; gap: 32px; }</style>\n</head>")
with open("index.html", "w", encoding="utf-8") as f:
    f.write(html)
