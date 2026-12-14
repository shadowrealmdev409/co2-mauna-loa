# Final Project - Mauna Loa CO2
# Marvin Pilar
# to run: streamlit run app.py

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(page_title="CO2 Over Mauna Loa", layout="centered")

# colors (colorblind safe - checked with Coblis)
gray = "#B8B8B8"
orange = "#D55E00"
dark_blue = "#0B3C5D"
light_blue = "#9CC3E0"

months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


# ---------- load the data ----------
# try to get the newest file from NOAA, if that doesn't work use my saved copy
@st.cache_data
def load_data():
    url = "https://gml.noaa.gov/webdata/ccgg/trends/co2/co2_mm_mlo.csv"
    try:
        df = pd.read_csv(url, comment="#")
    except:
        df = pd.read_csv("co2_mm_mlo.csv", comment="#")

    df = df.rename(columns={"average": "co2", "deseasonalized": "trend"})
    df["date"] = pd.to_datetime(df["year"].astype(str) + "-" + df["month"].astype(str) + "-15")
    return df


df = load_data()

# only use years that have all 12 months (1958 and this year are not complete)
months_per_year = df.groupby("year")["co2"].count()
full_years = months_per_year[months_per_year == 12].index
df_full = df[df["year"].isin(full_years)].copy()


