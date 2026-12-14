---
trigger: glob
globs: "*.py, *.json, *.toml"
description: "DERMAL performans ve hız kuralları."
---
# 02 – PERFORMANS VE HIZ
- Bütçeler: ilk açılış < 3 sn, rerun < 1 sn, DB sorgusu < 50 ms, INCI analizi < 500 ms, görsel işleme < 1 sn.
- Formları `st.form` içine al; büyük JSON dosyalarını `@st.cache_data` ile önbellekle; indeksli `O(1)` arama kullan.
- SQLite: kısa ömürlü bağlantı, `WAL` modu, indeksli sorgular ve `LIMIT`.
