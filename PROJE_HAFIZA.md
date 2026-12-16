# DERMAL – Canlı Durum (en fazla ~40 satır; her gün sonunda güncelle)

**Amaç:** Genel cilt bakımı bilgilendirme uygulaması. Teşhis/ilaç/tedavi YOK.
**Stack:** bkz. TECH-STACK.md (Python 3.14, Streamlit 1.68, SQLite, bcrypt 5, AI API)
**Yapı:** app.py · pages/ · core/ · data/ · tests/ (11 Fazlı Modüler Plan: faz-0.md .. faz-10.md)

## Durum
- Aktif faz: **Faz 1** (`faz-1.md`) – Gün 2 tamamlandı
- Son tamamlanan madde: F1-G2-4
- Bugünkü hedef: F1-G3-1 .. F1-G3-3 (Gün 3: Güvenlik adımı ve kayıt/giriş ekranı)

## Karar defteri (kısa)
- Parola: bcrypt, en fazla 72 bayt (bkz. 01-guvenlik.md)
- AI: tek sarmalayıcı `core/ai_client.py`; model adı `.env`’den
- Veriler: ürünler “örnek/jenerik”, gerçek marka iddiası yok
- Üyelik/Kota: Ücretsiz vs Premium kota ayrımı `users.plan` üzerinden yönetilir

## Açık sorunlar
- (yok)

## Son 3 commit mesajı
- `Faz 1 Gun 2: girdi dogrulama ve bcrypt kimlik dogrulama`
- `Faz 1 Gun 1: yapilandirma ve SQLite sema kurulumu`
- `Faz 0: kurulum ve acilis iskeleti`
