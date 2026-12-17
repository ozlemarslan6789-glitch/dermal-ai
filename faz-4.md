# FAZ 4 – Ürün İçerik Analizi (INCI Ayrıştırma ve Uyum Skoru)

**Amaç:** Kullanıcının ürün arkasındaki içerik listesini (INCI) yapıştırarak her bileşenin ne işe yaradığını, tahriş riskini, profilindeki alerjenlerle çakışmasını ve genel uyum skorunu görmesini sağlamak.
**Önkoşul:** Faz 3 bitti · **Çıktı:** INCI metni yapıştırılır → fayda/risk/alerjen/etkileşim analizi ve 0–100 uyum skoru üretilir.
**Oku:** `02-performans-hiz.md`, `01-guvenlik.md`, `03-kullanici-deneyimi.md`

## Gün 1 – Kozmetik İçerik Bilgi Tabanı (`data/ingredients.json`)
Dosyalar: `data/ingredients.json`, `tests/test_data.py`
- [x] **F4-G1-1** Standart şema oluştur:
  `{"name", "aliases": [], "category", "benefits": [], "irritation_risk": "düşük|orta|yüksek", "notes", "caution_for": [], "avoid_with": []}`
- [x] **F4-G1-2** En yaygın **40 kozmetik bileşeni** kendi cümlelerinle, tıbbi iddia olmadan ekle (`aqua`, `glycerin`, `hyaluronic acid`, `niacinamide`, `panthenol`, `ceramide np`, `squalane`, `shea butter`, `allantoin`, `urea`, `zinc oxide`, `titanium dioxide`, `retinol`, `salicylic acid`, `glycolic acid`, `lactic acid`, `ascorbic acid`, `tocopherol`, `azelaic acid`, `benzoyl peroxide`, `fragrance/parfum`, `alcohol denat.`, `menthol`, `limonene`, `linalool`, `essential oils`, `phenoxyethanol`, `ethylhexylglycerin`, `sodium lauryl sulfate`, `cocamidopropyl betaine`, `dimethicone`, `petrolatum`, `mineral oil`, `caffeine`, `centella asiatica`, `green tea extract`, `bisabolol`, `citric acid`, `xanthan gum`, `galactomyces`).
- [x] **F4-G1-3** `tests/test_data.py`: JSON geçerliliği, zorunlu alanlar, `irritation_risk` beyaz listesi ve takma ad (`aliases`) çakışmasızlığı testi.
- **Test:** `pytest -q tests/test_data.py` yeşil.

## Gün 2 – Ayrıştırma ve Puanlama Motoru
Dosyalar: `core/ingredients.py`, `tests/test_ingredients.py`
- [x] **F4-G2-1** `build_ingredient_index(items)` → tüm ad ve takma adları küçük harfe indirgeyerek `O(1)` arama sözlüğü döner.
- [x] **F4-G2-2** `parse_inci_text(raw_text)` → `clean_text(max_len=3000)` → virgül/satır/noktalı virgül ile böl, parantez içi notları temizle, tekrarları sırayı koruyarak çıkar.
- [x] **F4-G2-3** `analyze_ingredients(parsed_list, profile)`:
  - **Uyum Skoru:** 70 taban puan + her faydalı bileşen `+5` (en çok `+20`) − yüksek risk `15` − orta risk `7` → `[0, 100]` aralığına sabitle.
  - **Alerjen Çakışması:** Kullanıcının profilindeki alerjenlerle eşleşme varsa en üstte **Kırmızı Uyarı**.
  - **Bileşen Etkileşimi:** Retinol + AHA/BHA veya güçlü asit + saf C vitamini aynı listede ise “aynı rutinde dikkatli kullanın” notu.
  - **Veri Yeterliliği:** Bilinmeyen oranı `> %40` ise “Yetersiz veri: listedeki bileşenlerin önemli kısmı sözlükte yok” uyarısı.
- [x] **F4-G2-4** `tests/test_ingredients.py` (≥ 7 test) + 3000 karakterlik girdi hız testi (`< 500 ms`).
- **Test:** `pytest -q tests/test_ingredients.py` yeşil.

## Gün 3 – Ürün İçerik Analizi Ekranı
Dosya: `pages/3_Icerik_Analizi.py`
- [x] **F4-G3-1** `require_login()`, `page_header("Ürün İçerik Analizi", "Ürün etiketindeki INCI listesini yapıştır, cildine uygunluğunu incele")`, `disclaimer()`.
- [x] **F4-G3-2** `st.form` içinde içerik metin kutusu (3000 karakter sınırı), “Örnek Etiket Yükle” hızlı deneme düğmesi ve “İçerikleri Değerlendir” düğmesi.
- [x] **F4-G3-3** Sonuç hiyerarşisi:
  1. Alerjen & Etkileşim Uyarıları (varsa en üstte)
  2. Genel Uyum Skoru Kartı (skor + renk/ikon/metin rozeti + “Skor nasıl hesaplandı?” açılır kutusu)
  3. Faydalı Bileşenler ve Dikkat Gerektirenler Tablosu
  4. Bilinmeyen Bileşenler Listesi (varsa AI ile kısa terim açıklaması seçeneği)
- [x] **F4-G3-4** Analiz özetini `analyses` tablosuna (`kind="inci"`, `score`, `input_summary`) kaydet; sonucu `st.session_state` içinde tut. `/gun-bitir` ile commit.
- **Test:** Etiket yapıştırıldığında analiz görünür, veritabanına kaydedilir ve rerun'da kaybolmaz.

## İlke Kapıları
- **Güvenlik:** girdi ≤ 3000 karakter · alerjen koruması · tedavi iddiası olmayan sözlük metinleri · `user_id` filtresi
- **Performans/Hız:** JSON `@st.cache_data` ile önbellekli · `O(1)` indeks araması · analiz süresi `< 500 ms`
- **UX:** önce uyarılar, sonra skor, sonra tablo · “Skor nasıl hesaplandı?” şeffaflığı · örnek liste kolaylığı
- **Tasarım:** renk+ikon+metin risk rozetleri · mobil uyumlu tablo · sabit uyarı bandı

## Bitiş Kriteri
Kullanıcı herhangi bir ürünün içerik listesini değerlendirip alerjen, risk ve uyum skoru raporu alabiliyor. **Sonraki:** `faz-5.md`
