# Audit eksperimen retrieval lokal

Audit memeriksa qrels, pembagian kueri, implementasi, dan keterlacakan hasil pada korpus 100 tesis. Prioritas pertama adalah penilaian manusia atas kandidat label di D01–D10 dan V01–V06. Validasi dan evaluasi akhir juga berbeda pada ambang CSO, indeks semantik, dan kalibrasi. Karena itu, hasil yang dapat direproduksi di bawah ini berstatus **eksperimen lokal dengan qrels sementara pada ambang 0,1**. [Audit qrels](../data/evaluation/audit-qrels.md) · [Diagnostik terperinci](../data/evaluation/experiment-diagnostics.json)

## 1 Audit qrels uji dan validasi

**Masalah data.** Struktur dan ID untuk seluruh 16 kueri lolos pemeriksaan. Bukti isi menunjukkan label yang hilang pada beberapa kueri, termasuk Naive Bayes untuk D01, pemodelan topik untuk D06 dan V05, dan WordPress untuk D08. D03 dan V06 sama-sama melewatkan 13 tesis classifier sentimen yang sudah memenuhi D02 dan V01. Definisi *kustom* juga memerlukan keputusan yang konsisten untuk D09 dan V03. Satu dokumen dapat memenuhi beberapa definisi.

Ulangi pemeriksaan dengan pencarian istilah dan rujukan metode atau hasil pada lembar qrels. Label yang hilang menambah FN jika dokumen berada di luar top-k. Apabila dokumen masuk top-k, labelnya turut mengubah TP, FP, dan precision. Pada ranking tersimpan, usulan audit D03 menyamakan F1 ketiga tahap menjadi 0,5405. [Daftar keputusan penilai dan bukti](../data/evaluation/audit-qrels.md) · [Perhitungan D03](../data/evaluation/audit-d03.md)

## 2 Pemisahan keluarga topik

