# DERMAL – Teknoloji ve Sürümler

## 1. Çalışma ortamı
| Bileşen | Hedef sürüm | Not |
|---|---|---|
| Python | **3.14.11** (Alt sınır: 3.12) | `python --version` ile doğrula |
| Editör | VS Code **veya** Google Antigravity | Antigravity: `AGENTS.md` + `.agents/rules/` okur |

## 2. Uygulama bağımlılıkları (üretim)
| Paket | `requirements.in` aralığı | Ne için? |
|---|---|---|
| streamlit | `streamlit>=1.68,<2` | Arayüz |
| bcrypt | `bcrypt>=5.0,<6` | Parola hash (en fazla 72 bayt UTF-8) |
| python-dotenv | `python-dotenv>=1.1,<2` | `.env` okuma |
| pandas | `pandas>=3.1,<4` | Tablo ve değer analizi grafikleri |
| pillow | `pillow>=13.0,<14` | Fotoğraf doğrulama/EXIF silme |
| anthropic | `anthropic>=2.17,<3` | AI API (`core/ai_client.py`) |
| sqlite3 | Python ile gelir | Yerel ilişkisel veritabanı |

## 3. Geliştirme ve güvenlik bağımlılıkları
- `pytest>=9.1,<10`, `pytest-cov>=7.1,<8`, `ruff>=0.15`, `bandit>=1.8`, `pip-audit>=2.9`

## 4. Yapay zekâ modelleri (`.env` → `AI_MODEL`)
- Geliştirme + sohbet + içerik açıklama: `claude-haiku-5-5`
- Fotoğraf notu (görsel) + sunum günü: `claude-sonnet-5-5`
