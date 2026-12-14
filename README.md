# DERMAL – Genişletilmiş Yol Haritası (11 Faz · Token Dostu)

> Genel cilt bakımı ve kozmetik içerik **bilgilendirme** uygulaması. **Tıbbi teşhis aracı DEĞİLDİR.**
> Hedef: Küçük, token dostu ve modüler 11 fazda çalışan, güvenli, sunulabilir final projesi. Stack: Python + Streamlit + SQLite + AI API.

## Bu klasör nasıl kullanılır? (token dostu)

1. **Yalnızca aktif faz dosyasını** yapay zekâya ver (`faz-N.md`). Diğer fazları açma.
2. Oturum başında `PROJE_HAFIZA.md` + aktif `faz-N.md` yeterli. Başka bağlam yapıştırma.
3. Kurallar otomatik yüklenir (`AGENTS.md` + `.agents/rules/`). Tekrar anlatma.
4. Gün bitince: kutuları işaretle → `PROJE_HAFIZA.md` güncelle → `git commit`.

## Faz sırası (Faz 0 – Faz 10)

| Dosya | Modül / Ekran | Hedef | Bitince çalışan çıktı |
|---|---|---|---|
| [faz-0.md](faz-0.md) | Kurulum & Açılış İskeleti | Ortam, `.env`, `.gitignore`, tema, test altyapısı | `streamlit run app.py` açılır, testler çalışır |
| [faz-1.md](faz-1.md) | Güvenlik & Kayıt/Giriş | Veritabanı şeması, bcrypt, güvenlik adımı, giriş/kayıt | Açılış → Güvenlik → Kayıt/Giriş çalışır |
| [faz-2.md](faz-2.md) | Cilt Profili & Test | 10 soruluk cilt tipi testi, profil kaydetme ve geçmiş | Cilt profili oluşur ve kaydedilir |
| [faz-3.md](faz-3.md) | Fotoğraf & AI Görsel | EXIF temizleme, rıza adımı ve genel cilt özelliği analizi | İsteğe bağlı fotoğraf yüklenir ve değerlendirilir |
| [faz-4.md](faz-4.md) | Ürün İçerik Analizi | INCI listesi ayrıştırma, fayda/risk/alerjen ve uyum skoru | Etiket yapıştırılır, içerikler değerlendirilir |
| [faz-5.md](faz-5.md) | Kişiselleştirilmiş Öneri | Cilt profili ve bütçeye göre alerjensiz 5 ürün önerisi | Profile özel ürün önerileri listelenir |
| [faz-6.md](faz-6.md) | Sabah & Akşam Rutini | Kural tabanlı sabah/akşam rutini ve haftalık aktif takvimi | Kişisel sabah/akşam bakım rutini oluşur |
| [faz-7.md](faz-7.md) | İlerleme & Değer Analizi | Zaman içindeki skor/rutin takibi ve değer analizi grafikleri | Kullanıcı ilerlemesini takip eder ve analiz görür |
| [faz-8.md](faz-8.md) | AI Sohbet Asistanı | Kırmızı bayrak/injection korumalı bağlamsal cilt asistanı | Güvenli sohbet asistanı soruları yanıtlar |
| [faz-9.md](faz-9.md) | Profil Ayarları & Premium | Hesap/bildirim ayarları, veri silme ve Premium üyelik ekranı | Ayarlar yönetilir, Ücretsiz/Premium farkı çalışır |
| [faz-10.md](faz-10.md) | Güvenlik Denetimi & Teslim | Tam güvenlik taraması, performans/UX cilası, rapor ve demo | Sunuma ve teslime hazır final paket |

## Ekran ve Akış Haritası
- **Açılış & Güvenlik:** `app.py` (Açılış ekranı + Güvenlik/Rıza adımı + Kayıt ve Giriş sekmeleri)
- **Cilt Profili:** `pages/1_Cilt_Profili.py` (Cilt profili oluşturma + 10 soruluk test)
- **Fotoğraf Analizi:** `pages/2_Fotograf_Analizi.py` (Fotoğraf yükleme ve AI genel cilt özelliği sonuçları)
- **Ürün İçerik Analizi:** `pages/3_Icerik_Analizi.py` (INCI içerik değerlendirme + kişiselleştirilmiş öneri sekmesi)
- **Bakım Rutini:** `pages/4_Bakim_Rutini.py` (Sabah ve akşam bakım rutini + haftalık aktif takvimi)
- **Değer & İlerleme Analizi:** `pages/5_Deger_Analizi.py` (İlerleme takibi, rutin uyumu ve içerik/skor değer grafikleri)
- **Sohbet Asistanı:** `pages/6_Sohbet_Asistani.py` (Korumalı AI cilt bakım danışmanı)
- **Profil Ayarları & Premium:** `pages/7_Profil_Ayarlar.py` + `pages/8_Premium_Uyelik.py` (Ayarlar, hesap silme ve üyelik planları)
