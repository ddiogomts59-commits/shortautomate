"""Streamlit MVP Dashboard para acompanhar detecções, compliance e publicações."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from src.config_loader import load_config
from src.publishing.scheduler import MultiPlatformScheduler
from src.storage.database import Database

st.set_page_config(page_title="Gameplay de Milhões - Automação", layout="wide")
st.title("Gameplay de Milhões - Painel de Automação")

cfg = load_config()
db = Database(cfg.db_path)
scheduler = MultiPlatformScheduler(cfg, db)
metrics = db.get_summary_metrics()

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Momentos Detectados", metrics["moments_detected"])
c2.metric("Shorts Gerados", metrics["content_generated"])
c3.metric("Compliance Aprovados", metrics["compliance_passed"])
c4.metric("Publicados", metrics["publications_published"])
c5.metric("Agendados", metrics["publications_scheduled"])

tab1, tab2, tab3, tab4, tab5 = st.tabs(
    [
        "Descobertos (BR)",
        "Momentos Detectados",
        "Shorts Gerados",
        "Publicações Multi-Plataforma",
        "Canais & Credenciais",
    ]
)

with tab1:
    disc = db.list_rows("discovered_candidates", limit=100)
    if not disc:
        st.info("Nenhum candidato descoberto ainda. Rode: python main.py discover")
    else:
        st.dataframe(pd.DataFrame(disc), use_container_width=True)

with tab2:
    rows = db.list_rows("detected_moments", limit=100)
    st.dataframe(pd.DataFrame(rows) if rows else pd.DataFrame(), use_container_width=True)

with tab3:
    contents = db.list_rows("generated_content", limit=50)
    if not contents:
        st.info("Nenhum Short gerado ainda. Rode: python main.py demo")
    else:
        st.dataframe(pd.DataFrame(contents), use_container_width=True)
        approved = [c for c in contents if c.get("compliance_status") == "passed"]
        if approved:
            options = {f"#{c['id']} - {c['title']}": c for c in approved}
            chosen_label = st.selectbox("Selecionar Short aprovado:", list(options.keys()))
            chosen = options[chosen_label]

            col_a, col_b, col_c = st.columns(3)
            if col_a.button("Agendar Melhores Horários"):
                res = scheduler.schedule_content(int(chosen["id"]))
                st.success(f"Agendado para {len(res)} plataforma(s)!")
                st.json(res)
            if col_b.button("Publicar Agora (Dry-Run)"):
                res = scheduler.publish_content(int(chosen["id"]), dry_run=True)
                st.info("Simulação executada:")
                st.json([r.__dict__ for r in res])
            if col_c.button("Publicar Ao Vivo (APIs)"):
                res = scheduler.publish_content(int(chosen["id"]), dry_run=False)
                st.json([r.__dict__ for r in res])

            video_file = Path(chosen["video_path"])
            if video_file.exists():
                st.subheader(f"Pré-visualização: {chosen['title']}")
                st.video(str(video_file))

with tab4:
    pubs = db.list_rows("publications", limit=100)
    col_q1, col_q2 = st.columns(2)
    if col_q1.button("Executar Fila Pendente (Dry-Run)"):
        ran = scheduler.run_due_publications(dry_run=True)
        st.info(f"{len(ran)} item(ns) processado(s) em dry-run.")
    if col_q2.button("Executar Fila Pendente (Ao Vivo)"):
        ran = scheduler.run_due_publications(dry_run=False)
        st.success(f"{len(ran)} item(ns) processado(s) ao vivo.")
    st.dataframe(pd.DataFrame(pubs) if pubs else pd.DataFrame(), use_container_width=True)

with tab5:
    st.subheader("Status das APIs de Publicação")
    cols = st.columns(4)
    for idx, (name, pub) in enumerate(scheduler.publishers.items()):
        cols[idx].metric(name.upper(), "PRONTO" if pub.is_configured() else "PENDENTE")
    chans = db.list_rows("monitored_channels", limit=50)
    st.dataframe(pd.DataFrame(chans) if chans else pd.DataFrame(), use_container_width=True)
