"""Sidebar: personal code + saved lectures."""
import time

import streamlit as st

import api


def render_sidebar(ss) -> None:
    with st.sidebar:
        st.markdown("### Your lectures")
        code = st.text_input("Your name or code", value=ss.owner, placeholder="e.g. harshita-lab",
                             help="Saves your lectures so you can reopen them later. Anyone who knows this "
                                  "code can see them, so pick something private.").strip()
        if code != ss.owner:
            ss.owner, ss.history_id = code, None
            if code:
                st.query_params["u"] = code
                api.save_history(ss)
            elif "u" in st.query_params:
                del st.query_params["u"]
        if len(ss.owner) < 3:
            st.caption("Enter a code (3+ characters) to save and reopen your lectures.")
            return
        try:
            items = api.post("/history", method="GET", params={"owner": ss.owner})["items"]
        except Exception as e:
            st.caption(f"Could not load history: {e}")
            return
        if not items:
            st.caption("Nothing saved yet. Your next lecture will appear here.")
        for it in items:
            left, mid, right = st.columns([5, 1, 1], vertical_alignment="center")
            when = time.strftime("%d %b %H:%M", time.localtime(it["updated"]))
            if left.button(it["title"][:40] or "Lecture", key=f"open_{it['id']}", use_container_width=True,
                           help=f"{when}{' - notes ready' if it['has_notes'] else ''}"):
                data = api.post(f"/history/{it['id']}", method="GET", params={"owner": ss.owner})["data"]
                api.reset_results(ss)
                for k in ("transcript", "summary", "concepts", "quiz", "source"):
                    ss[k] = data.get(k) or ("" if k == "source" else None)
                for k in ("lecture_lang", "notes_lang"):
                    if data.get(k) in api.LANGS:
                        ss[k] = data[k]
                ss.history_id = it["id"]
                ss.title = it["title"]
                st.rerun()
            with mid.popover("\u270E", help="Rename"):
                new = st.text_input("New name", value=it["title"], key=f"rn_{it['id']}")
                if st.button("Save", key=f"rns_{it['id']}"):
                    if new.strip():
                        api.post(f"/history/{it['id']}", method="PATCH", json={"owner": ss.owner, "title": new})
                        if ss.history_id == it["id"]:
                            ss.title = new.strip()
                        st.rerun()
            if right.button("\u2715", key=f"del_{it['id']}", help="Delete"):
                api.post(f"/history/{it['id']}", method="DELETE", params={"owner": ss.owner})
                if ss.history_id == it["id"]:
                    ss.history_id = None
                st.rerun()
