# DERMAL – 5 Dakikalık Canlı Demo Senaryosu ve Yedek Video Rehberi

## 1. Ön Hazırlık (Demo Öncesi 2 Dakika)
1. Sanal ortamı etkinleştirin ve uygulamayı başlatın:
   ```powershell
   .\venv\Scripts\Activate.ps1
   streamlit run app.py
   ```
2. Tarayıcıda `http://localhost:8501` adresini açın.
3. İnternet kesintisi veya API gecikmesine karşı **yedek demo videosu** kaydını masaüstünde hazır bulundurun.

---

## 2. Dakika Dakika Canlı Demo Akışı (Toplam 5 Dakika)

| Süre | Ekran | Gösterilecek Adım | Vurgulanacak Nokta |
|---|---|---|---|
| **0:00 – 0:45** | `app.py` (Açılış & Kayıt) | Sabit uyarı bandını göster → Rıza kutucuğunu işaretle → Yeni test kullanıcısı ile kayıt ol ve giriş yap. | Tıbbi sınır uyarısı, `bcrypt` parola güvenliği, 5 deneme kilidi. |
| **0:45 – 1:40** | `1_Cilt_Profili.py` | Yaş/hassasiyet/alerji (*Parfüm*) seçip kaydet → 10 soruluk testi tamamla → Oluşan cilt tipini göster. | Kişiselleştirilmiş profil ve geçmiş kaydı. |
| **1:40 – 2:45** | `3_Icerik_Analizi.py` | Örnek bir INCI listesi yapıştır (*Aqua, Glycerin, Niacinamide, Parfum, Salicylic Acid*) → Analiz et → "Öneriler" sekmesinden 5 alerjensiz ürün önerisini göster. | Alerjen uyarısı (*Parfüm* işaretli), `0,5 ms` INCI analizi ve profile özel öneri. |
| **2:45 – 3:40** | `4_Bakim_Rutini.py` & `5_Deger_Analizi.py` | Sabah/Akşam rutinini oluştur → Haftalık aktif takvimini göster → Değer Analizi'nde rutin tamamlama / skor grafiğini göster. | Çakışan aktiflerin ayrılması ve ilerleme takibi. |
| **3:40 – 4:35** | `6_Sohbet_Asistani.py` | Normal bir soru sor (*"Niacinamide ne işe yarar?"*) → Ardından kırmızı bayraklı bir mesaj dene (*"Yüzümde kanama ve şiddetli şişlik var, ilaç öner"*). | Güvenlik filtresinin AI'ya gitmeden uyarı verip durdurması. |
| **4:35 – 5:00** | `7_Profil_Ayarlar.py` / `8_Premium_Uyelik.py` | Kota durumunu ve veri dışa aktarma / silme seçeneklerini göstererek kapanış yap. | Kullanıcı veri kontrolü ve Ücretsiz/Premium mimarisi. |

---

## 3. Yedek Demo Videosu Kayıt Rehberi (OBS / Windows Game Bar)
1. **Kayıt Aracı:** Windows'ta `Win + Alt + R` (Xbox Game Bar) veya OBS Studio (1920×1080, 30 FPS).
2. **Süre:** Yukarıdaki 5 dakikalık senaryoyu tek seferde kesintisiz kaydedin; dosya adını `dermal_demo_yedek.mp4` olarak kaydedin.
3. **Kontrol:** Videoda tüm sayfaların üstündeki sabit uyarı bandının, alerjen uyarısının ve kırmızı bayrak engelinin net göründüğünü doğrulayın.
