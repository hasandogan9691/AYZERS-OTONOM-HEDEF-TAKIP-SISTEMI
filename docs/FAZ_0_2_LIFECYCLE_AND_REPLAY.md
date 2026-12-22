# FAZ 0.2 — Takip Yaşam Döngüsü ve Tekrar

## Kabul edilen davranış

Bir anonim takip aşağıdaki sınırlı yaşam döngüsüne sahiptir:

```text
TENTATIVE -> CONFIRMED -> LOST -> STALE
```

- İlk algılama `TENTATIVE` takip açar.
- Yapılandırılmış sayıda ardışık eşleşme `CONFIRMED` durumuna geçirir.
- İlk eşleşmeme `LOST` durumuna geçirir.
- Yapılandırılmış kayıp sayısında takip `STALE` olur.
- `LOST` ve `STALE` takipler etkin sayılmaz ve association girdisi olamaz.
- Aynı yaşam döngüsünde rastgele kimlik üretilmez.
- Her yeni motor `track-000001` dizisinden deterministik başlar.

## Zaman kuralları

- Cycle zamanı finite, negatif olmayan ve kesin biçimde artan monotonic zamandır.
- Her detection kendi cycle zamanıyla aynı kaynak zamanını taşımalıdır.
- Ters, yinelenen veya uyumsuz zaman fail-closed reddedilir.

## Tekrar motoru

Replay motoru yalnız bellekte verilen sentetik/kayıtlı detection dizilerini işler. Kamera, ağ, telemetri, PX4 veya MAVLink erişimi yoktur. Her replay taze motorla başlar; aynı giriş ve yapılandırma aynı immutable sonucu üretir.

## Kabul kanıtı

GitHub dalındaki gerçek kaynaklarla:

```text
23 tests PASS
compileall PASS
```

Bu faz gerçek zamanlı detector, kamera sürücüsü, kimlik teşhisi, görev kararı veya uçuş entegrasyonu içermez.
