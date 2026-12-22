# FAZ 0.4 — Güvenli İşlem Hattı ve Denetim Zinciri

## İşlem hattı

```text
Bounded ingestion
  -> detector adapter
  -> detection validation
  -> tracking lifecycle
  -> immutable result
  -> audit record
```

- Kuyruğa yapılan her kabul veya ret kaydedilir.
- Detector çıktısı doğrulanmadan takip motoruna verilmez.
- Detector exception veya geçersiz çıktı üretirse işlem `REJECTED` olur.
- Reddedilen detector çevriminde takip motoru ilerlemez.
- Boş kuyruk `NO_FRAME` döndürür; var olmayan kare için sahte kayıt üretmez.
- İşlem hattının PX4, MAVLink, ağ, kamera ve uçuş komutu erişimi yoktur.

## Denetim kayıtları

Her kayıt şunları taşır:

- artan sıra numarası,
- işlem türü ve sonuç,
- sensör/kare kimliği,
- monotonic capture zamanı,
- detection ve track sayısı,
- normalize hata kodu,
- önceki kayıt hash'i,
- kendi SHA-256 hash'i.

İlk kayıt açık `GENESIS_HASH` değerine bağlanır. Aynı girdiler aynı kayıt zincirini üretir. Exception mesajı kayda yazılmaz; yalnız hata sınıfı saklanır.

Bu zincir bellekte append-only kanıt sağlar. Kalıcı disk imzası, anahtar yönetimi veya kriptografik kimlik doğrulaması sağladığı iddia edilmez.

## Doğrulama

GitHub dalındaki gerçek kaynaklarla:

```text
39 tests PASS
compileall PASS
```

Bu faz gerçek kamera, gerçek yapay zekâ modeli, kişisel kimlik, görev kararı veya uçuş entegrasyonu içermez.
