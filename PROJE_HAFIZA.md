# DERMAL – Canlı Durum (en fazla ~40 satır; her gün sonunda güncelle)

**Amaç:** Genel cilt bakımı bilgilendirme uygulaması. Teşhis/ilaç/tedavi YOK.
**Stack:** bkz. TECH-STACK.md (Python 3.14, Streamlit 1.68, SQLite, bcrypt 5, AI API)
**Yapı:** app.py · pages/ · core/ · data/ · tests/ (11 Fazlı Modüler Plan: faz-0.md .. faz-10.md)

## Durum
- Aktif faz: **Faz 10 Tamamlandı** (`faz-10.md`) — Tüm 11 faz (Faz 0 – Faz 10) tamamlandı
- Son tamamlanan madde: Bakım Rutini ürün ekleme formuna `peeling`, `asit` kategorileri ve kullanım sıklığı (`Her gün`, `Haftada 1–2`, `Haftada 2–3` vb.) desteği eklendi
- Bugünkü hedef: Proje teslim edildi (yedek demo videosu kaydı sunum öncesi kullanıcı tarafından alınabilir)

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
