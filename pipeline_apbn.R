library(tidyverse)
library(readr)
library(zoo)

file_path <- "data/data_series.csv"

header_data <- read_csv(file_path, n_max = 2, col_names = FALSE, show_col_types = FALSE)

years_row <- header_data[1, ]
years_filled <- na.locf(unlist(years_row))
metrics_row <- unlist(header_data[2, ])
combined_headers <- paste(years_filled[-1], metrics_row[-1], sep = "_")
final_colnames <- c("nama", combined_headers)

data <- read_csv(file_path, skip = 2, col_names = final_colnames, show_col_types = FALSE)

data_long <- data %>%
  pivot_longer(
    cols = -nama,
    names_to = "year_metric",
    values_to = "value",
    values_drop_na = TRUE
  ) %>%
  separate(year_metric, into = c("tahun", "metric"), sep = "_", extra = "merge") %>%
  filter(str_detect(tahun, "^\\d{4}$")) %>%
  mutate(
    metric = str_replace(metric, "Capaian %", "Capaian"),
    value = str_replace_all(value, "\\.", ""),
    value = str_replace(value, ",", "."),
    value = as.numeric(value),
    date = as.Date(paste(tahun, 12, 31, sep = "-"))
  ) %>%
  select(nama, tahun, metric, value, date)

dir.create("data/clean", showWarnings = FALSE)
write_csv(data_long, "data/clean/apbn.csv")
