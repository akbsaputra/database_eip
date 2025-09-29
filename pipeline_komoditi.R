library(readxl)
library(dplyr)
library(tidyr)
library(lubridate)
library(janitor)
library(stringr)
library(purrr)

komoditi_raw <- read_excel("data/CMO-Historical-Data-Monthly.xlsx",
                           sheet = "Monthly Prices",
                           skip = 6,
                           col_types = "text",
                           na = c("", "NA", "-", "…", "...")) %>%
  clean_names()

names(komoditi_raw)[1] <- "tanggal"
glimpse(komoditi_raw)

komoditi_long <- komoditi_raw %>%
  pivot_longer(
    cols      = -tanggal,
    names_to  = "commodity",
    values_to = "value"
  ) %>%
  mutate(
    tanggal = if_else(
      str_detect(tanggal, "^\\d{4}M\\d{2}$"),
      ymd(str_replace(tanggal, "M", "-") %>% paste0("-01")),
      as_date(as.numeric(tanggal), origin = "1899-12-30")
    ),
    value = as.numeric(value)
  ) %>%
  arrange(commodity, tanggal)


dir.create("data/clean", showWarnings = FALSE)
write_csv(komoditi_long, "data/clean/komoditi.csv")
