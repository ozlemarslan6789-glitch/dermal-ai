"""DERMAL günlük rutin takibi, cilt hissiyatı kaydı ve değer analizi ekranı."""

from datetime import date
from typing import Any

import pandas as pd
import streamlit as st

from core.database import init_db
from core.progress import (
    MAX_NOTE_LENGTH,
    get_value_analytics,
    log_routine_completion,
    log_skin_checkin,
)
from core.ui import page_header, require_login


def _empty_state(message: str) -> None:
    """Veri yokken boş grafik yerine yönlendirici bilgi kutusu gösterir."""
    st.info(message, icon="📊")


def _today_routine_defaults(routine_history: list[dict[str, Any]]) -> tuple[bool, bool]:
    """Bugün için kayıtlı sabah ve akşam rutin durumunu okur."""
    today_iso = date.today().isoformat()
    morning_done = False
    evening_done = False
    for entry in routine_history:
        if entry.get("log_date") != today_iso:
            continue
        if entry.get("period") == "morning":
            morning_done = bool(entry.get("completed", False))
        elif entry.get("period") == "evening":
            evening_done = bool(entry.get("completed", False))
    return morning_done, evening_done


def _render_daily_checkin_form(
    user_id: int,
    routine_history: list[dict[str, Any]],
) -> None:
    """Hızlı günlük rutin ve cilt hissiyatı kayıt formunu çizer."""
    default_morning, default_evening = _today_routine_defaults(routine_history)

    with st.container(border=True):
        st.markdown("### 📝 Hızlı Günlük Kayıt")
        st.caption(
            "Bugünkü rutin uyumunu ve cilt hissiyatını 10 saniyede kaydet; "
            "ilerleme grafiklerin anında güncellensin."
        )

        with st.form("daily_progress_form", clear_on_submit=False):
            col_m, col_e = st.columns(2)
            with col_m:
                morning_done = st.checkbox(
                    "☀️ Bugün Sabah rutinini tamamladım",
                    value=default_morning,
                )
            with col_e:
                evening_done = st.checkbox(
                    "🌙 Bugün Akşam rutinini tamamladım",
                    value=default_evening,
                )

            col_s, col_h, col_sens = st.columns(3)
            with col_s:
                skin_score = st.slider(
                    "Genel Cilt Hissi (1–5)",
                    min_value=1,
                    max_value=5,
                    value=4,
                    help="1: Çok rahatsız, 5: Çok dengeli ve konforlu",
                )
            with col_h:
                hydration_feel = st.slider(
                    "Nem Hissi (1–5)",
                    min_value=1,
                    max_value=5,
                    value=3,
                    help="1: Çok kuru/gergin, 5: Yeterince nemli",
                )
            with col_sens:
                sensitivity_feel = st.slider(
                    "Hassasiyet Hissi (1–5)",
                    min_value=1,
                    max_value=5,
                    value=2,
                    help="1: Hiç hassasiyet yok, 5: Belirgin hassasiyet/kızarıklık",
                )

            note = st.text_input(
                "Kısa Günlük Not (isteğe bağlı, en fazla 200 karakter)",
                max_chars=MAX_NOTE_LENGTH,
                placeholder="Örn: Yeni nemlendirici sonrası cilt daha konforlu hissettirdi.",
            )

            submitted = st.form_submit_button(
                "💾 Günlük Kaydı Kaydet",
                use_container_width=True,
            )

        if submitted:
            with st.spinner("Günlük ilerleme kaydınız kaydediliyor..."):
                today = date.today()
                log_routine_completion(
                    user_id=user_id,
                    log_date=today,
                    period="morning",
                    completed=morning_done,
                    note=note,
                )
                log_routine_completion(
                    user_id=user_id,
                    log_date=today,
                    period="evening",
                    completed=evening_done,
                    note=note,
                )
                log_skin_checkin(
                    user_id=user_id,
                    skin_score=skin_score,
                    hydration_feel=hydration_feel,
                    sensitivity_feel=sensitivity_feel,
                    note=note,
                )
            st.success("Günlük rutin ve cilt hissiyatı kaydınız güncellendi!")
            st.rerun()


def _render_summary_metrics(analytics: dict[str, Any]) -> None:
    """Üst bölümdeki 3 özet metrik kartını gösterir."""
    adherence_rate = float(analytics.get("adherence_rate", 0.0))
    completed_logs = int(analytics.get("completed_logs", 0))
    total_logs = int(analytics.get("total_logs", 0))
    average_score = analytics.get("average_score")
    inci_count = int(analytics.get("inci_count", 0))
    streak_days = int(analytics.get("streak_days", 0))
    total_analyses = int(analytics.get("total_analyses", 0))

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric(
            label="Rutin İstikrarı",
            value=f"%{adherence_rate:.0f}",
            delta=f"{completed_logs}/{total_logs} tamamlanan kayıt",
        )
    with col2:
        score_text = f"{average_score:.1f} / 100" if average_score is not None else "—"
        st.metric(
            label="Ortalama Ürün Uyum Skoru",
            value=score_text,
            delta=f"{inci_count} içerik analizi" if inci_count > 0 else "Henüz analiz yok",
        )
    with col3:
        st.metric(
            label="Toplam Analiz & Seri Günü",
            value=f"{streak_days} gün seri",
            delta=f"{total_analyses} toplam analiz",
        )


