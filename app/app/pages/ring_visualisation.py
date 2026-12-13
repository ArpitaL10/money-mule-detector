from __future__ import annotations

import math

import networkx as nx
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from utils.data_loader import (
    load_full_ml_accounts,
    load_v2_edge_scores,
    load_v2_node_features,
    load_v2_ring_groups,
    load_v2_ring_summary,
    show_data_error,
)


def _fmt(value, decimals=2):
    if pd.isna(value):
        return "—"
    return f"{value:,.{decimals}f}"


def _risk_color(value):
    """Colour a node using its graph incident-suspiciousness score."""
    if pd.isna(value):
        return "#94A3B8"
    if value >= 0.75:
        return "#EF4444"
    if value >= 0.40:
        return "#F59E0B"
    return "#38BDF8"


def _edge_color(value):
    if pd.isna(value):
        return "rgba(148,163,184,0.45)"
    if value >= 0.75:
        return "rgba(239,68,68,0.78)"
    if value >= 0.40:
        return "rgba(245,158,11,0.72)"
    return "rgba(100,116,139,0.55)"


def _build_network(
    members: pd.DataFrame,
    graph_edges: pd.DataFrame,
    node_features: pd.DataFrame,
    ml_accounts: pd.DataFrame,
    max_nodes: int,
    max_edges: int,
):
    """Build a readable directed account network from real Graph V2 edges."""
    member_ids = set(members["Node_ID"].dropna().astype(str))
    if not member_ids:
        st.info("This community has no member account IDs.")
        return

    # Only show account-pair edges whose two endpoints are members of this
    # selected community. Boundary edges are not silently mixed into it.
    internal = graph_edges[
        graph_edges["From_Node"].astype(str).isin(member_ids)
        & graph_edges["To_Node"].astype(str).isin(member_ids)
    ].copy()

    if internal.empty:
        st.warning(
            "No internal account-pair edges from edge_scores_v2.csv match "
            "the selected community's membership records."
        )
        return

    internal["From_Node"] = internal["From_Node"].astype(str)
    internal["To_Node"] = internal["To_Node"].astype(str)
    internal = internal[internal["From_Node"] != internal["To_Node"]].copy()

    for col in ["Suspiciousness_Score", "Total_Transactions", "Total_Amount"]:
        internal[col] = pd.to_numeric(internal[col], errors="coerce").fillna(0)

    # Rank accounts by internal connectivity and suspicious-edge evidence.
    degree = pd.concat(
        [internal["From_Node"], internal["To_Node"]]
    ).value_counts()
    selected_nodes = set(degree.head(max_nodes).index.astype(str))

    visible_edges = internal[
        internal["From_Node"].isin(selected_nodes)
        & internal["To_Node"].isin(selected_nodes)
    ].copy()

    # Retain the strongest graph-evidence edges for legibility.
    visible_edges = visible_edges.sort_values(
        ["Suspiciousness_Score", "Total_Transactions"],
        ascending=[False, False],
    ).head(max_edges)

    if visible_edges.empty:
        st.info("No edges remain after applying the network display limits.")
        return

    visible_nodes = sorted(
        set(visible_edges["From_Node"]) | set(visible_edges["To_Node"])
    )

    # Join Graph V2 node features and XGBoost account-level risk separately.
    node_data = pd.DataFrame({"Node_ID": visible_nodes})
    feature_cols = [
        c for c in [
            "Node_ID", "In_Degree", "Out_Degree", "Total_Degree",
            "Suspicious_Pattern_Count", "Average_Incident_Score",
            "Maximum_Incident_Score", "High_Risk_Edge_Count",
            "Critical_Risk_Edge_Count", "Fan_In_Flag", "Fan_Out_Flag",
            "Suspicious_Fan_Flag",
        ] if c in node_features.columns
    ]
    if len(feature_cols) > 1:
        node_data = node_data.merge(
            node_features[feature_cols].drop_duplicates("Node_ID"),
            on="Node_ID", how="left",
        )

    if "ML_Account_Risk" in ml_accounts.columns:
        node_data = node_data.merge(
            ml_accounts[["Node_ID", "ML_Account_Risk"]].drop_duplicates("Node_ID"),
            on="Node_ID", how="left",
        )

    graph_score_col = (
        "Maximum_Incident_Score"
        if "Maximum_Incident_Score" in node_data.columns
        else "Average_Incident_Score"
    )
    if graph_score_col not in node_data.columns:
        node_data[graph_score_col] = float("nan")

    # Force-directed layout: accounts become nodes, account-pair records edges.
    G = nx.DiGraph()
    for node in visible_nodes:
        G.add_node(node)
    for row in visible_edges.itertuples(index=False):
        G.add_edge(
            str(row.From_Node),
            str(row.To_Node),
            weight=max(float(row.Total_Transactions), 1.0),
        )

    # Use an undirected copy for stable force positioning; arrows still show
    # the original directed transaction relationship in the Plotly layer.
    layout_graph = nx.Graph(G)
    positions = nx.spring_layout(
        layout_graph,
        seed=42,
        iterations=80,
        weight="weight",
    )

    # Edge traces are grouped by risk colour to avoid one trace per edge.
    fig = go.Figure()
    edge_rows = list(visible_edges.itertuples(index=False))
    for row in edge_rows:
        source = str(row.From_Node)
        target = str(row.To_Node)
        x0, y0 = positions[source]
        x1, y1 = positions[target]
        score = float(row.Suspiciousness_Score)
        tx_count = float(row.Total_Transactions)
        width = 1.0 + min(4.0, math.log1p(max(tx_count, 0)) * 0.75)
        colour = _edge_color(score)

        fig.add_trace(go.Scatter(
            x=[x0, x1, None],
            y=[y0, y1, None],
            mode="lines",
            line={"width": width, "color": colour},
            hoverinfo="skip",
            showlegend=False,
        ))

        # Arrow points toward To_Node. A small offset keeps the arrowhead
        # visible instead of hiding it beneath the destination marker.
        fig.add_annotation(
            x=x1, y=y1, ax=x0, ay=y0,
            xref="x", yref="y", axref="x", ayref="y",
            showarrow=True, arrowhead=2, arrowsize=1.0,
            arrowwidth=max(1.0, width * 0.65),
            arrowcolor=colour,
            standoff=11,
        )

    # One node trace makes hover and point selection correspond to accounts.
    node_lookup = node_data.set_index("Node_ID", drop=False)
    node_x, node_y, node_text, node_custom, node_colors, node_sizes = (
        [], [], [], [], [], []
    )

    for node in visible_nodes:
        row = node_lookup.loc[node]
        x, y = positions[node]
        graph_score = row.get(graph_score_col, float("nan"))
        ml_score = row.get("ML_Account_Risk", float("nan"))
        degree_value = row.get("Total_Degree", degree.get(node, 0))
        node_x.append(x)
        node_y.append(y)
        node_text.append(node[-18:])
        node_colors.append(_risk_color(graph_score))
        node_sizes.append(15 + min(18, math.log1p(max(float(degree_value or 0), 0)) * 4))
        node_custom.append([
            node,
            _fmt(graph_score, 4),
            _fmt(ml_score, 4),
            _fmt(row.get("In_Degree", 0), 0),
            _fmt(row.get("Out_Degree", 0), 0),
            _fmt(row.get("Suspicious_Pattern_Count", 0), 0),
        ])

    fig.add_trace(go.Scatter(
        x=node_x,
        y=node_y,
        mode="markers+text",
        text=node_text,
        textposition="top center",
        textfont={"size": 9, "color": "#CBD5E1"},
        marker={
            "size": node_sizes,
            "color": node_colors,
            "line": {"width": 1.2, "color": "#E2E8F0"},
            "opacity": 0.95,
        },
        customdata=node_custom,
        hovertemplate=(
            "<b>Account: %{customdata[0]}</b><br>"
            "Graph max incident suspiciousness: %{customdata[1]}<br>"
            "ML account risk: %{customdata[2]}<br>"
            "In-degree: %{customdata[3]}<br>"
            "Out-degree: %{customdata[4]}<br>"
            "Suspicious pattern count: %{customdata[5]}"
            "<extra></extra>"
        ),
        name="Accounts",
    ))

    fig.update_layout(
        title="Directed Account Network",
        height=760,
        template="plotly_dark",
        showlegend=False,
        hovermode="closest",
        margin={"l": 15, "r": 15, "t": 55, "b": 15},
        xaxis={"visible": False, "showgrid": False, "zeroline": False},
        yaxis={"visible": False, "showgrid": False, "zeroline": False},
        plot_bgcolor="#111827",
        paper_bgcolor="#111827",
    )

    st.caption(
        f"Displaying **{len(visible_nodes):,} nodes** and "
        f"**{len(visible_edges):,} directed edges** from the selected "
        f"community. The full community has {len(member_ids):,} members "
        f"and {len(internal):,} internal graph-scored edges. The display "
        "selects the most connected accounts and highest-suspiciousness "
        "edges for readability."
    )
    selection = st.plotly_chart(
        fig,
        width="stretch",
        key="community_network_graph",
        on_select="rerun",
        selection_mode="points",
    )

    # Streamlit point selection allows a user to click a node and inspect it.
    selected_node = None
    try:
        points = selection.selection.points
        if points:
            selected_node = visible_nodes[int(points[0]["point_index"])]
    except (AttributeError, KeyError, IndexError, TypeError, ValueError):
        pass

    if selected_node is None:
        selected_node = st.selectbox(
            "Inspect an account node",
            visible_nodes,
            format_func=lambda value: value,
            key="network_account_inspector",
        )

    selected_node_row = node_lookup.loc[selected_node]
    st.markdown(f"#### Account details: `{selected_node}`")
    d1, d2, d3, d4 = st.columns(4)
    d1.metric("Graph max incident score", _fmt(selected_node_row.get(graph_score_col)))
    d2.metric("ML account risk score", _fmt(selected_node_row.get("ML_Account_Risk")))
    d3.metric("In-degree", _fmt(selected_node_row.get("In_Degree", 0), 0))
    d4.metric("Out-degree", _fmt(selected_node_row.get("Out_Degree", 0), 0))

    st.caption(
        "Node colour represents Graph V2 maximum incident suspiciousness "
        "(red ≥ 0.75, amber ≥ 0.40, blue < 0.40, grey unavailable). "
        "ML account risk is shown separately in the hover/details panel. "
        "Arrow direction follows From_Node → To_Node. Edge width reflects "
        "the number of transactions represented by that account pair."
    )

    selected_incident = visible_edges[
        (visible_edges["From_Node"] == selected_node)
        | (visible_edges["To_Node"] == selected_node)
    ].copy()
    st.markdown("#### Connections for selected account")
    if selected_incident.empty:
        st.info("No displayed edges touch this account.")
    else:
        st.dataframe(
            selected_incident[
                [
                    "From_Node", "To_Node", "Total_Transactions",
                    "Total_Amount", "Suspiciousness_Score", "Risk_Level",
                    "Pattern_Type_Count", "First_Evidence_Time",
                    "Last_Evidence_Time",
                ]
            ].sort_values("Suspiciousness_Score", ascending=False),
            hide_index=True,
            width="stretch",
        )


