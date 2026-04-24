from __future__ import annotations

import os
from pathlib import Path

import streamlit as st

from modules.data_gen import (
    build_tower_dataset,
    count_critical,
    critical_towers_csv,
    estimate_water_level_m,
)
from modules.ui_components import (
    render_advanced_metrics,
    render_app_header,
    render_hero,
    render_methodology,
    render_metric_card,
    render_operations_block,
    render_osm_status,
    render_recommendations,
    render_risk_legend,
    render_scenario_cards,
    render_sidebar_intro,
    render_territory_summary,
    render_tower_map,
    run_loading_sequence,
)


def load_css() -> None:
    css_path = Path("assets/style.css")
    st.markdown(f"<style>{css_path.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


def ensure_mapbox_token() -> None:
    """PyDeck + mapbox:// стили требуют токен: env или Streamlit secrets."""
    if os.environ.get("MAPBOX_API_KEY"):
        return
    try:
        key = st.secrets["MAPBOX_API_KEY"]
    except Exception:
        return
    if key:
        os.environ["MAPBOX_API_KEY"] = str(key).strip()


def apply_theme_tokens(theme: str) -> None:
    if theme == "Светлая":
        tokens = """
        :root {
            --bg-main: #f1f5f9;
            --bg-card: rgba(255, 255, 255, 0.92);
            --bg-soft: rgba(226, 232, 240, 0.85);
            --border: #cbd5e1;
            --text-main: #0f172a;
            --text-muted: #64748b;
            --title: #0f172a;
            --accent: #0ea5e9;
            --accent-soft: #7dd3fc;
            --hero-from: #e2e8f0;
            --hero-to: #f8fafc;
            --shadow: 0 12px 24px rgba(15, 23, 42, 0.08);
        }
        [data-testid="stAppViewContainer"] {
            background: radial-gradient(circle at top right, #e2e8f0 0%, #f8fafc 50%, #e0f2fe 100%);
        }
        """
    else:
        tokens = ""
    st.markdown(f"<style>{tokens}</style>", unsafe_allow_html=True)


def main() -> None:
    st.set_page_config(
        page_title="Прогноз подтоплений ЛЭП",
        layout="wide",
        page_icon="⚡",
    )
    ensure_mapbox_token()
    load_css()
    render_app_header()
    theme = st.sidebar.radio("Тема интерфейса", ("Тёмная", "Светлая"), index=0)
    apply_theme_tokens(theme)
    render_sidebar_intro()
    st.sidebar.divider()

    if "rainfall_slider" not in st.session_state:
        st.session_state.rainfall_slider = 35
    rainfall_mm = st.sidebar.slider(
        "Прогноз осадков (мм/24ч)",
        min_value=0,
        max_value=100,
        key="rainfall_slider",
        step=1,
    )
    crisis_clicked = st.sidebar.button("Сценарий кризиса (55 мм)")
    update_clicked = st.sidebar.button("Обновить прогноз")

    if "initialized" not in st.session_state:
        run_loading_sequence()
        st.session_state.initialized = True

    if crisis_clicked:
        st.session_state.rainfall_slider = 55
        rainfall_mm = 55
        run_loading_sequence()

    if update_clicked:
        run_loading_sequence()

    towers, live_data_used = build_tower_dataset(rainfall_mm)
    critical_count = count_critical(towers)
    water_level_m = estimate_water_level_m(rainfall_mm)
    avg_wear_resistance = round(sum(t["wear_resistance_percent"] for t in towers) / len(towers), 1) if towers else 0.0

    render_hero()
    render_risk_legend()

    if rainfall_mm > 40:
        st.markdown(
            """
            <div class="alert-banner">
            Внимание: превышен порог интенсивных осадков (> 40 мм/24ч). Требуется оперативный контроль опор в пойме реки Сунжа.
            </div>
            """,
            unsafe_allow_html=True,
        )

    render_osm_status(live_data_used)
    st.markdown("")

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        render_metric_card("Опор под мониторингом", str(len(towers)))
    with col2:
        render_metric_card("Текущий уровень воды", f"{water_level_m} м")
    with col3:
        render_metric_card("Опор в критической зоне", str(critical_count))
    with col4:
        render_metric_card("Средняя износостойкость", f"{avg_wear_resistance}%")

    render_scenario_cards(rainfall_mm, water_level_m, critical_count)
    render_territory_summary(towers)
    render_advanced_metrics(towers)
    render_methodology()
    st.markdown('<div class="section-title">Карта уязвимости опор ЛЭП (Назрань, р. Сунжа)</div>', unsafe_allow_html=True)
    map_theme = "light" if theme == "Светлая" else "dark"
    render_tower_map(towers, theme=map_theme)

    csv_payload = critical_towers_csv(towers)
    st.download_button(
        "Скачать CSV (критические опоры)",
        data=csv_payload,
        file_name="critical_towers.csv",
        mime="text/csv",
        use_container_width=True,
    )
    render_operations_block(critical_count)
    render_recommendations(critical_count)

    st.markdown(
        """
        <div class="pitch-quote">
        Сейчас энергетики обнаружили подмыв опоры случайно, во время обхода.
        А если бы этот обход пропустили? ЛЭП могла рухнуть, и целый район остался
        бы без света. Наша модель говорит: вот опоры, за которыми нужно следить
        в ближайшие дни, потому что река выходит из берегов.
        </div>
        """,
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
