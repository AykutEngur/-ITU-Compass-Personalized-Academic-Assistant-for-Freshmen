# İTÜ Compass · Düzeltme sonrası kabul durumu

28 Aralık 2026 · Yerel çalışma kopyası · Başlangıç sürümü b25de85

İlk denetim raporu değişiklik öncesini anlatır. Bu sonuçlar güncel kodun yerel doğrulamasıdır. **Tam kabul henüz doğrulanmadı.**

| Alan | Yapılan değişiklik ve doğrulama |
|---|---|
| FR-01–05 | Test hesapları benzersiz. Artılı notlar, not sıralaması ve PostgreSQL alanları güncellendi. |
| FR-06–11, FR-22 | Resmî İTÜ bağlantıları ve belge kapsamı denetleniyor. Sayfa bağlantıları, sohbet tarihleri, eksik atıf reddi, giriş boyutu ve servis hata yolları güncellendi. Embedding kesintisinde yalnız soru kalıyor. |
| FR-12–15 | Sağlanan ön koşullar, ders seçerek plan oluşturma, tamamlanmış notlar, senaryo açıklamaları ve kayıtlı sonuçları yeniden açma eklendi. On kural kontrolü geçti. |
| FR-16–17, FR-20 | Dört akademisyenin İTÜ Akademi profili ve yayın bilgisi aktarıldı. Bölüm filtresi ve her kartta danışmanlık uyarısı var. Beş konunun ilk eşleşmesi beklenen kişiyle aynı. |
| FR-18–21 | Etkinlik ve öğretim üyesi düzenleme, belge sürümü başlatma, tüm etkinlikleri ve kayıtları listeleme, bağımsız bileşen hata yönetimi eklendi. |
| NFR-01–03,07,09,13–17 | PostgreSQL geçişleri, otomatik kontroller, ortam değişkenleri, dağıtım iş akışı, hata testleri ve belgeler eklendi. GitHub ve bulut tarafındaki işlemler gerçekleşmedi. |
| NFR-04–06,08,10–12 | Yerel performans, tarayıcı, erişilebilirlik, arama ve eşleşme kanıtları toplandı. Gerçek model, kullanıcı ve canlı ortam kabulü ayrı tutuldu. |

## Sınırlar

- Resmî içerik bir staj belgesi ve dört profille sınırlı. Örnek ders planı ve takvim gerçek akademik kararlar için kullanılmamalı. Güncel bölüm müfredatı, takvim ve diğer belgeler yönetici tarafından doğrulanarak alınmalı.
- LLM bağlantısı tanımlı olmadığı için ilgili sorularda servis bildirimi ve bağlantılar görünür. Arama sonuçlarının doğru sayfaya gitmesi, üretilen her iddianın doğruluğunu garanti etmez.
- Beş öğrenciyle görev testi, yirmi yanıtın ve beş konunun insan değerlendirmesi, bağımsız kurulum, tam klavye turu ve gerçek Safari kontrolü açık.
- Canlı PostgreSQL sunucusunun kapatılması yerine arıza testte simüle edildi. GitHub dal koruması, gerçek CI çalışması, bulut dağıtımı, canlı günlük ve bütçe incelemesi yapılmadı.

[İlk denetim](Rapor.md) · [Tasarım](../docs/Design_Specification.md) · [Testler ve kanıtlar](../docs/Test_Specification.md) · [İnsan değerlendirme formu](../docs/evidence/review.csv) · [Dağıtım](../docs/Deployment.md)
