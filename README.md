# DERMAL – Kişiselleştirilmiş Cilt Bakımı ve İçerik Bilgilendirme Uygulaması

> **Önemli Uyarı:** DERMAL genel cilt bakımı ve kozmetik içerik **bilgilendirme** uygulamasıdır. **Tıbbi teşhis, tedavi veya ilaç önerisi sunmaz.** Ciltle ilgili sağlık sorunları için bir dermatoloji uzmanına başvurulmalıdır.

DERMAL; kullanıcının cilt profilini oluşturmasını, isteğe bağlı fotoğraf üzerinden genel cilt özelliklerini değerlendirmesini, kozmetik ürünlerin INCI içerik listelerini analiz etmesini, profile uygun ürün önerileri ve sabah/akşam bakım rutini oluşturmasını, ilerlemesini takip etmesini ve korumalı yapay zekâ asistanından genel bilgilendirme almasını sağlayan modüler bir Python + Streamlit uygulamasıdır.

---

## 4 Komutluk Hızlı Kurulum

Proje kök klasöründe sırasıyla aşağıdaki 4 adımı çalıştırın:

```powershell
# 1. Sanal ortam oluştur ve etkinleştir (Windows PowerShell)
python -m venv venv
.\venv\Scripts\Activate.ps1

# 2. Bağımlılıkları kur
pip install -r requirements.txt

# 3. Örnek ortam dosyasını kopyala ve kendi AI API anahtarını ekle
Copy-Item .env.example .env

# 4. Uygulamayı başlat
streamlit run app.py
```

> Linux/macOS için sanal ortam etkinleştirme komutu `source venv/bin/activate`, kopyalama komutu `cp .env.example .env` şeklindedir.

---

## Güvenlik ve Tıbbi Sınır İlkeleri

- **Tıbbi Sınır:** Uygulama hiçbir koşulda hastalık teşhisi koymaz, ilaç/doz/tedavi önermez; tüm metinlerde bilgilendirici ("genellikle/olabilir") dil ve her sayfada sabit uyarı bandı (`core/ui.py → disclaimer()`) kullanılır.
- **Kimlik ve Parola Güvenliği:** Parolalar `bcrypt` (`rounds=12`, UTF-8 en fazla 72 bayt) ile hashlenir; girişte tek tip hata mesajı verilir ve 5 ardışık başarısız denemede hesap 5 dakika kilitlenir.
- **Veritabanı İzolasyonu:** Tüm SQLite sorguları parametreli (`?`) çalışır; `PRAGMA foreign_keys = ON` ve `WAL` modu aktiftir. Kullanıcıya ait tüm sorgularda `WHERE user_id = ?` izolasyonu uygulanır.
- **Görsel ve AI Güvenliği:** Yüklenen fotoğrafların EXIF/konum meta verileri bellek içinde temizlenir, diske görsel yazılmaz. Yapay zekâ çağrıları sabit sistem promptu, kırmızı bayrak/prompt-injection filtresi ve dakika/günlük kota denetimi (`ai_usage`) ile korunur.
- **Sır Yönetimi:** API anahtarları yalnızca `.env` dosyasında tutulur; kodda, loglarda veya hata mesajlarında asla paylaşılmaz. `.env`, `venv/` ve `data/dermal.db` Git dışında bırakılır.

---

## Ekranlar ve Mimari Yapı

- **Arayüz (`app.py`, `pages/`):**
  - `app.py`: Açılış ekranı, güvenlik/rıza onayı, kayıt ve giriş akışı
  - `pages/1_Cilt_Profili.py`: Cilt profili oluşturma ve 10 soruluk cilt tipi testi
  - `pages/2_Fotograf_Analizi.py`: İsteğe bağlı fotoğraf yükleme, EXIF temizleme ve AI genel cilt özelliği değerlendirmesi
  - `pages/3_Icerik_Analizi.py`: INCI içerik listesi analizi (fayda/risk/alerjen/uyum skoru) ve profile göre 5 ürün önerisi
  - `pages/4_Bakim_Rutini.py`: Kural tabanlı sabah/akşam bakım rutini ve haftalık aktif takvimi
  - `pages/5_Deger_Analizi.py`: Rutin uyumu, cilt skoru takibi ve değer analizi grafikleri
  - `pages/6_Sohbet_Asistani.py`: Kırmızı bayrak ve prompt-injection korumalı AI sohbet asistanı
  - `pages/7_Profil_Ayarlar.py`: Hesap ayarları, veri dışa aktarma ve kalıcı hesap silme
  - `pages/8_Premium_Uyelik.py`: Ücretsiz / Premium plan karşılaştırması ve kota görünümü
- **Çekirdek İş Mantığı (`core/`):** Saf Python modülleri (`auth`, `security`, `database`, `skin_quiz`, `profile`, `image_utils`, `photo_analyzer`, `ingredients`, `recommender`, `routine`, `progress`, `assistant`, `account`, `ai_client`, `config`, `ui`).
- **Veri (`data/`):** Jenerik/örnek kozmetik içerik ve ürün katalogları (`ingredients.json`, `products.json`) ile çalışma zamanında oluşan yerel `dermal.db`.
- **Dokümantasyon (`docs/`):**
  - [docs/teknik_rapor.md](docs/teknik_rapor.md) – Mimari, veritabanı şeması, 4 ilke uygulaması ve test/performans sonuçları
  - [docs/performans.md](docs/performans.md) – Performans bütçesi ölçümleri
  - [docs/ux_denetimi.md](docs/ux_denetimi.md) – Kullanılabilirlik ve tasarım denetimi

---

## Test ve Kalite Doğrulama

```powershell
# Tüm birim ve entegrasyon testlerini kapsam raporuyla çalıştır
.\venv\Scripts\python.exe -m pytest --cov=core -q

# Kod kalitesi ve güvenlik taraması
.\venv\Scripts\ruff check .
.\venv\Scripts\bandit -r core pages app.py
```

Son doğrulamada `core/` altındaki tüm modüllerde toplam **%91** test kapsamı ile **123/123** test geçmiştir.
