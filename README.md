# AYZERS Otonom Hedef Takip Sistemi

Görüntü kaynaklarından doğrulanabilir algılama kanıtı ve zamana bağlı takip durumu üreten AYZERS alt sistemidir.

## Yetki sınırı

Bu depo:

- kamera veya kayıtlı görüntüden algılama kanıtı üretir,
- algılamaları anonim takip kimlikleriyle ilişkilendirir,
- güven, geometri, kaynak ve zaman bilgisini taşır,
- kayıp veya eskimiş takipleri açık biçimde işaretler,
- simülasyon ve çevrimdışı tekrar testlerini destekler.

Bu depo:

- PX4, MAVLink, motor veya aktüatör komutu vermez,
- arm/disarm, kalkış, iniş, rota, irtifa veya yön komutu üretmez,
- kişiyi güvenilir kimlikle teşhis etmez,
- algılamayı görev, tehdit, karar veya uçuş izni saymaz.

Bağlayıcı ayrım:

```text
Detection Evidence != Track != Event != Intent != Flight Command
```

Gerçek uçuş yetkisi yalnızca **AYZERS-PRUVA** içindedir. İnsan pilot arayüzü **AYZERS-PILOT**, hava sahası ve filo koordinasyonu **AYZERS-AIRPORT** sorumluluğundadır.

## İlk faz

FAZ 0 — Mimari sınır ve veri sözleşmeleri.

İlk kabul adayı yalnız saf Python veri modelleri, fail-closed doğrulama ve birim testlerinden oluşur. Kamera sürücüsü, yapay zekâ modeli, gerçek zamanlı çalıştırma ve uçuş entegrasyonu bu fazın kapsamında değildir.

## Geliştirme

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
python3 scripts/verify.py
```

`scripts/verify.py` ağ erişimi veya üçüncü taraf denetim aracı kullanmadan kaynakları derler, tam test kümesini çalıştırır, paketi içe aktarır ve çalışma zamanı kaynaklarında ağ/alt süreç/dinamik kod sınırlarını doğrular.

Ayrıntılar için [FAZ 0 mimari sınır belgesine](docs/FAZ_0_ARCHITECTURE_BOUNDARY.md) bakın.
