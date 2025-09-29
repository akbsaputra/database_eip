
import streamlit as st
import pandas as pd
import numpy as np
import altair as alt
import unicodedata as ud
from pathlib import Path
import plotly.graph_objects as go
import plotly.colors as pc

st.set_page_config(page_title="Basis Data EIP", layout="wide")

DATA_DIR = Path(".")

@st.cache_data
def load_data():
    # Processed (preferred)
    apbn_sum   = pd.read_csv("processed_apbn_summary.csv")
    apbn_comp  = pd.read_csv("processed_apbn_components.csv")
    contrib_pp = pd.read_csv("processed_apbn_contributions_pp.csv")
    seki_df    = pd.read_csv("processed_seki_goods_ca.csv")
    imf_df     = pd.read_csv("processed_imf_macro.csv")
    kom_ann    = pd.read_csv("processed_commodities_annual.csv")
    kanwil     = pd.read_csv("processed_kanwil_netto_annual.csv")
    sam_mat    = pd.read_csv("SAM_2022_65x65_matrix_clean.csv", index_col=0)
    # Raw (fallbacks for some visuals)
    apbn_raw   = pd.read_csv("apbn.csv")
    seki_raw   = pd.read_csv("seki.csv")
    imf_raw    = pd.read_csv("imf.csv")
    kom_raw    = pd.read_csv("komoditi.csv")
    kanwil_raw = pd.read_csv("penerimaan_per_kanwil.csv")
    return apbn_sum, apbn_comp, contrib_pp, seki_df, imf_df, kom_ann, kanwil, sam_mat, apbn_raw, seki_raw, imf_raw, kom_raw, kanwil_raw

(apbn_sum, apbn_comp, contrib_pp, seki_df, imf_df, kom_ann, kanwil, sam_mat,
 apbn_raw, seki_raw, imf_raw, kom_raw, kanwil_raw) = load_data()

st.title("Basis Data EIP")

# ---------- Sidebar global controls ----------
st.sidebar.markdown("### Rentang Tahun")

# Gabungkan sumber tahun agar slider tetap muncul meski satu file kosong
if apbn_sum is not None and "year" in apbn_sum.columns: 
    years = sorted(apbn_sum["year"].dropna().unique().tolist()) 
else: 
    years = list(range(2010, 2026))

yr_min, yr_max = st.sidebar.select_slider(
    "Tahun",
    options=years,
    value=(years[0], years[-1]),
    key="year_range",
)
show_yoy = st.sidebar.checkbox("Tampilkan YoY", value=True, key="show_yoy")

st.sidebar.divider()
LAST_UPDATE = "11 Aug 2025"  # hardcode sementara
st.sidebar.markdown(f"**Last data update:** {LAST_UPDATE}")

st.sidebar.divider()
# Ekspor dipindah ke expander agar tidak “menggeser” slider
with st.sidebar.expander("Ekspor Data", expanded=False):
    from pathlib import Path
    file_map = {
        "APBN — Summary": Path("processed_apbn_summary.csv"),
        "APBN — Components": Path("processed_apbn_components.csv"),
        "APBN — Contributions (pp)": Path("processed_apbn_contributions_pp.csv"),
        "SEKI — Goods CA": Path("processed_seki_goods_ca.csv"),
        "IMF — Macro": Path("processed_imf_macro.csv"),
        "Komoditas — Annual": Path("processed_commodities_annual.csv"),
        "Kanwil — Netto Annual": Path("processed_kanwil_netto_annual.csv"),
        "SNSE — Codebook": Path("SAM_SNSE_codebook.csv"),
        "SNSE — Block Matrix (9x9)": Path("SAM_SNSE_block_matrix.csv"),
        "SNSE — Matrix Labeled": Path("SAM_SNSE_matrix_labeled.csv"),
        "SNSE — Matrix 65x65 Clean": Path("SAM_2022_65x65_matrix_clean.csv"),
        "SNSE — Edges 65x65 Clean": Path("SAM_2022_65x65_edges_clean.csv"),
        "Output — Scenario t+1": Path("scenario_t1.csv"),
        "Output — Komoditas Rolling Corr Heatmap": Path("commodities_rolling_corr_heatmap.csv"),
    }
    available = {k: p for k, p in file_map.items() if p.exists()}
    if not available:
        st.info("Belum ada berkas yang ditemukan.")
    else:
        sel_label = st.selectbox("Pilih berkas", list(available.keys()), key="export_sel")
        sel_path = available[sel_label]
        mime = "text/csv" if sel_path.suffix.lower() == ".csv" else "application/octet-stream"
        st.download_button("Download", data=sel_path.read_bytes(), file_name=sel_path.name, mime=mime, use_container_width=True)


# ---------- Tabs ----------
tabs = st.tabs([
    "Overview",
    "APBN",
    "Komoditi",
    "Makro",
    "Regional (Kanwil)",
    "Financial Programming",
    "SAM"
])

# ================= Overview =================
with tabs[0]:
    st.caption("Overview pendapatan, belanja, dan current account")
    if apbn_sum is None or seki_df is None:
        st.warning("Butuh processed_apbn_summary.csv dan processed_seki_goods_ca.csv")
    else:
        df = apbn_sum.query("@yr_min <= year <= @yr_max").copy()
        # Metrics (last year in range)
        if df.empty or df["year"].isna().all():
            last_y = None
        else:
            last_y = int(df["year"].max())

        for c in ["revenue_midr","spending_midr","balance_midr"]:
            if c in df.columns:
                df[c] = pd.to_numeric(df[c], errors="coerce")

        def get_value(df_, year, col):
            if year is None or col not in df_.columns:
                return np.nan
            s = df_.loc[df_["year"] == year, col]
            return float(s.iloc[0]) if len(s) else np.nan

        rev = get_value(df, last_y, "revenue_midr")
        exp = get_value(df, last_y, "spending_midr")
        bal = get_value(df, last_y, "balance_midr")
        # Current account
        ca_df = seki_df[seki_df["year"].between(yr_min, yr_max)]
        ca_last = float(ca_df[ca_df["year"]==last_y]["current_account_usd_m"].iloc[0]) if last_y in ca_df["year"].values else np.nan

        c1,c2,c3,c4 = st.columns(4)
        c1.metric("Pendapatan (Rp miliar)", f"{rev:,.0f}" if np.isfinite(rev) else "NA")
        c2.metric("Belanja (Rp miliar)", f"{exp:,.0f}" if np.isfinite(exp) else "NA")
        c3.metric("Saldo (A − B)", f"{bal:,.0f}" if np.isfinite(bal) else "NA")
        c4.metric("Current Account (USD juta)", f"{ca_last:,.0f}" if np.isfinite(ca_last) else "NA")

        # Lines
        left, right = st.columns(2)
        left.altair_chart(
            alt.Chart(df).mark_line().encode(
                x=alt.X("year:O", title="tahun"), y=alt.Y("revenue_midr:Q", title="Rp miliar"),
                tooltip=["year","revenue_midr"]
            ).properties(height=280, title="Pendapatan"),
            use_container_width=True
        )
        right.altair_chart(
            alt.Chart(df).mark_line().encode(
                x=alt.X("year:O", title="tahun"), y=alt.Y("spending_midr:Q", title="Rp miliar"),
                tooltip=["year","spending_midr"]
            ).properties(height=280, title="Belanja"),
            use_container_width=True
        )

        if show_yoy:
            df["rev_yoy_%"] = df["revenue_midr"].pct_change()*100
            df["exp_yoy_%"] = df["spending_midr"].pct_change()*100
            df_long = df.melt("year", value_vars=["rev_yoy_%","exp_yoy_%"], var_name="Series", value_name="YoY")
            st.altair_chart(
                alt.Chart(df_long).mark_line().encode(
                    x=alt.X("year:O", title="tahun"),
                    y=alt.Y("YoY:Q", title="%"),
                    color=alt.Color("Series:N", title="Series"),
                    tooltip=[alt.Tooltip("year:O"), alt.Tooltip("Series:N"), alt.Tooltip("YoY:Q")]
                ).properties(height=240, title="Pendapatan vs Belanja (YoY)"),
                use_container_width=True
            )

