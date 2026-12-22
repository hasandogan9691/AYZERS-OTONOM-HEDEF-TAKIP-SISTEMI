# FAZ 0 — Mimari Sınır

## Amaç

Sistem, görüntü gözlemlerinden izlenebilir algılama kanıtı ve anonim takip durumu üretir. Çıktılar karar veya fiziksel hareket emri değildir.

## Kaynak incelemesi

AYZERS-PRUVA içindeki canonical vision modelleri ve legacy migration denetimi incelendi. Aşağıdaki fikirler kontrollü biçimde yeniden kullanılabilir:

- geçerli bounding-box geometrisi,
- açık kaynak ve monotonic zaman bilgisi,
- güven değeri ve model kimliği,
- benzersiz takip kimliği,
- kayıp/eski takip yaşam döngüsü,
- sınırlı geçmiş ve belirsizliğin açık taşınması.

Aşağıdaki eski örüntüler taşınmayacaktır:

- tespit sonrası doğrudan goto/orbit/HOLD,
- takip kaybı sonrası doğrudan uçuş hareketi,
- algılamanın görev veya tehdit kabul edilmesi,
- eksik bilginin güvenli varsayılması,
- model dosyasının kaynağı ve hash'i olmadan kullanılması.

## Veri akışı

```text
Frame metadata
  -> Detection evidence
  -> Association / track update
  -> Track snapshot
  -> Consumer-owned assessment
```

Bu zincirin hiçbir çıktısı uçuş komutu değildir.

## İlk sözleşmeler

- `FrameSource`: sensör, kare, zaman ve boyut bilgisi.
- `BoundingBox`: normalize edilmiş ve doğrulanan görüntü geometrisi.
- `DetectionEvidence`: sınıf etiketi, güven, model ve kaynak bilgisi.
- `TrackSnapshot`: anonim takip kimliği, yaşam döngüsü ve son gözlem.
- `TrackState`: `TENTATIVE`, `CONFIRMED`, `LOST`, `STALE`.

## Fail-closed ilkeleri

- NaN ve sonsuz sayılar reddedilir.
- Ters veya görüntü dışı kutular reddedilir.
- Güven değeri [0, 1] dışında olamaz.
- Boş kaynak, model, sınıf ve kimlik değerleri reddedilir.
- Negatif zaman ve geleceğe ters zaman sırası reddedilir.
- `LOST` ve `STALE` takipler etkin takip sayılamaz.
- Kimlik veya insan teşhisi bu sözleşmelerin parçası değildir.

## Entegrasyon sınırı

Gelecekte PRUVA entegrasyonu sürümlemeli bir salt-okunur çıktı sözleşmesiyle yapılacaktır. PRUVA kendi Safety, FlightPermission, FlightAuthority, admission ve revalidation zincirini uygulamadan hiçbir fiziksel hareket oluşamaz.

## Sonraki faz kapıları

1. Saf sözleşme ve doğrulama testleri.
2. Kayıtlı sentetik karelerle deterministik association testi.
3. Model bağımsız detector adapter arayüzü.
4. Kamera yaşam döngüsü ve bounded queue.
5. Jetson bench ölçümleri.
6. Yalnız güvenlik incelemesinden sonra PRUVA salt-okunur entegrasyonu.