# ---------- numbers for the decade chart ----------
# average CO2 for each year
yearly = df_full.groupby("year")["co2"].mean().reset_index()
# how much it went up from the year before
yearly["increase"] = yearly["co2"].diff()
yearly = yearly.dropna()
# group into decades (1963 -> 1960)
yearly["decade"] = (yearly["year"] // 10) * 10
decades = yearly.groupby("decade")["increase"].mean().reset_index()
decades = decades[decades["decade"] >= 1960]  # 1950s only has 1 year so skip it
decades["label"] = decades["decade"].astype(str) + "s"

rate_1960s = decades["increase"].iloc[0]
rate_now = decades["increase"].iloc[-1]
latest_decade = decades["label"].iloc[-1]
times_faster = rate_now / rate_1960s
last_full_year = yearly["year"].max()


# ---------- numbers for the seasons chart ----------
# for each month, how far above or below that year's average
df_full["year_avg"] = df_full.groupby("year")["co2"].transform("mean")
df_full["diff"] = df_full["co2"] - df_full["year_avg"]
avg_shape = df_full.groupby("month")["diff"].mean()
swing = avg_shape.max() - avg_shape.min()

first = df.iloc[0]
last = df.iloc[-1]


# ---------- title and intro ----------
st.title(f"Faster Every Decade: CO₂ Over Mauna Loa Is Rising {times_faster:.0f}x Faster Than in the 1960s")

st.write("""
Since 1958, scientists have measured the air on **Mauna Loa** on Hawaiʻi Island. It's the longest
record of carbon dioxide (CO₂) in the world. CO₂ is a gas that traps heat. It's measured in
**ppm (parts per million)**, which is how much CO₂ is in the air.

Everyone knows CO₂ is going up. But when I looked closer, I found that **it's going up faster
every decade**, and the seasons can't bring it back down.
""")

col1, col2, col3 = st.columns(3)
col1.metric(f"CO₂ in {first['year']}", f"{first['co2']:.0f} ppm")
col2.metric(f"CO₂ in {last['year']}", f"{last['co2']:.0f} ppm")
col3.metric("Speed of the rise vs. 1960s", f"{times_faster:.1f}x faster")


# ---------- chart 1: line chart ----------
# "what if" line: where CO2 would be if it kept going up at the 1960s speed
start_1960 = df_full[df_full["year"] == 1960]["co2"].mean()
df["pace_1960s"] = start_1960 + rate_1960s * (df["decimal date"] - 1960.5)
pace_df = df[df["year"] >= 1960]

pace_end = pace_df["pace_1960s"].iloc[-1]
trend_end = pace_df["trend"].iloc[-1]
gap = trend_end - pace_end

st.subheader(f"If CO₂ had kept rising at the 1960s speed, it would be about {pace_end:.0f} ppm today, "
             f"not {trend_end:.0f}")
st.write(f"""
The light zigzag is the real reading each month. The dark line has the seasons taken out so you
can see the overall trend. The dashed gray line shows where CO₂ would be if it had kept going up
at the 1960s speed ({rate_1960s:.2f} ppm a year). The real line curves away from it, and the gap is now
about **{gap:.0f} ppm**. That gap is what "speeding up" looks like.
""")

fig1 = go.Figure()
fig1.add_trace(go.Scatter(x=df["date"], y=df["co2"], mode="lines",
                          line=dict(color=light_blue, width=1.5), name="Monthly reading"))
fig1.add_trace(go.Scatter(x=df["date"], y=df["trend"], mode="lines",
                          line=dict(color=dark_blue, width=3), name="Trend (seasons removed)"))
fig1.add_trace(go.Scatter(x=pace_df["date"], y=pace_df["pace_1960s"], mode="lines",
                          line=dict(color="#777777", width=2.5, dash="dash"), name="1960s pace"))

# labels right next to the lines instead of a legend
last_date = df["date"].iloc[-1]
fig1.add_annotation(x=last_date, y=trend_end, text=f"<b>Actual: {trend_end:.0f} ppm</b>",
                    xanchor="left", showarrow=False, font=dict(color=dark_blue, size=15))
fig1.add_annotation(x=last_date, y=pace_end, text=f"1960s pace: {pace_end:.0f} ppm",
                    xanchor="left", showarrow=False, font=dict(color="#555555", size=15))
fig1.add_annotation(x=pd.Timestamp("1972-01-01"), y=df[df["year"] == 1972]["co2"].max(),
                    text="Monthly readings (light)<br>and trend (dark)", ax=-10, ay=-60,
                    font=dict(size=13, color="#555555"))

fig1.update_layout(yaxis_title="CO₂ (ppm)", xaxis_title="Year", font=dict(size=16),
                   template="plotly_white", height=470, showlegend=False,
                   margin=dict(r=170))
fig1.update_xaxes(range=[df["date"].iloc[0], last_date])  # stop the axis at the last reading
st.plotly_chart(fig1, use_container_width=True, theme=None)


# ---------- chart 2: bar chart (main finding) ----------
st.subheader(f"CO₂ is now rising {times_faster:.0f}x faster than in the 1960s")
st.write(f"""
Each bar is how much CO₂ went up **per year** on average in that decade. In the 1960s it was
about **{rate_1960s:.2f} ppm a year**. In the {latest_decade} it's about **{rate_now:.2f} ppm a year**.
""")

# make every bar gray except the last one
bar_colors = [gray] * len(decades)
bar_colors[-1] = orange

fig2 = go.Figure()
fig2.add_trace(go.Bar(x=decades["label"], y=decades["increase"], marker_color=bar_colors,
                      texttemplate="%{y:.2f}", textposition="outside"))
fig2.add_annotation(x="1990s", y=decades[decades["decade"] == 1990]["increase"].iloc[0],
                    text="Mt. Pinatubo eruption (1991)<br>slowed it down for a bit",
                    ax=-80, ay=-60, yshift=22, font=dict(size=13))
fig2.update_layout(yaxis_title="Average increase per year (ppm)", xaxis_title="Decade",
                   font=dict(size=16), template="plotly_white", height=450)
fig2.update_yaxes(range=[0, decades["increase"].max() * 1.3])  # start at zero
st.plotly_chart(fig2, use_container_width=True, theme=None)
st.caption(f"The {latest_decade} bar uses full years up to {last_full_year}. "
           "The 1990s dip happened after the Mt. Pinatubo volcano erupted in 1991.")


# ---------- chart 3: seasons line chart ----------
st.subheader(f"Every year CO₂ goes up and down about {swing:.0f} ppm, but the pattern stays the same")
st.write(f"""
Each line is one year. It shows how far each month is above or below that year's average.
Plants in the northern half of the world soak up CO₂ in spring and summer, so it's lowest around
**{months[avg_shape.idxmin() - 1]}**. When leaves fall it goes back up and peaks around
**{months[avg_shape.idxmax() - 1]}**. Light lines are older years and dark lines are newer years.
The orange line is the average.
""")

df_full["month_name"] = df_full["month"].apply(lambda m: months[m - 1])
fig3 = px.line(df_full, x="month_name", y="diff", color="year",
               color_discrete_sequence=px.colors.sample_colorscale("Blues", len(full_years), low=0.2))
fig3.update_traces(line=dict(width=1))
fig3.add_trace(go.Scatter(x=months, y=avg_shape.values, mode="lines",
                          line=dict(color=orange, width=4), name="Average"))
fig3.update_layout(yaxis_title="Above/below year's average (ppm)", xaxis_title="Month",
                   font=dict(size=16), template="plotly_white", height=450, showlegend=False)
st.plotly_chart(fig3, use_container_width=True, theme=None)


# ---------- chart 4: heatmap ----------
st.subheader("Every month since 1959 in one picture: the colors keep getting brighter")
st.write("""
Each row is a year and each column is a month. Dark blue means less CO₂ and yellow means more.
Going across a row you can see the seasons. Going down, every year is brighter than the one before.
""")

grid = df_full.pivot(index="year", columns="month", values="co2")  # full years only
fig4 = px.imshow(grid, x=months, color_continuous_scale="Cividis", aspect="auto",
                 labels=dict(x="Month", y="Year", color="CO₂ (ppm)"))
fig4.update_layout(font=dict(size=16), height=800)
st.plotly_chart(fig4, use_container_width=True, theme=None)


# ---------- ending ----------
st.subheader("The takeaway")
st.write(f"""
The CO₂ measured on Mauna Loa isn't just going up, it's speeding up. It's rising about
**{times_faster:.0f}x faster** than in the 1960s, and the seasons only move it about {swing:.0f} ppm,
which isn't enough to bring it back down.
""")

st.caption("Data: NOAA Global Monitoring Laboratory, Mauna Loa CO₂ monthly mean data "
           "(gml.noaa.gov/ccgg/trends/data.html). Made by Marvin Pilar with Python and Streamlit.")
