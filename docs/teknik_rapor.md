# DERMAL – Teknik Proje Raporu

**Proje Adı:** DERMAL (Kişiselleştirilmiş Cilt Bakımı ve Kozmetik İçerik Bilgilendirme Uygulaması)  
**Sürüm:** 1.0 (Faz 0 – Faz 10 Final Teslimi)  
**Teknoloji Yığını:** Python 3.14.3 · Streamlit 1.68.0 · SQLite (WAL) · bcrypt 5.1.0 · Pillow 13.0.0 · Anthropic SDK 2.20.0 · pytest 9.2.0

---

## 1. Yönetici Özeti ve Kapsam

DERMAL, bireylerin kendi cilt özelliklerini tanımasına, kozmetik ürünlerin INCI (International Nomenclature of Cosmetic Ingredients) içerik listelerini güvenli bir şekilde yorumlamasına ve günlük sabah/akşam bakım rutinlerini takip etmesine yardımcı olan **genel bilgilendirme amaçlı** bir web uygulamasıdır.

Sistem tasarımının merkezinde **tıbbi sınır ilkesi** yer alır: uygulama hiçbir koşulda hastalık teşhisi koymaz, ilaç/doz/tedavi önermez ve tıbbi kesinlik iddiasında bulunmaz. Tüm ekranlarda sabit yasal/bilgilendirme bandı (`core/ui.py → disclaimer()`) gösterilir; tüm analizler "genellikle / olabilir" olasılık diliyle sunulur.

---

## 2. Sistem Mimarisi

Uygulama, arayüz katmanı (`app.py`, `pages/`), saf Python iş mantığı katmanı (`core/`) ve veri katmanı (`data/`) olmak üzere üç katmanlı modüler bir yapıda geliştirilmiştir. İş mantığının `core/` altında toplanması sayesinde tüm modüller Streamlit arayüzünden bağımsız olarak birim testlerle doğrulanabilir.

```mermaid
flowchart TD
    U[Kullanıcı Tarayıcısı] --> UI["Arayüz Katmanı: app.py + pages/ (9 Ekran)"]
    UI --> AUTH["Kimlik & Güvenlik: core/auth.py, core/security.py"]
    UI --> LOGIC["İş Mantığı: core/skin_quiz.py, profile.py, ingredients.py, recommender.py, routine.py, progress.py, account.py"]
    UI --> MEDIA["Görsel & AI: core/image_utils.py, photo_analyzer.py, assistant.py"]
    MEDIA --> AI["Tek AI Sarmalayıcı: core/ai_client.py (Anthropic SDK - Lazy Import)"]
    AUTH --> DB[("SQLite: data/dermal.db (9 Tablo + WAL)")]
    LOGIC --> DB
    LOGIC --> JSON[("Statik Katalog: data/ingredients.json (40), data/products.json (35)")]
    MEDIA --> DB
```

### Katman Sorumlulukları
- **Arayüz Katmanı (`app.py`, `pages/1_*.py` .. `pages/8_*.py`):** Yalnızca kullanıcı etkileşimi, form doğrulama, durum gösterimi (`info`, `spinner`, `success`, `error`) ve sayfa yönlendirmelerini yönetir. Doğrudan SQL veya AI API çağrısı içermez.
- **Çekirdek Katman (`core/`):**
  - `config.py`, `database.py`, `ui.py`: Ortam değişkenleri (`.env`), parametreli SQLite bağlantısı ve ortak arayüz bileşenleri.
  - `auth.py`, `security.py`: `bcrypt` parola özetleme, 5 hatalı denemede 5 dakika kilitleme, kırmızı bayrak ve prompt-injection ön filtreleri.
  - `skin_quiz.py`, `profile.py`: 10 soruluk cilt tipi belirleme motoru ve profil yönetimi.
  - `image_utils.py`, `photo_analyzer.py`: Bellek içi EXIF/GPS meta veri temizleme, yeniden boyutlandırma ve görsel değerlendirme.
  - `ingredients.py`, `recommender.py`: `O(1)` önbellekli INCI ayrıştırıcı, fayda/risk/alerjen puanlama ve alerjen filtreli 5 ürün önerisi.
  - `routine.py`, `progress.py`: Kural tabanlı sabah/akşam rutini, haftalık aktif takvimi ve rutin uyum/skor takibi.
  - `assistant.py`, `ai_client.py`, `account.py`: Korumalı sohbet asistanı, dakika/günlük kota denetimi ve hesap dışa aktarma/silme.

---

## 3. Veritabanı Şeması (9 Tablo ve İndeksler)

Veritabanı bağlantıları `core/database.py → get_conn()` üzerinden kısa ömürlü olarak açılır; `PRAGMA foreign_keys = ON`, `PRAGMA journal_mode = WAL` ve `PRAGMA busy_timeout = 3000` ayarları her bağlantıda etkinleştirilir. Tüm veri erişimleri yalnızca parametreli (`?`) sorgularla ve `WHERE user_id = ?` izolasyonuyla gerçekleştirilir.

