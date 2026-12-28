# İTÜ Compass uyum denetimi

28 Aralık 2026 · main · b25de85 · Yerel demo

**Tam kabul için hazır değil.** En önemli engeller resmî kaynakların bulunmaması, PDF atıflarının doğru sayfayı açmaması, eksik değerlendirme setleri ve teslim altyapısı.

## Kapsam ve kanıt

Ana ölçüt [Requirements Specification v1.0](../ITU_Compass_Requirements_Specification.pdf) §2 ve §3.4. GitHub kopyası aynı SHA-1 değerine sahip. Requirements Analysis, Project Plan ve final planındaki kabul hedefleriyle çapraz kontrol yapıldı. Project Charter teknik kapsam için kullanıldı. Design ve Test Specification Markdown dosyaları doldurulmamış şablonlar. İzlenen dosyalarda tamamlanmış iki rapor bulunamadı. Bu nedenle tasarım bileşenlerinin diyagramları ve test raporunun teslim uygunluğu onaylanamadı. Kök dizindeki izlenmeyen eski uygulama ve migrations klasörü GitHub sürümünün parçası sayılmadı.

“Uygun” incelenen kod ve testlerde ölçütün desteklendiğini, “Kısmi” davranış veya kabul kanıtı eksiğini, “Eksik” açık bir karşılanmayan koşulu, “Açık” gerekli ortam veya insan değerlendirmesinin bulunmadığını ifade eder. Arayüz bulguları kaynak kodu incelemesine dayanır. Tüm ekranlar tarayıcıda uçtan uca denenmedi.

- [İlk pytest](tests.log) 173/175. BB-33 ve ders tekrarı testi öğrenci kaydında 201 yerine 409 aldı. [İki test ayrı](retest.log) 2/2, [ikinci tam koşu](run2.log) 175/175. Olası neden backend/tests/conftest.py içinde ortak veritabanıyla birlikte kullanılan id(counter) değerinin yeniden tahsisi. Benzersiz kimlik veya test başına izolasyon önerilir. pytest-cov yerel ortamda bulunmadığı için kapsam yüzdesi ölçülmedi.
- [Arama](eval.log) 10/10 beklenen belge ve sayfa, 3/3 kapsam dışı soruda boş sonuç, başka bölümden 0 pasaj. evaluate.py yalnız arama sonucunu ölçüyor.
- [Yerel performans](perf.json) ayrı SQLite demo kopyasında 10 eşzamanlı oturum, tek Can hesabı, 700 GET, 0 hata, p95 62,5 ms. LLM kapalıyken 13 sohbet isteği, 0 hata, p90 3,7 ms. Canlı yerel API sağlık kontrolü başarılı. Dashboard, profil, dersler, yönlendirme, mezuniyet, sohbet listesi ve kayıtlı öğeler HTTP 200 döndürdü.
- Tekrar için backend içinde python -m pytest -q ve demo verisiyle python eval/evaluate.py çalıştırılır. Ayrı demo sunucusunda python -m scripts.load_test --load --chat kullanılır. Testler üretim ortamını veya gerçek İTÜ verisini doğrulamaz.

## İşlevsel gereksinimler

Dosya adları backend/app, backend/tests ve frontend/app altındadır. FR-14, 16, 17, 18 ve 21 Should, diğerleri Must önceliğindedir.