# ================= Revenue & Spending =================
with tabs[1]:
    st.caption("Eksplorasi sumber pendapatan dan kontribusi ke pertumbuhan.")
    if apbn_sum is None or apbn_comp is None:
        st.warning("Butuh processed_apbn_summary.csv dan processed_apbn_components.csv")
    else:
        years_rs = sorted(apbn_sum["year"].unique().tolist())
        rmin, rmax = max(yr_min, years_rs[0]), min(yr_max, years_rs[-1])

        # Level vs YoY toggle
        mode = st.radio("Mode", ["Level", "YoY"], horizontal=True, index=0)
        df = apbn_sum.query("@rmin <= year <= @rmax").copy()
        if mode == "Level":
            st.altair_chart(
                alt.Chart(df.melt("year", value_vars=["revenue_midr","spending_midr"])).mark_line().encode(
                    x="year:O", y=alt.Y("value:Q", title="Rp miliar"), color=alt.Color("variable:N", title="Series"),
                    tooltip=["year","variable","value"]
                ).properties(height=320, title="Pendapatan vs Belanja"),
                use_container_width=True
            )
        else:
            df["rev_yoy_%"] = df["revenue_midr"].pct_change()*100
            df["exp_yoy_%"] = df["spending_midr"].pct_change()*100
            st.altair_chart(
                alt.Chart(df.melt("year", value_vars=["rev_yoy_%","exp_yoy_%"])).mark_line().encode(
                    x="year:O", y=alt.Y("value:Q", title="%"), color=alt.Color("variable:N", title="Series"),
                    tooltip=["year","variable","value"]
                ).properties(height=320, title="YoY pendapatan & belanja"),
                use_container_width=True
            )

        st.subheader("Komposisi Pendapatan")
        comp = apbn_comp[apbn_comp["year"].between(rmin, rmax)].copy()
        comp_long = comp.melt("year", var_name="komponen", value_name="nilai")
        st.altair_chart(
            alt.Chart(comp_long).mark_area(opacity=0.8).encode(
                x="year:O", y="nilai:Q", color="komponen:N", tooltip=["year","komponen","nilai"]
            ).properties(height=280),
            use_container_width=True
        )

        st.subheader("Kontribusi ke Pertumbuhan (%)")
        if contrib_pp is not None and not contrib_pp.empty:
            years_c = sorted(contrib_pp["year"].unique().tolist())
            valid_years = [y for y in years_c if y > years_c[0]]  # ensure t-1 exists
            if len(valid_years) == 0:
                st.info("Tidak cukup tahun untuk menghitung perubahan (perlu minimal dua tahun).")
            else:
                y_sel = st.selectbox("Tahun (t vs t-1)", valid_years, index=len(valid_years)-1)

                if y_sel not in contrib_pp["year"].values:
                    st.info("Data kontribusi tidak tersedia untuk tahun terpilih.")
                else:
                    s = (contrib_pp.set_index("year").loc[y_sel].dropna())
                    df_row = (s.sort_values(ascending=False)
                                .rename("Pp")
                                .reset_index()
                                .rename(columns={"index": "Komponen"}))

                    st.altair_chart(
                        alt.Chart(df_row).mark_bar().encode(
                            x=alt.X("Pp:Q", title="%"),
                            y=alt.Y("Komponen:N", sort="-x"),
                            tooltip=["Komponen", "Pp"]
                        ).properties(height=220, title=f"Kontribusi ke pertumbuhan pendapatan — {y_sel}"),
                        use_container_width=True
                    )