**Keputusan metodologis.** Ketiga pasangan split memiliki nol irisan string setelah normalisasi. Validator membandingkan kueri evaluasi akhir dengan teks kalibrasi. Ia tidak membandingkan makna atau membandingkan kueri uji dengan kueri validasi. Dokumen yang sama memang dipakai untuk semua tahap, sesuai desain korpus. Risiko kebocoran berasal dari kebutuhan informasi dan label yang nyaris sama, terutama ketika V memengaruhi pemilihan ambang D. [Validator](../src/evaluate.py#L174) · [Perpotongan qrels](../data/evaluation/experiment-diagnostics.json)

| Keluarga topik | Kalibrasi terkait | Validasi | Uji | Bukti irisan V dan D |
| --- | --- | --- | --- | --- |
| Sentimen, klasifikasi, deteksi, dan sistem cerdas | C01, C02, C04, C05, C06 | V01, V06 | D01, D02, D03 | V01 dan D02 berbagi 14 dari 14 dokumen dalam gabungannya. Semua 13 label D03 ada di V06. |
| Kriptografi dan keamanan | C14 | V04 | D04, D05 | V04 dan D05 berbagi 19 dari 19. |
| Pola, klasterisasi, dan keputusan | C03, C10, C12 | V05, V06 | D06, D10 | V05 dan D06 berbagi 13 dari 13. V06 dan D10 berbagi sembilan dari 24. |
| Web, CMS, SEO, penjualan, dan layanan | C07, C08, C09, C11, C12, C13 | V02, V03 | D07, D08, D09 | Semua 17 label D08 ada di V02. V03 dan D09 berbagi 16 dari 17. |

Daftar ini memetakan hubungan luas dan jembatan topik. V06 menghubungkan klasifikasi ke sistem penunjang keputusan. C12 menghubungkan proses bisnis ke sistem transaksi. Hubungan C dengan D berupa risiko keterwakilan atau kemiripan topik. Kalibrasi C memakai skor tanpa qrels. Untuk evaluasi mendatang, tetapkan keluarga, terjemahan, dan kueri penghubung sebelum melihat hasil. Tempatkan kueri validasi dan uji pada keluarga yang terpisah atau kumpulkan keluarga tambahan untuk menjaga cukup banyak kueri. Tetapkan sampel kalibrasi dari data pengembangan dengan cakupan bahasa yang direncanakan. Audit ini tidak mengestimasi besarnya bias generalisasi. [Kueri kalibrasi](../data/evaluation/calibration-queries.tsv) · [Kueri validasi](../data/evaluation/validation-queries.tsv) · [Kueri uji](../data/evaluation/dataset-queries.tsv)

## 3 Cakupan kueri kalibrasi

**Keputusan metodologis.** Tiga belas dari 14 kueri kalibrasi berbahasa Inggris. Pada kueri uji, sebagian besar berbahasa Indonesia atau bercampur istilah teknis. Seluruh token berbeda yang lolos prapemrosesan untuk 30 kueri muncul di indeks keyword, termasuk token dengan IDF nol. Calon yang tidak ditemukan dihitung sebagai skor mentah nol pada 100 dokumen. Calon yang ditemukan dengan cosine nol juga dihitung. [Per kueri dan cabang](../data/evaluation/experiment-diagnostics.json)

| Split | Kueri yang memiliki topik terindeks | Skor nol keyword | Skor nol semantik |
| --- | ---: | ---: | ---: |
| Kalibrasi | 13 dari 14 | 43,36% | 81,79% |
| Validasi | 6 dari 6 | 17,50% | 65,17% |
| Uji | 9 dari 10 | 42,30% | 73,90% |

D02 dan V01 sama-sama mengenai sentimen dan sama-sama memiliki 78% skor semantik nol. Proporsi nol keyword berbeda, 77% dan 47%. C14 dan D07 tidak menghasilkan topik terindeks. Perbedaan agregat keyword kalibrasi–uji kecil pada ukuran ini. Variasi antarkueri dan perbedaan cabang semantik tetap tampak. Jalankan skrip diagnostik dan periksa `coverage` untuk token, topik, kandidat, dan proporsi nol per kueri. Angka ini bersifat deskriptif dan tidak dipakai untuk merancang kalibrasi baru.

## 4 Skor nol, ties, dan norma vektor nol

**Keputusan metodologis.** Pada kalibrasi yang cocok dengan indeks evaluasi, nol keyword dipetakan ke 0. Nol semantik dipetakan ke **0,009036**, sehingga pada bobot 0,5 kontribusinya menjadi **0,004518**. Nilai semantik ini konstan di seluruh hasil awal D07 dan urutannya ditentukan oleh skor keyword dan ID dokumen. Dalam kueri dengan kecocokan di kedua cabang, nilai dasar untuk dokumen tanpa kecocokan semantik dapat memengaruhi selisih skor.

Uji manual memakai empat nilai per cabang. Keyword `[0, 0.25, 0.75, 1]` dan semantik `[0, 0.5, 0.5, 1]` menghasilkan nilai gabungan terurut `[0, 0, 0.25, 0.5, 0.5, 0.75, 1, 1]`. Ketika skor sedikit di bawah 0,5, ECDF semantik berada pada 1/4 dan invers target mengembalikan 0. Tepat pada 0,5, ECDF berada pada 3/4 dan invers mengembalikan 0,75. Uji kandidat dengan norma dokumen nol dan kueri dengan norma nol mengembalikan cosine mentah nol. Hasil cocok dengan aturan ECDF kontinu dari kanan dan invers umum target. Memberi kontribusi nol setelah normalisasi memerlukan keputusan metodologis karena akan mengubah pemetaan yang dipakai. [Normalisasi dan cosine](../src/retrieve.py) · [Uji yang dapat diulang](../tools/audit_experiment.py)

## 5 Seed CSO untuk frasa panjang

**Keputusan metodologis.** Retrieval memakai pencocokan topik terpanjang, sedangkan ekspansi mengambil unigram dan bigram. Diagnostik `cso_trace` merinci frasa, seed, kandidat, relasi, skor Branch Similarity, dan alasan keputusan setiap kandidat D06, D08, dan D10. Hasil terpilih diuji kesamaannya dengan laporan tersimpan.

Untuk D08, frasa `content management system` cocok dengan URI lengkap saat retrieval. Seed `content management` menerima `knowledge_engineering` pada skor 0,8333. Seed unigram `system` juga cocok dengan label CSO yang telah dinormalisasi, termasuk `p2p_system`. Dari 65 pasangan seed–kandidat, 49 kandidat gugur karena tidak terindeks dan 16 diterima. Lima belas tambahan D08 berasal dari seed P2P. Empat dokumen relevan keluar dan hanya satu di antara penggantinya relevan, sehingga TP turun dari 10 menjadi 7 setelah ekspansi. D10 mengenali `sistem penunjang keputusan` sebagai `decision_support_systems`. Karena frasa itu terdiri dari tiga token dan setiap uni/bigram D10 tidak cocok sebagai seed, ekspansi mendapat nol kandidat. Menggunakan frasa panjang sebagai seed akan mengubah kontrak. [Pemilihan seed](../src/ontology_expansion.py#L19) · [Jejak kandidat](../data/evaluation/experiment-diagnostics.json)

## 6 URI ekuivalen dan bobot D06

**Keputusan metodologis.** D06 menerima 35 URI. Pemeriksaan hubungan CSO di antara URI tambahan menemukan enam kelompok terhubung yang mencakup varian aturan asosiasi, fuzzy c-means, frequent itemset, frequent pattern, k-means, serta nearest neighbor. Kelompok terakhir memuat `k-nearest_neighbor`, `k-nearest_neighbors`, `k_nearest_neighbor`, `knn`, dan `nearest_neighbors`. Ketiganya yang menyebut *k-nearest* berkontribusi pada keyword bersama *nearest neighbors*. Token `nearest` muncul empat kali pada label tambahan, dengan bobot akhir 0,6443. `neighbor` dan `neighbors` masing-masing muncul dua kali, dengan bobot 0,3575 dan 0,4592. `knn` berbobot 0,1855. Di cabang semantik setiap URI memiliki bobot sendiri. Nilai lima URI ini berturut-turut 2,1203, 2,6593, 2,1203, 2,0402, dan 3,9120.

Audit membentuk kelompok hanya dari hubungan ekuivalen yang dinyatakan dalam CSO di antara tambahan terpilih. Itu mempertahankan perbedaan preferensi CSO dan memungkinkan penelusuran setiap bobot. TF pembagi maksimum juga berubah. Sebagai contoh, bobot keyword `klasterisasi` turun dari 2,3026 menjadi 0,2093 walau frekuensinya tetap satu. Dampak kelompok tertentu pada F1 belum diisolasi. Penggabungan URI memerlukan aturan eksplisit untuk representasi cabang semantik dan label cabang keyword. [Bobot, relasi, dan kelompok `equivalence_d06`](../data/evaluation/experiment-diagnostics.json)

## 7 Jalur positif FP-Growth

**Keputusan metodologis untuk ambang eksperimen.** Uji positif kode lulus. Enam transaksi sintetis dibentuk dengan `sentence_items` sehingga `naive bayes` adalah satu item frasa. Pasangan `{naive bayes, sentimen}` muncul dua kali, `{naive bayes, berita}` sekali, `{sentimen}` sekali, dan `{berita}` dua kali. FP-Growth menemukan tiga singleton dengan count 3, serta pasangan `{naive bayes, sentimen}` dengan count 2 pada minsup 0,30. Aturan `naive bayes → sentimen` memiliki support 2/6 dan confidence 2/3. Aturan diterima pada minconf 0,60, ditolak pada 0,70, dan menambah `sentimen` satu kali. Uji integrasi memakai sidecar sintetis dan memverifikasi panggilan retrieval kedua menerima `sentimen` sebagai istilah tambahan. [Uji `toy_ar`](../tools/audit_experiment.py)

Pada replay seluruh kueri uji, D02 dan D06 masing-masing memiliki satu itemset singleton `data` dengan support 20,65% dan 23,26%. Delapan kueri lain tidak memiliki itemset frequent. Tidak ada aturan yang memenuhi kontrak antecedent dan consequent. AR menghasilkan ranking yang sama dengan Initial pada semua kueri. Klaim lama bahwa tidak ada itemset frequent tidak cocok dengan replay. [Diagnostik `support_and_replacements`](../data/evaluation/experiment-diagnostics.json)

## 8 Prapemrosesan istilah dan bagian dokumen

**Keputusan metodologis untuk tokenisasi dan cakupan dokumen. Masalah data untuk keterlacakan daftar stopword.** Pada indeks evaluasi, C, C++ dan C# menjadi C sebelum penyaringan, lalu hilang. B2B dan B2C menjadi pasangan huruf dan hilang. YOLOv5 dan YOLOv8 sama-sama menjadi `yolov`. SHA-256 dan SHA-512 sama-sama menjadi `sha` dan keliru cocok dengan URI `sha-1` serta `sha-3`. `content dan management system` menjadi sama dengan `content management system` setelah `dan` dihapus. Pencocokan frasa kehilangan informasi pemisah asli. [Tokenisasi](../src/preprocess.py#L65) · [Pencocokan frasa](../src/semantic_index.py#L32)

Pada sepuluh dokumen feedback D03, 974 transaksi mempertahankan `suhanah` dan `university` bersama, sedangkan 63 memuat penanda DOI dan `org`. Di 2111500688, judul daftar isi dan daftar pustaka tersaring, tetapi entri daftar dan referensi masih muncul sebagai token pada sidecar. Contoh bagian tersebut dapat ditelusuri lewat judul Flowchart Split Dataset dan referensi ber-DOI pada teks. Ini membuktikan bahwa bagian nonisi ikut membentuk transaksi dan dapat memengaruhi penyebut support. Dampak kuantitatif untuk menghapus bagian tersebut belum diukur. [Daftar isi](../data/processed/2111500688-Full%20Text.txt#L274) · [Bibliografi](../data/processed/2111500688-Full%20Text.txt#L5034) · [Penanda POS dan hitungan](../data/evaluation/experiment-diagnostics.json)

Indeks memuat seluruh stopword dari berkas yang dilacak Git ditambah 157 entri. Tambahannya mencakup `c`, `perpustakaan`, `budi`, `luhur`, `daftar`, `isi`, dan `pustaka`. Skrip memeriksa selisih himpunan dan menyimpan daftar tambahan. Dengan demikian, instruksi membangun ulang hanya dari `data/stopwords-id.txt` akan memakai leksikon yang berbeda. [Stopword yang dilacak](../data/stopwords-id.txt) · [Selisih himpunan](../data/evaluation/experiment-diagnostics.json)

## 9 Pasangan tuning dan evaluasi akhir

**Masalah data untuk pasangan artefak. Keputusan metodologis untuk antarmuka evaluasi.** Tuning tersimpan memilih **0,0**. Semua kueri evaluasi akhir mencatat **0,1**. Indeks semantik dan kalibrasi juga berbeda. Hash SQLite dan CSO sama. Parameter feedback, top-k, minsup, minconf, bobot fusion, batas itemset, dan batas topik sama. Pemilihan berdasarkan Branch Similarity berlaku di kedua laporan. [Validasi tersimpan](../data/processed/validation.json) · [Evaluasi tersimpan](../data/processed/evaluation-dataset.json)

| Artefak atau parameter | Validasi | Evaluasi |
| --- | --- | --- |
| Ambang CSO | 0,0 | 0,1 |
| SHA-256 indeks semantik, 12 karakter awal | `0660e98fbf9d` | `22c355c25d35` |
| SHA-256 kalibrasi, 12 karakter awal | `7ca0beee52f9` | `a87cfa2d26bd` |
| SHA-256 indeks keyword, 12 karakter awal | `0ed3d0871993` | `0ed3d0871993` |
| SHA-256 CSO, 12 karakter awal | `95dd78e0263b` | `95dd78e0263b` |

Ulangi perbandingan dengan `input_hashes`, `validation_parameters`, dan `evaluation_parameters` dari skrip diagnostik. Evaluator menerima angka eksplisit dan memvalidasi bahwa kalibrasi sesuai dengan indeks yang dipakai untuk retrieval. Ia tidak membaca laporan tuning. Angka 0,1 tidak dapat diklaim berasal dari artefak validasi lokal ini. Jika alur resmi perlu kaitan yang dapat ditegakkan, tambahkan opsi terpisah untuk memuat laporan tuning dan memverifikasi hash serta parameter. Keputusan tersebut terpisah dari audit ini. [CLI dan provenance yang dicatat](../src/evaluate.py#L174)

## 10 Hitungan manual dan batas metrik

**Keputusan metodologis yang terdokumentasi.** Uji manual dan evaluator menghasilkan angka yang sama. Precision memakai jumlah dokumen unik yang dikembalikan, meskipun kurang dari k. Ranking normal dibangun dari kandidat unik. Jika input metrik berisi ID duplikat, konversi ke himpunan mengabaikan pengulangan dan tidak mengambil pengganti di luar top-k.

| Kasus | Hasil | Relevan | TP | FP | FN | Precision | Recall | F1 |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Hasil kosong | ∅ | A | 0 | 0 | 1 | 0 | 0 | 0 |
| Relevansi kosong | B | ∅ | 0 | 1 | 0 | 0 | 0 | 0 |
| Keduanya kosong | ∅ | ∅ | 0 | 0 | 0 | 0 | 0 | 0 |
| Kurang dari 10 | A, B | A, C, D | 1 | 1 | 2 | 0,5 | 1/3 | 0,4 |
| ID duplikat | A, A, B | A, C | 1 | 1 | 1 | 0,5 | 0,5 | 0,5 |

Skrip memeriksa ulang setiap metrik dari daftar ID tersimpan dan menghitung makro sebagai rata-rata metrik per kueri tanpa pembobotan berdasarkan jumlah dokumen. Ketiga tahap cocok dengan hasil tersimpan. [Implementasi evaluator](../src/evaluate.py#L67) · [Uji dan makro](../data/evaluation/experiment-diagnostics.json)

## 11 Rancangan pembanding retrieval

**Keputusan metodologis.** Gunakan kueri asli, snapshot indeks yang sama, qrels yang sudah ditinjau, top-10, dan pemutus seri ID dokumen untuk ketiga kondisi awal.

| Kondisi | Kandidat | Skor untuk pengurutan |
| --- | --- | --- |
| Keyword-only | Kandidat SQL dari bobot token kueri | Cosine keyword mentah |
| Semantic-only | Kandidat SPARQL dari bobot URI kueri | Cosine semantik mentah |
| Hybrid Initial | Gabungan kandidat SQL dan SPARQL | CombSUM terkalibrasi dengan bobot yang dibekukan |

Kedua baseline satu cabang bisa dibuat dari `HybridSearch.raw_scores(query)` dengan mengurutkan map cabang masing-masing. Uji bahwa dokumen eksklusif cabang lain tidak muncul dan laporkan jumlah hasil apabila kurang dari 10, termasuk jika cabang semantik kosong. Memberi bobot hybrid 0 atau 1 masih memakai kandidat gabungan dan dapat mengisi ranking dengan hasil dari cabang lain. Raw cosine mempertahankan urutan cabang sebelum normalisasi ECDF yang dapat menambah ties.

Bandingkan ketiga kondisi tanpa ekspansi untuk menilai fusion. Untuk menilai AR gunakan Initial vs AR. Untuk menilai tambahan CSO gunakan AR vs AR + CSO pada ambang yang berasal dari validasi yang cocok. Jika kemudian membandingkan pengaruh fusion setelah ekspansi, tahan string, label dan URI ekspansi tetap sama untuk ketiga ranker agar perubahan feedback tidak ikut terukur. Laporkan P, R, F1, dan jumlah hasil per kueri, dengan makro sebagai ringkasan. Rancangan ini belum menghasilkan skor baseline. [Kandidat dan skor yang tersedia](../src/retrieve.py#L197)

## 12 Ringkasan angka untuk naskah

**Masalah data untuk diagnostik historis dan provenance.** Pada snapshot evaluasi, eksekusi ulang dengan kode saat audit menghasilkan kembali semua ranking, tambahan istilah, aturan, dan metrik. Satu-satunya perbedaan di setiap objek kueri ialah jumlah transaksi. Laporan menyimpan 3.957–7.036 transaksi, sedangkan replay menghitung 8.917–13.817 dengan multiplicity. Angka tersimpan juga berbeda dari hitungan transaksi unik pada replay. Versi pembuat laporan awal dan asal perbedaan ini tidak tercatat. Pakai hitungan replay untuk diagnostik AR dan tandai qrels sebagai sementara.

| Tahap | Precision makro | Recall makro | F1 makro |
| --- | ---: | ---: | ---: |
| Initial | 0,8900 | 0,6500 | 0,7448 |
| AR | 0,8900 | 0,6500 | 0,7448 |
| AR + CSO | 0,8600 | 0,6338 | 0,7236 |

D03 memperoleh TP 3 → 4 dan F1 0,2609 → 0,3478. D08 memperoleh TP 10 → 7 dan D09 memperoleh 9 → 8. Angka 4 → 5 untuk D03 tidak cocok dengan snapshot lokal ini. Untuk tabel per kueri gunakan `paper_rows`. Untuk penjelasan peralihan hasil gunakan `support_and_replacements`, yang mencatat ID masuk/keluar dan status relevansinya berdasarkan label sekarang. Angka untuk skenario perbaikan label D03 tersedia pada lembar D03 dan memiliki status usulan. Naskah kerja yang memuat Tabel II, Tabel III, dan Bagian V-C tidak ditemukan di workspace ini. [Diagnostik dan sumber angka](../data/evaluation/experiment-diagnostics.json) · [Audit D03](../data/evaluation/audit-d03.md)

Snapshot memakai 100 dokumen, top-10, 10 dokumen feedback, minsup 0,20, minconf 0,10, bobot semantik 0,50, tanpa batas ukuran itemset atau jumlah topik, dan CSO v3.5 berambang 0,1. Pereproduksi memerlukan POS sidecar, dua indeks, dan kalibrasi yang cocok. Diagnostik menyimpan hash qrels, kueri, ontologi, kalibrasi, indeks, kode sumber yang dipakai saat audit, dan snapshot korpus POS. Kosakata `aliases-id-local.tsv` cocok dengan kosakata di indeks ketika dibangun memakai stopword yang disimpan indeks. HEAD saat audit adalah `4e3790ead57e74301c2428e47e6c3f0d6348f7cd`. [Bukti provenance](../data/evaluation/experiment-diagnostics.json)

### Reproduksi

Jalankan dari root dengan Python 3.12 dan RDFLib 7.1.4. Simpan replay dengan nama baru agar hasil tersimpan dapat dibandingkan.

```powershell
python -m tools.audit_experiment
python -m src.evaluate --queries data/evaluation/dataset-queries.tsv --qrels data/evaluation/dataset-qrels.json --min-similarity 0.1 --macro-average --output data/processed/evaluation-audit-replay.json
```

Bandingkan `queries` dan `macro_average` antara replay dan laporan tersimpan. Gunakan `saved_transactions`, `transactions`, dan `distinct_transactions` untuk menelusuri perbedaan diagnostik. Skrip juga memeriksa hash input dan mengulang uji manual normalisasi, AR, serta metrik.

### Pemisahan tindak lanjut

Audit menemukan masalah data dan dokumentasi serta pilihan metodologis yang berdampak pada interpretasi. Uji yang dijalankan tidak mengonfirmasi bug pada perhitungan ECDF, FP-Growth, atau metrik. Penilaian label, definisi keluarga topik, aturan seed dan ekuivalensi, perlakuan bagian dokumen, dan baseline merupakan keputusan eksperimen. Setelah penelaahan label dan pembagian, tuning dan evaluasi resmi perlu memakai pasangan artefak yang cocok. Audit memakai input dan parameter yang sudah tersimpan.