| Kimlik | Sonuç | Kanıt ve gereken işlem |
|---|---|---|
| FR-01 | Uygun | test_auth ve SEC-04 öğrenci rolünü, mükerrer adresi ve istemcinin rol veremediğini kontrol ediyor. |
| FR-02 | Uygun | test_auth JWT alanları, yanlış parola ve pasif kullanıcıyı kapsıyor. |
| FR-03 | Uygun | deps.py, test_access, test_auth, test_assistant ve frontend/lib rol, sahiplik, çıkış ve 401 yönlendirmesini destekliyor. |
| FR-04 | Uygun | profile/page.js ve test_profile kayıt, bölüm listesi ve geri okumayı kapsıyor. |
| FR-05 | Uygun | CompletedCourses.js, test_completed_courses ve test_planner ders, not, dönem, tekrar ve son deneme kurallarını destekliyor. |
| FR-06 | Kısmi | admin_validation.py:17–22 PDF ve alanları denetliyor. URL için yalnız http başlangıcı aranıyor. Geçerli resmî kaynak doğrulanmıyor. |
| FR-07 | Kısmi | test_documents ve indexing.py işleme ve hata durumlarını kapsıyor. document_versions.py:6–18 yalnız başlık ve türle eşleştiriyor. Farklı bölümlerde aynı başlığa sahip belgeler birbirini geçersiz kılabilir. |
| FR-08 | Kısmi | Profil ve yıl filtreleri var. data/sources.json örnek belge kullanıyor. routers/assistant.py geçerli atıf numarasını kontrol ediyor, her iddianın dayanağı insan incelemesiyle doğrulanmadı. |
| FR-09 | Eksik | assistant/page.js:125–126 sayıları yazıyor ama bağlantı yalnız official_url. Her sayfa için gerçek PDF adresi ve #page=N hedefi gerekli. Uyarı mevcut. |
| FR-10 | Uygun | test_assistant kapsam dışı yanıtı, eval ise 3 boş aramayı doğruluyor. |
| FR-11 | Uygun | test_assistant ve services/context.py geçmişi, sahipliği ve varsayılan son 6 mesajı kapsıyor. UC-05 tarih eksiği ayrıca aşağıda. |
| FR-12 | Uygun | test_planner ve planner/page.js uygunluk ve eksik asgari notları gösteriyor. |
| FR-13 | Uygun | planner/page.js:11–39 kategori, kredi, gerekçe ve engelleri gösteriyor. |
| FR-14 | Uygun | test_planner geçici değişiklikleri ve profilin korunmasını doğruluyor. Hipotetik sonuç ve farklar gösteriliyor. UC-07 açıklamaları eksik. |
| FR-15 | Uygun | graduation/page.js:25–50 ve test_planner kredi, yüzde, tamamlanan ve kalan zorunlu derslerle seçmeli grupları kapsıyor. |
| FR-16 | Kısmi | test_matching sıralama ve boş sonuç içeriyor. Beş konu için ekip değerlendirmesi doğrulanamadı. |
| FR-17 | Kısmi | supervisors/page.js:47–62 uyarıyı liste üstünde gösteriyor, ilgili çalışma koşullu. faculty_profiles.json içindeki bağlantılar example.edu. |
| FR-18 | Kısmi | test_dashboard kayıt ve silmeyi kapsıyor. dashboard/page.js:24–29 plan ve senaryodan yalnız /planner açıyor. Kayıtlı durum geri yüklenmiyor. |
| FR-19 | Uygun | admin/page.js JSON düzenleme ve test_planner döngü, bilinmeyen ders, kredi ve sürüm güncellemesini kapsıyor. |
| FR-20 | Kısmi | test_matching boş URL reddini doğruluyor. faculty_normalize.py:64 http önekini yeterli görüyor. Resmî profil kanıtı eksik. |
| FR-21 | Kısmi | routers/dashboard.py bitiş gününü dahil ediyor ancak events[:5] altıncı geçerli etkinliği gizliyor. Tümünü gör seçeneği gerekli. |
| FR-22 | Kısmi | test_llm_unavailable_shows_notice_and_sources hata yolunu doğruluyor. routers/assistant.py:111–116 URL boşken servis uyarısı yerine SUPPORTED alıntı dönüyor. Kapalı servis kabul testiyle uyuşmuyor. |

## İşlevsel olmayan gereksinimler

