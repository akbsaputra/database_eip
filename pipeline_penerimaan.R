library(data.table)
library(tidyverse)
library(janitor)
library(lubridate)

kanwil_raw <- fread(
  input = "data/kanwil.csv",
  encoding = "UTF-8",
  sep = "auto",
  na.strings = c("", "NA", "-")
) %>% 
  clean_names()

kanwil_clean <- kanwil_raw %>%
  mutate(
    bulan = as.character(bulan),
    tahun = as.integer(substr(bulan, 1, 4)),
    bulan_awal = as.integer(substr(bulan, 5, 6)),
    bulan_akhir = as.integer(substr(bulan, 7, 8)),
    triwulan = case_when(
      bulan_akhir == 3  ~ 1L,
      bulan_akhir == 6  ~ 2L,
      bulan_akhir == 9  ~ 3L,
      bulan_akhir == 12 ~ 4L
    ) %>%
      factor(levels = 1:4, labels = c("Q1","Q2","Q3","Q4")),
    tanggal = make_date(year = tahun, month = bulan_awal, day = 1),
    kode_kanwil = substr(bulan, 9, 11),
    target = as.numeric(target),
    bruto = as.numeric(bruto),
    restitusi = as.numeric(spmkp),
    netto = as.numeric(netto),
    pencapaian = as.numeric(pencapaian)
  ) %>%
  select(
    kode_kanwil, kanwil, tahun, triwulan, tanggal,
    target, bruto, restitusi, netto, pencapaian
  )

head(kanwil_clean, 10)

dir.create("data/clean", showWarnings = FALSE)
write_csv(kanwil_clean, "data/clean/penerimaan.csv")
