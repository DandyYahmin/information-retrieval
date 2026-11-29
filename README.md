# ICETISI 2027

Workspace riset untuk implementasi query expansion dengan association rules dan ontologi.

Pencarian hibrida memakai SQLite untuk indeks kata kunci dan RDFLib untuk indeks semantik serta kueri SPARQL. PEBAHASA digunakan pada penyiapan korpus.

## Ekstraksi dataset dengan Docker

1. Jalankan Docker Desktop atau Docker Engine dengan Docker Compose.
2. Masukkan PDF dataset ke [`data/raw/`](data/raw/). Subfolder didukung.
3. Jalankan perintah berikut dari folder proyek.

   ```powershell
   docker compose run --build --rm preprocess
   ```

Hasil ekstraksi dan pembersihan spasi dasar disimpan sebagai `.txt` UTF-8 di [`data/processed/`](data/processed/). Misalnya, `data/raw/network/DOC001.pdf` menghasilkan `data/processed/network/DOC001.txt`. Jalankan ulang perintah untuk memperbarui hasil. PDF hasil pindai tanpa lapisan teks memerlukan OCR sebelum dapat diproses.

## Tokenisasi, penyaringan stopword, dan POS tagging

Setelah ekstraksi, jalankan perintah berikut untuk memproses dokumen berbahasa Indonesia.

```powershell
docker compose run --build --rm preprocess python -m src.preprocess --tag-only
```

PEBAHASA memecah teks menjadi kalimat. Dalam tiap kalimat, program mengganti angka, tanda baca, dan karakter nonhuruf lainnya dengan spasi, lalu memecah teks menjadi token. Stopword dicocokkan per token tanpa membedakan huruf besar dan kecil. Token yang lolos diberi tag oleh model HMM PEBAHASA.

Untuk setiap `.txt`, perintah menghasilkan file pendamping `.pos.tsv` di folder yang sama. Misalnya, `DOC001.txt` menghasilkan `DOC001.pos.tsv` dengan kolom `sentence`, `token`, dan `tag`. Nomor kalimat mengikuti urutan sebelum penyaringan dan bisa melompat jika semua token dalam satu kalimat dibuang.

Urutan tokenisasi, penghapusan stopword, dan POS tagging mengikuti Afuan dkk. Paper menyebut 910 stopword tanpa menerbitkan daftarnya. Project memakai daftar Stopwords ISO bahasa Indonesia dengan 736 entri yang dapat cocok sebagai token tunggal. Gunakan `--stopwords` dengan path yang dapat dibaca di dalam container untuk mengganti daftar bawaan. File pengganti harus berformat UTF-8 dengan satu kata per baris. [Sumber daftar dan perbedaan model](src/AGENTS.md)

Paper referensi ada di [`docs/`](docs/). Panduan tiap folder dan tahapan implementasi berikutnya tercantum di [`AGENTS.md`](AGENTS.md).

## Computer Science Ontology

Unduh dan verifikasi CSO v3.5 dari root proyek pada host.

```powershell
python -m tools.fetch_cso
```

Graf RDF N-Triples tersimpan di `data/ontology/CSO.3.5.nt` dan tersedia di Docker melalui mount hanya-baca. CSO menyediakan topik yang setara, lebih umum, dan lebih spesifik untuk calon ekspansi query. Label rilis ini berbahasa Inggris. Istilah Indonesia seperti `basis data` memerlukan pemetaan ke topik CSO seperti `database`. Lihat [panduan ontologi](data/ontology/AGENTS.md) untuk sumber, lisensi, dan relasi RDF yang dipakai.

Buka [peta CSO](data/ontology/CSO.3.5.html) di browser. Tarik peta dengan mouse atau jari. Klik `+` untuk membuka cabang, atau klik nama topik untuk memusatkan peta padanya. Tombol panah juga bisa menggeser peta, dan `Home` mengembalikan topik aktif ke tengah. Untuk membuat ulang peta dari file RDF lokal, jalankan `python -m tools.view_ontology` di host. Jika RDFLib belum tersedia, pasang dengan `python -m pip install rdflib`.

## Indeks dan pencarian hibrida

Setelah CSO, teks, dan POS sidecar tersedia, bangun indeks kata kunci dan semantik. Siapkan `data/evaluation/calibration-queries.tsv` dengan kolom `query_id` dan `query`. Pilih beberapa kueri pengembangan dengan cakupan kata kunci dan CSO. Pisahkan kueri ini dari kueri uji akhir.

```powershell
docker compose run --build --rm preprocess python -m src.retrieve index
docker compose run --rm preprocess python -m src.retrieve calibrate --queries data/evaluation/calibration-queries.tsv
docker compose run --rm preprocess python -m src.retrieve search "basis data" --top-k 10
```

Indeks dan hasil kalibrasi tersimpan di `data/processed/`. Jalankan kembali pengindeksan dan kalibrasi jika korpus, ontologi, daftar stopword, atau pemetaan istilah berubah. Gunakan `--aliases PATH` dan `--stopwords PATH` pada perintah `index` untuk konfigurasi khusus.

## Ekspansi aturan asosiasi dan CSO

```powershell
docker compose run --rm preprocess python -m src.association_rules "basis data" --output data/processed/hasil-ar.json
```

Untuk mendapatkan ambang Branch Similarity, siapkan TSV kueri validasi dan JSON penilaian relevansinya menggunakan format data evaluasi. Jalankan penyetelan dengan kueri validasi yang terpisah dari kueri uji akhir.

```powershell
docker compose run --rm preprocess python -m src.evaluate --tune-similarity --queries data/evaluation/validation-queries.tsv --qrels data/evaluation/validation-qrels.json --output data/processed/validation.json
```

Gunakan angka `selected_threshold` dari hasil validasi untuk menggantikan `TAU` pada perintah berikut.

```powershell
docker compose run --rm preprocess python -m src.ontology_expansion "basis data" --min-similarity TAU --output data/processed/hasil-ontologi.json
docker compose run --rm preprocess python -m src.evaluate --qrels data/evaluation/dataset-qrels.json --min-similarity TAU --output data/processed/evaluation-dataset.json
```

Evaluasi membandingkan tiga hasil pencarian per kueri dengan penilaian relevansi yang sama. Gunakan `--macro-average` jika perlu menyertakan rata-rata makro. Penilaian relevansi lokal masih bersifat awal. [Format data evaluasi](data/evaluation/AGENTS.md)
