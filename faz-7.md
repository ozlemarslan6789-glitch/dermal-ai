# FAZ 7 – İlerleme Takibi ve Değer Analizi Ekranı

**Amaç:** Kullanıcının günlük rutin uyumunu ve cilt hissiyatını takip edebilmesi; yapılan analizlerin, uyum skorlarının ve rutin istikrarının görsel grafiklerle (Değer Analizi) sunulması.
**Önkoşul:** Faz 6 bitti · **Çıktı:** Günlük rutin tamamlama kaydı + cilt ilerleme ve değer analizi grafikleri çalışır.
**Oku:** `02-performans-hiz.md`, `03-kullanici-deneyimi.md`, `04-frontend-tasarim-kalitesi.md`

## Gün 1 – İlerleme Takibi ve Değer Analizi Hesaplama Motoru
Dosyalar: `core/progress.py`, `tests/test_progress.py`
- [x] **F7-G1-1** Günlük rutin kaydı fonksiyonları:
  - `log_routine_completion(user_id, log_date, period, completed, note)` (`routine_logs` tablosuna kayıt/güncelleme).
  - `log_skin_checkin(user_id, skin_score, hydration_feel, sensitivity_feel, note)` (`progress_notes` tablosuna 1–5 arası öznel takip kaydı).
- [x] **F7-G1-2** Değer Analizi metrikleri (`get_value_analytics(user_id)`):
  - **Rutin İstikrar Oranı (%):** Son 30 günde tamamlanan sabah/akşam rutin yüzdesi ve kesintisiz seri (streak) sayısı.
  - **İçerik Kalite Ortalaması:** Kullanıcının analiz ettiği ürünlerin ortalama uyum skoru ve en sık karşılaştığı faydalı/riskli bileşenler.
  - **Cilt Hissiyatı Eğilimi:** Zaman içindeki nem dengesi ve hassasiyet değişimi özeti.
- [x] **F7-G1-3** `tests/test_progress.py` (≥ 5 test): seri (streak) hesaplama, boş veri durumu, başka kullanıcının kayıtlarının karışmaması.
- **Test:** `pytest -q tests/test_progress.py` yeşil.

## Gün 2 – Günlük Takip Bileşeni ve Değer Analizi Ekranı
Dosya: `pages/5_Deger_Analizi.py`
- [x] **F7-G2-1** `require_login()`, `page_header("İlerleme Takibi ve Değer Analizi", "Rutin istikrarını ve cilt bakım yolculuğundaki değişimi izle")`, `disclaimer()`.
- [x] **F7-G2-2** **Hızlı Günlük Kayıt Kartı (`st.form`):** Bugün Sabah/Akşam rutinini tamamladım onay kutuları + Nem Hissi (1–5) + Hassasiyet Hissi (1–5) + kısa not (≤ 200 karakter).
- [x] **F7-G2-3** **Üst Özet Metrik Kartları (3 sütun):** Rutin İstikrarı (%) · Ortalama Ürün Uyum Skoru · Toplam Analiz & Seri Günü.
- [x] **F7-G2-4** **Görsel Grafikler (Pandas + Streamlit yerel grafikler):**
  - Grafik 1: Son 14/30 günlük Nem ve Hassasiyet değişim çizgisi (`st.line_chart`).
  - Grafik 2: Analiz edilen ürünlerin uyum skoru dağılımı ve en sık görülen bileşen kategorileri (`st.bar_chart`).
- [x] **F7-G2-5** Veri henüz yoksa boş grafik yerine `empty_state("İlk günlük kaydını girerek ilerleme grafiğini başlat")` + `/gun-bitir` ile commit.
- **Test:** 3 günlük kayıt girildiğinde seri sayısı ve grafikler anında güncellenir.

## İlke Kapıları
- **Güvenlik:** tüm sorgular `WHERE user_id = ?` ve `LIMIT` ile sınırlı · not alanı uzunluk kontrollü
- **Performans/Hız:** SQLite sorguları `< 50 ms` · `pandas` basit tablo/grafik için (`inplace=True` yok)
- **UX:** günlük kayıt 10 saniyede tamamlanır · boş grafik yerine teşvik edici yönlendirme
- **Tasarım:** 3 özet metrik kartı + temiz grafikler · palet renkleriyle uyumlu

## Bitiş Kriteri
Kullanıcı günlük ilerlemesini kaydedebiliyor ve değer analizi ekranında istikrar/uyum grafiklerini görebiliyor. **Sonraki:** `faz-8.md`
