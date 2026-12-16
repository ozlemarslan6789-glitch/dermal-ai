# FAZ 1 – Veritabanı, Güvenlik Adımı ve Kayıt / Giriş Ekranı

**Amaç:** Tüm modülleri taşıyacak SQLite veritabanı şemasını kurmak; açık rıza/güvenlik adımı ile kayıt ve giriş ekranlarını tamamlamak.
**Önkoşul:** Faz 0 bitti · **Çıktı:** Açılış ekranı → Güvenlik/Rıza adımı → Kayıt → Giriş → Oturum koruması çalışır.
**Oku:** `01-guvenlik.md`, `03-kullanici-deneyimi.md`, `04-frontend-tasarim-kalitesi.md`

## Gün 1 – Yapılandırma ve Genişletilmiş Veritabanı Şeması
Dosyalar: `core/config.py`, `core/database.py`
- [x] **F1-G1-1** `core/config.py`: `python-dotenv` ile `.env` oku; `DB_PATH` (`data/dermal.db`, testler için ortam değişkeniyle geçersiz kılınabilir) ve AI limitlerini tanımla. Anahtarı loglama/yazdırma.
- [x] **F1-G1-2** `core/database.py`: `get_conn()` (`PRAGMA foreign_keys=ON; journal_mode=WAL; busy_timeout=3000`) + `init_db()`.
- [x] **F1-G1-3** 9 tabloluk şemayı oluştur:
  - `users(id, email UNIQUE, password_hash BLOB, display_name, plan DEFAULT 'free', consent_at, failed_logins DEFAULT 0, locked_until, created_at)`
  - `profiles(user_id PK FK CASCADE, age_range, sensitivity, allergies JSON, concerns JSON, budget, updated_at)`
  - `quiz_results(id, user_id FK CASCADE, answers JSON, skin_type, scores JSON, created_at)`
  - `analyses(id, user_id FK CASCADE, kind, input_summary, score INTEGER, result TEXT, created_at)`
  - `routines(id, user_id FK CASCADE, period, steps JSON, created_at)`
  - `routine_logs(id, user_id FK CASCADE, log_date, period, completed INTEGER, note, created_at)`
  - `progress_notes(id, user_id FK CASCADE, skin_score INTEGER, hydration_feel INTEGER, sensitivity_feel INTEGER, note, created_at)`
  - `chat_messages(id, user_id FK CASCADE, role, content, created_at)`
  - `ai_usage(id, user_id FK CASCADE, endpoint, created_at)`
- [x] **F1-G1-4** İndeksler: `ix_quiz_user`, `ix_analyses_user`, `ix_routines_user`, `ix_logs_user`, `ix_progress_user`, `ix_chat_user`, `ix_usage_user`.
- **Test:** `python -c "from core.database import init_db; init_db()"` → `data/dermal.db` içinde 9 tablo ve `foreign_keys=1`.

## Gün 2 – Girdi Doğrulama, Parola Güvenliği ve Kimlik Doğrulama
Dosyalar: `core/security.py`, `core/auth.py`, `tests/test_auth.py`
- [x] **F1-G2-1** `core/security.py`: `valid_email()` (regex + ≤ 254), `valid_password()` (**8–72 bayt UTF-8**), `clean_text(s, max_len)`.
- [x] **F1-G2-2** `core/auth.py`: `hash_password` (`bcrypt.gensalt(rounds=12)`), `verify_password` (72 bayt üstü → `False`, çökme yok), `register(email, password, name, consent)`, `login(email, password)`.
- [x] **F1-G2-3** Güvenlik korumaları: zamanlama saldırısına karşı sahte hash (`_DUMMY`) ile `checkpw`, tek tip giriş hatası (“E-posta veya parola hatalı.”), 5 başarısız denemede 5 dk `locked_until` kilidi.
- [x] **F1-G2-4** `tests/test_auth.py` (≥ 7 test): başarılı kayıt, aynı e-posta reddi, rızasız kayıt reddi, kısa/73+ bayt parola reddi, SQL injection denemesi (`' OR 1=1 --`), 5 hatalı giriş kilidi.
- **Test:** `pytest -q tests/test_auth.py` yeşil, `bandit -r core` temiz.

## Gün 3 – Güvenlik Adımı ve Kayıt / Giriş Ekranı
Dosyalar: `core/ui.py`, `app.py`
- [x] **F1-G3-1** `core/ui.py`: `disclaimer()`, `page_header()`, `require_login()` (giriş yoksa uyarı + `st.stop()`), `logout()` (`st.session_state` temizliği).
- [x] **F1-G3-2** `app.py` Güvenlik Adımı & Giriş/Kayıt akışı:
  - Giriş yapmamış kullanıcıya önce **Açılış + Güvenlik & Veri Bilgilendirme Kartı** (verilerin yerel/şifreli saklandığı, tıbbi teşhis yapılmadığı, 18+ yaş beyanı).
  - `st.tabs(["Giriş Yap", "Kayıt Ol"])` içinde `st.form` formları; kayıt formunda zorunlu açık rıza onay kutusu.
- [x] **F1-G3-3** Giriş yapan kullanıcı için karşılama ve modül yönlendirme özeti + `/gun-bitir` ile commit.
- **Test:** Rıza kutusu işaretlenmeden kayıt engellenir; giriş sonrası oturum açılır, çıkışta kapanır.

## İlke Kapıları
- [x] **Güvenlik:** bcrypt + 72 bayt sınırı · parametreli SQL · `require_login()` · tek tip giriş hatası · 5 deneme kilidi · açık rıza kaydı (`consent_at`)
- [x] **Performans/Hız:** kısa ömürlü DB bağlantısı · indeksler hazır · formlar `st.form` içinde
- [x] **UX:** güvenlik adımı sade ve anlaşılır · hata sonrası form girdileri korunuyor · sabit uyarı bandı aktif
- [x] **Tasarım:** palet uyumu (`#1F5F5B`, `#F4F1EA`) · tek birincil düğme · 380 px mobil uyumlu görünüm

## Bitiş Kriteri
Güvenlik adımı, kayıt, giriş ve oturum koruması uçtan uca çalışıyor ve testler yeşil. **Sonraki:** `faz-2.md`
