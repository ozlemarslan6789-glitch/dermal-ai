*# FAZ 0 – Hazırlık, Açılış İskeleti ve Güvenlik Temeli

**Amaç:** Çalışma ortamını kurmak, açılış ekranı iskeletini ve güvenlik/test altyapısını oluşturmak.
**Önkoşul:** Yok · **Çıktı:** `streamlit run app.py` açılış ekranını gösterir, `pytest` ve `ruff` çalışır, ilk güvenli commit atılır.
**Oku:** `TECH-STACK.md`, `.agents/rules/01-guvenlik.md`

## Gün 1 – Ortam, Sürüm Kilitleme ve Açılış İskeleti
### F0-G1-A Ortam ve Klasörler
- [x] **F0-G1-1** Python **3.14.11** (veya 3.12+) kur ve doğrula: `python --version`.
- [x] **F0-G1-2** Proje klasörü + sanal ortam oluştur (`python -m venv venv` → aktive et → `python -m pip install -U pip`).
- [x] **F0-G1-3** Bu yol haritası dosyalarını proje köküne yerleştir (`AGENTS.md`, `CLAUDE.md`, `.agents/`, `faz-*.md`, `TECH-STACK.md`, `PROJE_HAFIZA.md`, `README.md`).
- [x] **F0-G1-4** Alt klasörleri aç: `core/`, `pages/`, `data/`, `tests/`, `docs/`, `.streamlit/` ve boş `core/__init__.py`, `tests/__init__.py` oluştur.

### F0-G1-B Güvenlik Temeli (Commit'ten ÖNCE)
- [x] **F0-G1-5** `.gitignore` oluştur (`venv/`, `.env`, `data/dermal.db`, `data/*.db-wal`, `data/*.db-shm`, `__pycache__/`, `.pytest_cache/`, `.ruff_cache/`, `.streamlit/secrets.toml`).
- [x] **F0-G1-6** `.env.example` oluştur ve kopyalayıp `.env` dosyasını hazırla (`AI_API_KEY`, `AI_MODEL=claude-haiku-5-5`, `AI_TIMEOUT=20`, `AI_MAX_TOKENS=400`, `AI_CALLS_PER_MIN=5`, `AI_CALLS_PER_DAY=50`).
- [x] **F0-G1-7** `requirements.in` yaz (`streamlit>=1.68,<2`, `bcrypt>=5.0,<6`, `python-dotenv>=1.1,<2`, `pandas>=3.1,<4`, `pillow>=13.0,<14`, `anthropic>=2.17,<3`, `pytest>=9.1,<10`, `pytest-cov>=7.1,<8`, `ruff>=0.15`, `bandit>=1.8`, `pip-audit>=2.9`).
- [x] **F0-G1-8** Kur ve kilitle: `pip install -r requirements.in` → `pip freeze > requirements.txt` → `pip-audit` temiz olmalı.

### F0-G1-C Açılış Ekranı İskeleti ve İlk Test
- [x] **F0-G1-9** `.streamlit/config.toml` içine tema ve güvenlik ayarlarını ekle (`enableXsrfProtection=true`, `maxUploadSize=5`, `showErrorDetails="none"`).
- [x] **F0-G1-10** `core/ui.py` taslağı: sabit uyarı bandı `disclaimer()` (“DERMAL genel bilgilendirme amaçlıdır; tıbbi teşhis ve tedavi önerisi değildir.”).
- [x] **F0-G1-11** `app.py` (Açılış ekranı): marka başlığı, 3 adımlı değer özeti (Cilt Profili → İçerik & Fotoğraf Analizi → Kişisel Rutin) ve sabit uyarı bandı.
- [x] **F0-G1-12** `tests/test_smoke.py` yaz; `streamlit run app.py`, `pytest -q`, `ruff check .`, `bandit -r app.py core` çalıştır.
- [x] **F0-G1-13** `git init` → `git add .` (`.env` ve `venv/` yok) → `git commit -m "Faz 0: kurulum ve acilis iskeleti"` → `PROJE_HAFIZA.md` güncelle.

## İlke Kapıları
- [x] **Güvenlik:** `.env` git dışında · `requirements.txt` kilitli · `pip-audit` temiz · Pillow ≥ 13
- [x] **Performans/Hız:** yalnızca gerekli paketler kurulu · açılış < 3 sn
- [x] **UX:** açılış ekranında net değer önerisi ve sabit uyarı bandı var
- [x] **Tasarım:** tema `config.toml` içinde · tek `st.title` hiyerarşisi

## Bitiş Kriteri
Uygulama açılış ekranı ile çalışıyor, test ve güvenlik taramaları geçiyor, ilk commit atıldı. **Sonraki:** `faz-1.md`
