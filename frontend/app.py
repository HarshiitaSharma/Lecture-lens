"""Lecture Lens: Streamlit entry point. Run with `streamlit run frontend/app.py`.   OWNER: Harshita

This file only wires the pieces together:
  api.py          Harshita   backend start-up, HTTP helpers, session state
  views_input.py  Harshita   hero, steps, upload / paste, transcript
  theme.py        Diksha     pastel theme, CSS, HTML helpers
  views_study.py  Diksha     generate button, stats, summary, concepts, quiz
"""
import streamlit as st

import api                      # first: loads secrets into the environment before the backend is imported
import theme
import views_history
import views_input
import views_study

st.set_page_config(page_title="Lecture Lens", page_icon="📖", layout="wide")
theme.inject()
api.init_state(st.session_state)
ss = st.session_state

views_history.render_sidebar(ss)   # before the language selectors so opening a lecture can set them
views_input.render_hero()
views_input.render_steps(ss)
views_input.render_input(ss)

if ss.transcript:
    views_study.render_generate(ss)
    views_study.render_stats(ss)
    t_tr, t_sum, t_con, t_quiz = st.tabs(["Transcript", "Summary", "Key concepts", "Quiz"])
    with t_tr:
        views_input.render_transcript(ss)
    with t_sum:
        views_study.render_summary(ss)
    with t_con:
        views_study.render_concepts(ss)
    with t_quiz:
        views_study.render_quiz(ss)

theme.html('<div class="ll-foot">Lecture Lens &middot; Neural Networks and Deep Learning Lab</div>')
