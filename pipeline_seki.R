# Memuat library yang diperlukan
library(tidyverse)
library(stringr)
library(zoo)

# Fungsi untuk memproses setiap file neraca pembayaran
process_file_R <- function(filepath, data_start_row) {
  
  # 1. Baca blok data yang relevan, perlakukan semua sebagai karakter untuk saat ini
  df <- read_csv(filepath, skip = data_start_row, col_names = FALSE, col_types = cols(.default = "c"))
  
  # 2. Ekstrak baris header
  h1 <- as.character(df[1, ])
  h2 <- as.character(df[2, ])
  
  # 3. Isi nilai tahun yang kosong (merged cells) menggunakan fill-forward
  h1_filled <- na.locf(h1)
  
  # 4. Ambil data aktual (semua baris setelah 2 baris header)
  data <- df[-c(1, 2), ]
  
  # 5. Temukan indeks kolom "KETERANGAN"
  keterangan_idx <- which(str_detect(h1, "KETERANGAN") | str_detect(h2, "KETERANGAN"))[1]
  
  # 6. Temukan indeks kolom tahunan (di mana header kedua adalah NA)
  annual_indices <- which(is.na(h2))
  
  # 7. Buat dataframe final
  # Mulai dengan kolom KETERANGAN
  final_df <- data.frame(KETERANGAN = data[[keterangan_idx]])
  
  # Tambahkan setiap kolom tahunan
  for (idx in annual_indices) {
    # Ambil nama tahun dari header pertama yang sudah diisi
    year_name <- str_extract(h1_filled[idx], "\\d{4}")
    # Pastikan itu adalah nama tahun yang valid sebelum menambahkannya
    if (!is.na(year_name)) {
      final_df[[year_name]] <- data[[idx]]
    }
  }
  
  # 8. Bersihkan dataframe
  final_df <- final_df %>%
    filter(!is.na(KETERANGAN) & str_trim(KETERANGAN) != "" & nchar(str_trim(KETERANGAN)) > 3)
  
  return(final_df)
}

# --- Proses kedua file menggunakan fungsi di atas ---
df1 <- process_file_R('data/TABEL5_1.xls - Th 2004-2010.csv', 9)
df2 <- process_file_R('data/TABEL5_1.xls - 5.1.csv', 4)

cat("Analisis dan ekstraksi data dari kedua file berhasil.\n")

# --- Gabungkan dan finalisasi data ---

# Hapus kolom 2010 dari df1 untuk menghindari duplikasi
if ("2010" %in% names(df1)) {
  df1 <- df1 %>% select(-`2010`)
}

# Gabungkan kedua dataframe (outer join)
df_merged <- full_join(df1, df2, by = "KETERANGAN") %>%
  # Bersihkan kolom KETERANGAN dari penomoran di awal
  mutate(KETERANGAN = str_replace(KETERANGAN, "^[IVXABC\\d\\.]+\\s*", "") %>% str_trim()) %>%
  # Hapus duplikat berdasarkan KETERANGAN yang sudah bersih
  distinct(KETERANGAN, .keep_all = TRUE) %>%
  # Ubah semua kolom data (yang dimulai dengan angka) menjadi numerik
  mutate(across(matches("^\\d{4}$"), as.numeric)) %>%
  # Hapus baris di mana semua nilai tahun adalah NA
  filter(if_any(matches("^\\d{4}$"), ~ !is.na(.)))


# Tampilkan pratinjau data gabungan
cat("\nBerikut adalah pratinjau data gabungan:\n")
print(head(df_merged))

# Simpan hasil akhir ke file CSV
output_filename <- "data_tahunan_gabungan_R.csv"
write_csv(df_merged, output_filename)

cat(paste("\nProses berhasil. Data gabungan disimpan di '", output_filename, "'\n", sep=""))