# ================= Commodities =================
with tabs[2]:
    st.caption("Relasi harga komoditas dengan PNBP/Bea Keluar")
    if kom_ann is None or apbn_comp is None:
        st.warning("Butuh processed_commodities_annual.csv dan processed_apbn_components.csv")
    else:
        commodities = [c for c in kom_ann.columns if c.startswith("comm_")]
        default = [c for c in ["comm_coal_aus","comm_palm_oil","comm_nickel","comm_copper","comm_tin","comm_crude_brent"] if c in commodities]
        choice = st.multiselect("Pilih komoditas", commodities, default=default)
        df_comm = kom_ann[kom_ann["year"].between(yr_min, yr_max)]
        st.altair_chart(
            alt.Chart(df_comm.melt("year", value_vars=choice)).mark_line().encode(
                x="year:O", y="value:Q", color="variable:N", tooltip=["year","variable","value"]
            ).properties(height=640, title="Harga komoditas (rata-rata tahunan)"),
            use_container_width=True
        )

        # Rolling correlation with PNBP YoY
        st.subheader("Heatmap korelasi bergulir vs PNBP YoY")

        win = st.number_input("Window (tahun)", min_value=3, max_value=10, value=5)
        target_label = st.selectbox("Bandingkan dengan", ["pnbp_midr"], index=0)

        if target_label not in apbn_comp.columns:
            st.info(f"Kolom {target_label} tidak ada di processed_apbn_components.csv")
        else:
            base = apbn_comp[["year", target_label]].dropna().sort_values("year").copy()
            base["target_yoy"] = base[target_label].pct_change()*100

            comm_cols = [c for c in kom_ann.columns if c.startswith("comm_")]
            selected = choice if len(choice) > 0 else comm_cols

            rows = []
            for var in selected:
                dfm = kom_ann[["year", var]].dropna().sort_values("year").merge(
                    base[["year", "target_yoy"]], on="year", how="inner"
                )
                dfm["comm_yoy"] = dfm[var].pct_change()*100
                dfm["roll_corr"] = dfm["target_yoy"].rolling(int(win)).corr(dfm["comm_yoy"])
                if dfm.empty:
                    continue
                tmp = dfm[["year", "roll_corr"]].copy()
                tmp["commodity"] = var.replace("comm_", "").replace("_", " ").title()
                rows.append(tmp)

            if len(rows) == 0:
                st.info("Tidak ada data yang cukup untuk menghitung korelasi.")
            else:
                heat = pd.concat(rows, ignore_index=True)
                heat["year"] = pd.to_numeric(heat["year"], errors="coerce").astype("Int64")
                heat["commodity"] = heat["commodity"].astype(str)
                heat["roll_corr"] = pd.to_numeric(heat["roll_corr"], errors="coerce").clip(-1, 1)
                heat = heat.dropna(subset=["year", "roll_corr"])

                # ukuran vertikal & axis agar label tidak terpotong
                n_rows = heat["commodity"].nunique()
                chart_h = max(220, n_rows * 75)

                chart = alt.Chart(heat).mark_rect().encode(
                    x=alt.X("year:O", title="Tahun"),
                    y=alt.Y(
                        "commodity:N",
                        title="Komoditas",
                        sort=alt.SortField(field="commodity", order="ascending"),
                        axis=alt.Axis(
                            labelLimit=1000,      # jangan dipotong
                            labelOverlap=False,   # tampilkan semua
                            labelPadding=6,
                            labelFontSize=12,
                            titleFontSize=12
                        )
                    ),
                    color=alt.Color(
                        "roll_corr:Q", title="corr",
                        scale=alt.Scale(domain=[-1, 0, 1], scheme="redblue")
                    ),
                    tooltip=["commodity", "year", alt.Tooltip("roll_corr:Q", format=".2f")]
                ).properties(height=chart_h, title=f"Rolling corr {win}y: {target_label} YoY vs komoditas")

                st.altair_chart(chart, use_container_width=True)

                csv = heat.rename(columns={"roll_corr": "corr"}).to_csv(index=False).encode("utf-8")
                st.download_button("Download heatmap data (CSV)", data=csv,
                                file_name="commodities_rolling_corr_heatmap.csv", mime="text/csv")


# ================= IMF Macro =================
with tabs[3]:
    st.caption("Indikator ekonomi makro dan hubungannya dengan APBN.")
    if imf_df is None or apbn_sum is None:
        st.warning("Butuh processed_imf_macro.csv dan processed_apbn_summary.csv")
    else:
        d = imf_df[imf_df["year"].between(yr_min, yr_max)]
        c1,c2 = st.columns(2)
        c1.altair_chart(
            alt.Chart(d).mark_line().encode(x="year:O", y=alt.Y("real_gdp_growth_pct:Q", title="%"), tooltip=["year","real_gdp_growth_pct"]).properties(height=260, title="Real GDP growth (%)"),
            use_container_width=True
        )
        c2.altair_chart(
            alt.Chart(d).mark_line().encode(x="year:O", y=alt.Y("revenue_pct_gdp:Q", title="% of GDP"), tooltip=["year","revenue_pct_gdp"]).properties(height=260, title="Revenue (% of GDP)"),
            use_container_width=True
        )
        st.altair_chart(
            alt.Chart(d).mark_line().encode(x="year:O", y=alt.Y("fiscal_balance_pct_gdp:Q", title="% of GDP"), tooltip=["year","fiscal_balance_pct_gdp"]).properties(height=260, title="Overall balance (% of GDP)"),
            use_container_width=True
        )
        # Pro-cyclical check (dengan garis kuadran & arsiran pro-siklis)
        df = apbn_sum.merge(imf_df[["year","real_gdp_growth_pct"]], on="year", how="left").dropna(subset=["real_gdp_growth_pct"])
        df["rev_yoy_%"] = df["revenue_midr"].pct_change()*100
        plot_df = df.dropna(subset=["rev_yoy_%"]).copy()

        if plot_df.empty:
            st.info("Data tidak cukup untuk menampilkan scatter pro-siklitas.")
        else:
            # pastikan domain sumbu selalu mencakup 0 agar garis/arsiran terlihat
            x_min = float(np.nanmax([0, plot_df["real_gdp_growth_pct"].max()])) * -1
            x_max = float(np.nanmax([0, plot_df["real_gdp_growth_pct"].max()]))
            y_min = float(np.nanmin([0, plot_df["rev_yoy_%"].min()]))
            y_max = float(np.nanmin([0, plot_df["rev_yoy_%"].min()])) *  -1

            # Label teks untuk tiap kuadran (posisi di tengah kuadran)
            q_labels = pd.DataFrame([
                {"x": (0 + x_max)/2,  "y": (0 + y_max)/2,  "label": "Kuadran I (pro-siklis)"},
                {"x": (x_min + 0)/2,  "y": (0 + y_max)/2,  "label": "Kuadran II"},
                {"x": (x_min + 0)/2,  "y": (y_min + 0)/2,  "label": "Kuadran III (pro-siklis)"},
                {"x": (0 + x_max)/2,  "y": (y_min + 0)/2,  "label": "Kuadran IV"},
            ])

            qtext = (
                alt.Chart(q_labels)
                .mark_text(color="#aaa", fontSize=18)
                .encode(
                    x=alt.X("x:Q", scale=alt.Scale(domain=(x_min, x_max))),
                    y=alt.Y("y:Q", scale=alt.Scale(domain=(y_min, y_max))),
                    text="label:N"
                )
            )

            # arsiran hijau transparan untuk kuadran pro-siklis (I dan III)
            quads = pd.DataFrame([
                {"x1": 0,    "x2": x_max, "y1": 0,    "y2": y_max},  # Kuadran I
                {"x1": x_min,"x2": 0,     "y1": y_min,"y2": 0    },  # Kuadran III
            ])
            bg = alt.Chart(quads).mark_rect(color="#2ecc71", opacity=0.15).encode(
                x=alt.X("x1:Q", scale=alt.Scale(domain=(x_min, x_max))),
                x2="x2:Q",
                y=alt.Y("y1:Q", scale=alt.Scale(domain=(y_min, y_max))),
                y2="y2:Q"
            )

            # garis kuadran x=0 dan y=0
            vline = alt.Chart(pd.DataFrame({"x":[0]})).mark_rule(color="#777", strokeDash=[5,5]).encode(x="x:Q")
            hline = alt.Chart(pd.DataFrame({"y":[0]})).mark_rule(color="#777", strokeDash=[5,5]).encode(y="y:Q")

            # titik scatter
            pts = (
                alt.Chart(plot_df)
                .mark_circle(size=80, opacity=0.9)
                .encode(
                    x=alt.X("real_gdp_growth_pct:Q", title="Real GDP growth (%)",
                            scale=alt.Scale(domain=(x_min, x_max))),
                    y=alt.Y("rev_yoy_%:Q", title="Revenue YoY (%)",
                            scale=alt.Scale(domain=(y_min, y_max))),
                    tooltip=["year",
                            alt.Tooltip("real_gdp_growth_pct:Q", title="Real GDP YoY", format=".2f"),
                            alt.Tooltip("rev_yoy_%:Q",          title="Revenue YoY",  format=".2f")]
                )
            )

            chart = (bg + vline + hline + qtext + pts).properties(
                height=640,
                title="Pro-siklitas pendapatan"
            )

            st.altair_chart(chart, use_container_width=True)


