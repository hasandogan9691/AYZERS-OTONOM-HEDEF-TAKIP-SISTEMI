# FAZ 0.8 — Çevrimdışı Doğrulama ve Paketleme

## Tek komutlu doğrulama

`scripts/verify.py` yalnız Python standart kütüphanesini kullanır:

- kaynak, test ve örnek dosyalarını derler,
- tam unittest kümesini çalıştırır,
- paketi doğrudan `src` üzerinden içe aktarır,
- runtime kaynaklarında yasak ağ/alt süreç/dinamik kod sınırlarını AST ile denetler.

Çalıştırma:

```bash
python3 scripts/verify.py
```

Başarılı sonuç:

```text
AYZERS_FAZ0_VERIFY_PASS tests=48 compile=PASS ast_boundary=PASS import=PASS
```

## Paketleme bulgusu

Tamamen temiz bir `venv`, bu ortamda `setuptools` içermedi. Ağ ve build isolation kapalı editable kurulum şu nedenle başlamadı:

```text
ModuleNotFoundError: No module named 'setuptools'
```

Bu kaynak veya test hatası değildir; `pyproject.toml` tarafından açıkça bildirilen build backend gereksinimidir. Başarısız deneme PASS olarak kaydedilmez.

Sistem ortamında önceden bulunan `setuptools 84.2.1` görünür kılınarak, ağ erişimi ve bağımlılık indirmesi olmadan aşağıdaki deneme geçti:

```text
editable wheel build PASS
ayzers-target-tracking 0.1.0 install PASS
AYZERS_EDITABLE_IMPORT_PASS
```

Sonuç:

- Kaynak doğrulaması üçüncü taraf pakete ihtiyaç duymaz.
- Pip paket kurulumu için `setuptools>=68` önceden mevcut olmalıdır.
- Doğrulama süreci eksik build backend'i internetten sessizce indirmez.
- Üretim/Jetson paketleme ayrı, sürüm-sabitli bir ortam manifesti gerektirir.
