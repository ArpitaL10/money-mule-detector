import streamlit as st


def render():
    st.title("🕸️ Ring Visualisation")
    st.caption("Money mule community and transaction-network analysis")

    st.info(
        "The graph integration is intentionally pending until Member C's V2 pipeline "
        "outputs have been finalised and verified."
    )
    st.markdown(
        """
        **Planned functionality**
        - Select an individual detected ring or community.
        - Display only the selected community and its relevant account connections.
        - Show available edge-level transaction information.
        - Keep large network graphs out of the initial page view.

        No sample or unverified graph is displayed here.
        """
    )
