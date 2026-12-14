# FAZ 6 – Sabah ve Akşam Bakım Rutini Oluşturucu

**Amaç:** Kullanıcının cilt profiline göre güvenli aktif içerik kurallarına uyan sabah ve akşam bakım rutini oluşturmasını, haftalık aktif takvimini görmesini ve rutinini kaydetmesini sağlamak.
**Önkoşul:** Faz 5 bitti · **Çıktı:** Sabah/akşam bakım rutini ve haftalık takvim oluşturulup kaydedilir.
**Oku:** `01-guvenlik.md`, `03-kullanici-deneyimi.md`, `04-frontend-tasarim-kalitesi.md`

## Gün 1 – Kural Tabanlı Rutin Motoru
Dosyalar: `core/routine.py`, `tests/test_routine.py`
- [ ] **F6-G1-1** `generate_routine(profile, skin_type, sensitive, recommended_products)`:
  - **Sabah Rutini (4 Adım):**
    1. Nazik Temizleyici (kuru/hassas ciltte su veya krem bazlı öneri notu)
    2. Antioksidan / Nem Serumu (isteğe bağlı)
    3. Bariyer Destekleyici Nemlendirici
    4. **Güneş Koruyucu (SPF 30+ / 50+ — tüm cilt tiplerinde zorunlu son adım)**
  - **Akşam Rutini (3–4 Adım):**
    1. Temizleyici (güneş koruyucu/makyaj varsa çift aşamalı temizlik notu)
    2. Hedefe Yönelik Aktif İçerik (haftada **2–3 gece**; hassas profilde **1–2 gece**)
    3. Onarıcı Nemlendirici
- [ ] **F6-G1-2** Güvenlik ve Çakışma Kuralları:
  - Aynı akşam **en fazla 1 güçlü aktif** (Retinol, AHA, BHA aynı geceye yazılmaz).
  - Yeni ürün eklerken **yama testi (patch test)** hatırlatması.
  - Hamilelik, emzirme veya dermatolojik tedavi durumunda doktora danışma notu.
- [ ] **F6-G1-3** Haftalık 7 günlük aktif içerik dağılım tablosu (`build_weekly_schedule`) + `tests/test_routine.py` (≥ 6 test).
- **Test:** `pytest -q tests/test_routine.py` yeşil; her cilt tipinde sabah güneş koruyucu bulunur ve aynı gece iki güçlü aktif yer almaz.

## Gün 2 – Rutin Kaydetme ve AI İyileştirme Seçeneği
Dosyalar: `core/routine.py`, `core/database.py`
- [ ] **F6-G2-1** `save_user_routine(user_id, period, steps)` ve `get_user_routines(user_id)` (parametreli SQL, `WHERE user_id = ?`).
- [ ] **F6-G2-2** Kullanıcının mevcut rutin adımlarını özelleştirebilmesi (adım notu düzenleme veya önerilen örnek ürünü adıma atama).
- [ ] **F6-G2-3** İsteğe bağlı “AI ile Rutin İpuçları” yardımcı fonksiyonu (hız sınırı ve kırmızı bayrak kontrollü; AI kapalıysa kural tabanlı ipuçları çalışmaya devam eder).
- **Test:** Sabah ve akşam rutinleri ayrı ayrı kaydedilir ve tekrar yüklendiğinde korunur.

## Gün 3 – Bakım Rutini Ekranı
Dosya: `pages/4_Bakim_Rutini.py`
- [ ] **F6-G3-1** `require_login()`, `page_header("Sabah ve Akşam Bakım Rutini", "Cildini yormayan, dengeli günlük ve haftalık bakım planı")`, `disclaimer()`.
- [ ] **F6-G3-2** Üstte “Profilime Göre Otomatik Rutin Oluştur” düğmesi; altta **Sabah Rutini** ve **Akşam Rutini** sekmeleri (`st.tabs`), adım numaralı kartlar ve ürün önerisi eşleşmeleri.
- [ ] **F6-G3-3** **Haftalık Aktif Takvimi** kartı (Pazartesi–Pazar: Dinlenme / Nem Gecesi vs Aktif İçerik Gecesi) + “Rutini Kaydet” düğmesi.
- [ ] **F6-G3-4** `app.py` ana paneline aktif rutin kartını bağla + `/gun-bitir` ile commit.
- **Test:** Rutin oluşturulur, haftalık takvim görünür, kaydedildiğinde ana sayfada özetlenir.

## İlke Kapıları
- **Güvenlik:** aynı gece çoklu güçlü aktif engeli · yama testi ve tıbbi uyarı notu · `user_id` filtresi
- **Performans/Hız:** kural tabanlı üretim `< 50 ms` · AI özelleştirme isteğe bağlı ve önbellekli
- **UX:** sabah/akşam ayrımı net · adım sırası numaralı · boş durumda tek tıkla rutin üretimi
- **Tasarım:** adım kartları + tutarlı ikonlar · haftalık takvim tablosu · 380 px uyumlu

## Bitiş Kriteri
Kullanıcı kendine özel sabah ve akşam bakım rutinini oluşturup düzenleyebiliyor ve kaydedebiliyor. **Sonraki:** `faz-7.md`
