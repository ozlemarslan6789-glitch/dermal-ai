# DERMAL – Canlı Durum (en fazla ~40 satır; her gün sonunda güncelle)

**Amaç:** Genel cilt bakımı bilgilendirme uygulaması. Teşhis/ilaç/tedavi YOK.
**Stack:** bkz. TECH-STACK.md (Python 3.14, Streamlit 1.68, SQLite, bcrypt 5, AI API)
**Yapı:** app.py · pages/ · core/ · data/ · tests/ (11 Fazlı Modüler Plan: faz-0.md .. faz-10.md)

## Durum
- Aktif faz: **Faz 2** (`faz-2.md`) — Gün 3 tamamlandı (Faz 2 bitti)
- Son tamamlanan madde: F2-G3-4 (`pages/1_Cilt_Profili.py`, `app.py` özet kartı, `tests/test_profile_page.py`, 41/41 test yeşil)
- Bugünkü hedef: Faz 3 Gün 1 (`faz-3.md` – Fotoğraf Analizi altyapısı)

## Karar defteri (kısa)
- Parola: bcrypt, en fazla 72 bayt (bkz. 01-guvenlik.md)
- AI: tek sarmalayıcı `core/ai_client.py`; model adı `.env`’den
- Veriler: ürünler “örnek/jenerik”, gerçek marka iddiası yok
- Üyelik/Kota: Ücretsiz vs Premium kota ayrımı `users.plan` üzerinden yönetilir
- Git: Her gün/görev sonunda uygun branch üzerinde otomatik commit atılır

## Açık sorunlar
- (yok)

## Son 3 commit mesajı
- `Faz 2 Gun 3: cilt profili ekrani, 10 soruluk test arayuzu ve ana panel ozet karti`
- `Faz 1 Gun 3: guvenlik adimi, kayit/giris ekrani ve oturum korumasi`
- `Faz 1 Gun 2: girdi dogrulama ve bcrypt kimlik dogrulama`
