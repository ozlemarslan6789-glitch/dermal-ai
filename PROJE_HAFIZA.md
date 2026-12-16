# DERMAL – Canlı Durum (en fazla ~40 satır; her gün sonunda güncelle)

**Amaç:** Genel cilt bakımı bilgilendirme uygulaması. Teşhis/ilaç/tedavi YOK.
**Stack:** bkz. TECH-STACK.md (Python 3.14, Streamlit 1.68, SQLite, bcrypt 5, AI API)
**Yapı:** app.py · pages/ · core/ · data/ · tests/ (11 Fazlı Modüler Plan: faz-0.md .. faz-10.md)

## Durum
- Aktif faz: **Faz 1 tamamlandı** → Sıradaki: **Faz 2** (`faz-2.md`, kullanıcı onayı bekleniyor)
- Son tamamlanan madde: F1-G3-3
- Bugünkü hedef: Faz 2 geçiş onayı (`F2-G1-1`)

## Karar defteri (kısa)
- Parola: bcrypt, en fazla 72 bayt (bkz. 01-guvenlik.md)
- AI: tek sarmalayıcı `core/ai_client.py`; model adı `.env`’den
- Veriler: ürünler “örnek/jenerik”, gerçek marka iddiası yok
- Üyelik/Kota: Ücretsiz vs Premium kota ayrımı `users.plan` üzerinden yönetilir

## Açık sorunlar
- (yok)

## Son 3 commit mesajı
- `Faz 1 Gun 3: guvenlik adimi, kayit/giris ekrani ve oturum korumasi`
- `Faz 1 Gun 2: girdi dogrulama ve bcrypt kimlik dogrulama`
- `Faz 1 Gun 1: yapilandirma ve SQLite sema kurulumu`