```mermaid
erDiagram
    users ||--o| profiles : "1:1"
    users ||--o{ quiz_results : "1:N"
    users ||--o{ analyses : "1:N"
    users ||--o{ routines : "1:N"
    users ||--o{ routine_logs : "1:N"
    users ||--o{ progress_notes : "1:N"
    users ||--o{ chat_messages : "1:N"
    users ||--o{ ai_usage : "1:N"
```

| # | Tablo Adı | Amaç | İlişki ve İndeks |
|---|---|---|---|
| 1 | `users` | Kimlik bilgileri, `bcrypt` parola özeti, plan (`free`/`premium`), rıza zamanı ve kilit durumu | `id` PK, `email` UNIQUE |
| 2 | `profiles` | Yaş aralığı, hassasiyet, alerjiler (JSON), hedefler (JSON) ve bütçe tercihi | `user_id` PK/FK (`ON DELETE CASCADE`) |
| 3 | `quiz_results` | 10 soruluk test yanıtları, hesaplanan cilt tipi ve alt skorlar | `ix_quiz_user (user_id, created_at)` |
| 4 | `analyses` | Fotoğraf ve INCI içerik analiz kayıtları, uyum skoru ve sonuç özeti | `ix_analyses_user (user_id, created_at)` |
| 5 | `routines` | Sabah/akşam bakım rutini adımları ve haftalık aktif planı | `ix_routines_user (user_id, created_at)` |
| 6 | `routine_logs` | Günlük rutin tamamlama işaretleri ve kullanıcı notları | `ix_logs_user (user_id, log_date)` |
| 7 | `progress_notes` | Cilt skoru, nem ve hassasiyet hissi puanları ile ilerleme notları | `ix_progress_user (user_id, created_at)` |
| 8 | `chat_messages` | Sohbet asistanı kullanıcı/asistan mesaj geçmişi | `ix_chat_user (user_id, created_at)` |
| 9 | `ai_usage` | Yapay zekâ uç noktası bazlı dakika/günlük kota takip kayıtları | `ix_usage_user (user_id, created_at)` |

---

## 4. Dört Temel İlkenin Uygulanması

### 4.1 Güvenlik (`01-guvenlik.md`)
- **Kimlik Doğrulama:** Parolalar `bcrypt` (`rounds=12`, UTF-8 en fazla 72 bayt) ile saklanır. Başarısız girişlerde kullanıcıya tek tip mesaj (`"E-posta veya parola hatalı."`) döndürülür; 5 ardışık hatada hesap 5 dakika kilitlenir.
- **Girdi ve Enjeksiyon Koruması:** E-posta (≤ 254), ad (≤ 60), INCI listesi (≤ 3000) ve sohbet mesajı (≤ 500) uzunlukları sınırlandırılmıştır. `core/security.py` kırmızı bayrak (acil tıbbi durum anahtar kelimeleri) ve prompt-injection kalıplarını AI çağrısı öncesinde yakalar.
- **Görsel Gizliliği:** `core/image_utils.py`, yüklenen fotoğrafları yalnızca RAM üzerinde `Pillow` ile yeniden işler; tüm EXIF/GPS etiketlerini temizler ve diske kesinlikle dosya yazmaz.
- **Sır ve Hata Yönetimi:** API anahtarları yalnızca `.env` dosyasında tutulur. Hata durumunda kullanıcıya teknik stack trace gösterilmez; kontrollü Türkçe uyarı verilir.

### 4.2 Performans ve Hız (`02-performans-hiz.md`)
- **Geç Yükleme (Lazy Import):** `core/ai_client.py` içinde `anthropic` modülü yalnızca AI çağrısı yapıldığında yüklenir; böylece ilk açılış süresi **5,31 sn → 0,87 sn** seviyesine indirilmiştir.
- **Önbellek ve İndeks:** `data/ingredients.json` verisi `lru_cache` ile bellek içi `O(1)` sözlük indeksine alınır. Tüm SQLite kullanıcı sorguları indeksli ve `LIMIT` sınırlıdır.
- **Kota ve Form Kontrolü:** `st.form` kullanımıyla gereksiz rerun engellenir; AI çağrıları `ai_usage` tablosu üzerinden dakika/günlük kotayla korunur.

### 4.3 Kullanıcı Deneyimi (`03-kullanici-deneyimi.md`)
- **Uçtan Uca Akış:** Açılış/Rıza → Kayıt/Giriş → Cilt Profili → Fotoğraf/İçerik Analizi → Bakım Rutini → Değer Analizi → Sohbet Asistanı → Ayarlar/Premium akışı kesintisiz çalışır.
- **4 Ekran Durumu:** Her sayfada boş yönlendirme (`st.info`), yükleniyor (`st.spinner`), başarı (`st.success` + sonraki adım bağlantısı) ve anlaşılır hata (`st.error`/`st.warning`) durumları mevcuttur.

