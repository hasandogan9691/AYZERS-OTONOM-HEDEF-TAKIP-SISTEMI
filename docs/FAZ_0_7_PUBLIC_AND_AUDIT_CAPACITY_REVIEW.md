# FAZ 0.7 — Public Depo ve Audit Kapasitesi Denetimi

## Public içerik taraması

PR #1 içindeki 25 değişen dosyanın tam diff'i ve GitHub dalındaki gerçek kaynaklar tarandı.

Bulunmayan içerikler:

- parola, API anahtarı, erişim tokenı veya private key,
- kullanıcıya özel `/home` veya `/mnt` yolları,
- özel ağ adresleri,
- subprocess, shell, eval, exec veya pickle çalıştırması,
- PX4/MAVLink/aktüatör komut kodu.

PX4, MAVLink ve arm/disarm ifadeleri yalnız README ve mimari belgelerde yetki bulunmadığını açıklayan negatif güvenlik sınırlarında geçmektedir.

Kaynakta tek geniş `except Exception` kullanımı pipeline detector sınırındadır. `KeyboardInterrupt` ve `SystemExit` yakalanmaz. Detector/plugin hatası normalize edilerek fail-closed `REJECTED` sonucuna dönüştürülür; exception mesajı audit kaydına yazılmaz.

## Audit kapasitesi

Bellek içi audit defterinin sınırsız büyümesi engellendi:

- varsayılan `max_records=10_000`,
- kapasite aşımında kayıt silme veya üzerine yazma yok,
- `AuditCapacityError` ile fail-stop,
- pipeline queue veya tracking state'i değiştirmeden önce audit kapasitesini ayırır,
- kapasite yoksa bekleyen kare kuyrukta korunur,
- geçersiz/NaN/negatif audit zamanları reddedilir.

Kalıcı üretim ortamı bu sınıra ulaşmadan audit kayıtlarını doğrulanmış bir sink'e yazmalı ve açık rotasyon protokolü uygulamalıdır. Bu faz disk sink'i veya imzalı kalıcı kayıt iddiasında bulunmaz.

## Doğrulama

GitHub dalındaki gerçek kaynaklarla:

```text
48 tests PASS
compileall PASS
synthetic example PASS
audit_verified=True
public secret/path/command scan PASS
```
