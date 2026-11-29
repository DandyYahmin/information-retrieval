# Audit relevansi D03

D03 adalah kueri uji "klasifikasi dan deteksi". Peninjauan awal terhadap 100 tesis mengusulkan 15 penambahan dan satu penghapusan, sehingga jumlah dokumen relevan berubah dari 13 menjadi 27 dalam skenario audit. Keputusan akhir menunggu peninjauan manusia independen. [Kueri](dataset-queries.tsv). [Kriteria evaluasi](AGENTS.md#local-corpus-topics). [Label saat ini](dataset-qrels.json)

## Kriteria penilaian

Tesis memenuhi D03 apabila studi menerapkan atau mengevaluasi classifier, detector, AI gim, atau otomasi IoT. Kelas sentimen termasuk keluaran classifier. Satu tesis dapat memenuhi lebih dari satu kueri. Detektor berbasis aturan juga memenuhi kriteria apabila peneliti mengimplementasikan atau menguji deteksi sebagai fungsi yang substantif.

Audit menafsirkan "sistem cerdas" sesuai kebutuhan informasi D03. Pengelompokan eksploratif, pemodelan topik, rekomendasi bundling, dan pemeringkatan alternatif dengan SAW, Profile Matching, atau AHP memerlukan fungsi D03 tambahan. Verifikasi integritas dalam alur enkripsi dan perhitungan poin pelanggan diperlakukan sebagai kasus batas. Penilai perlu meninjau batas ini, terutama untuk studi yang melaporkan uji modifikasi ciphertext.

Peninjauan mencakup judul dan abstrak setiap dokumen, pencarian variasi istilah pada teks, dan pemeriksaan bagian metode atau hasil untuk kasus yang perlu ditelusuri. Tautan bukti menunjuk ke baris awal cuplikan teks hasil ekstraksi. Kolom keputusan manusia dapat diisi dengan Relevan atau Tidak relevan beserta rujukan tambahan bila diperlukan.

## Perhitungan ulang pada ranking tersimpan

Laporan lokal memakai top-10 dan ambang CSO 0,1. Hash qrels pada laporan cocok dengan qrels yang diperiksa. Tabel memakai ranking tetap dan fungsi metrik evaluator untuk mengisolasi pengaruh usulan label. [Laporan lokal](../processed/evaluation-dataset.json). [Evaluator](../../src/evaluate.py)

| Label | Tahap | TP@10 | Precision | Recall | F1 | F1 makro 10 kueri |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Saat ini | Initial | 3 | 0,3000 | 0,2308 | 0,2609 | 0,7448 |
| Saat ini | AR | 3 | 0,3000 | 0,2308 | 0,2609 | 0,7448 |
| Saat ini | AR + CSO | 4 | 0,4000 | 0,3077 | 0,3478 | 0,7236 |
| Usulan audit | Initial | 10 | 1,0000 | 0,3704 | 0,5405 | 0,7728 |
| Usulan audit | AR | 10 | 1,0000 | 0,3704 | 0,5405 | 0,7728 |
| Usulan audit | AR + CSO | 10 | 1,0000 | 0,3704 | 0,5405 | 0,7428 |

Dalam skenario audit, 2011520166 dan 2111501702 keluar dari top-10 sesudah ekspansi. Keduanya relevan berdasarkan bukti audit, begitu pula 1911502373 dan 2112501263 yang masuk menggantikannya. F1 D03 menjadi sama pada ketiga tahap. Secara makro, AR + CSO tetap di bawah Initial dan AR.

Artefak validasi lokal mencatat ambang terpilih 0,0, sedangkan laporan yang dipakai untuk audit menyimpan 0,1. Perhitungan di atas berlaku untuk ranking tersimpan pada 0,1. Setelah label disahkan, cocokkan konfigurasi dengan run yang hendak dilaporkan dan catat ambang beserta sumbernya. [Laporan validasi](../processed/validation.json)

## Lembar penilaian

| ID dokumen | Label saat ini | Usulan | Bukti dan alasan | Keputusan manusia |
| --- | --- | --- | --- | --- |
| 1911502373 | Relevan | Relevan | SVM diuji untuk klasifikasi sentimen tentang Makan Bergizi Gratis di X. [Teks, baris 67](../processed/1911502373-Full%20Text.txt#L67) | |
| 1911510152 | Tidak relevan | Tidak relevan | Studi mengimplementasikan situs penjualan, e-commerce, atau integrasi transaksi. [Teks, baris 59](../processed/1911510152-Full%20Text.txt#L59) | |
| 1911510392 | Tidak relevan | Tidak relevan | Studi mengimplementasikan situs penjualan, e-commerce, atau integrasi transaksi. [Teks, baris 58](../processed/1911510392-Full%20Text.txt#L58) | |
| 1911520201 | Tidak relevan | Tidak relevan | Studi menerapkan kriptografi atau steganografi untuk proteksi data. [Teks, baris 51](../processed/1911520201-Full%20Text.txt#L51) | |
| 1911530036 | Relevan | Relevan | Sensor kualitas udara dan alarm otomatis diuji melalui buzzer dan Telegram. [Teks, baris 125](../processed/1911530036-Full%20Text.txt#L125) | |
| 2011500192 | Tidak relevan | Tidak relevan | Studi menerapkan kriptografi atau steganografi untuk proteksi data. [Teks, baris 49](../processed/2011500192-Full%20Text.txt#L49) | |
| 2011500903 | Relevan | Relevan | KNN mengklasifikasikan jenis bencana pada data X dan diuji dengan beberapa pembagian data. [Teks, baris 62](../processed/2011500903-Full%20Text.txt#L62) | |
| 2011520075 | Tidak relevan | Tidak relevan | Studi menerapkan kriptografi atau steganografi untuk proteksi data. [Teks, baris 43](../processed/2011520075-Full%20Text.txt#L43) | |
| 2011520166 | Relevan | Relevan | YOLOv8 digunakan dan diuji untuk deteksi dan penghitungan kendaraan pada rekaman lalu lintas. [Teks, baris 3648](../processed/2011520166-Full%20Text.txt#L3648) | |
| 2011520273 | Tidak relevan | Tidak relevan | Studi menerapkan kriptografi atau steganografi untuk proteksi data. [Teks, baris 48](../processed/2011520273-Full%20Text.txt#L48) | |
| 2011530066 | Tidak relevan | Tidak relevan | Studi menerapkan kriptografi atau steganografi untuk proteksi data. [Teks, baris 166](../processed/2011530066-Full%20Text.txt#L166) | |
| 2012500050 | Tidak relevan | Tidak relevan | Studi mengimplementasikan situs penjualan, e-commerce, atau integrasi transaksi. [Teks, baris 47](../processed/2012500050-Full%20Text.txt#L47) | |
| 2012510034 | Tidak relevan | Tidak relevan | Studi mengimplementasikan CRM atau sistem layanan operasional. [Teks, baris 102](../processed/2012510034-Full%20Text.txt#L102) | |
| 2012510729 | Tidak relevan | Tidak relevan | Studi mengimplementasikan CRM atau sistem layanan operasional. [Teks, baris 44](../processed/2012510729-Full%20Text.txt#L44) | |
| 2111500076 | Tidak relevan | Tidak relevan | Studi menggunakan aturan asosiasi untuk analisis pola atau bundling. [Teks, baris 47](../processed/2111500076-Full%20Text.txt#L47) | |
| 2111500175 | Tidak relevan | Relevan | Multinomial Naive Bayes dan Logistic Regression dibandingkan pada 1.089 tweet tentang impor BBM. [Teks, baris 58](../processed/2111500175-Full%20Text.txt#L58) | |
| 2111500183 | Tidak relevan | Tidak relevan | AES-GCM mengautentikasi file yang disembunyikan dalam audio. Pemeriksaan tag berada dalam alur enkripsi dan ekstraksi. [Teks, baris 714](../processed/2111500183-Full%20Text.txt#L714) | |
| 2111500282 | Tidak relevan | Tidak relevan | Studi menerapkan kriptografi atau steganografi untuk proteksi data. [Teks, baris 95](../processed/2111500282-Full%20Text.txt#L95) | |
| 2111500324 | Tidak relevan | Relevan | Naive Bayes diuji pada tiga kelas sentimen dari 848 komentar YouTube tentang makan bergizi gratis. [Teks, baris 51](../processed/2111500324-Full%20Text.txt#L51) | |
| 2111500373 | Tidak relevan | Tidak relevan | Studi menerapkan kriptografi atau steganografi untuk proteksi data. [Teks, baris 50](../processed/2111500373-Full%20Text.txt#L50) | |
| 2111500399 | Tidak relevan | Relevan | Naive Bayes diuji pada tiga kelas sentimen tentang Makan Bergizi Gratis di X. [Teks, baris 58](../processed/2111500399-Full%20Text.txt#L58) | |
| 2111500407 | Tidak relevan | Relevan | Modul CIAM mendeteksi pola percobaan login dan melaporkan pengujian pemblokiran otomatis. [Teks, baris 2484](../processed/2111500407-Full%20Text.txt#L2484) | |
| 2111500423 | Tidak relevan | Relevan | Multinomial Naive Bayes diuji pada dua kelas sentimen ulasan Glints. [Teks, baris 58](../processed/2111500423-Full%20Text.txt#L58) | |
| 2111500571 | Tidak relevan | Tidak relevan | Studi menerapkan kriptografi atau steganografi untuk proteksi data. [Teks, baris 47](../processed/2111500571-Full%20Text.txt#L47) | |
| 2111500688 | Relevan | Relevan | Multinomial Naive Bayes diuji untuk klasifikasi tiga kategori berita CNN Indonesia. [Teks, baris 55](../processed/2111500688-Full%20Text.txt#L55) | |
| 2111500936 | Tidak relevan | Relevan | Multinomial Naive Bayes diuji pada sentimen cuitan tentang pemecatan Patrick Kluivert. [Teks, baris 108](../processed/2111500936-Full%20Text.txt#L108) | |
| 2111501140 | Tidak relevan | Relevan | Sistem web menguji Naive Bayes pada sentimen di X tentang akuisisi Warner Bros. oleh Netflix. [Teks, baris 99](../processed/2111501140-Full%20Text.txt#L99) | |
| 2111501173 | Tidak relevan | Relevan | Multinomial Naive Bayes diuji pada kelas sentimen ulasan Super App Polri. [Teks, baris 52](../processed/2111501173-Full%20Text.txt#L52) | |
| 2111501207 | Tidak relevan | Tidak relevan | Studi menerapkan kriptografi atau steganografi untuk proteksi data. [Teks, baris 48](../processed/2111501207-Full%20Text.txt#L48) | |
| 2111501611 | Tidak relevan | Relevan | Naive Bayes diuji pada tiga kelas sentimen tentang peralihan industri otomotif ke kendaraan listrik. [Teks, baris 57](../processed/2111501611-Full%20Text.txt#L57) | |
| 2111501702 | Tidak relevan | Relevan | Naive Bayes diuji pada sentimen Makan Bergizi Gratis di X dengan dan tanpa SMOTE. [Teks, baris 109](../processed/2111501702-Full%20Text.txt#L109) | |
| 2111501744 | Tidak relevan | Relevan | Naive Bayes diuji pada klasifikasi sentimen komentar YouTube tentang AI dan pekerjaan. [Teks, baris 53](../processed/2111501744-Full%20Text.txt#L53) | |
| 2111510018 | Tidak relevan | Tidak relevan | Studi menggunakan aturan asosiasi untuk analisis pola atau bundling. [Teks, baris 49](../processed/2111510018-Full%20Text.txt#L49) | |
| 2111510109 | Tidak relevan | Tidak relevan | Uji pemulihan berkas cadangan membandingkan hash file awal dan hasil pemulihan. [Teks, baris 91](../processed/2111510109-Full%20Text.txt#L91) | |
| 2111510125 | Tidak relevan | Tidak relevan | Studi menerapkan kriptografi atau steganografi untuk proteksi data. [Teks, baris 101](../processed/2111510125-Full%20Text.txt#L101) | |
| 2111510380 | Tidak relevan | Tidak relevan | Studi menerapkan kriptografi atau steganografi untuk proteksi data. [Teks, baris 47](../processed/2111510380-Full%20Text.txt#L47) | |
| 2111510448 | Tidak relevan | Tidak relevan | Studi menerapkan kriptografi atau steganografi untuk proteksi data. [Teks, baris 51](../processed/2111510448-Full%20Text.txt#L51) | |
| 2111510703 | Relevan | Relevan | Decision Tree dilatih dan diuji untuk mendeteksi akun bot di X. [Teks, baris 100](../processed/2111510703-Full%20Text.txt#L100) | |
| 2111530024 | Tidak relevan | Tidak relevan | Studi menerapkan kriptografi atau steganografi untuk proteksi data. [Teks, baris 112](../processed/2111530024-Full%20Text.txt#L112) | |
| 2111530073 | Tidak relevan | Tidak relevan | Studi menerapkan kriptografi atau steganografi untuk proteksi data. [Teks, baris 99](../processed/2111530073-Full%20Text.txt#L99) | |
| 2112500430 | Tidak relevan | Tidak relevan | Studi mengimplementasikan situs penjualan, e-commerce, atau integrasi transaksi. [Teks, baris 45](../processed/2112500430-Full%20Text.txt#L45) | |
| 2112500539 | Tidak relevan | Tidak relevan | Studi menggunakan aturan asosiasi untuk analisis pola atau bundling. [Teks, baris 100](../processed/2112500539-Full%20Text.txt#L100) | |
| 2112501107 | Tidak relevan | Tidak relevan | Studi mengimplementasikan CRM atau sistem layanan operasional. [Teks, baris 51](../processed/2112501107-ft.txt#L51) | |
| 2112501123 | Tidak relevan | Tidak relevan | Studi mengimplementasikan CRM atau sistem layanan operasional. [Teks, baris 44](../processed/2112501123-ft.txt#L44) | |
| 2112501131 | Tidak relevan | Tidak relevan | Studi menguji klasterisasi untuk segmentasi atau pemetaan pola. [Teks, baris 91](../processed/2112501131-ft.txt#L91) | |
| 2112501164 | Tidak relevan | Tidak relevan | Studi mengimplementasikan situs penjualan, e-commerce, atau integrasi transaksi. [Teks, baris 44](../processed/2112501164-Full%20Text.txt#L44) | |
| 2112501180 | Tidak relevan | Tidak relevan | Studi mengimplementasikan situs penjualan, e-commerce, atau integrasi transaksi. [Teks, baris 48](../processed/2112501180-Full%20Text.txt#L48) | |
| 2112501198 | Tidak relevan | Tidak relevan | Studi mengimplementasikan situs penjualan, e-commerce, atau integrasi transaksi. [Teks, baris 47](../processed/2112501198-ft.txt#L47) | |
| 2112501263 | Relevan | Relevan | C4.5 dan Random Forest diuji untuk klasifikasi depresi pada pelajar. [Teks, baris 106](../processed/2112501263-ft.txt#L106) | |
| 2112501321 | Relevan | Relevan | Naive Bayes dan Logistic Regression diuji untuk klasifikasi risiko penyakit jantung. [Teks, baris 117](../processed/2112501321-ft.txt#L117) | |
| 2112501339 | Tidak relevan | Tidak relevan | Studi mengelompokkan profil APT historis dan mengusulkan sistem deteksi untuk pengembangan lanjutan. [Teks, baris 330](../processed/2112501339-ft.txt#L330) | |
| 2112501370 | Tidak relevan | Tidak relevan | Studi menguji klasterisasi untuk segmentasi atau pemetaan pola. [Teks, baris 99](../processed/2112501370-ft.txt#L99) | |
| 2112501412 | Tidak relevan | Tidak relevan | Studi menguji klasterisasi untuk segmentasi atau pemetaan pola. [Teks, baris 97](../processed/2112501412-ft.txt#L97) | |
| 2112501461 | Tidak relevan | Tidak relevan | Studi mengimplementasikan situs penjualan, e-commerce, atau integrasi transaksi. [Teks, baris 84](../processed/2112501461-ft.txt#L84) | |
| 2112501487 | Tidak relevan | Tidak relevan | Studi mengimplementasikan situs penjualan, e-commerce, atau integrasi transaksi. [Teks, baris 48](../processed/2112501487-ft.txt#L48) | |
| 2112501560 | Tidak relevan | Tidak relevan | Studi menguji klasterisasi untuk segmentasi atau pemetaan pola. [Teks, baris 49](../processed/2112501560-ft.txt#L49) | |
| 2112510066 | Tidak relevan | Tidak relevan | Sistem pendukung keputusan memberi skor dan merangking alternatif. [Teks, baris 48](../processed/2112510066-Full%20Text.txt#L48) | |
| 2112510090 | Tidak relevan | Tidak relevan | Sistem pendukung keputusan memberi skor dan merangking alternatif. [Teks, baris 103](../processed/2112510090-ft.txt#L103) | |
| 2112510132 | Tidak relevan | Tidak relevan | Sistem pendukung keputusan memberi skor dan merangking alternatif. [Teks, baris 50](../processed/2112510132-ft.txt#L50) | |
| 2112510223 | Tidak relevan | Tidak relevan | Sistem pendukung keputusan memberi skor dan merangking alternatif. [Teks, baris 41](../processed/2112510223-ft.txt#L41) | |
| 2112510249 | Tidak relevan | Tidak relevan | Studi menguji klasterisasi untuk segmentasi atau pemetaan pola. [Teks, baris 43](../processed/2112510249-ft.txt#L43) | |
| 2112510280 | Tidak relevan | Tidak relevan | Sistem pendukung keputusan memberi skor dan merangking alternatif. [Teks, baris 51](../processed/2112510280-ft.txt#L51) | |
| 2112510298 | Tidak relevan | Tidak relevan | Sistem pendukung keputusan memberi skor dan merangking alternatif. [Teks, baris 45](../processed/2112510298-ft.txt#L45) | |
| 2112510330 | Tidak relevan | Tidak relevan | Sistem pendukung keputusan memberi skor dan merangking alternatif. [Teks, baris 39](../processed/2112510330-ft.txt#L39) | |
| 2112510421 | Tidak relevan | Tidak relevan | Sistem pendukung keputusan memberi skor dan merangking alternatif. [Teks, baris 105](../processed/2112510421-ft.txt#L105) | |
| 2112510470 | Tidak relevan | Tidak relevan | Studi mengimplementasikan CRM atau sistem layanan operasional. [Teks, baris 42](../processed/2112510470-Full%20Text.txt#L42) | |
| 2112510520 | Tidak relevan | Tidak relevan | Studi mengimplementasikan situs penjualan, e-commerce, atau integrasi transaksi. [Teks, baris 54](../processed/2112510520-ft.txt#L54) | |
| 2112510538 | Tidak relevan | Tidak relevan | Studi mengimplementasikan situs penjualan, e-commerce, atau integrasi transaksi. [Teks, baris 94](../processed/2112510538-Full%20Text.txt#L94) | |
| 2112520040 | Tidak relevan | Tidak relevan | Studi mengimplementasikan situs penjualan, e-commerce, atau integrasi transaksi. [Teks, baris 52](../processed/2112520040-ft.txt#L52) | |
| 2112520057 | Tidak relevan | Tidak relevan | Studi mengimplementasikan situs penjualan, e-commerce, atau integrasi transaksi. [Teks, baris 115](../processed/2112520057-ft.txt#L115) | |
| 2112520065 | Tidak relevan | Tidak relevan | Studi mengimplementasikan e-commerce CMS. Chatbot muncul dalam saran pengembangan. [Teks, baris 2911](../processed/2112520065-ft.txt#L2911) | |
| 2112530015 | Tidak relevan | Tidak relevan | CRM mencatat poin transaksi dan bertujuan mengenali pelanggan aktif. Bukti yang ditinjau belum menunjukkan pengujian fungsi klasifikasi pelanggan. [Teks, baris 4016](../processed/2112530015-ft.txt#L4016) | |
| 2112530064 | Tidak relevan | Tidak relevan | Studi mengimplementasikan situs penjualan, e-commerce, atau integrasi transaksi. [Teks, baris 51](../processed/2112530064-Full%20Text.txt#L51) | |
| 2112530080 | Tidak relevan | Tidak relevan | Sistem pendukung keputusan memberi skor dan merangking alternatif. [Teks, baris 52](../processed/2112530080-ft.txt#L52) | |
| 2211500141 | Relevan | Relevan | A* diimplementasikan dan diuji pada navigasi karakter lawan dalam gim. [Teks, baris 76](../processed/2211500141-Full%20Text.txt#L76) | |
| 2211500232 | Tidak relevan | Tidak relevan | Studi menguji klasterisasi untuk segmentasi atau pemetaan pola. [Teks, baris 47](../processed/2211500232-Full%20Text.txt#L47) | |
| 2211500331 | Tidak relevan | Relevan | Multinomial Naive Bayes diuji pada sentimen tentang kegagalan timnas lolos ke Piala Dunia. [Teks, baris 82](../processed/2211500331-Full%20Text.txt#L82) | |
| 2211500810 | Tidak relevan | Tidak relevan | Studi menguji penolakan ciphertext yang dimodifikasi dalam alur verifikasi integritas enkripsi. Cakupan D03 untuk fitur ini perlu dikonfirmasi penilai. [Teks, baris 62](../processed/2211500810-Full%20Text.txt#L62) | |
| 2211501073 | Tidak relevan | Relevan | Naive Bayes diuji pada 155 data uji tentang sentimen kebijakan bensin E10 di X. [Teks, baris 63](../processed/2211501073-Full%20Text.txt#L63) | |
| 2211501115 | Tidak relevan | Relevan | Sistem berbasis klasterisasi mendeteksi indikasi banjir dan divalidasi terhadap laporan BPBD. [Teks, baris 5567](../processed/2211501115-Full%20Text.txt#L5567) | |
| 2211501180 | Relevan | Relevan | Multinomial Naive Bayes dan KNN dibandingkan pada 43 kelas intent chatbot kampus. [Teks, baris 69](../processed/2211501180-Full%20Text.txt#L69) | |
| 2211501321 | Relevan | Relevan | Finite State Machine diimplementasikan dan diuji untuk perilaku karakter lawan dalam gim. [Teks, baris 52](../processed/2211501321-Full%20Text.txt#L52) | |
| 2211501362 | Relevan | Tidak relevan | NMF mengekstraksi tema komentar untuk ditampilkan di web. Studi membatasi ruang lingkup pada pemodelan topik. [Teks, baris 421](../processed/2211501362-Full%20Text.txt#L421) | |
| 2211501941 | Tidak relevan | Tidak relevan | Implementasi dan evaluasi berfokus pada klasterisasi penjualan K-Medoids. Bagian percobaan juga menyebut deteksi tren. [Teks, baris 3279](../processed/2211501941-Full%20Text.txt#L3279) | |
| 2211510413 | Tidak relevan | Tidak relevan | Studi menerapkan kriptografi atau steganografi untuk proteksi data. [Teks, baris 45](../processed/2211510413-Full%20Text.txt#L45) | |
| 2211510934 | Relevan | Relevan | Prototipe IoT mendeteksi keterisian slot parkir dengan sensor inframerah dan menguji hasilnya. [Teks, baris 63](../processed/2211510934-Full%20Text.txt#L63) | |
| 2212500041 | Tidak relevan | Tidak relevan | Studi mengimplementasikan situs penjualan, e-commerce, atau integrasi transaksi. [Teks, baris 88](../processed/2212500041-Full%20Text.txt#L88) | |
| 2212500181 | Tidak relevan | Tidak relevan | Studi mengimplementasikan situs penjualan, e-commerce, atau integrasi transaksi. [Teks, baris 41](../processed/2212500181-Full%20Text.txt#L41) | |
| 2212500512 | Tidak relevan | Tidak relevan | Studi mengimplementasikan CRM atau sistem layanan operasional. [Teks, baris 46](../processed/2212500512-Full%20Text.txt#L46) | |
| 2212500579 | Tidak relevan | Tidak relevan | Studi mengimplementasikan CRM atau sistem layanan operasional. [Teks, baris 44](../processed/2212500579-Full%20Text.txt#L44) | |
| 2212500827 | Tidak relevan | Tidak relevan | Studi mengimplementasikan CRM atau sistem layanan operasional. [Teks, baris 44](../processed/2212500827-Full%20Text.txt#L44) | |
| 2212500892 | Tidak relevan | Tidak relevan | Studi mengimplementasikan situs penjualan, e-commerce, atau integrasi transaksi. [Teks, baris 48](../processed/2212500892-Full%20Text.txt#L48) | |
| 2212501023 | Tidak relevan | Tidak relevan | Studi mengimplementasikan situs penjualan, e-commerce, atau integrasi transaksi. [Teks, baris 48](../processed/2212501023-Full%20Text.txt#L48) | |
| 2212501163 | Tidak relevan | Relevan | Empat algoritma, termasuk Naive Bayes dan SVM, diuji pada klasifikasi sentimen ulasan MyBluebird. [Teks, baris 58](../processed/2212501163-Full%20Text.txt#L58) | |
| 2212501353 | Tidak relevan | Tidak relevan | Studi mengimplementasikan situs penjualan, e-commerce, atau integrasi transaksi. [Teks, baris 43](../processed/2212501353-Full%20Text.txt#L43) | |
| 2212501510 | Tidak relevan | Tidak relevan | Studi mengimplementasikan situs penjualan, e-commerce, atau integrasi transaksi. [Teks, baris 48](../processed/2212501510-Full%20Text.txt#L48) | |
| 2212510206 | Tidak relevan | Tidak relevan | Studi mengimplementasikan CRM atau sistem layanan operasional. [Teks, baris 57](../processed/2212510206-Full%20Text.txt#L57) | |
| 2212510271 | Tidak relevan | Tidak relevan | Studi mengimplementasikan situs penjualan, e-commerce, atau integrasi transaksi. [Teks, baris 54](../processed/2212510271-Full%20Text.txt#L54) | |
| 2212510297 | Tidak relevan | Tidak relevan | Studi mengimplementasikan situs penjualan, e-commerce, atau integrasi transaksi. [Teks, baris 42](../processed/2212510297-ft.txt#L42) | |
| 2212510420 | Tidak relevan | Tidak relevan | Studi mengimplementasikan situs penjualan, e-commerce, atau integrasi transaksi. [Teks, baris 44](../processed/2212510420-ft.txt#L44) | |
