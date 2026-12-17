# FAZ 3 – Fotoğraf Yükleme ve AI Genel Cilt Özelliği Analizi

**Amaç:** Kullanıcının isteğe bağlı yüz/cilt fotoğrafı yüklemesini, güvenli görsel temizliğinden (EXIF silme, boyutlandırma) geçirmesini ve yapay zekânın fotoğrafı yalnızca genel kozmetik cilt özellikleri açısından değerlendirmesini sağlamak.
**Önkoşul:** Faz 2 bitti · **Çıktı:** Fotoğraf yükleme ve AI genel cilt özelliği değerlendirme ekranı güvenli şekilde çalışır.
**Oku:** `01-guvenlik.md`, `02-performans-hiz.md`, `03-kullanici-deneyimi.md`

## Gün 1 – Güvenli Görsel İşleme ve AI İstemci Altyapısı
Dosyalar: `core/image_utils.py`, `core/ai_client.py`, `tests/test_image.py`
- [x] **F3-G1-1** `core/image_utils.py → prepare_safe_image(uploaded_file) -> bytes`:
  - Uzantı ve MIME kontrolü (yalnızca `JPG/JPEG` ve `PNG`).
  - Boyut kontrolü (`≤ 5 MB`).
  - `Image.open(f, formats=["PNG", "JPEG"])` ve `verify()`.
  - Piksel sınırı kontrolü + **yeni görüntü oluşturarak tüm EXIF/konum verisini silme**.
  - `thumbnail((1024, 1024))` ve bellekte (`BytesIO`) JPEG kalitesi ~85 olarak sıkıştırma. **Diske kesinlikle yazılmaz.**
- [x] **F3-G1-2** `core/ai_client.py`: `ask_text(...)` ve `ask_vision(system_prompt, image_bytes, user_note)` temel sarmalayıcısı (`timeout=AI_TIMEOUT`, 1 yeniden deneme, hata durumunda teknik detay gizleyen `AIUnavailable` istisnası).
- [x] **F3-G1-3** `tests/test_image.py`: geçersiz dosya (PDF/TXT), 6 MB dosya reddi, EXIF bilgili JPEG yüklendiğinde çıktı baytlarında EXIF kalmadığının testi.
- **Test:** `pytest -q tests/test_image.py` yeşil; proje klasöründe geçici görsel dosyası oluşmuyor.

## Gün 2 – Görsel Değerlendirme İstemleri ve Çıktı Filtresi
Dosyalar: `core/photo_analyzer.py`, `tests/test_photo.py`
- [ ] **F3-G2-1** Sabit sistem istemi (`PHOTO_SYSTEM_PROMPT`):
  - Yalnızca gözlemlenebilir genel cilt özelliklerini (parlama/yağlanma eğilimi, kuruluk/pullanma görünümü, ton eşitliği, gözenek görünümü) kozmetik açıdan yorumla.
  - **Kesin yasaklar:** hastalık adı, tıbbi teşhis, lezyon/ben yorumu, ilaç/tedavi önerisi, yaş veya kimlik tahmini **YASAK**. En fazla 120 kelime, temkinli Türkçe (“gözlemlenebilir genel özelliklere göre...”).
- [ ] **F3-G2-2** Çıktı güvenlik filtresi (`sanitize_photo_output`): yanıtta yasaklı tıbbi terim/hastalık/ilaç kelimesi geçerse çıktıyı engelle ve güvenli genel değerlendirme metnine düş.
- [ ] **F3-G2-3** `analyze_skin_photo(user_id, image_bytes, profile_summary)` → hız sınırı kontrolü (`check_rate_limit`) + AI çağrısı + sonucu `analyses` tablosuna `kind="photo"` olarak **yalnızca metin** kaydet (fotoğraf saklanmaz).
- **Test:** `pytest -q tests/test_photo.py` (sahte/mock AI yanıtıyla tıbbi terim filtresi testi dahil).

## Gün 3 – Fotoğraf Yükleme ve Analiz Sonuçları Ekranı
Dosya: `pages/2_Fotograf_Analizi.py`
- [ ] **F3-G3-1** `require_login()`, `page_header("Fotoğraf ile Genel Cilt Değerlendirmesi", "İsteğe bağlı görsel kozmetik ön değerlendirme")`, `disclaimer()`.
- [ ] **F3-G3-2** **Zorunlu Açık Rıza Adımı:** “Fotoğrafımın sunucuda saklanmayacağını, EXIF verilerinin silinerek yalnızca genel kozmetik özellik analizi için yapay zekâ servisine iletileceğini onaylıyorum (18+ yaş)” kutusu işaretlenmeden `st.file_uploader` kapalı kalır.
- [ ] **F3-G3-3** Fotoğraf çekim ipuçları (gün ışığı, filtresiz, makyajsız) + yükleme → `st.spinner("Görsel güvenli işleniyor ve değerlendiriliyor...")` → **Analiz Sonuçları Kartı** (genel gözlemler, odaklanılabilecek bakım alanları, “İçerik Analizine Git” ve “Rutin Oluştur” düğmeleri).
- [ ] **F3-G3-4** API anahtarı yoksa veya kota dolduysa uygulama çökmez; bilgilendirici mesaj gösterilir. Geçmiş fotoğraf metin özetleri altta listelenir. `/gun-bitir` ile commit.
- **Test:** Rızasız yükleme kapalı; fotoğraf yüklendiğinde sonuç kartı açılır ve diskte dosya kalmaz.

## İlke Kapıları
- **Güvenlik:** açık rıza zorunlu · EXIF silme · diske yazmama · tıbbi teşhis yasağı + çıktı filtresi · hız sınırı aktif
- **Performans/Hız:** görsel ≤ 1024 px · işleme < 1 sn · `max_tokens=300` · `timeout=20` sn
- **UX:** isteğe bağlı olduğu vurgulanmış · çekim rehberi · net sonuç kartı ve sonraki adım yönlendirmesi
- **Tasarım:** uyarı bandı · sonuç maddeleri okunaklı kartlarda · mobil uyumlu düzen

## Bitiş Kriteri
Kullanıcı isteğe bağlı fotoğraf yükleyip genel cilt özellikleri değerlendirmesini alabiliyor; görsel diske kaydedilmiyor. **Sonraki:** `faz-4.md`
