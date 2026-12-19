# FAZ 5 – Kişiselleştirilmiş Bakım ve Ürün Önerileri

**Amaç:** Kullanıcının cilt tipine, hassasiyet durumuna, alerjilerine, hedeflerine ve bütçesine göre en uygun ürün kategorilerini ve örnek ürünleri gerekçeleriyle önermek.
**Önkoşul:** Faz 4 bitti · **Çıktı:** Cilt profiline özel kişiselleştirilmiş bakım önerileri ekranı çalışır.
**Oku:** `02-performans-hiz.md`, `03-kullanici-deneyimi.md`, `04-frontend-tasarim-kalitesi.md`

## Gün 1 – Örnek Ürün Veri Tabanı (`data/products.json`)
Dosyalar: `data/products.json`, `tests/test_data.py`
- [x] **F5-G1-1** Jenerik/örnek ürün şeması oluştur (gerçek marka/fiyat iddiası yok):
  `{"id", "name", "category": "temizleyici|tonik|serum|nemlendirici|güneş koruyucu", "skin_types": [], "concerns": [], "ingredients": [], "price_band": "düşük|orta|yüksek", "usage_time": "sabah|akşam|her ikisi"}`
- [x] **F5-G1-2** Tüm cilt tiplerini (kuru, yağlı, karma, normal, hassas) ve tüm kategorileri kapsayan **35 örnek ürün** oluştur (örn. “Örnek Bariyer Onarıcı Nemlendirici A”).
- [x] **F5-G1-3** `tests/test_data.py` içine ürün JSON doğrulama testlerini ekle (her ürünün `ingredients` listesi `ingredients.json` ile uyumlu olmalı).
- **Test:** `pytest -q tests/test_data.py` yeşil.

## Gün 2 – Kişiselleştirilmiş Öneri Algoritması
Dosyalar: `core/recommender.py`, `tests/test_recommender.py`
- [x] **F5-G2-1** `recommend_products(profile, skin_type, sensitive, products, ingredient_index, limit=5)`:
  - **Sert Eleme:** Kullanıcının profilindeki herhangi bir alerjeni içeren ürün **kesinlikle elenir**.
  - **Puanlama:**
    - Cilt tipi tam uyumu: `+30` puan
    - Hedef (`concerns`) eşleşmesi: her eşleşme `+10` (en fazla `+30`)
    - İçerik uyum skoru (`analyze_ingredients` sonucu) × `0.3`
    - Hassas cilt profilinde `yüksek` tahriş riskli içerik barındırıyorsa: `-20`
    - Bütçe bandı aşımı varsa: `-10`
- [x] **F5-G2-2** Her önerilen ürün için insan dilinde **“Neden Önerildi?”** gerekçe listesi üret (örn. “Karma cilt tipinizle uyumlu”, “Nem desteği hedefiniz için Niacinamide içerir”, “Bildirdiğiniz parfüm alerjenini içermez”).
- [x] **F5-G2-3** `tests/test_recommender.py` (≥ 5 test): alerjenli ürünün elenmesi, cilt tipi önceliği, hassas cilt cezası, bütçe etkisi.
- **Test:** `pytest -q tests/test_recommender.py` yeşil.

## Gün 3 – Kişiselleştirilmiş Öneriler Arayüzü
Dosya: `pages/3_Icerik_Analizi.py` (sekme entegrasyonu)
- [x] **F5-G3-1** Kullanıcının cilt testi henüz yoksa `empty_state("Kişiselleştirilmiş öneriler için önce Cilt Profili testini tamamlamalısın")` ve doğrudan yönlendirme düğmesi göster.
- [x] **F5-G3-2** Kategori filtresi (`Tümü`, `Temizleyici`, `Serum`, `Nemlendirici`, `Güneş Koruyucu`) + En iyi 5 öneri kartı:
  - Ürün adı, kategori rozeti, bütçe bandı, uyum yüzdesi, öne çıkan 3 faydalı bileşen.
  - Genişletilebilir **“Neden sana önerildi?”** açıklaması ve “Örnek/bilgilendirme amaçlı ürün verisi” etiketi.
- [x] **F5-G3-3** Seçilen öneriyi tek tıkla “Bakım Rutinime Ekle” taslağına aktarma desteği + `/gun-bitir` ile commit.
- **Test:** Alerjisi “parfüm” olan kullanıcıya parfümlü hiçbir öneri gösterilmez; gerekçe kutuları doğru bilgi verir.

## İlke Kapıları
- **Güvenlik:** alerjenli ürün sıfır toleransla elenir · gerçek marka/reklam iddiası yok
- **Performans/Hız:** ürün ve içerik verileri önbellekli · öneri hesaplama < 100 ms
- **UX:** boş profilde yönlendirme · şeffaf “Neden önerildi?” gerekçesi · kategori filtresi
- **Tasarım:** tutarlı ürün kartları · net rozet hiyerarşisi · mobil uyumlu düzen

## Bitiş Kriteri
Kullanıcı profiline ve alerjilerine tam uyumlu kişiselleştirilmiş bakım önerilerini gerekçeleriyle görebiliyor. **Sonraki:** `faz-6.md`
