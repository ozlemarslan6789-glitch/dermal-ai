# DERMAL – Performans Ölçüm Raporu (Faz 10 Gün 2)

Bu belge, `02-performans-hiz.md` ilkesinde tanımlanan performans bütçelerinin `time.perf_counter()` ile ölçülen gerçek sonuçlarını ve yapılan iyileştirmeyi özetler.

## Ölçüm Yöntemi
- **Ortam:** Python 3.14 (`venv`), Windows, yerel SQLite (`WAL` modu + indeksli sorgular).
- **Araç:** `time.perf_counter()` ve Streamlit `AppTest` (`app.py`).
- **Optimizasyon:** İlk ölçümde `core/ai_client.py` modülünün en üstünde yer alan `import anthropic` satırının `app.py` ilk açılışını ~5,31 saniyeye çıkardığı tespit edildi. `anthropic` kütüphanesi yalnızca yapay zekâ çağrısı sırasında (`_build_client` ve `_call_with_retry` içinde) geç yüklemeye (lazy import) alınarak ilk açılış süresi **0,87 saniyeye** düşürüldü.

## Performans Bütçesi Sonuç Tablosu

| Metrik | Hedef Bütçe | Ölçülen Değer | Durum | Not |
|---|---:|---:|---|---|
| İlk açılış (`app.py` ilk çalıştırma) | < 3,00 sn | **0,87 sn** (`1,65 sn` tam süreç) | ✅ Geçti | `anthropic` lazy import sonrası |
| Rerun (`app.py` yeniden çalıştırma) | < 1,00 sn | **0,035 sn** (34,6 ms) | ✅ Geçti | Oturum ve şema hazır |
| Veritabanı sorgusu (`SELECT ... LIMIT 10`) | < 50 ms | **2,12 ms** | ✅ Geçti | Kısa ömürlü bağlantı + `WAL` + indeks |
| INCI içerik analizi (17 bileşen) | < 500 ms | **0,51 ms** (ilk) / **0,07 ms** (önbellekli) | ✅ Geçti | `lru_cache` + `O(1)` sözlük araması |
| Fotoğraf EXIF temizleme + yeniden boyutlandırma | < 1,00 sn | **139,13 ms** (0,14 sn) | ✅ Geçti | 2400×1800 JPEG → temiz JPEG (EXIF yok) |

## Önbellek, İndeks ve Kota Kontrolleri
- `core/ingredients.py`: `get_default_index()` ile `data/ingredients.json` verisi bellek içi önbellekte tutulur ve `O(1)` sözlük araması yapılır.
- `core/database.py`: Tüm kullanıcı tablolarında `(user_id, created_at)` / `(user_id, log_date)` indeksleri, `WAL` modu ve `LIMIT` kullanımı aktiftir.
- Formlar: Veri girişi yapılan tüm ekranlarda `st.form` kullanılarak gereksiz rerun yükü engellenmiştir.
