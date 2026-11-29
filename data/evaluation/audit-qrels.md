# Audit label relevansi kueri uji dan validasi

Peninjauan mencakup 100 tesis dan definisi 16 kueri. Audit struktur memeriksa seluruh 1.600 pasangan kueri–dokumen melalui representasi qrels. Audit isi memakai judul, abstrak, pencarian istilah di seluruh korpus, pembandingan kueri yang kriterianya beririsan, serta cuplikan metode dan hasil untuk kandidat yang meragukan. Daftar ini memprioritaskan pekerjaan penilai independen. Pasangan yang tidak muncul di daftar masih memerlukan penilaian manusia. [Definisi relevansi](AGENTS.md) · [Qrels uji](dataset-qrels.json) · [Qrels validasi](validation-qrels.json)

## Kasus dengan bukti langsung

| Kueri | Dokumen | Label sekarang | Bukti dan keputusan yang diusulkan |
| --- | --- | --- | --- |
| D01 | 2212501163 | Tidak relevan | Naive Bayes adalah satu dari empat algoritma yang diuji pada ulasan MyBluebird. Tambahkan. [Abstrak dan hasil](../processed/2212501163-Full%20Text.txt#L60) |
| D03, V06 | 13 tesis analisis sentimen | Tidak relevan | Seluruh anggota V01 atau D02 selain 1911502373 menjalankan classifier pada data penelitiannya. Tambahkan ke kedua kueri. Contohnya 2111500175 membandingkan Multinomial Naive Bayes dengan Logistic Regression dan melaporkan hasil uji. Semua ID, bukti per dokumen, serta label usulan tersedia pada lembar D03. [Contoh](../processed/2111500175-Full%20Text.txt#L58) · [Lembar D03](audit-d03.md#lembar-penilaian) |
| D03, V06 | 2111500407 | Tidak relevan | Modul CIAM mendeteksi pola percobaan login dan diuji dengan pemblokiran otomatis. Tambahkan ke kedua kueri. [Hasil pengujian](../processed/2111500407-Full%20Text.txt#L2484) |
| D03, V06 | 2211501115 | Tidak relevan | Klasterisasi dipakai untuk mendeteksi indikasi banjir, dengan TP, FP, dan FN terhadap laporan BPBD. Tambahkan ke kedua kueri. [Validasi deteksi](../processed/2211501115-Full%20Text.txt#L5567) |
| D03, V06 | 2211501362 | Relevan | NMF dipakai untuk menemukan dan memvisualisasikan topik. Usulkan penghapusan untuk kedua kueri jika pemodelan topik eksploratif berada di luar cakupan deteksi. Dokumen memenuhi D06 dan V05. [Batasan penelitian](../processed/2211501362-Full%20Text.txt#L415) |
| D06, V05 | 2212501163 | Tidak relevan | BERTopic dijalankan pada ulasan MyBluebird dan menghasilkan tema dominan. Tambahkan ke kedua kueri. [Abstrak dan hasil](../processed/2212501163-Full%20Text.txt#L65) |
| D08 | 2112501180 | Tidak relevan | Sistem penjualan menggunakan CMS WordPress, WooCommerce, dan fungsi pesanan yang diuji. Tambahkan. [Abstrak](../processed/2112501180-Full%20Text.txt#L64) |
| D08 | 2212510420 | Tidak relevan | Studi mengembangkan CMS backend berbasis Laravel dan mendokumentasikan antarmuka CMS administrator. Tambahkan jika CMS kustom termasuk dalam definisi D08 sebagaimana tertulis. [Abstrak](../processed/2212510420-ft.txt#L63) · [Implementasi](../processed/2212510420-ft.txt#L5227) |

## Kasus yang memerlukan keputusan cakupan atau bukti tambahan

| Kueri | Dokumen | Label sekarang | Bukti yang perlu ditelaah |
| --- | --- | --- | --- |
| D03, V06 | 2211500810, 2111500183, 2111510109 | Tidak relevan | HMAC diuji untuk menolak ciphertext termodifikasi. Dua studi lain menggunakan autentikasi AES-GCM atau membandingkan hash setelah pemulihan. Tetapkan apakah verifikasi integritas kriptografis termasuk sebagai detector. [Uji HMAC](../processed/2211500810-Full%20Text.txt#L62) · [Autentikasi AES-GCM](../processed/2111500183-Full%20Text.txt#L714) · [Uji pemulihan](../processed/2111510109-Full%20Text.txt#L91) |
| D03, V06 | 2112530015 | Tidak relevan | Sistem CRM memakai poin transaksi dan menyebut identifikasi pelanggan aktif. Periksa apakah ada aturan kelas yang diimplementasikan dan diuji. [Abstrak](../processed/2112530015-ft.txt#L104) · [Kesimpulan](../processed/2112530015-ft.txt#L4016) |
| D05, V04 | 1911510392 | Tidak relevan | Studi menerapkan JWT pada API. Periksa konsistensi batas antara penggunaan JWT untuk autentikasi dan implementasi proteksi kriptografis. Sebagai pembanding, 2111510448 secara eksplisit menambahkan enkripsi AES-256 ke JWT dan sudah relevan pada kedua kueri. [JWT](../processed/1911510392-Full%20Text.txt#L58) · [JWT dan AES](../processed/2111510448-Full%20Text.txt#L65) |
| D07 | 2112501123 | Tidak relevan | Laravel ada di kata kunci dan landasan teori. Abstrak menjelaskan fitur aplikasi CRM tanpa menyebut stack implementasinya. Penilai perlu mencocokkan metode, kode, atau bukti deployment sebelum menambahkan. [Abstrak](../processed/2112501123-ft.txt#L65) · [Teori](../processed/2112501123-ft.txt#L1000) |
| D07 | 2212500827 | Tidak relevan | Sumber mendefinisikan Laravel di landasan teori. Cari bukti penggunaan di bagian implementasi sebelum mempertimbangkan perubahan label. [Teori](../processed/2212500827-Full%20Text.txt#L979) |
| D09, V03 | 2112501180 serta 17 tesis D08 | Barnik relevan. Seluruh anggota D08 tidak relevan untuk D09 dan V03. | Barnik mengembangkan alur pesanan khusus di atas WordPress/WooCommerce. Tesis BML Comp juga membuat sistem dengan pembayaran, laporan, dan proses pesanan tetapi berada di luar kedua label penjualan. Tetapkan bobot kata *kustom* terhadap konfigurasi CMS, alur khusus, dan kode khusus, lalu tinjau seluruh kohor D08. [Barnik](../processed/2112501180-Full%20Text.txt#L64) · [BML Comp](../processed/2112500430-Full%20Text.txt#L52) · [Kohor D08](dataset-qrels.json) |
| D09, V03 | 2012510034 | D09 tidak relevan, V03 relevan | Prototipe layanan aqiqah mencakup pemesanan, pembayaran, dan pelacakan. V03 mencakup layanan operasional. D09 perlu keputusan apakah komponen transaksi studi memenuhi definisi penjualan web. [Kebutuhan sistem](../processed/2012510034-Full%20Text.txt#L1548) |
| D10 | 2112520057 | Tidak relevan | Laporan mendokumentasikan bundling pada bisnis berjalan dan konten promosi. Periksa kontribusi yang benar-benar dijalankan oleh studi sebelum memasukkannya sebagai implementasi strategi bundling. [Paket produk](../processed/2112520057-ft.txt#L2226) · [Promosi](../processed/2112520057-ft.txt#L3173) |
| V02 | 2012510034 | Tidak relevan | Daftar kebutuhan memuat artikel untuk SEO, sedangkan analisis SEO mendalam di luar batas penelitian. Kriteria V02 menerima desain konkret, sehingga penilai perlu memeriksa rancangan atau fitur artikel sebelum menilai. [Batasan](../processed/2012510034-Full%20Text.txt#L544) · [Kebutuhan](../processed/2012510034-Full%20Text.txt#L1548) |

## Catatan per kueri

| Kueri | Relevan sekarang | Catatan penyaringan |
| --- | ---: | --- |
| D01 | 15 | MyBluebird memenuhi syarat. Penyebutan Naive Bayes pada studi klasterisasi ginjal berada pada kajian pustaka. [Kajian pustaka](../processed/2112501560-ft.txt#L832) |
| D02 | 14 | Himpunan identik dengan V01. Penyaringan abstrak tidak menemukan kasus tambahan yang kuat. |
| D03 | 13 | Lembar D03 mencatat semua 100 dokumen dan mengusulkan 27 relevan. |
| D04 | 12 | Pemeriksaan contoh positif mengonfirmasi AES-256 pada inventaris. Penyebutan AES pada studi RSA, 3DES, dan Vigenère/RC4 muncul dalam perbandingan, rujukan, atau saran. [AES inventaris](../processed/2111510448-Full%20Text.txt#L65) · [Contoh saran](../processed/2111530024-Full%20Text.txt#L3228) |
| D05 | 19 | Himpunan identik dengan V04. Cakupan autentikasi berbasis JWT perlu penetapan. |
| D06 | 13 | Himpunan identik dengan V05. MyBluebird memenuhi syarat tema berbasis data. |
| D07 | 10 | Dua rujukan Laravel perlu verifikasi implementasi. 2112510470 sudah relevan dan secara eksplisit menyebut Laravel untuk aplikasi studi. [Implementasi](../processed/2112510470-Full%20Text.txt#L1335) |
| D08 | 17 | Barnik menyebut WordPress dan WooCommerce secara eksplisit. Golden Star mendokumentasikan CMS kustom. |
| D09 | 16 | Cakupan penjualan web di atas CMS dan layanan aqiqah memerlukan penetapan. |
| D10 | 11 | Periksa bundling di Olaif terhadap kontribusi penelitian. |
| V01 | 14 | Temuan D02 berlaku untuk dua kueri ini. |
| V02 | 22 | Telaah kasus aqiqah. Pada contoh positif, studi Solahart mendokumentasikan pengaturan Sitemap XML pada Google Search Console. [Implementasi](../processed/2012500050-Full%20Text.txt#L4035) |
| V03 | 17 | Label sama dengan D09 ditambah layanan aqiqah. Terapkan definisi *kustom* terhadap kohor CMS secara konsisten. |
| V04 | 19 | Temuan D05 berlaku pada kedua kueri berdasarkan kriteria yang tertulis. |
| V05 | 13 | Temuan D06 berlaku pada kedua kueri. |
| V06 | 22 | Mencakup seluruh label D03 saat ini ditambah sembilan tesis SPK. Terapkan kriteria classifier dan detector yang sama pada kasus yang tercatat untuk D03. |

## Prosedur pemeriksaan

Jalankan `python -m tools.audit_experiment` untuk memeriksa struktur qrels, hash, dan perpotongan himpunan. Untuk mengulang pemeriksaan isi, cari istilah seperti `Na[ïi]ve Bayes|BERTopic|Laravel|WooCommerce|bundling` dengan `rg -ni --no-ignore -g '*.txt' data/processed`, lalu buka metode atau hasil pada ID yang muncul. Penilai dapat memutuskan setiap pasangan berdasarkan bukti studi sebelum melihat ranking. Perselisihan tentang cakupan perlu diselesaikan dengan definisi yang berlaku sama di seluruh korpus.

Klasifikasi temuan ini adalah masalah data. Penambahan dokumen relevan mengubah penyebut recall dan FN walaupun dokumen tidak muncul di top-10. Perubahan label pada dokumen yang masuk atau keluar dari ranking turut mengubah TP dan precision. Dampak D03 pada ranking tersimpan dihitung dalam lembar terpisah. [Perhitungan D03](audit-d03.md#perhitungan-ulang-pada-ranking-tersimpan)