def _render_feel_chart(checkins: list[dict[str, Any]], trend_summary: str) -> None:
    """Nem ve hassasiyet değişim çizgi grafiğini çizer."""
    st.markdown("### 📈 Nem ve Hassasiyet Değişimi")
    if not checkins:
        _empty_state("İlk günlük kaydını girerek ilerleme grafiğini başlat")
        return

    rows = []
    for idx, item in enumerate(checkins, start=1):
        raw_date = str(item.get("created_at", ""))[:10]
        label = f"{raw_date} (#{idx})" if raw_date else f"Kayıt #{idx}"
        rows.append(
            {
                "Kayıt": label,
                "Nem Hissi": int(item.get("hydration_feel", 0)),
                "Hassasiyet Hissi": int(item.get("sensitivity_feel", 0)),
            }
        )

    df = pd.DataFrame(rows).set_index("Kayıt")
    st.line_chart(df, color=["#1F5F5B", "#B3261E"])
    if trend_summary:
        st.caption(f"ℹ️ {trend_summary}")


def _render_ingredient_charts(analytics: dict[str, Any]) -> None:
    """Analiz edilen ürün uyum skorları ve bileşen kategorisi grafiklerini çizer."""
    inci_scores: list[int] = analytics.get("inci_scores") or []
    category_counts: dict[str, int] = analytics.get("category_counts") or {}
    top_beneficial: list[dict[str, Any]] = analytics.get("top_beneficial") or []
    top_risky: list[dict[str, Any]] = analytics.get("top_risky") or []

    col_left, col_right = st.columns(2)

    with col_left:
        st.markdown("### 🧪 Ürün Uyum Skoru Dağılımı")
        if not inci_scores:
            _empty_state(
                "Henüz içerik analizi bulunmuyor. İçerik Analizi sayfasından ürün "
                "eklediğinizde skor dağılımı burada görünür."
            )
        else:
            score_df = pd.DataFrame(
                {
                    "Analiz": [f"#{i}" for i in range(1, len(inci_scores) + 1)],
                    "Uyum Skoru": inci_scores,
                }
            ).set_index("Analiz")
            st.bar_chart(score_df, color="#1F5F5B")

    with col_right:
        st.markdown("### 🧴 En Sık Görülen Bileşen Kategorileri")
        if not category_counts:
            _empty_state(
                "İçerik analizlerinizdeki bileşen kategorileri biriktikçe dağılım "
                "grafiği burada oluşturulur."
            )
        else:
            cat_df = pd.DataFrame(
                {
                    "Kategori": list(category_counts.keys()),
                    "Sıklık": list(category_counts.values()),
                }
            ).set_index("Kategori")
            st.bar_chart(cat_df, color="#2E7D32")

    if top_beneficial or top_risky:
        b_col, r_col = st.columns(2)
        with b_col:
            with st.container(border=True):
                st.markdown("**✅ Sık Karşılaşılan Destekleyici Bileşenler**")
                if not top_beneficial:
                    st.caption("Henüz yeterli veri yok.")
                else:
                    for item in top_beneficial:
                        st.markdown(f"- {item['name']} ({item['count']} kez)")
        with r_col:
            with st.container(border=True):
                st.markdown("**⚠️ Dikkat Gerektirebilen Bileşenler**")
                if not top_risky:
                    st.caption("Analizlerinizde sık görülen riskli bileşen saptanmadı.")
                else:
                    for item in top_risky:
                        st.markdown(f"- {item['name']} ({item['count']} kez)")


def render_analytics_page() -> None:
    """İlerleme takibi ve değer analizi sayfasını oluşturur."""
    init_db()
    user = require_login()
    user_id = int(user["id"])

    page_header(
        "İlerleme Takibi ve Değer Analizi",
        "Rutin istikrarını ve cilt bakım yolculuğundaki değişimi izle",
    )

    period_choice = st.radio(
        "Analiz Zaman Aralığı",
        options=[14, 30],
        index=1,
        format_func=lambda d: f"Son {d} Gün",
        horizontal=True,
    )

    analytics = get_value_analytics(user_id=user_id, days=int(period_choice))

    _render_daily_checkin_form(user_id, analytics.get("routine_history") or [])

    st.divider()
    _render_summary_metrics(analytics)

    st.divider()
    _render_feel_chart(
        analytics.get("checkins") or [],
        str(analytics.get("feel_trend_summary") or ""),
    )

    st.divider()
    _render_ingredient_charts(analytics)


def main() -> None:
    """Sayfayı güvenli hata yakalama katmanıyla çalıştırır."""
    try:
        render_analytics_page()
    except (RuntimeError, ValueError, OSError):
        st.error(
            "Değer analizi sayfası yüklenirken beklenmeyen bir sorun oluştu. "
            "Lütfen sayfayı yenileyip tekrar deneyin."
        )


if __name__ == "__main__":
    main()
