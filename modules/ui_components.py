from __future__ import annotations

import base64
import os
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


def render_advanced_metrics(towers: List[Dict]) -> None:
    st.markdown('<div class="section-title">Расширенные инженерные метрики</div>', unsafe_allow_html=True)
    if not towers:
        return

    avg_wear = round(sum(t["wear_resistance_percent"] for t in towers) / len(towers), 1)
    avg_corrosion = round(sum(t["corrosion_risk_percent"] for t in towers) / len(towers), 1)
    avg_load = round(sum(t["foundation_load_index"] for t in towers) / len(towers), 1)
    avg_stability = round(sum(t["stability_score"] for t in towers) / len(towers), 1)
    max_priority = max(t["inspection_priority"] for t in towers)

    st.markdown(
        f"""
        <div class="detail-grid">
            <div class="detail-card">
                <div class="detail-label">Средняя износостойкость</div>
                <div class="detail-value">{avg_wear}%</div>
            </div>
            <div class="detail-card">
                <div class="detail-label">Средний риск коррозии</div>
                <div class="detail-value">{avg_corrosion}%</div>
            </div>
            <div class="detail-card">
                <div class="detail-label">Средний индекс нагрузки основания</div>
                <div class="detail-value">{avg_load}/100</div>
            </div>
        </div>
        <div class="detail-grid">
            <div class="detail-card">
                <div class="detail-label">Средний индекс устойчивости</div>
                <div class="detail-value">{avg_stability}/100</div>
            </div>
            <div class="detail-card">
                <div class="detail-label">Макс. приоритет инспекции</div>
                <div class="detail-value">{max_priority}/100</div>
            </div>
            <div class="detail-card">
                <div class="detail-label">Фичи модели</div>
                <div class="detail-value">Осадки, дистанция до русла, тип грунта, износостойкость, коррозия</div>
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


def render_methodology() -> None:
    st.markdown('<div class="section-title">Методология оценки риска</div>', unsafe_allow_html=True)
    st.markdown(
        """
        <div class="detail-grid">
            <div class="detail-card">
                <div class="detail-label">Критический риск</div>
                <div class="detail-value">Осадки > 40 мм/24ч и расстояние до русла < 50 м</div>
            </div>
            <div class="detail-card">
                <div class="detail-label">Повышенный риск</div>
                <div class="detail-value">Осадки > 20 мм/24ч или индекс уязвимости превышает порог</div>
            </div>
            <div class="detail-card">
                <div class="detail-label">Низкий риск</div>
                <div class="detail-value">Стандартное гидрологическое поведение, мониторинг по графику</div>
            </div>
        </div>
        <div class="methodology-note">
            Индекс уязвимости учитывает осадки, близость к руслу и локальную нагрузку на опору. При обновлении сценария
            пересчет выполняется автоматически по всем точкам наблюдения.
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_operations_block(critical_count: int) -> None:
    st.markdown('<div class="section-title">Операционный контур (SLA и чеклист)</div>', unsafe_allow_html=True)
    dispatch_sla = "15 минут" if critical_count > 0 else "30 минут"
    field_sla = "до 60 минут" if critical_count > 0 else "до 120 минут"
    st.markdown(
        f"""
        <div class="ops-grid">
            <div class="detail-card">
                <div class="detail-label">SLA диспетчерского центра</div>
                <div class="detail-value">Подтверждение инцидента: {dispatch_sla}</div>
                <div class="methodology-note">Ответственный: дежурный инженер РЭС</div>
            </div>
            <div class="detail-card">
                <div class="detail-label">SLA выездной бригады</div>
                <div class="detail-value">Прибытие на критичную опору: {field_sla}</div>
                <div class="methodology-note">Ответственный: мастер аварийной группы</div>
            </div>
        </div>
        <div class="detail-card">
            <div class="detail-label">Чеклист реагирования</div>
            <ol class="ops-list">
                <li>Подтвердить сценарий осадков и зафиксировать количество критичных опор.</li>
                <li>Назначить приоритет 1 для опор с минимальной дистанцией до русла.</li>
                <li>Передать маршрут бригаде и проверить наличие аварийного комплекта.</li>
                <li>После осмотра обновить статус и повторить расчет прогноза через 6 часов.</li>
            </ol>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_territory_summary(towers: List[Dict]) -> None:
    st.markdown('<div class="section-title">Территориальная сводка</div>', unsafe_allow_html=True)
    if not towers:
        st.markdown(
            """
            <div class="detail-card">
                <div class="detail-label">Данные недоступны</div>
                <div class="detail-value">Не удалось сформировать территориальную сводку.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    sorted_by_river = sorted(towers, key=lambda t: t["distance_to_river"])
    near_river = sum(1 for t in towers if t["distance_to_river"] < 80)
    warning_or_higher = sum(1 for t in towers if t["risk_status"] in {"warning", "critical"})
    critical = sum(1 for t in towers if t["risk_status"] == "critical")
    top1, top2 = sorted_by_river[0], sorted_by_river[min(1, len(sorted_by_river) - 1)]

    st.markdown(
        f"""
        <div class="detail-grid">
            <div class="detail-card">
                <div class="detail-label">Опоры в прибрежной полосе (&lt; 80 м)</div>
                <div class="detail-value">{near_river}</div>
            </div>
            <div class="detail-card">
                <div class="detail-label">Опоры под усиленным контролем</div>
                <div class="detail-value">{warning_or_higher}</div>
            </div>
            <div class="detail-card">
                <div class="detail-label">Критичные точки по территории</div>
                <div class="detail-value">{critical}</div>
            </div>
        </div>
        <div class="detail-card">
            <div class="detail-label">Приоритетные точки маршрута</div>
            <div class="detail-value">
                Опора {top1["id"]} ({top1["distance_to_river"]} м до русла), затем опора {top2["id"]} ({top2["distance_to_river"]} м).
            </div>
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
                "wear_resistance_percent": tower["wear_resistance_percent"],
                "corrosion_risk_percent": tower["corrosion_risk_percent"],
                "foundation_load_index": tower["foundation_load_index"],
                "stability_score": tower["stability_score"],
                "inspection_priority": tower["inspection_priority"],
                "radius": max(95, int(tower["inspection_priority"] * 1.8)),
                "status": RISK_LABELS[tower["risk_status"]],
                "color": RISK_COLORS[tower["risk_status"]],
            }
        )
    return rows


def render_tower_map(towers: List[Dict], theme: str = "dark") -> None:
    if not towers:
        st.warning("Карта недоступна: нет координат опор для отображения.")
        return

    map_rows = _prepare_map_rows(towers)
    center_lat = sum(t["lat"] for t in towers) / len(towers)
    center_lon = sum(t["lon"] for t in towers) / len(towers)
    view_state = pdk.ViewState(latitude=center_lat, longitude=center_lon, zoom=12.2, pitch=38)
    mapbox_key = os.environ.get("MAPBOX_API_KEY", "").strip()

    layer = pdk.Layer(
        "ScatterplotLayer",
        data=map_rows,
        get_position="[lon, lat]",
        get_fill_color="color",
        get_radius="radius",
        pickable=True,
        opacity=0.9,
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
            "<b>Износостойкость:</b> {wear_resistance_percent}%<br/>"
            "<b>Риск коррозии:</b> {corrosion_risk_percent}%<br/>"
            "<b>Нагрузка основания:</b> {foundation_load_index}/100<br/>"
            "<b>Индекс устойчивости:</b> {stability_score}/100<br/>"
            "<b>Приоритет инспекции:</b> {inspection_priority}/100<br/>"
            "<b>Расстояние до реки:</b> {distance_to_river} м<br/>"
            "<b>Статус:</b> {status}"
        ),
        "style": {"backgroundColor": tooltip_bg, "color": tooltip_text},
    }
    if mapbox_key:
        map_provider = "mapbox"
        map_style = "mapbox://styles/mapbox/dark-v10" if theme == "dark" else "mapbox://styles/mapbox/light-v11"
    else:
        map_provider = "carto"
        map_style = "dark" if theme == "dark" else "light"
        st.caption("Используется бесплатная интернет-подложка CARTO (без токена Mapbox).")

    st.pydeck_chart(
        pdk.Deck(
            layers=[layer],
            initial_view_state=view_state,
            map_provider=map_provider,
            map_style=map_style,
            tooltip=tooltip,
        ),
        use_container_width=True,
    )
