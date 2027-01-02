import altair as alt
import pandas as pd

# dataset is over altairs 5000 row default
alt.data_transformers.disable_max_rows()

df = pd.read_csv("data/co2_pop_gdp.csv")

# cleaning
# shorter usa label for the chart
df["Entity"] = df["Entity"].replace({"United States": "USA"})

# the 8 sectors with shorter labels, largest worldwide first
SECTORS = {
    "Electricity and heat": "Electricity & heat",
    "Transport": "Transport",
    "Manufacturing and construction": "Manufacturing & construction",
    "Buildings": "Buildings",
    "Industry": "Industry",
    "Aviation and shipping": "Aviation & shipping",
    "Other fuel combustion": "Other fuel combustion",
    "Fugitive emissions": "Fugitive emissions",
}
SECTOR_LABELS = list(SECTORS.values())

# country years with zero total emissions have no shares
shares = df[df["Fossil emissions"] > 0].rename(columns=SECTORS)

# missing sectors stay missing and are not filled with 0
shares[SECTOR_LABELS] = shares[SECTOR_LABELS].div(shares[SECTOR_LABELS].sum(axis=1), axis=0) * 100

shares = shares[["Entity", "Year"] + SECTOR_LABELS].round(3)

# 1990 shares for the reference tick, one row per country and sector, missing values are dropped so they get no tick
shares_1990 = shares[shares.Year == 1990].melt(id_vars="Entity", value_vars=SECTOR_LABELS, var_name="Sector", value_name="Share 1990").dropna()
shares_1990["key"] = shares_1990.Entity + "|" + shares_1990.Sector
shares_1990 = shares_1990[["key", "Share 1990"]]

# drop rows with no gdp or zero emissions per person
df = df[df["GDP per capita"].notna() & (df["Fossil emissions per capita"] > 0)]

# only keep what panel A uses
df = df[["Entity", "Year", "Region", "Population", "GDP per capita", "Fossil emissions", "Fossil emissions per capita"]]


# style
COLOURS = ["#257de0", "#f2a600", "#008a17", "#ee7fac", "#ec4647", "#6a4ce2", "#00b894", "#f47230"]
EXTRA = "#555555"  # 9th selection onwards
GREY = "#b0b0b0"
INK = "#191919"
MUTED = "#666666"

# panel A size on the A4 page
WIDTH = 470
HEIGHT = 300

# size of each chart in panel B
SMALL_WIDTH = 120
SMALL_HEIGHT = 128
COLUMNS = 3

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


# panel A - gdp vs fossil co2 per person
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
    title=alt.Title(alt.expr("'Income and fossil CO₂ per person, ' + year_shown"), subtitle="Click a country to select it, cmd/ctrl + click to add more", offset=25),  # lines the title up with panel B's
)


# panel B - sector fingerprint, one bullet chart per selected country
sector_base = alt.Chart(shares)

share_scale = alt.Scale(domain=[0, 100], nice=False)
share_x = alt.X("Share:Q", title=None, scale=share_scale).axis(values=[0, 50, 100], labelExpr="datum.value + '%'", labelFlush=True)
tick_x = alt.X("Share 1990:Q", title=None, scale=share_scale)
sector_y = alt.Y("Sector:N", title=None, sort=SECTOR_LABELS).axis(ticks=False, domain=False, labelLimit=200, labelPadding=6)

# invisible full width bars, so small, zero and missing shares can still be hovered
hover = sector_base.mark_bar(opacity=0).encode(
    x=alt.value(0),
    x2=alt.value(SMALL_WIDTH),
    y=sector_y,
    tooltip=[
        alt.Tooltip("Entity:N", title="Country"),
        alt.Tooltip("Sector:N", title="Source"),
        alt.Tooltip("Year:Q"),
        alt.Tooltip("share_text:N", title="Share of fossil CO₂"),
        alt.Tooltip("share_1990_text:N", title="Share in 1990"),
    ],
)

bars = sector_base.transform_filter("isValid(datum.Share)").mark_bar(height=9).encode(x=share_x, y=sector_y, color=colour)

ticks = sector_base.transform_filter("isValid(datum['Share 1990'])").mark_tick(orient="vertical", color=INK, thickness=2, height=14, opacity=1).encode(x=tick_x, y=sector_y)

# tells a missing share apart from a share of 0
no_data = sector_base.transform_filter("!isValid(datum.Share)").mark_text(align="left", dx=5, fontSize=9, color=MUTED).encode(x=alt.value(0), y=sector_y, text=alt.value("no data"))

# hover goes last so it sits on top of the other marks
panel = (bars + ticks + no_data + hover).properties(width=SMALL_WIDTH, height=SMALL_HEIGHT)

# facet in the order the countries were selected
fingerprint = panel.facet(
    facet=alt.Facet("Entity:N", title=None, sort=alt.EncodingSortField("position", op="min")).header(labelFontSize=11, labelFontWeight="bold", labelColor=INK, labelAnchor="start", labelPadding=4),
    columns=COLUMNS,
    spacing={"row": 14, "column": 18},
)

# one row per sector for the selected countries in the selected year and 1990 share alongside
fingerprint = fingerprint.transform_filter(selected).transform_filter(year == alt.datum.Year).transform_fold(SECTOR_LABELS, as_=["Sector", "Share"]).transform_calculate(
    key="datum.Entity + '|' + datum.Sector",
    position="indexof(selected.Entity, datum.Entity)",
).transform_lookup(lookup="key", from_=alt.LookupData(shares_1990, key="key", fields=["Share 1990"])).transform_calculate(
    share_text="isValid(datum.Share) ? format(datum.Share, '.1f') + '%' : 'no data'",
    share_1990_text="isValid(datum['Share 1990']) ? format(datum['Share 1990'], '.1f') + '%' : 'no data'",
).properties(
    title=alt.Title(alt.expr("'Sector fingerprint: share of fossil CO₂ by source, ' + year_shown"), subtitle="Bar = selected year, black tick = 1990. No tick means there is no 1990 data.", offset=10),
)


# panel A on the left and panel B on the right
page = alt.hconcat(scatter, fingerprint, spacing=36).resolve_legend(size="independent").properties(autosize=alt.AutoSizeParams(type="pad", resize=True))

# save
chart = page.configure(font="system-ui, sans-serif").configure_view(stroke=None).configure_title(anchor="start", fontSize=15, color=INK, subtitleColor=MUTED, subtitleFontSize=11).configure_axis(gridColor="#e7e7e7", domainColor="#c2c2c2", tickColor="#c2c2c2", labelColor=MUTED, titleColor=MUTED, titleFontWeight="normal").configure_legend(labelColor=MUTED, titleColor=MUTED, titleFontWeight="normal")
html = chart.to_html(embed_options={"actions": False})
# css puts the slider under the panels with the search box to its right
html = html.replace("</head>", "<style>body { font: 13px system-ui, sans-serif; } #vis.vega-embed { display: block; } .vega-bindings { display: flex; align-items: center; gap: 32px; }</style>\n</head>")
with open("index.html", "w", encoding="utf-8") as f:
    f.write(html)
