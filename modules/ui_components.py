from __future__ import annotations

import base64
import time
from pathlib import Path
from typing import Dict, List

import pydeck as pdk
import streamlit as st

_LOGO_SVG = Path(__file__).resolve().parent.parent / "assets" / "logo_sunzha_lep.svg"


def _logo_data_uri() -> str:
    raw = _LOGO_SVG.read_bytes()
    b64 = base64.standard_b64encode(raw).decode("ascii")
    return f"data:image/svg+xml;base64,{b64}"


def render_app_header() -> None:
    """Шапка по макету Figma (Logo / Sunzha LEP + бренд-блок)."""
    src = _logo_data_uri()
    st.markdown(
        f"""
        <header class="app-header">
            <div class="app-header-inner">
                <img class="app-logo" src="{src}" width="48" height="48" alt="" />
                <div class="app-brand">
                    <div class="app-brand-eyebrow">СУНЖА · ЛЭП</div>
                    <div class="app-brand-title">Прогноз подтоплений ЛЭП</div>
                </div>
            </div>
        </header>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar_intro() -> None:
    st.sidebar.markdown(
        """
        <div class="sidebar-intro">
            <div class="sidebar-intro-title">Сценарий</div>
            <p class="sidebar-intro-text">Осадки, кризис, обновление прогноза — зона управления.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


RISK_COLORS = {
    "critical": [239, 68, 68, 220],
    "warning": [245, 158, 11, 210],
    "safe": [16, 185, 129, 200],
}

RISK_LABELS = {
    "critical": "Критический",
    "warning": "Повышенный",
    "safe": "Низкий",
}


def run_loading_sequence() -> None:
    steps = [
        ("Подключение к Overpass API (OSM)...", 1.0),
        ("Сбор реальных геоданных опор ЛЭП (Назрань, р. Сунжа)...", 1.0),
        ("Интеграция с метеорологическими радарами...", 1.0),
        ("Анализ топографии и расчет индекса уязвимости...", 1.5),
    ]
    status_placeholder = st.empty()
    progress = st.progress(0)
    total = len(steps)

    for i, (label, delay_s) in enumerate(steps, start=1):
        status_placeholder.markdown(f"**{label}**")
        progress.progress(int(i * 100 / total))
        time.sleep(delay_s)

    status_placeholder.empty()
    progress.empty()


def render_metric_card(title: str, value: str) -> None:
    st.markdown(
        f"""
        <div class="glass-card">
            <div class="metric-value">{value}</div>
            <div class="metric-label">{title}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_hero() -> None:
    st.markdown(
        """
        <section class="hero-panel">
            <div class="eyebrow">КРИЗИСНЫЙ МОНИТОРИНГ ЛЭП · АПРЕЛЬ 2026</div>
            <h1 class="hero-title">Прогноз подтоплений в пойме Сунжи</h1>
            <p class="hero-subtitle">
                Визуальная модель раннего предупреждения: опоры, уровень воды, зона риска.
            </p>
        </section>
        """,
        unsafe_allow_html=True,
    )


def render_osm_status(is_live_data: bool) -> None:
    if is_live_data:
        text = "● LIVE — Данные OSM: Подключено (Реальные геоданные)"
        css_class = "status-live"
    else:
        text = "● FALLBACK — Данные OSM: Резервный режим (локальный набор координат)"
        css_class = "status-fallback"
    st.markdown(
        f'<span class="status-badge {css_class}">{text}</span>',
        unsafe_allow_html=True,
    )


def render_risk_legend() -> None:
    st.markdown(
        """
        <div class="detail-grid">
            <div class="detail-card">
                <div class="detail-label"><span class="risk-dot" style="background:#EF4444;"></span>Критический риск</div>
                <div class="detail-value">Ливень > 40 мм и опора ближе 50 м к руслу</div>
            </div>
            <div class="detail-card">
                <div class="detail-label"><span class="risk-dot" style="background:#F59E0B;"></span>Повышенный риск</div>
                <div class="detail-value">Ливень > 20 мм, требуется усиленный контроль</div>
            </div>
            <div class="detail-card">
                <div class="detail-label"><span class="risk-dot" style="background:#10B981;"></span>Низкий риск</div>
                <div class="detail-value">Нормальный режим наблюдения</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_scenario_cards(rainfall_mm: int, water_level_m: float, critical_count: int) -> None:
    st.markdown('<div class="section-title">Сценарий ближайших 24 часов</div>', unsafe_allow_html=True)
    st.markdown(
        f"""
        <div class="detail-grid">
            <div class="detail-card">
                <div class="detail-label">Прогноз осадков</div>
                <div class="detail-value">{rainfall_mm} мм/24ч</div>
            </div>
            <div class="detail-card">
                <div class="detail-label">Ожидаемый уровень воды</div>
                <div class="detail-value">{water_level_m} м</div>
            </div>
            <div class="detail-card">
                <div class="detail-label">Критичных опор</div>
                <div class="detail-value">{critical_count}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_recommendations(critical_count: int) -> None:
    message = (
        "Немедленно направить бригаду на 5 ближайших к руслу опор, подготовить аварийные материалы."
        if critical_count > 0
        else "Критичных опор нет. Поддерживать штатный мониторинг и повторить анализ через 6 часов."
    )
    st.markdown('<div class="section-title">Рекомендации диспетчеру</div>', unsafe_allow_html=True)
    st.markdown(
        f"""
        <div class="detail-card">
            <div class="detail-label">Действие</div>
            <div class="detail-value">{message}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _prepare_map_rows(towers: List[Dict]) -> List[Dict]:
    rows: List[Dict] = []
    for tower in towers:
        rows.append(
            {
                "id": tower["id"],
                "lat": tower["lat"],
                "lon": tower["lon"],
                "distance_to_river": tower["distance_to_river"],
                "vulnerability_index": tower["vulnerability_index"],
                "status": RISK_LABELS[tower["risk_status"]],
                "color": RISK_COLORS[tower["risk_status"]],
            }
        )
    return rows


def render_tower_map(towers: List[Dict], theme: str = "dark") -> None:
    map_rows = _prepare_map_rows(towers)
    view_state = pdk.ViewState(latitude=43.205, longitude=44.757, zoom=11.8, pitch=42)

    layer = pdk.Layer(
        "ScatterplotLayer",
        data=map_rows,
        get_position="[lon, lat]",
        get_fill_color="color",
        get_radius=130,
        pickable=True,
        opacity=0.88,
        stroked=True,
        get_line_color=[226, 232, 240, 140],
        line_width_min_pixels=1,
    )

    tooltip_bg = "#0f172a" if theme == "dark" else "#ffffff"
    tooltip_text = "#e2e8f0" if theme == "dark" else "#0f172a"
    tooltip = {
        "html": (
            "<b>Опора:</b> {id}<br/>"
            "<b>Индекс уязвимости:</b> {vulnerability_index}<br/>"
            "<b>Расстояние до реки:</b> {distance_to_river} м<br/>"
            "<b>Статус:</b> {status}"
        ),
        "style": {"backgroundColor": tooltip_bg, "color": tooltip_text},
    }
    map_style = "mapbox://styles/mapbox/dark-v10" if theme == "dark" else "mapbox://styles/mapbox/light-v11"

    st.pydeck_chart(
        pdk.Deck(
            layers=[layer],
            initial_view_state=view_state,
            map_style=map_style,
            tooltip=tooltip,
        ),
        use_container_width=True,
    )
