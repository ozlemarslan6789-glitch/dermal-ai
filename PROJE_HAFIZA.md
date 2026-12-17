# DERMAL – Canlı Durum (en fazla ~40 satır; her gün sonunda güncelle)

**Amaç:** Genel cilt bakımı bilgilendirme uygulaması. Teşhis/ilaç/tedavi YOK.
**Stack:** bkz. TECH-STACK.md (Python 3.14, Streamlit 1.68, SQLite, bcrypt 5, AI API)
**Yapı:** app.py · pages/ · core/ · data/ · tests/ (11 Fazlı Modüler Plan: faz-0.md .. faz-10.md)

## Durum
- Aktif faz: **Faz 2** (`faz-2.md`) — Gün 2 tamamlandı
- Son tamamlanan madde: F2-G2-3 (`core/profile.py` + `tests/test_profile.py`, 7/7 test yeşil)
- Bugünkü hedef: Faz 2 Gün 3 (`F2-G3-1`..`F2-G3-4`, `pages/1_Cilt_Profili.py` ve `app.py` özet kartı)

## Karar defteri (kısa)
- Parola: bcrypt, en fazla 72 bayt (bkz. 01-guvenlik.md)
- AI: tek sarmalayıcı `core/ai_client.py`; model adı `.env`’den
- Veriler: ürünler “örnek/jenerik”, gerçek marka iddiası yok
- Üyelik/Kota: Ücretsiz vs Premium kota ayrımı `users.plan` üzerinden yönetilir
- Git: Her gün/görev sonunda uygun branch üzerinde otomatik commit atılır

## Açık sorunlar
- (yok)

## Son 3 commit mesajı
- `Faz 1 Gun 3: guvenlik adimi, kayit/giris ekrani ve oturum korumasi`
- `Faz 1 Gun 2: girdi dogrulama ve bcrypt kimlik dogrulama`
- `Faz 1 Gun 1: yapilandirma ve SQLite sema kurulumu`
