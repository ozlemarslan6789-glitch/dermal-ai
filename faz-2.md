# FAZ 2 – Cilt Profili Oluşturma ve Cilt Tipi Testi

**Amaç:** Kullanıcının 10 soruluk cilt tipi testini çözmesini, alerji/hedef/bütçe bilgilerini girerek kalıcı cilt profilini oluşturmasını sağlamak.
**Önkoşul:** Faz 1 bitti · **Çıktı:** Cilt tipi testi çözülür, cilt profili kaydedilir ve güncellenebilir.
**Oku:** `03-kullanici-deneyimi.md`, `04-frontend-tasarim-kalitesi.md`

## Gün 1 – Cilt Tipi Test Motoru
Dosyalar: `core/skin_quiz.py`, `tests/test_quiz.py`
- [x] **F2-G1-1** `QUESTIONS` sabiti (10 soru, 3–4 seçenek): yıkama sonrası gerginlik, öğlen parlaklık, gözenek görünümü, yeni ürüne tepki, güneşte kızarma, pullanma, T bölgesi, yanaklar, ürün tutunması, mevsim geçişi. Her seçenek `{"kuru", "yagli", "hassas"}` puanları (0–2) taşır.
- [x] **F2-G1-2** `calculate_skin_type(answers: dict[str, int]) -> dict`:
  - `kuru >= 8` ve `yagli >= 8` ve `abs(kuru - yagli) <= 2` → `karma`
  - `kuru < 6` ve `yagli < 6` → `normal`
  - Aksi halde yüksek olan (`kuru` veya `yagli`) + `hassas >= 8` ise `sensitive=True` (“hassasiyet eğilimi”).
- [x] **F2-G1-3** Her cilt tipi için tıbbi olmayan 2 cümlelik açıklama ve 3 genel bakım ipucu sözlüğü + `tests/test_quiz.py` (≥ 6 test).
- **Test:** `pytest -q tests/test_quiz.py` yeşil.

## Gün 2 – Cilt Profili Mantığı
Dosyalar: `core/profile.py`, `tests/test_profile.py`
- [x] **F2-G2-1** Beyaz listeler: `AGE_RANGES`, `SENSITIVITY_LEVELS` (`düşük`, `orta`, `yüksek`), `COMMON_ALLERGIES` (`parfüm`, `alkol denat.`, `mentol`, `esansiyel yağlar`, `sülfat`), `CONCERNS` (`nem desteği`, `ton eşitsizliği`, `akne eğilimi`, `ince çizgi`, `gözenek görünümü`), `BUDGETS` (`düşük`, `orta`, `yüksek`).
- [x] **F2-G2-2** `save_profile(user_id, data)` ve `get_profile(user_id)` (parametreli SQL, `WHERE user_id = ?`). Ek alerji serbest metni ≤ 60 karakter temizlenir.
- [x] **F2-G2-3** `save_quiz_result(user_id, answers, result)` ve `get_latest_quiz(user_id)` fonksiyonları.
- **Test:** `pytest -q tests/test_profile.py` yeşil; iki kullanıcının profili birbirine karışmaz.

## Gün 3 – Cilt Profili Oluşturma Ekranı
Dosya: `pages/1_Cilt_Profili.py`
- [x] **F2-G3-1** İlk satırda `require_login()`, `page_header("Cilt Profili", "Cildini tanıyalım; öneriler buna göre şekillenir")`, `disclaimer()`.
- [x] **F2-G3-2** İki sekme: **1) Cilt Profilim** (yaş aralığı, hassasiyet, alerjiler, hedefler, bütçe formu + kayıtlı cilt tipi rozeti) ve **2) Cilt Tipi Testi** (10 soru, `index=None`, ilerleme sayacı “Cevaplanan: X/10”).
- [x] **F2-G3-3** Eksik soru bırakılırsa uyarı verilir ve işaretlenen cevaplar korunur; tamamlanınca sonuç kartı (“Büyük olasılıkla: ...”) ve sonraki adım düğmesi (“Fotoğraf Analizi veya Ürün Analizine Geç”) gösterilir.
- [x] **F2-G3-4** `app.py` ana paneline Cilt Profili özet kartını bağla + `/gun-bitir` ile commit.
- **Test:** Test çöz → sonuç kaydedilir → Cilt Profili sekmesinde aktif cilt tipi görünür.

## İlke Kapıları
- **Güvenlik:** sunucu tarafı beyaz liste doğrulaması · parametreli SQL · `user_id` izolasyonu
- **Performans/Hız:** `QUESTIONS` modül sabiti · hesaplama < 50 ms · `st.form` ile rerun önleme
- **UX:** varsayılan cevap yok · ilerleme göstergesi · sonuç dili “büyük olasılıkla” · sonraki adım düğmesi
- **Tasarım:** özet kartı + rozet · `core/ui.py` bileşenleri · 380 px uyumlu

## Bitiş Kriteri
Kullanıcı cilt profilini ve 10 soruluk test sonucunu oluşturup kaydedebiliyor. **Sonraki:** `faz-3.md`
