# /guvenlik-denetimi
Açıklama: Projede hızlı güvenlik taraması yap ve bulguları raporla.

1. `.env` izleniyor mu? `git ls-files | grep -E "(^|/)\.env$"` → boş olmalı.
2. SQL enjeksiyonu taraması: `grep -rnE "execute\(f["']|execute\(.*(\+|%).*" core pages app.py` → bulgu olmamalı.
3. Sır taraması: `grep -rnE "(api[_-]?key|secret|password)\s*=\s*["'][^"']+" core pages app.py` → sabit sır olmamalı.
4. `bandit -r core pages app.py` ve `pip-audit` çalıştır.
5. Her `pages/*.py` dosyasının ilk çalıştırılan satırlarında `require_login()` var mı kontrol et.