# ================= Financial Programming (lite) =================
with tabs[5]:
    # st.caption("Checker konsistensi sederhana antara asumsi makro IMF dan agregat APBN.")
    if apbn_sum is None or imf_df is None:
        st.warning("Butuh processed_apbn_summary.csv dan processed_imf_macro.csv")
    else:
        base_year = int(apbn_sum["year"].max()-1)
        base = apbn_sum[apbn_sum["year"]==base_year].iloc[0]
        weo = imf_df.set_index("year")
        revpct = weo.get("revenue_pct_gdp")
        if revpct is not None and base_year in revpct.index and revpct.loc[base_year] > 0:
            gdp_nom_base = base["revenue_midr"]/(revpct.loc[base_year]/100.0)
        else:
            gdp_nom_base = np.nan
        st.metric("Nominal GDP (base, imputed)", f"{gdp_nom_base:,.0f}" if np.isfinite(gdp_nom_base) else "NA")

        g_real = st.number_input("Real GDP growth (%)", value=float(weo.get("real_gdp_growth_pct", pd.Series()).get(base_year+1, 5.0)))
        g_defl = st.number_input("GDP deflator / inflation (%)", value=4.0)
        rev_ratio = st.number_input("Revenue (% of GDP)", value=float(revpct.get(base_year+1, revpct.get(base_year, 12.0)) if revpct is not None else 12.0))
        bal_ratio = st.number_input("Overall balance (% of GDP)", value=float(weo.get("fiscal_balance_pct_gdp", pd.Series()).get(base_year+1, -2.5)))

        g_nom = (1+g_real/100.0)*(1+g_defl/100.0)-1
        gdp_nom_t1 = gdp_nom_base*(1+g_nom) if np.isfinite(gdp_nom_base) else np.nan
        rev_t1 = rev_ratio/100.0 * gdp_nom_t1
        bal_t1 = bal_ratio/100.0 * gdp_nom_t1
        spend_t1 = rev_t1 - bal_t1
        fin_need = -bal_t1

        c1,c2,c3,c4,c5 = st.columns(5)
        c1.metric("Nominal GDP (t+1)", f"{gdp_nom_t1:,.0f}" if np.isfinite(gdp_nom_t1) else "NA")
        c2.metric("Revenue (t+1)", f"{rev_t1:,.0f}" if np.isfinite(rev_t1) else "NA")
        c3.metric("Spending (t+1)", f"{spend_t1:,.0f}" if np.isfinite(spend_t1) else "NA")
        c4.metric("Overall balance (t+1)", f"{bal_t1:,.0f}" if np.isfinite(bal_t1) else "NA")
        c5.metric("Financing need (t+1)", f"{fin_need:,.0f}" if np.isfinite(fin_need) else "NA")

        # Export button
        if st.button("Export scenario_t1.csv"):
            scen = pd.DataFrame([{
                "base_year": base_year,
                "gdp_nom_base": gdp_nom_base,
                "real_gdp_growth_%": g_real,
                "deflator_%": g_defl,
                "rev_%_gdp": rev_ratio,
                "bal_%_gdp": bal_ratio,
                "gdp_nom_t1": gdp_nom_t1,
                "revenue_t1": rev_t1,
                "spending_t1": spend_t1,
                "balance_t1": bal_t1,
                "financing_need_t1": fin_need
            }])
            scen.to_csv("scenario_t1.csv", index=False)
            st.success("Tersimpan sebagai scenario_t1.csv — unduh dari tab Data & Exports.")

# ================= Regional (Kanwil) =================
with tabs[4]:
    # st.caption("Konsentrasi dan dinamika penerimaan per kanwil.")
    if kanwil is None or kanwil.empty:
        st.warning("Butuh processed_kanwil_netto_annual.csv")
    else:
        dfk = kanwil.copy()
        dfk["year"] = pd.to_numeric(dfk["year"], errors="coerce").astype("Int64")
        dfk = dfk.dropna(subset=["year"])

        # Pakai rentang tahun dari sidebar (yr_min, yr_max)
        mask = (dfk["year"] >= yr_min) & (dfk["year"] <= yr_max)
        dfk = dfk.loc[mask].copy()

        if dfk.empty:
            st.info(f"Tidak ada data pada rentang {yr_min}–{yr_max}. Atur ulang slider tahun di panel kiri.")
        else:
            # Gunakan tahun akhir dari rentang (atau max yang tersedia dalam rentang)
            y_sel = int(dfk["year"].max())

            latest = dfk[dfk["year"] == y_sel].sort_values("netto", ascending=False)
            latest["share"] = latest["netto"] / latest["netto"].sum()

            # Metric ringkas
            topk = st.number_input("Top-N", min_value=3, max_value=30, value=10, step=1, key="topk_kanwil")
            c1, c2 = st.columns(2)
            with c1:
                hhi = float((latest["share"] ** 2).sum())
                st.metric("HHI", f"{hhi:.3f}")
            with c2:
                st.metric(f"Top-{int(topk)} share", f"{latest.head(int(topk))['share'].sum()*100:,.1f}%")

            st.caption(f"Ringkasan untuk tahun {y_sel} (mengikuti batas atas slider di panel kiri).")

            # Top-K Kanwil (tahun y_sel)
            st.altair_chart(
                alt.Chart(latest.head(int(topk))).mark_bar().encode(
                    x=alt.X("netto:Q", title="Netto (Rp)"),
                    y=alt.Y("kanwil:N", sort="-x", title="Kanwil"),
                    tooltip=[
                        alt.Tooltip("kanwil:N", title="Kanwil"),
                        alt.Tooltip("netto:Q", title="Netto", format=",.0f"),
                        alt.Tooltip("share:Q", title="Share", format=".2%"),
                    ],
                ).properties(height=420, title=f"Top {int(topk)} Kanwil — {y_sel}"),
                use_container_width=True,
            )

            # Tren per kanwil pada rentang sidebar
            sel = st.selectbox("Pilih kanwil untuk tren", sorted(dfk["kanwil"].unique().tolist()))
            ts = dfk[dfk["kanwil"] == sel].sort_values("year")
            st.altair_chart(
                alt.Chart(ts).mark_line(point=True).encode(
                    x=alt.X("year:O", title="Tahun"),
                    y=alt.Y("netto:Q", title="Netto (Rp)"),
                    tooltip=[
                        alt.Tooltip("year:O", title="Tahun"),
                        alt.Tooltip("netto:Q", title="Netto", format=",.0f"),
                    ],
                ).properties(height=480, title=f"Trend Netto — {sel} (rentang {yr_min}–{yr_max})"),
                use_container_width=True,
            )


