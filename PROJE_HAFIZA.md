# DERMAL – Canlı Durum (en fazla ~40 satır; her gün sonunda güncelle)

**Amaç:** Genel cilt bakımı bilgilendirme uygulaması. Teşhis/ilaç/tedavi YOK.
**Stack:** bkz. TECH-STACK.md (Python 3.14, Streamlit 1.68, SQLite, bcrypt 5, AI API)
**Yapı:** app.py · pages/ · core/ · data/ · tests/ (11 Fazlı Modüler Plan: faz-0.md .. faz-10.md)

## Durum
- Aktif faz: **Faz 7** (`faz-7.md`) — Tamamlandı (Gün 1 ve Gün 2 bitti)
- Son tamamlanan madde: Faz 7 (`core/progress.py`, `tests/test_progress.py`, `pages/5_Deger_Analizi.py` — 5/5 test + 3 günlük seri doğrulaması geçti)
- Bugünkü hedef: Faz 8 (`faz-8.md` — bir sonraki oturumda)

## Karar defteri (kısa)
- Parola: bcrypt, en fazla 72 bayt (bkz. 01-guvenlik.md)
- AI: tek sarmalayıcı `core/ai_client.py`; model adı `.env`’den
- Veriler: ürünler “örnek/jenerik”, gerçek marka iddiası yok
- Üyelik/Kota: Ücretsiz vs Premium kota ayrımı `users.plan` üzerinden yönetilir
- Git: Her gün/görev sonunda uygun branch üzerinde otomatik commit atılır

## Açık sorunlar
- (yok)

## Son 3 commit mesajı
- `Faz 3 Gun 1: guvenli gorsel isleme, EXIF temizleme ve AI istemci altyapisi`
- `Faz 2 Gun 3: cilt profili ekrani, 10 soruluk test arayuzu ve ana panel ozet karti`
- `Faz 2 Gun 1-2: cilt tipi test motoru ve cilt profili mantigi`