| Kimlik | Sonuç | Kanıt ve eksik kabul adımı |
|---|---|---|
| NFR-01 | Uygun | security.py ve test_password_is_hashed bcrypt kullanıyor. Uygulama hesabı ile giriş var. |
| NFR-02 | Uygun | deps.py ve test_auth imza, süre ve rol kontrolünü kapsıyor. |
| NFR-03 | Kısmi | test_access, test_security ve sahiplik testleri geçti. Tüm servis günlükleri ve dış ortam incelenmedi. |
| NFR-04 | Kısmi | Yerel p95 62,5 ms, sınır 2 s. Barındırılan ortamda 10 ayrı kullanıcı ve yönetim işlemleriyle tekrar edilmeli. |
| NFR-05 | Açık | Gerçek LLM açıkken barındırılan ortamda p90 ≤15 s ölçülmeli. |
| NFR-06 | Açık | Beş öğrenciyle profil, soru ve planlama görevlerinde en az dört yardımsız başarı kaydı gerekli. |
| NFR-07 | Kısmi | Bozuk belge, geçersiz veri ve servis hata testleri var. Demo içeriği resmî bilgi gibi sunulabiliyor. |
| NFR-08 | Eksik | eval/questions.json 13 soru içeriyor. En az 7 soru daha ve 20 yanıtın resmî sayfa bazında insan kontrolü gerekli. |
| NFR-09 | Kısmi | Kural testleri geçti. Önceden belirlenen 10 senaryonun beklenen sonuçlarıyla birebir eşleme doğrulanamadı. |
| NFR-10 | Kısmi | Eşleşme açıklamaları var. Beş konuluk insan değerlendirmesi ve gerçek profil bağlantıları eksik. |
| NFR-11 | Açık | Chrome, Firefox, Safari × 375 px, 768 px ve masaüstü için dokuz kontrol gerekli. |
| NFR-12 | Açık | Klavye, görünür odak, kontrast ve otomatik erişilebilirlik raporu gerekli. |
| NFR-13 | Eksik | Compose PostgreSQL tanımlıyor. main.py create_all kullanıyor. Sürümlü migration yok. .github/workflows/ci.yml backend testleri ve frontend derlemesi yapıyor. Frontend ve E2E test adımları yok. GitHub birleştirme koruması doğrulanmadı. |
| NFR-14 | Eksik | /api/health mevcut. CI içinde buluta dağıtım adımı yok. Compose JWT için sabit yedek değer içeriyor. Canlı dağıtım ve DB kapalıyken 503 testi doğrulanmadı. |
| NFR-15 | Kısmi | README, docs/ARCHITECTURE.md, API.md, USER_GUIDE.md ve FastAPI OpenAPI var. Bağımsız kurulum ve kullanıcı deneyi doğrulanmadı. |
| NFR-16 | Kısmi | Tarih ve kaynak alanları var. Örnek bağlantılar belgenin veya kişinin resmî kaynağını kanıtlamıyor. |
| NFR-17 | Kısmi | 1000 karakter soru, 6 mesaj, 4 pasaj ve 9 s LLM zaman aşımı var. llm.py tüm geçmiş metinlerini birleştiriyor. Toplam girdi boyutu için kesin bütçe sınırı doğrulanamadı. |

## Kullanım senaryoları ve kabul için düzeltmeler

| Senaryo | İnceleme sonucu |
|---|---|
| UC-01 | Kayıt, alan doğrulama ve mükerrer adres testleri geçti. |
| UC-02 | Giriş, pasif hesap, süre aşımı ve çıkış API testleri geçti. |
| UC-03 | Profil kaydı, ders ekleme, düzenleme, silme ve tekrar onayı mevcut. |
| UC-04 | A3 soruyu koruyor. A2 sayfa hedefi eksik. E2 yalnız soruyu saklamalıyken routers/assistant.py:92–93 hata mesajını da kaydediyor. |
| UC-05 | assistant/page.js:104–110 sohbet başlığını gösteriyor, son etkinlik tarihi eksik. |
| UC-06 | planner/page.js:126–138 sağlanan ön koşulları listelemiyor. A1 için öğrenci ders seçemiyor, satır 194 tüm guidance verisini kaydediyor. |
| UC-07 | planner/page.js:181–186 değişen dersleri yazıyor, her değişikliğin nedenini göstermiyor. |
| UC-08 | Tamamlanma, sıfır kredi, eksik müfredat ve kalan gereksinimler için ekran durumları mevcut. |
| UC-09 | supervisors/page.js bölüm bilgisini gösteriyor ancak A2 bölüm filtresi yok. |
| UC-10 | Kayıtlı plan ve senaryo açılmıyor. E1 için yalnız ilerleme bileşeninde bağımsız hata yönetimi var. Diğer sorguların hatası tüm yanıtı etkileyebilir. |
| UC-11 | Arşiv ve yeniden deneme mevcut. Mevcut belge üzerinden yeni sürüm başlatma eylemi eksik. Genel yükleme formu kullanılıyor. |
| UC-12 | Müfredat düzenleniyor. admin/page.js öğretim üyesi ve etkinlik için ekleme ve silme sunuyor, mevcut kaydı düzenleme eksik. |

## Önerilen sıra

1. Resmî PDF ve profilleri doğrulayarak yükleyin. Her atıf sayfasını ayrı açın. Demo verisini açıkça etiketleyin. Kapalı servis ve embedding hata davranışını şartnameye uyarlayın.
2. Plan seçimini ve kayıtların geri yüklenmesini tamamlayın. Etkinlik sınırını, filtreleri ve yönetim düzenleme akışlarını düzeltin.
3. Test hesabı çakışmasını giderin. PostgreSQL migration, frontend ve E2E testleri, zorunlu CI kontrolleri ve otomatik dağıtım ekleyin.
4. 20 soru, 10 senaryo, 5 konu ve 5 öğrenci sonuçlarını belgeleyin. Canlı LLM, tarayıcı ve erişilebilirlik ölçümlerinden sonra kabul kararını yenileyin.