def render():
    st.title("🕸️ Ring Visualisation")
    st.caption(
        "Explore candidate communities as directed account networks. "
        "Nodes represent bank-aware accounts; arrows represent suspicious "
        "account-pair relationships from Graph V2."
    )

    try:
        rings = load_v2_ring_summary()
        memberships = load_v2_ring_groups()
        graph_edges = load_v2_edge_scores()
        node_features = load_v2_node_features()
        ml_accounts = load_full_ml_accounts()
    except Exception as exc:
        show_data_error(exc)
        return

    if rings.empty:
        st.warning("The Graph V2 community summary contains no records.")
        return

    st.warning(
        "These are algorithmically detected candidate communities, not "
        "confirmed money mule rings. Graph suspiciousness is a heuristic "
        "investigative measure, not a probability or proof of wrongdoing."
    )

    # Filter the community catalogue using the actual Graph V2 schema.
    config_options = sorted(rings["Configuration"].dropna().astype(str).unique())
    config_col, window_col = st.columns(2)
    with config_col:
        selected_config = st.selectbox(
            "Graph configuration", config_options, key="network_config"
        )

    config_rings = rings[rings["Configuration"].astype(str) == selected_config]
    window_options = sorted(config_rings["Window_ID"].dropna().astype(str).unique())
    with window_col:
        selected_window = st.selectbox(
            "Time window", window_options, key="network_window"
        )

    filtered_rings = config_rings[
        config_rings["Window_ID"].astype(str) == selected_window
    ].copy()
    filtered_rings = filtered_rings.sort_values(
        ["Suspicious_Edge_Count", "Account_Count"],
        ascending=[False, False],
    )

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Candidate communities", f"{len(filtered_rings):,}")
    c2.metric(
        "Membership instances",
        f"{int(filtered_rings['Account_Count'].fillna(0).sum()):,}",
    )
    c3.metric(
        "Suspicious edges in catalogue",
        f"{int(filtered_rings['Suspicious_Edge_Count'].fillna(0).sum()):,}",
    )
    c4.metric(
        "Transaction amount represented",
        _fmt(filtered_rings["Total_Transaction_Amount"].sum(), 0),
    )

    catalogue_columns = [
        "Community_ID", "Detection_Method", "Account_Count",
        "Suspicious_Edge_Count", "Average_Suspiciousness_Score",
        "Maximum_Suspiciousness_Score", "Critical_Edges",
        "High_Risk_Edges", "Internal_Edge_Percentage",
    ]
    st.subheader("Candidate community catalogue")
    st.dataframe(
        filtered_rings[catalogue_columns].head(100),
        hide_index=True,
        width="stretch",
    )

    community_ids = filtered_rings["Community_ID"].dropna().astype(str).tolist()
    if not community_ids:
        st.info("No community IDs are available for this configuration/window.")
        return

    selected_community = st.selectbox(
        "Choose a community to visualise",
        community_ids,
        format_func=lambda cid: (
            f"{cid} · "
            f"{int(filtered_rings.loc[filtered_rings['Community_ID'].astype(str) == cid, 'Account_Count'].iloc[0]):,} accounts"
        ),
        key="network_selected_community",
    )
    selected = filtered_rings[
        filtered_rings["Community_ID"].astype(str) == selected_community
    ].iloc[0]

    members = memberships[
        (memberships["Community_ID"].astype(str) == selected_community)
        & (memberships["Configuration"].astype(str) == selected_config)
        & (memberships["Window_ID"].astype(str) == selected_window)
    ].copy()
    members = members.dropna(subset=["Node_ID"])
    members["Node_ID"] = members["Node_ID"].astype(str)

    st.divider()
    st.header("Community network")
    st.markdown(f"**Selected community:** `{selected_community}`")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Member accounts", f"{members['Node_ID'].nunique():,}")
    m2.metric("Suspicious edges", f"{int(selected['Suspicious_Edge_Count']):,}")
    m3.metric("Critical edges", f"{int(selected['Critical_Edges']):,}")
    m4.metric("Internal edge percentage", f"{_fmt(selected['Internal_Edge_Percentage'])}%")

    st.caption(
        f"Detection method: {selected['Detection_Method']} · "
        f"Window: {selected['Window_Start']} to {selected['Window_End']} "
        "(end exclusive)"
    )

    controls1, controls2 = st.columns(2)
    with controls1:
        max_nodes = st.slider(
            "Maximum nodes in network",
            min_value=10,
            max_value=150,
            value=50,
            step=10,
            key="network_max_nodes",
        )
    with controls2:
        max_edges = st.slider(
            "Maximum edges in network",
            min_value=20,
            max_value=500,
            value=180,
            step=20,
            key="network_max_edges",
        )

    _build_network(
        members=members,
        graph_edges=graph_edges,
        node_features=node_features,
        ml_accounts=ml_accounts,
        max_nodes=max_nodes,
        max_edges=max_edges,
    )

    with st.expander("View community member accounts"):
        member_display = members.merge(
            node_features, on="Node_ID", how="left"
        )
        if "ML_Account_Risk" in ml_accounts.columns:
            member_display = member_display.merge(
                ml_accounts[["Node_ID", "ML_Account_Risk"]],
                on="Node_ID",
                how="left",
            )
        st.dataframe(
            member_display.head(500),
            hide_index=True,
            width="stretch",
        )
        if len(member_display) > 500:
            st.caption("Showing 500 member records. The complete membership data remains in the source dataset.")
