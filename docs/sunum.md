# DERMAL – Sunum Taslağı (11 Slayt)

> Her slayt 3–4 kısa madde ve konuşmacı notu içerir. 5 dakikalık demo ile birlikte toplam ~10–12 dakikalık sunuma uygundur.

---

## Slayt 1 – Kapak
- **Başlık:** DERMAL – Kişiselleştirilmiş Cilt Bakımı ve İçerik Bilgilendirme Uygulaması
- **Alt Başlık:** Güvenli, Modüler ve Ölçeklenebilir Streamlit + SQLite + AI Mimarisi
- **Not:** Genel bilgilendirme uygulamasıdır; tıbbi teşhis veya tedavi amacı taşımaz.

## Slayt 2 – Problem ve Motivasyon
- Kozmetik ürün etiketlerindeki INCI listeleri son kullanıcı için karmaşık ve anlaşılmazdır.
- Kullanıcılar kendi cilt tiplerine ve alerjilerine uygun ürünleri seçmekte zorlanır.
- İnternetteki kontrolsüz içerik önerileri yanlış ürün kullanımına yol açabilir.

## Slayt 3 – Çözüm ve Tıbbi Sınır İlkesi
- **Çözüm:** Cilt profili, INCI analizi, rutin oluşturma, ilerleme takibi ve korumalı AI asistanı tek çatı altında toplanır.
- **Kırmızı Çizgi:** Teşhis, hastalık adı, ilaç/doz/tedavi önerisi **kesinlikle yoktur**.
- Her ekranda sabit uyarı bandı (`disclaimer()`) ve olasılık dili ("genellikle/olabilir") kullanılır.

## Slayt 4 – Kullanıcı Yolculuğu (9 Ekran)
1. Açılış & Rıza → Kayıt / Giriş (`app.py`)
2. Cilt Profili & 10 Soruluk Test (`pages/1_Cilt_Profili.py`)
3. İsteğe Bağlı Fotoğraf & AI Değerlendirmesi (`pages/2_Fotograf_Analizi.py`)
4. INCI İçerik Analizi & 5 Ürün Önerisi (`pages/3_Icerik_Analizi.py`)
5. Sabah/Akşam Bakım Rutini & Haftalık Takvim (`pages/4_Bakim_Rutini.py`)
6. İlerleme & Değer Analizi (`pages/5_Deger_Analizi.py`)
7. Korumalı Sohbet Asistanı (`pages/6_Sohbet_Asistani.py`)
8. Profil Ayarları & Premium Üyelik (`pages/7_Profil_Ayarlar.py`, `pages/8_Premium_Uyelik.py`)

## Slayt 5 – Sistem Mimarisi
- **Üç Katmanlı Yapı:** Arayüz (`app.py`, `pages/`) · Çekirdek İş Mantığı (`core/`) · Veri (`data/`).
- `core/` katmanı tamamen saf Python ile yazıldığı için arayüzden bağımsız test edilir.
- Tek AI sarmalayıcı (`core/ai_client.py`) ile sağlayıcı ve kota yönetimi merkezileştirilmiştir.

## Slayt 6 – Veritabanı Tasarımı (9 Tablo + WAL)
- SQLite üzerinde 9 ilişkisel tablo: `users`, `profiles`, `quiz_results`, `analyses`, `routines`, `routine_logs`, `progress_notes`, `chat_messages`, `ai_usage`.
- Tüm bağlantılarda `PRAGMA foreign_keys = ON` ve `WAL` modu aktiftir.
- Her kullanıcı verisi `WHERE user_id = ?` ve bileşik indekslerle izole edilir.

## Slayt 7 – Güvenlik Mimarisi
- **Kimlik:** `bcrypt` (`rounds=12`), 5 hatalı denemede 5 dk hesap kilidi, tek tip hata mesajı.
- **Görsel Gizlilik:** Fotoğraflar yalnızca RAM'de işlenir, EXIF/GPS silinir, diske yazılmaz.
- **AI Koruması:** Kırmızı bayrak (acil tıbbi durum) ve prompt-injection ön filtresi + dakika/günlük kota.

## Slayt 8 – Performans Mühendisliği
- `anthropic` SDK'sının geç yüklenmesi (lazy import) ile ilk açılış **5,31 sn → 0,87 sn**'ye düşürüldü.
- `O(1)` önbellekli INCI sözlük araması: **0,51 ms** (ilk) / **0,07 ms** (önbellekli).
- Rerun süresi **34,6 ms**, DB sorgusu **2,12 ms**, EXIF temizleme **139 ms**.

## Slayt 9 – Kalite Güvencesi ve Test Sonuçları
- **123/123** birim ve entegrasyon testi geçer.
- `core/` modüllerinde toplam **%91** test kapsamı (tüm modüller ≥ %80).
- Çoklu kullanıcı izolasyonu, hata sızıntısı (stack trace yok) ve 380 px / 1280 px duyarlı tasarım doğrulandı.

## Slayt 10 – Canlı Demo Akışı (5 Dakika)
- Kayıt + Rıza → 10 Soruluk Test → INCI Etiket Analizi → Sabah/Akşam Rutini → Güvenli Sohbet Asistanı.
- *(Bu slaytta canlı demo veya yedek demo videosu oynatılır.)*

## Slayt 11 – Gelecek Planı ve Teşekkür
- CosIng eşanlamlı INCI genişletmesi ve çoklu dil desteği.
- Etiket fotoğrafından OCR ile otomatik INCI okuma.
- PDF rutin/ilerleme raporu dışa aktarımı.
- **Sorularınız?**