# ================= SNSE (SAM 2022) =================
with tabs[6]:
    from pathlib import Path
    import plotly.graph_objects as go

    # st.caption("SNSE 2022: heatmap blok 9×9, drilldown akun, dan multiplier sederhana.")

    # --- File yang dibutuhkan ---
    snse_mat_path   = Path("SAM_SNSE_matrix_labeled.csv")   # matriks berlabel
    snse_code_path  = Path("SAM_SNSE_codebook.csv")         # codebook (kode → blok, label)
    snse_block_path = Path("SAM_SNSE_block_matrix.csv")     # matriks agregat per blok (9×9)

    # Fallback minimal (drilldown saja) bila file SNSE belum ada
    fallback_mat_path = Path("SAM_2022_65x65_matrix_clean.csv")

    def _norm(s: str) -> str:
        return ud.normalize("NFKC", str(s)).strip()

    # --- Load matriks utama (samL) ---
    samL = None
    if snse_mat_path.exists():
        samL = pd.read_csv(snse_mat_path, index_col=0)
    elif fallback_mat_path.exists():
        samL = pd.read_csv(fallback_mat_path, index_col=0)

    if samL is None:
        st.warning(
            "Tidak menemukan file SNSE. Sediakan setidaknya salah satu: "
            "`SAM_SNSE_matrix_labeled.csv` (disarankan) atau `SAM_2022_65x65_matrix_clean.csv`."
        )
        st.stop()

    # Normalisasi label agar akses aman
    samL.index = samL.index.map(_norm)
    samL.columns = samL.columns.map(_norm)
    samL = samL.astype(float)

    # --- Codebook untuk label tanpa kode & kategori ---
    codebook = None
    if snse_code_path.exists():
        codebook = pd.read_csv(snse_code_path)
        codebook["label_unique"]  = codebook["label_unique"].map(_norm)
        codebook["label_display"] = codebook["label_unique"].str.replace(r"\s*\|\s*#\d+$", "", regex=True)
        if "block" in codebook.columns:
            codebook["block"] = codebook["block"].astype(str).map(_norm)
        # mapping: label_display -> daftar label_unique
        disp_to_uni = codebook.groupby("label_display")["label_unique"].apply(list).to_dict()
    else:
        disp_to_uni = {}

    # ================= Overview blok (9×9) =================
    st.subheader("Diagram arus 9 klasifikasi neraca")
    st.caption("Dalam triliun rupiah")

    if snse_block_path.exists():
        blockM = pd.read_csv(snse_block_path, index_col=0)

        # ===== SANKEY antar blok 9×9 (pembayar → penerima), warna sinkron & label akurat =====
        bm = blockM.copy()
        bm.index = bm.index.astype(str)     # baris = penerima
        bm.columns = bm.columns.astype(str) # kolom = pembayar

        # Kontrol UI
        c1, c2 = st.columns([1,1])
        with c1:
            include_diag = st.checkbox("Sertakan arus intra-blok (diagonal)", value=False)
        with c2:
            _pos_count = int((pd.to_numeric(bm.stack(), errors="coerce").fillna(0) > 0).sum())
            _maxN = max(9, min(81, _pos_count))
            topN = st.slider("Top-N arus yang ditampilkan", min_value=9, max_value=_maxN, value=min(20, _maxN), step=1)

        # Edge list (row=receiver, col=payer)
        edges = (
            bm.rename_axis("row_label").reset_index()
            .melt(id_vars="row_label", var_name="col_label", value_name="value")
        )
        edges["value"] = pd.to_numeric(edges["value"], errors="coerce").fillna(0.0)
        if not include_diag:
            edges = edges[edges["row_label"] != edges["col_label"]]
        edges = edges[edges["value"] > 0].sort_values("value", ascending=False).head(topN)

        # Susunan node: kiri = pembayar (kolom), kanan = penerima (baris)
        # Urutan baku SNSE (atas → bawah)
        canonical_order = [
            "Alokasi Pendapatan Primer",
            "Barang dan Jasa (produk)",
            "Distribusi Pendapatan Sekunder",
            "Luar Negeri",
            "Neraca Finansial",
            "Neraca Kapital",
            "Penciptaan Pendapatan",
            "Penggunaan Pendapatan",
            "Produksi (industri)"
        ]

        # Terapkan urutan ke kolom (pembayar) dan baris (penerima)
        payers    = [c for c in canonical_order if c in bm.columns] + [c for c in bm.columns if c not in canonical_order]
        receivers = [r for r in canonical_order if r in bm.index]   + [r for r in bm.index   if r not in canonical_order]

        # Pastikan matriks ikut diurutkan supaya link & label konsisten
        bm = bm.loc[receivers, payers]

        # === WARNA: terang & kontras tinggi, sinkron kiri–kanan ===
        # palet terang & color-blind safe; cukup untuk >9 kategori
        base_palette = (pc.qualitative.Bold + pc.qualitative.Safe + pc.qualitative.Light24)

        # dedup sambil mempertahankan urutan
        palette = []
        _seen = set()
        for c in base_palette:
            if c not in _seen:
                palette.append(c); _seen.add(c)

        cats = sorted(set(payers).union(set(receivers)))

        # sebarkan indeks agar warna bersebelahan makin kontras
        def spread_indices(k, m):
            step = (m // k) + 1
            return [(i * step) % m for i in range(k)]

        idx = spread_indices(len(cats), len(palette))
        picked = [palette[i] for i in idx]
        color_map = {cat: picked[i] for i, cat in enumerate(cats)}

        # warna node kiri+kanan
        node_colors = [color_map[p] for p in payers] + [color_map[r] for r in receivers]

        # util: dukung "#rrggbb" atau "rgb(r,g,b)" → "rgba(...,a)"
        def color_to_rgba(c, a=0.55):
            if isinstance(c, str) and c.lower().startswith("rgb"):
                nums = c[c.find("(")+1:c.find(")")].split(",")
                r, g, b = [int(float(x)) for x in nums[:3]]
                return f"rgba({r},{g},{b},{a})"
            c = c.lstrip("#")
            r, g, b = int(c[0:2],16), int(c[2:4],16), int(c[4:6],16)
            return f"rgba({r},{g},{b},{a})"

        # link mengikuti warna sumber (pembayar) dengan alpha sedang
        link_colors = [color_to_rgba(color_map[c], 0.55) for c in edges["col_label"]]

        # Posisi eksplisit & arrangement FIXED agar tidak diubah oleh Plotly
        fig_height_px = 640
        node_thick_px = 16
        def spaced_y(n, pad=0.02):
            if n <= 1: return [0.5]
            return np.linspace(pad, 1 - pad, n).tolist()
        y_left  = spaced_y(len(payers))
        y_right = spaced_y(len(receivers))
        offset_y = (node_thick_px / (10 * fig_height_px))

        # Map link source-target
        src = [payers.index(c) for c in edges["col_label"]]
        tgt = [len(payers) + receivers.index(r) for r in edges["row_label"]]
        vals = edges["value"].astype(float).tolist()
        hovers_link = [f"{c} → {r}: {v:,.0f}" for r, c, v in edges[["row_label","col_label","value"]].itertuples(index=False)]

        # Hover node yang jelas sisi & nama
        node_custom = np.array([["Pembayar", p] for p in payers] + [["Penerima", r] for r in receivers])

        sankey = go.Sankey(
            arrangement="fixed",  # <-- kunci: cegah re-layout otomatis
            node=dict(
                pad=18, thickness=node_thick_px,
                label=[""] * (len(payers) + len(receivers)),  # kosong; label kita taruh di luar
                color=node_colors,
                x=[0.01] * len(payers) + [0.99] * len(receivers),
                y=y_left + y_right,
                customdata=node_custom,
                hovertemplate="%{customdata[0]} — %{customdata[1]}<extra></extra>"
            ),
            link=dict(
                source=src, target=tgt, value=vals,
                color=link_colors,
                customdata=hovers_link,
                hovertemplate="%{customdata}<extra></extra>"
            )
        )

        fig = go.Figure(sankey)
        fig.update_layout(
            height=fig_height_px,
            margin=dict(l=200, r=200, t=100, b=100)
        )

        # Judul sisi
        fig.add_annotation(x=-0.1, y=1.1, xref="paper", yref="paper",
                        text="<b>Pembayar</b>", showarrow=False, xanchor="left", align="left")
        fig.add_annotation(x=1.1, y=1.1, xref="paper", yref="paper",
                        text="<b>Penerima</b>", showarrow=False, xanchor="right", align="right")

        # Konversi koordinat node.y (0=TOP) → paper (0=BOTTOM) untuk label
        y_ann_left  = [max(0, min(1, 1 - y - offset_y)) for y in y_left]
        y_ann_right = [max(0, min(1, 1 - y - offset_y)) for y in y_right]

        for i, lab in enumerate(payers):
            fig.add_annotation(
                x=-0.01, y=y_ann_left[i], xref="paper", yref="paper",
                text=f"<span style='color:{color_map[lab]}'>{lab}</span>",
                showarrow=False, xanchor="right", align="right"
            )
        for j, lab in enumerate(receivers):
            fig.add_annotation(
                x=1.01, y=y_ann_right[j], xref="paper", yref="paper",
                text=f"<span style='color:{color_map[lab]}'>{lab}</span>",
                showarrow=False, xanchor="left", align="left"
            )

        st.plotly_chart(fig, use_container_width=True)

    else:
        st.info("`SAM_SNSE_block_matrix.csv` belum tersedia.")



    # ================= Drilldown akun =================
    st.subheader("Drilldown akun")

    # ---- helper: multiselect dengan opsi "(Semua)" ----
    def multiselect_semua(label, opts_df, key):
        """
        opts_df: DataFrame berisi kolom ['label_display','label_unique'] (sudah drop_duplicates).
        Mengembalikan list label_unique sesuai pilihan user, dengan dukungan opsi "(Semua)".
        """
        options_disp = ["(Semua)"] + opts_df["label_display"].tolist()
        selection = st.multiselect(label, options=options_disp, default=["(Semua)"], key=key)

        # Jika "(Semua)" saja ATAU kosong -> pakai semua
        if ("(Semua)" in selection and len(selection) == 1) or len(selection) == 0:
            uniques = opts_df["label_unique"].tolist()
            st.caption(f"Menggunakan semua {len(uniques)} label.")
            return uniques

        # Jika user memilih sebagian, abaikan "(Semua)"
        sel_clean = [s for s in selection if s != "(Semua)"]
        uniques = opts_df.set_index("label_display").loc[sel_clean, "label_unique"].tolist()
        st.caption(f"Terpilih {len(uniques)} dari {len(opts_df)} label.")
        return uniques

    # --- Normalisasi ringan agar mapping stabil ---
    cb = codebook.copy()
    for col in ["label_display", "label_unique", "block"]:
        cb[col] = cb[col].astype(str).str.normalize("NFKC").str.strip()

    samN = samL.copy()
    samN.index   = samN.index.astype(str).str.normalize("NFKC").str.strip()
    samN.columns = samN.columns.astype(str).str.normalize("NFKC").str.strip()

    # Peta display <-> unique
    disp_to_uni = dict(zip(cb["label_display"], cb["label_unique"]))
    uni_to_disp = dict(zip(cb["label_unique"], cb["label_display"]))

    # ========== Tata letak: kiri (Pembayar), kanan (Penerima) ==========
    left, right = st.columns([1, 1])

    # ------------------ KIRI: PEMBAYAR (KOLOM) ------------------
    with left:
        st.markdown("**Pembayar**")
        pay_blocks_all = sorted(cb["block"].unique().tolist())
        pay_block = st.selectbox("Kategori", options=pay_blocks_all, key="drill_pay_block")

        pay_opts = (cb.loc[cb["block"] == pay_block, ["label_display","label_unique"]]
                    .drop_duplicates())
        pay_uniques = multiselect_semua("Subkategori", pay_opts, key="drill_pay_labels")

    # ------------------ KANAN: PENERIMA (BARIS) ------------------
    with right:
        st.markdown("**Penerima**")
        rec_blocks_all = sorted(cb["block"].unique().tolist())
        rec_block = st.selectbox("Kategori", options=rec_blocks_all, key="drill_rec_block")

        rec_opts = (cb.loc[cb["block"] == rec_block, ["label_display","label_unique"]]
                    .drop_duplicates())
        rec_uniques = multiselect_semua("Subkategori", rec_opts, key="drill_rec_labels")


    # --- Guard: pilihan kosong ---
    if len(pay_uniques) == 0 or len(rec_uniques) == 0:
        st.info("Pilih minimal satu **pembayar** dan satu **penerima** untuk menampilkan grafik.")
        st.stop()

    # --- Subset matriks: (i, j) = bayar dari kolom j (pembayar) ke baris i (penerima) ---
    missing_rows = [u for u in rec_uniques if u not in samN.index]
    missing_cols = [u for u in pay_uniques if u not in samN.columns]
    if missing_rows or missing_cols:
        st.warning(
            "Beberapa label tidak ditemukan di matriks SAM. "
            f"Baris hilang: {len(missing_rows)}, Kolom hilang: {len(missing_cols)}. "
            "Label yang ada tetap ditampilkan."
        )

    rows = [u for u in rec_uniques if u in samN.index]
    cols = [u for u in pay_uniques if u in samN.columns]
    sub = samN.loc[rows, cols].copy().fillna(0.0)

    # --- Kontrol Top-N penerima (aman untuk kasus kecil) ---
    tot_by_row = sub.sum(axis=1).sort_values(ascending=False)
    maxN = int(min(len(tot_by_row), 30))
    minN = 5 if maxN > 5 else 1
    if maxN <= minN:
        topN = maxN
        st.caption(f"Top-N penerima = {topN} (otomatis; hanya tersedia {maxN} kategori).")
    else:
        defaultN = 10 if maxN >= 10 else maxN
        topN = st.slider(
            "Top-N penerima (berdasarkan total arus masuk)",
            min_value=minN, max_value=maxN, value=defaultN, step=1, key="drill_topn"
        )

    top_rows = tot_by_row.head(topN).index.tolist()
    sub_top = sub.loc[top_rows]

    # --- Bentuk long df + label display ---
    sub_long = (
        sub_top.rename_axis("row_unique").reset_index()
            .melt(id_vars="row_unique", var_name="col_unique", value_name="value")
    )
    sub_long["value"] = pd.to_numeric(sub_long["value"], errors="coerce").fillna(0.0)
    sub_long = sub_long[sub_long["value"] > 0]
    sub_long["row_disp"] = sub_long["row_unique"].map(uni_to_disp).fillna(sub_long["row_unique"])
    sub_long["col_disp"] = sub_long["col_unique"].map(uni_to_disp).fillna(sub_long["col_unique"])

    # --- Grafik batang horizontal + kontrol tinggi chart ---
    if sub_long.empty:
        st.info("Tidak ada arus bernilai positif untuk kombinasi pilihan saat ini.")
    else:
        chart = (
            alt.Chart(sub_long)
            .mark_bar()
            .encode(
                y=alt.Y("row_disp:N", title="Penerima (baris)", sort="-x"),
                x=alt.X("value:Q", title="Nilai", axis=alt.Axis(format="~s")),
                color=alt.Color("col_disp:N", title="Pembayar (kolom)"),
                tooltip=[
                    alt.Tooltip("row_disp:N", title="Penerima"),
                    alt.Tooltip("col_disp:N", title="Pembayar"),
                    alt.Tooltip("value:Q", title="Nilai", format=",.0f")
                ]
            )
            .properties(title="", height=480)
        )
        st.altair_chart(chart, use_container_width=True)

        # --- Tabel ringkas (opsional) ---
        # with st.expander("Lihat data (Top-N penerima)"):
        #     tbl = (sub_long
        #         .groupby(["row_disp", "col_disp"], as_index=False)["value"].sum()
        #         .sort_values(["row_disp", "value"], ascending=[True, False]))
        #     st.dataframe(tbl, use_container_width=True)

        # --- Unduh CSV ---
        # csv = sub_long[["row_disp", "col_disp", "value"]].rename(
        #     columns={"row_disp": "penerima", "col_disp": "pembayar"}
        # ).to_csv(index=False).encode("utf-8")
        # st.download_button("Unduh CSV (drilldown)", data=csv, file_name="drilldown_sam.csv", mime="text/csv")

    # ================= Rumah Tangga Q1–Q5 =================
    st.subheader("Rumah Tangga Q1–Q5 (penerimaan & pengeluaran)")

    if codebook is None:
        st.info("Panel ini butuh codebook untuk mengenali label 'Rumah Tangga Q1–Q5'.")
    else:
        # mapping display↔unique (tanpa kode)
        disp_to_uni = (
            codebook.groupby("label_display")["label_unique"]
                    .apply(lambda s: [x for x in s.dropna().unique().tolist()])
                    .to_dict()
        )
        def to_disp(s):  # label tampilan (buang ' | #kode')
            return str(s).rsplit("| #", 1)[0].strip()

        # daftar RT
        rt_disp = [f"Rumah Tangga Q{i}" for i in range(1,6)]
        rt_uni = []
        for d in rt_disp:
            rt_uni += disp_to_uni.get(d, [])
        rt_uni = [u for u in rt_uni if u in samL.index and u in samL.columns]
        if not rt_uni:
            st.info("Tidak menemukan akun 'Rumah Tangga Q1–Q5' di SAM.")
        else:
            full = samL.copy()
            full.index.name, full.columns.name = "row", "col"
            edges_all = (full.stack(dropna=False)
                            .rename_axis(index=["row","col"])
                            .reset_index(name="value"))
            edges_all["value"]    = pd.to_numeric(edges_all["value"], errors="coerce").fillna(0.0)
            edges_all["row_disp"] = edges_all["row"].map(to_disp)
            edges_all["col_disp"] = edges_all["col"].map(to_disp)

            mode = st.radio("Mode", ["Penerimaan (baris)","Pengeluaran (kolom)"], horizontal=True)
            topk = 5  # sesuai permintaan: selalu Top-5
            # opsi: keluarkan lawan transaksi sesama RT
            exclude_self = True

            if mode == "Penerimaan (baris)":
                df_rt = edges_all[edges_all["row"].isin(rt_uni)].copy()
                df_rt["rt"] = df_rt["row_disp"]
                # buang lawan transaksi sesama RT jika diminta
                if exclude_self:
                    df_rt = df_rt[~df_rt["col_disp"].str.contains(r"Rumah\s*Tangga", case=False, na=False)]
                grp = (df_rt.groupby(["rt","col_disp"], as_index=False)["value"].sum())
                grp = grp.sort_values(["rt","value"], ascending=[True, False])
                grp["rank"] = grp.groupby("rt").cumcount() + 1
                show = grp[grp["rank"] <= topk].copy()
                x_field = "col_disp:N"
                title = "Top-5 sumber penerimaan per quintile"
            else:
                df_rt = edges_all[edges_all["col"].isin(rt_uni)].copy()
                df_rt["rt"] = df_rt["col_disp"]
                if exclude_self:
                    df_rt = df_rt[~df_rt["row_disp"].str.contains(r"Rumah\s*Tangga", case=False, na=False)]
                grp = (df_rt.groupby(["rt","row_disp"], as_index=False)["value"].sum())
                grp = grp.sort_values(["rt","value"], ascending=[True, False])
                grp["rank"] = grp.groupby("rt").cumcount() + 1
                show = grp[grp["rank"] <= topk].rename(columns={"row_disp":"col_disp"}).copy()
                x_field = "col_disp:N"
                title = "Top-5 tujuan pengeluaran per quintile"

            # FACET dibungkus multi-kolom agar tidak melebar; skala independen per facet
            facet_cols = 3   # hasilnya 3 kolom × 2 baris (Q1–Q5 muat tanpa scroll)
            base = (
                alt.Chart(show)
                .mark_bar()
                .encode(
                    x=alt.X(
                        x_field,
                        title="",
                        sort='-y',
                        axis=alt.Axis(labelAngle=-40, labelLimit=200, labelOverlap=False)
                    ),
                    y=alt.Y("value:Q", title=""),
                    tooltip=["rt", x_field, alt.Tooltip("value:Q", format=",.0f")]
                )
                .properties(width=240, height=260)  # lebih sempit per facet supaya tidak scroll
            )
            chart = base.facet(
                facet=alt.Facet("rt:N", title=None, sort=rt_disp),
                columns=facet_cols
            ).resolve_scale(x='independent', y='independent').properties(title=title)

            st.altair_chart(chart, use_container_width=True)


    # ================= Multiplier (opsional; butuh codebook) =================
    # st.subheader("Multiplier")
    # if not snse_code_path.exists():
    #     st.info("`SAM_SNSE_codebook.csv` belum tersedia → panel multiplier dinonaktifkan.")
    # else:
    #     codebook = pd.read_csv(snse_code_path)
    #     # normalisasi label & blok
    #     if "label_unique" in codebook.columns:
    #         codebook["label_unique"] = codebook["label_unique"].map(_norm)
    #     if "block" in codebook.columns:
    #         codebook["block"] = codebook["block"].astype(str).map(_norm)

    #     all_blocks = sorted(codebook["block"].dropna().unique().tolist())
    #     # default endogen: semua kecuali akun penyerap eksogen
    #     default_endog = [b for b in all_blocks if b not in ["Rest of World", "Capital Account", "Financial Account"]]
    #     endog_blocks = st.multiselect("Pilih blok endogen", options=all_blocks, default=default_endog)

    #     if len(endog_blocks) < 1:
    #         st.info("Pilih minimal satu blok endogen.")
    #     else:
    #         endog_labels = codebook.loc[codebook["block"].isin(endog_blocks), "label_unique"].dropna().tolist()
    #         E = samL.reindex(index=endog_labels, columns=endog_labels).fillna(0.0).astype(float)

    #         # Matriks propensi pengeluaran rata-rata (normalisasi kolom)
    #         colsum = E.sum(axis=0).replace(0, np.nan)
    #         T = E.div(colsum, axis=1).fillna(0.0)

    #         try:
    #             I = np.eye(len(E))
    #             L = np.linalg.inv(I - T.values)

    #             target = st.selectbox("Akun target shock (kolom)", endog_labels)
    #             shock_val = st.number_input("Besaran shock", value=10000.0, step=1000.0)
    #             shock = pd.Series(0.0, index=endog_labels); shock.loc[target] = shock_val

    #             delta = L @ shock.values
    #             delta = pd.Series(delta, index=endog_labels, name="delta")

    #             # Ringkas per blok
    #             lab2block = codebook.set_index("label_unique")["block"].to_dict()
    #             delta_block = delta.groupby([lab2block.get(lbl, "Unknown") for lbl in delta.index]).sum().sort_values(ascending=False)

    #             st.write("Dampak total per blok:")
    #             st.dataframe(delta_block.reset_index().rename(columns={"index":"block", 0:"delta"}), use_container_width=True)

    #             # Unduh hasil
    #             csv = delta.reset_index().rename(columns={"index":"akun"}).to_csv(index=False).encode("utf-8")
    #             st.download_button("Download dampak per akun (CSV)", data=csv, file_name="snse_multiplier_delta.csv", mime="text/csv")

    #         except np.linalg.LinAlgError:
    #             st.error("Matrix (I − T) singular. Coba ubah pilihan blok endogen atau filter akun.")

# ================= Data & Exports =================
# with tabs[7]:
#     st.caption("Unduh data hasil olahan dan skenario.")
#     files = [
#         "processed_apbn_summary.csv",
#         "processed_apbn_components.csv",
#         "processed_apbn_contributions_pp.csv",
#         "processed_seki_goods_ca.csv",
#         "processed_imf_macro.csv",
#         "processed_commodities_annual.csv",
#         "processed_kanwil_netto_annual.csv",
#         "processed_merged_for_modeling.csv",
#         "SAM_2022_65x65_matrix_clean.csv",
#         "SAM_2022_65x65_edges_clean.csv",
#         "scenario_t1.csv"
#     ]
#     available = [f for f in files if Path(f).exists()]
#     for f in available:
#         with open(f, "rb") as fp:
#             st.download_button(f"Download {f}", data=fp, file_name=f, mime="text/csv")
#     if not available:
#         st.info("Tidak ada file yang tersedia di folder kerja.")