### 4.4 Front-end Tasarım Kalitesi (`04-frontend-tasarim-kalitesi.md`)
- **Görsel Tutarlılık:** `.streamlit/config.toml` ile tanımlanan renk paleti (Birincil `#1F5F5B`, Yüzey `#F4F1EA`, Zemin `#FFFFFF`, Metin `#222222`) tüm sayfalarda ortak `core/ui.py` bileşenleriyle korunur.
- **Duyarlı Düzen:** `380 px` mobil ve `1280 px` masaüstü görünümlerinde yatay taşma olmadan kart ve sütun yerleşimleri doğrulanmıştır (`docs/ekran-goruntuleri/`).

---

## 5. Test, Güvenlik Taraması ve Performans Sonuçları

### 5.1 Otomatik Test ve Kapsam (`pytest --cov=core -q`)
Son doğrulamada toplam **123/123** birim ve entegrasyon testi başarıyla geçmiştir. Çekirdek modüllerde toplam kod kapsamı **%91** (`1593` ifade, `150` eksik) olup tüm modüller ≥ %80 hedefini sağlamaktadır:

| Modül | Kapsam | Modül | Kapsam |
|---|---:|---|---:|
| `core/database.py` | %100 | `core/profile.py` | %90 |
| `core/ui.py` | %100 | `core/routine.py` | %90 |
| `core/skin_quiz.py` | %97 | `core/security.py` | %89 |
| `core/progress.py` | %96 | `core/ai_client.py` | %87 |
| `core/recommender.py` | %96 | `core/auth.py` | %87 |
| `core/ingredients.py` | %92 | `core/config.py` | %85 |
| `core/assistant.py` | %91 | `core/account.py` | %84 |
| `core/photo_analyzer.py` | %91 | `core/image_utils.py` | %82 |

### 5.2 Performans Bütçesi Ölçümleri (`docs/performans.md`)
| Metrik | Hedef Bütçe | Ölçülen Değer | Sonuç |
|---|---:|---:|---|
| İlk açılış (`app.py`) | < 3,00 sn | **0,87 sn** | ✅ Geçti |
| Rerun (`app.py`) | < 1,00 sn | **0,035 sn** (34,6 ms) | ✅ Geçti |
| Veritabanı sorgusu (`SELECT ... LIMIT 10`) | < 50 ms | **2,12 ms** | ✅ Geçti |
| INCI içerik analizi (17 bileşen) | < 500 ms | **0,51 ms** (ilk) / **0,07 ms** (önbellekli) | ✅ Geçti |
| Fotoğraf EXIF temizleme + boyutlandırma | < 1,00 sn | **139,13 ms** (0,14 sn) | ✅ Geçti |

---

## 6. Kaynakça (CosIng / SCCS) ve Veri Sınırları

Uygulamadaki `data/ingredients.json` (40 kozmetik bileşen) ve `data/products.json` (35 jenerik/örnek ürün) veri setleri eğitim ve bilgilendirme amacıyla oluşturulmuştur; gerçek ticari marka veya klinik etkinlik iddiası taşımaz. İçerik fonksiyonları ve genel güvenlik notları aşağıdaki referans çerçevelerine dayanır:

1. **European Commission – CosIng (Cosmetic Ingredients Database):** Kozmetik bileşenlerin standart INCI adlandırması, temel işlev sınıfları (nemlendirici, antioksidan, eksfoliyan, yüzey aktif madde vb.) ve AB Kozmetik Tüzüğü (EC) No 1223/2009 kapsamındaki kısıtlama çerçevesi.
2. **SCCS (Scientific Committee on Consumer Safety):** Kozmetik bileşenler için genel güvenlik değerlendirme kılavuzları (SCCS Notes of Guidance) ve yaygın koku alerjenleri ile aktif bileşenlerin (ör. AHA/BHA, retinoid türevleri, koruyucular) hassasiyet/kullanım dikkati prensipleri.
3. **OWASP Top 10 & SQLite WAL Dokümantasyonu:** Parola özetleme (`bcrypt`), parametreli sorgular, girdi doğrulama ve eşzamanlı okuma/yazma güvenliği.

---

## 7. Gelecek Geliştirme Planı

- **Çoklu Dil ve Genişletilmiş INCI Kataloğu:** `ingredients.json` veri setinin CosIng eşanlamlı adlarıyla (synonyms) genişletilmesi ve İngilizce/Türkçe arayüz desteği.
- **Barkod / OCR Etiket Okuma:** Kamera veya etiket fotoğrafından otomatik INCI metni çıkarımı (mevcut EXIF temizleme hattı korunarak).
- **Gelişmiş Erişilebilirlik ve PDF Raporlama:** Kullanıcının haftalık bakım rutini ve ilerleme özetini tek tıkla yazdırılabilir PDF olarak dışa aktarması.
