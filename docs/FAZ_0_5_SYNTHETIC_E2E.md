# FAZ 0.5 — Sentetik Uçtan Uca Kabul

## Amaç

Gerçek kamera, gerçek model veya uçuş sistemi kullanmadan tüm veri yolunun birlikte çalıştığını kanıtlamak.

## Senaryo

Dört sentetik kare kullanılır:

1. Nesne ilk kez görünür: `TENTATIVE`
2. Aynı nesne tekrar görünür: `CONFIRMED`
3. Nesne görünmez: `LOST`
4. Nesne hâlâ görünmez: `STALE`

Sentetik detector, `payload_ref` ile kayıtlı immutable nesne açıklamalarını bulur. Nesne kimliğine göre deterministik sıralama yapar ve model kimliği için sabit SHA-256 üretir. Kayıtlı olmayan payload fail-closed reddedilir.

## Gerçek çalıştırma sonucu

```text
frame=1 status=PROCESSED tracks=track-000001:TENTATIVE
frame=2 status=PROCESSED tracks=track-000001:CONFIRMED
frame=3 status=PROCESSED tracks=track-000001:LOST
frame=4 status=PROCESSED tracks=track-000001:STALE
audit_records=8 audit_verified=True
```

Aynı senaryo iki ayrı taze pipeline üzerinde çalıştırıldığında işlem sonuçları ve audit hash zinciri birebir eşleşmiştir.

## Doğrulama

GitHub dalındaki gerçek kaynaklarla:

```text
43 tests PASS
compileall PASS
synthetic example PASS
```

Çalıştırma:

```bash
PYTHONPATH=src python3 examples/run_synthetic_scenario.py
```

Bu kabul gerçek görüntü algılama doğruluğu, model performansı, Jetson gecikmesi veya uçuş kabiliyeti kanıtı değildir.
