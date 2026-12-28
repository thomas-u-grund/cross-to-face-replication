# ============================================================
# PARALLEL OBITUARY IMAGE SCRAPER
# ============================================================
#
# Workflow:
#
# 1. Retrieve the current partner-publisher catalogue from:
#      https://www.trauer.de/partnerverlage
#
# 2. For each enabled publisher and calendar year:
#      - crawl paginated search-result pages;
#      - collect every "Zum Trauerfall" URL;
#      - save the detail-page catalogue.
#
# 3. Process detail pages in parallel:
#      - open each memorial/detail page;
#      - locate the linked full obituary image;
#      - exclude thumbnail URLs;
#      - download JPG/JPEG files;
#      - save logs after every batch.
#
# 4. Resume support:
#      - completed search years are not crawled again;
#      - completed detail pages are skipped;
#      - existing files are retained unless overwrite = TRUE.
#
# Console output is limited to:
#      - publisher status;
#      - year status;
#      - search-page status;
#      - parallel download-batch status.
# ============================================================


# ============================================================
# 0. Install and load packages
# ============================================================

required_packages <- c(
  "rvest",
  "xml2",
  "httr",
  "fs",
  "tibble",
  "readr",
  "dplyr",
  "stringr",
  "purrr",
  "future",
  "furrr",
  "digest"
)

missing_packages <- required_packages[
  !vapply(
    required_packages,
    requireNamespace,
    logical(1),
    quietly = TRUE
  )
]

if (length(missing_packages) > 0L) {
  install.packages(missing_packages)
}

library(rvest)
library(xml2)
library(httr)
library(fs)
library(tibble)
library(readr)
library(dplyr)
library(stringr)
library(purrr)
library(future)
library(furrr)
library(digest)


# ============================================================
# 1. Project configuration
# ============================================================

# Change this one line when moving the project.
project_dir <- Sys.getenv("PROJECT_ROOT", ".")

project_dir <- path_expand(project_dir)

if (!dir_exists(project_dir)) {
  stop(
    "Project directory does not exist:\n",
    project_dir,
    "\n\nCreate it first or change project_dir."
  )
}


# ------------------------------------------------------------
# Project folders
# ------------------------------------------------------------

scripts_dir <- file.path(
  project_dir,
  "scripts"
)

output_dir <- file.path(
  project_dir,
  "data"
)

config_dir <- file.path(
  output_dir,
  "config"
)

catalogue_dir <- file.path(
  output_dir,
  "catalogues"
)

logs_dir <- file.path(
  output_dir,
  "logs"
)

images_dir <- file.path(
  project_dir,
  "data",
  "images"
)

dir_create(
  scripts_dir,
  recurse = TRUE
)

dir_create(
  config_dir,
  recurse = TRUE
)

dir_create(
  catalogue_dir,
  recurse = TRUE
)

dir_create(
  logs_dir,
  recurse = TRUE
)

dir_create(
  images_dir,
  recurse = TRUE
)


# ------------------------------------------------------------
# Publisher source
# ------------------------------------------------------------

partner_page_url <- paste0(
  "https://www.trauer.de/",
  "partnerverlage"
)


# ------------------------------------------------------------
# Years
# ------------------------------------------------------------

first_year <- 2010L
last_year  <- 2025L


# ------------------------------------------------------------
# Parallelisation
# ------------------------------------------------------------

available_cores <- parallel::detectCores(
  logical = TRUE
)

number_of_workers <- min(
  8L,
  max(
    1L,
    available_cores - 1L
  )
)

download_batch_size <- 100L


# ------------------------------------------------------------
# Request delays
# ------------------------------------------------------------

detail_pause_min_seconds <- 0.30
detail_pause_max_seconds <- 0.80

image_pause_min_seconds <- 0.15
image_pause_max_seconds <- 0.40

search_page_pause_seconds <- 1

pause_between_years_seconds <- 2
pause_between_publishers_seconds <- 5


# ------------------------------------------------------------
# Search stopping rule
# ------------------------------------------------------------

stop_after_empty_pages <- 2L
maximum_pages_per_year <- 10000L


# ------------------------------------------------------------
# HTTP settings
# ------------------------------------------------------------

request_timeout_seconds <- 60

user_agent_text <- paste(
  "Mozilla/5.0",
  "(compatible; academic research scraper;",
  "contact: replace-with-your-email@example.com)"
)


# ------------------------------------------------------------
# Existing images
# ------------------------------------------------------------

overwrite_existing_images <- FALSE


# ------------------------------------------------------------
# Main output paths
# ------------------------------------------------------------

publisher_config_path <- file.path(
  config_dir,
  "publisher_configuration.csv"
)

overall_summary_path <- file.path(
  logs_dir,
  "overall_pipeline_summary.csv"
)


message("========================================")
message("Project configuration")
message("========================================")
message("Project:       ", project_dir)
message("Images:        ", images_dir)
message("Catalogues:    ", catalogue_dir)
message("Logs:          ", logs_dir)
message("Configuration: ", config_dir)
message("Workers:       ", number_of_workers)
message("Years:         ", first_year, "–", last_year)
message("========================================")


# ============================================================
# 2. Generic helper functions
# ============================================================

timestamp_now <- function() {
  
  format(
    Sys.time(),
    "%Y-%m-%d %H:%M:%S"
  )
}


normalise_website <- function(website) {
  
  website <- trimws(website)
  
  sub(
    "/+$",
    "",
    website
  )
}


safe_slug <- function(x) {
  
  x <- iconv(
    x,
    from = "",
    to = "ASCII//TRANSLIT"
  )
  
  x <- tolower(x)
  
  x <- gsub(
    "^https?://",
    "",
    x
  )
  
  x <- gsub(
    "[^a-z0-9]+",
    "_",
    x
  )
  
  gsub(
    "^_+|_+$",
    "",
    x
  )
}


safe_filename <- function(filename) {
  
  filename <- URLdecode(filename)
  
  filename <- gsub(
    '[<>:"/\\\\|?*]',
    "_",
    filename
  )
  
  filename <- trimws(filename)
  
  if (
    is.na(filename) ||
    !nzchar(filename)
  ) {
    
    filename <- paste0(
      "obituary_",
      digest(
        paste0(
          Sys.time(),
          runif(1)
        ),
        algo = "xxhash64"
      ),
      ".jpg"
    )
  }
  
  filename
}


random_pause <- function(
    minimum_seconds,
    maximum_seconds
) {
  
  if (
    is.na(minimum_seconds) ||
    is.na(maximum_seconds) ||
    maximum_seconds <= 0
  ) {
    return(invisible(NULL))
  }
  
  Sys.sleep(
    runif(
      1,
      min = max(
        0,
        minimum_seconds
      ),
      max = max(
        minimum_seconds,
        maximum_seconds
      )
    )
  )
  
  invisible(NULL)
}


get_response_safely <- function(
    url,
    user_agent_text,
    timeout_seconds = 60
) {
  
  tryCatch(
    GET(
      url,
      user_agent(
        user_agent_text
      ),
      timeout(
        timeout_seconds
      )
    ),
    error = function(e) e
  )
}


construct_search_url <- function(
    website,
    search_path,
    start_date,
    end_date
) {
  
  website <- normalise_website(
    website
  )
  
  search_path <- gsub(
    "^/+|/+$",
    "",
    search_path
  )
  
  start_date_text <- format(
    as.Date(start_date),
    "%d-%m-%Y"
  )
  
  end_date_text <- format(
    as.Date(end_date),
    "%d-%m-%Y"
  )
  
  resolved_path <- gsub(
    "\\{start_date\\}",
    start_date_text,
    search_path
  )
  
  resolved_path <- gsub(
    "\\{end_date\\}",
    end_date_text,
    resolved_path
  )
  
  paste0(
    website,
    "/",
    resolved_path
  )
}


construct_results_page_url <- function(
    base_search_url,
    page_number,
    page_path
) {
  
  if (page_number == 1L) {
    return(base_search_url)
  }
  
  resolved_page_path <- gsub(
    "\\{page\\}",
    as.character(page_number),
    page_path
  )
  
  resolved_page_path <- gsub(
    "^/+|/+$",
    "",
    resolved_page_path
  )
  
  paste0(
    base_search_url,
    "/",
    resolved_page_path
  )
}


write_csv_atomic <- function(
    data,
    destination
) {
  
  dir_create(
    path_dir(destination),
    recurse = TRUE
  )
  
  temporary_path <- paste0(
    destination,
    ".tmp"
  )
  
  write_csv(
    data,
    temporary_path,
    na = ""
  )
  
  if (file_exists(destination)) {
    file_delete(destination)
  }
  
  file_move(
    temporary_path,
    destination
  )
  
  invisible(destination)
}


read_existing_csv <- function(path) {
  
  if (!file_exists(path)) {
    return(tibble())
  }
  
  tryCatch(
    read_csv(
      path,
      show_col_types = FALSE,
      progress = FALSE
    ),
    error = function(e) {
      
      warning(
        "Could not read CSV: ",
        path,
        "\n",
        conditionMessage(e)
      )
      
      tibble()
    }
  )
}


# ============================================================
# 3. Retrieve partner publishers directly from trauer.de
# ============================================================

extract_publishers_from_web <- function(
    partner_page_url,
    output_csv,
    user_agent_text,
    timeout_seconds = 60,
    preserve_existing_configuration = TRUE
) {
  
  response <- get_response_safely(
    url = partner_page_url,
    user_agent_text = user_agent_text,
    timeout_seconds = timeout_seconds
  )
  
  if (inherits(response, "error")) {
    stop(
      "Could not retrieve the partner page: ",
      conditionMessage(response)
    )
  }
  
  http_status <- status_code(response)
  
  if (http_status != 200L) {
    stop(
      "Partner page returned HTTP ",
      http_status,
      ": ",
      partner_page_url
    )
  }
  
  html <- tryCatch(
    read_html(response),
    error = function(e) e
  )
  
  if (inherits(html, "error")) {
    stop(
      "Could not parse partner page: ",
      conditionMessage(html)
    )
  }
  
  
  # ----------------------------------------------------------
  # Preferred extraction from publisher cards
  # ----------------------------------------------------------
  
  partner_links <- html |>
    html_elements(
      "a.partner-card__link[href]"
    )
  
  if (length(partner_links) > 0L) {
    
    publisher_name <- partner_links |>
      html_text2() |>
      str_squish()
    
    website <- partner_links |>
      html_attr("href")
    
    company_name <- rep(
      NA_character_,
      length(website)
    )
    
  } else {
    
    # --------------------------------------------------------
    # Fallback: external links in the main content
    # --------------------------------------------------------
    
    all_links <- html |>
      html_elements(
        "main a[href]"
      )
    
    publisher_name <- all_links |>
      html_text2() |>
      str_squish()
    
    website <- all_links |>
      html_attr("href")
    
    keep <- (
      !is.na(website) &
        nzchar(website) &
        grepl(
          "^https?://",
          website,
          ignore.case = TRUE
        ) &
        !grepl(
          "^https?://(www\\.)?trauer\\.de",
          website,
          ignore.case = TRUE
        ) &
        nzchar(publisher_name)
    )
    
    publisher_name <- publisher_name[keep]
    website <- website[keep]
    
    company_name <- rep(
      NA_character_,
      length(website)
    )
  }
  
  
  live_publishers <- tibble(
    publisher_name = publisher_name,
    company_name = company_name,
    website = website
  ) |>
    filter(
      !is.na(website),
      nzchar(website)
    ) |>
    mutate(
      website = normalise_website(
        website
      ),
      publisher_name = if_else(
        is.na(publisher_name) |
          !nzchar(publisher_name),
        website,
        publisher_name
      ),
      company_name = na_if(
        company_name,
        ""
      ),
      publisher_id = safe_slug(
        website
      ),
      source_page = partner_page_url,
      extracted_at = timestamp_now()
    ) |>
    distinct(
      website,
      .keep_all = TRUE
    ) |>
    relocate(
      publisher_id,
      publisher_name,
      company_name,
      website
    )
  
  
  if (nrow(live_publishers) == 0L) {
    stop(
      "No partner publishers could be extracted. ",
      "The website structure may have changed."
    )
  }
  
  
  # ----------------------------------------------------------
  # Default portal configuration
  # ----------------------------------------------------------
  
  live_publishers <- live_publishers |>
    mutate(
      search_path = paste0(
        "traueranzeigen-suche/",
        "zeitraum-{start_date}-bis-{end_date}"
      ),
      page_path = "seite-{page}",
      detail_link_text = "Zum Trauerfall",
      image_selector = ".js-ie11-anzeigen img",
      image_link_selector = ".js-ie11-anzeigen a",
      image_alt_pattern = "Traueranzeige",
      image_url_pattern = "\\.jpe?g($|\\?)",
      exclude_image_pattern = paste(
        "THUMB",
        "PDF_THUMB",
        "thumbnail",
        "profil_",
        "trauervideos",
        sep = "|"
      ),
      enabled = FALSE,
      configuration_status = "needs_testing"
    )
  
  
  # ----------------------------------------------------------
  # Preserve manual settings from existing CSV
  # ----------------------------------------------------------
  
  if (
    preserve_existing_configuration &&
    file_exists(output_csv)
  ) {
    
    existing_configuration <- read_existing_csv(
      output_csv
    )
    
    manual_columns <- c(
      "website",
      "search_path",
      "page_path",
      "detail_link_text",
      "image_selector",
      "image_link_selector",
      "image_alt_pattern",
      "image_url_pattern",
      "exclude_image_pattern",
      "enabled",
      "configuration_status"
    )
    
    manual_columns <- intersect(
      manual_columns,
      names(existing_configuration)
    )
    
    if (
      "website" %in% manual_columns &&
      length(manual_columns) > 1L
    ) {
      
      existing_settings <- existing_configuration |>
        select(
          all_of(manual_columns)
        ) |>
        distinct(
          website,
          .keep_all = TRUE
        )
      
      live_publishers <- live_publishers |>
        left_join(
          existing_settings,
          by = "website",
          suffix = c(
            "",
            "_existing"
          )
        )
      
      configurable_fields <- setdiff(
        manual_columns,
        "website"
      )
      
      for (field in configurable_fields) {
        
        existing_field <- paste0(
          field,
          "_existing"
        )
        
        if (
          existing_field %in%
          names(live_publishers)
        ) {
          
          live_publishers[[field]] <- coalesce(
            live_publishers[[existing_field]],
            live_publishers[[field]]
          )
          
          live_publishers[[existing_field]] <- NULL
        }
      }
    }
  }
  
  
  # ----------------------------------------------------------
  # Hersfelder Zeitung is already tested
  # ----------------------------------------------------------
  
  live_publishers <- live_publishers |>
    mutate(
      enabled = website != "https://trauer.hersfelder-zeitung.de",
      
      configuration_status = case_when(
        website ==
          "https://trauer.hersfelder-zeitung.de" ~
          "completed",
        
        TRUE ~
          "enabled_untested"
      )
    ) |>
    arrange(
      publisher_name
    )
  
  write_csv_atomic(
    live_publishers,
    output_csv
  )
  
  
  message(
    sprintf(
      paste0(
        "Publisher catalogue updated | ",
        "%d publishers | %d enabled"
      ),
      nrow(live_publishers),
      sum(
        live_publishers$enabled,
        na.rm = TRUE
      )
    )
  )
  
  
  live_publishers
}


publisher_configuration <-
  extract_publishers_from_web(
    partner_page_url =
      partner_page_url,
    output_csv =
      publisher_config_path,
    user_agent_text =
      user_agent_text,
    timeout_seconds =
      request_timeout_seconds,
    preserve_existing_configuration =
      TRUE
  )


# ============================================================
# 4. Extract "Zum Trauerfall" links
# ============================================================

extract_detail_links <- function(
    html,
    page_url,
    detail_link_text = "Zum Trauerfall"
) {
  
  links <- html |>
    html_elements(
      "a[href]"
    )
  
  visible_text <- links |>
    html_text2() |>
    str_squish()
  
  href <- links |>
    html_attr("href")
  
  target_text <- str_to_lower(
    str_squish(
      detail_link_text
    )
  )
  
  keep <- (
    !is.na(href) &
      nzchar(href) &
      str_to_lower(visible_text) ==
      target_text
  )
  
  href[keep] |>
    url_absolute(page_url) |>
    unique()
}


# ============================================================
# 5. Crawl one publisher and year
# ============================================================

crawl_one_publisher_year <- function(
    publisher_row,
    year,
    stop_after_empty = 2L,
    max_pages = 10000L,
    page_pause_seconds = 1,
    user_agent_text,
    timeout_seconds = 60
) {
  
  year_start <- as.Date(
    paste0(
      year,
      "-01-01"
    )
  )
  
  year_end <- as.Date(
    paste0(
      year,
      "-12-31"
    )
  )
  
  
  publisher_catalogue_dir <- file.path(
    catalogue_dir,
    publisher_row$publisher_id[[1]]
  )
  
  year_catalogue_dir <- file.path(
    publisher_catalogue_dir,
    as.character(year)
  )
  
  dir_create(
    year_catalogue_dir,
    recurse = TRUE
  )
  
  
  detail_catalogue_path <- file.path(
    year_catalogue_dir,
    paste0(
      "detail_urls_",
      year,
      ".csv"
    )
  )
  
  page_log_path <- file.path(
    year_catalogue_dir,
    paste0(
      "search_page_log_",
      year,
      ".csv"
    )
  )
  
  
  base_search_url <- construct_search_url(
    website =
      publisher_row$website[[1]],
    search_path =
      publisher_row$search_path[[1]],
    start_date =
      year_start,
    end_date =
      year_end
  )
  
  
  existing_details <- read_existing_csv(
    detail_catalogue_path
  )
  
  existing_page_log <- read_existing_csv(
    page_log_path
  )
  
  
  # ----------------------------------------------------------
  # Skip completed search catalogue
  # ----------------------------------------------------------
  
  if (
    nrow(existing_page_log) > 0L &&
    any(
      existing_page_log$status %in%
      c(
        "finished_empty",
        "finished_404"
      ),
      na.rm = TRUE
    )
  ) {
    
    existing_count <- if (
      "detail_url" %in%
      names(existing_details)
    ) {
      n_distinct(
        existing_details$detail_url
      )
    } else {
      0L
    }
    
    message(
      sprintf(
        "%s | %d | search already complete | %d cases",
        publisher_row$publisher_id[[1]],
        year,
        existing_count
      )
    )
    
    return(
      list(
        detail_catalogue =
          existing_details,
        page_log =
          existing_page_log,
        base_search_url =
          base_search_url
      )
    )
  }
  
  
  first_page <- if (
    nrow(existing_page_log) == 0L
  ) {
    
    1L
    
  } else {
    
    max(
      existing_page_log$page,
      na.rm = TRUE
    ) + 1L
  }
  
  
  new_details <- tibble()
  new_page_log <- tibble()
  
  consecutive_empty <- 0L
  
  
  for (
    page_number in seq.int(
      from = first_page,
      to = max_pages
    )
  ) {
    
    page_started_at <- Sys.time()
    
    page_url <- construct_results_page_url(
      base_search_url =
        base_search_url,
      page_number =
        page_number,
      page_path =
        publisher_row$page_path[[1]]
    )
    
    
    response <- get_response_safely(
      url =
        page_url,
      user_agent_text =
        user_agent_text,
      timeout_seconds =
        timeout_seconds
    )
    
    
    # --------------------------------------------------------
    # Request error
    # --------------------------------------------------------
    
    if (inherits(response, "error")) {
      
      page_row <- tibble(
        publisher_id =
          publisher_row$publisher_id[[1]],
        publisher_name =
          publisher_row$publisher_name[[1]],
        website =
          publisher_row$website[[1]],
        year =
          year,
        timeframe_start =
          as.character(year_start),
        timeframe_end =
          as.character(year_end),
        search_url =
          base_search_url,
        page =
          page_number,
        page_url =
          page_url,
        http_status =
          NA_integer_,
        detail_links_found =
          NA_integer_,
        consecutive_empty_pages =
          consecutive_empty,
        status = paste0(
          "request_error: ",
          conditionMessage(response)
        ),
        checked_at =
          timestamp_now()
      )
      
      new_page_log <- bind_rows(
        new_page_log,
        page_row
      )
      
      write_csv_atomic(
        bind_rows(
          existing_page_log,
          new_page_log
        ),
        page_log_path
      )
      
      message(
        sprintf(
          "%s | %d | page %d | request error",
          publisher_row$publisher_id[[1]],
          year,
          page_number
        )
      )
      
      Sys.sleep(
        page_pause_seconds
      )
      
      next
    }
    
    
    http_status <- status_code(
      response
    )
    
    
    # --------------------------------------------------------
    # HTTP 404
    # --------------------------------------------------------
    
    if (http_status == 404L) {
      
      page_row <- tibble(
        publisher_id =
          publisher_row$publisher_id[[1]],
        publisher_name =
          publisher_row$publisher_name[[1]],
        website =
          publisher_row$website[[1]],
        year =
          year,
        timeframe_start =
          as.character(year_start),
        timeframe_end =
          as.character(year_end),
        search_url =
          base_search_url,
        page =
          page_number,
        page_url =
          page_url,
        http_status =
          http_status,
        detail_links_found =
          0L,
        consecutive_empty_pages =
          consecutive_empty,
        status =
          "finished_404",
        checked_at =
          timestamp_now()
      )
      
      new_page_log <- bind_rows(
        new_page_log,
        page_row
      )
      
      write_csv_atomic(
        bind_rows(
          existing_page_log,
          new_page_log
        ),
        page_log_path
      )
      
      message(
        sprintf(
          "%s | %d | page %d | HTTP 404 | search complete",
          publisher_row$publisher_id[[1]],
          year,
          page_number
        )
      )
      
      break
    }
    
    
    # --------------------------------------------------------
    # Other HTTP error
    # --------------------------------------------------------
    
    if (http_status != 200L) {
      
      page_row <- tibble(
        publisher_id =
          publisher_row$publisher_id[[1]],
        publisher_name =
          publisher_row$publisher_name[[1]],
        website =
          publisher_row$website[[1]],
        year =
          year,
        timeframe_start =
          as.character(year_start),
        timeframe_end =
          as.character(year_end),
        search_url =
          base_search_url,
        page =
          page_number,
        page_url =
          page_url,
        http_status =
          http_status,
        detail_links_found =
          NA_integer_,
        consecutive_empty_pages =
          consecutive_empty,
        status = paste0(
          "http_",
          http_status
        ),
        checked_at =
          timestamp_now()
      )
      
      new_page_log <- bind_rows(
        new_page_log,
        page_row
      )
      
      write_csv_atomic(
        bind_rows(
          existing_page_log,
          new_page_log
        ),
        page_log_path
      )
      
      message(
        sprintf(
          "%s | %d | page %d | HTTP %d",
          publisher_row$publisher_id[[1]],
          year,
          page_number,
          http_status
        )
      )
      
      Sys.sleep(
        page_pause_seconds
      )
      
      next
    }
    
    
    html <- tryCatch(
      read_html(response),
      error = function(e) e
    )
    
    
    if (inherits(html, "error")) {
      
      detail_urls <- character()
      page_status <- "parse_error"
      
    } else {
      
      detail_urls <- extract_detail_links(
        html =
          html,
        page_url =
          page_url,
        detail_link_text =
          publisher_row$detail_link_text[[1]]
      )
      
      page_status <- "success"
    }
    
    
    number_found <- length(
      detail_urls
    )
    
    
    if (number_found == 0L) {
      
      consecutive_empty <- consecutive_empty + 1L
      
    } else {
      
      consecutive_empty <- 0L
    }
    
    
    if (number_found > 0L) {
      
      detail_rows <- tibble(
        publisher_id =
          publisher_row$publisher_id[[1]],
        publisher_name =
          publisher_row$publisher_name[[1]],
        website =
          publisher_row$website[[1]],
        year =
          year,
        timeframe_start =
          as.character(year_start),
        timeframe_end =
          as.character(year_end),
        search_url =
          base_search_url,
        search_page =
          page_number,
        search_page_url =
          page_url,
        detail_url =
          detail_urls,
        discovered_at =
          timestamp_now()
      )
      
      
      new_details <- bind_rows(
        new_details,
        detail_rows
      ) |>
        distinct(
          detail_url,
          .keep_all = TRUE
        )
      
      
      write_csv_atomic(
        bind_rows(
          existing_details,
          new_details
        ) |>
          distinct(
            detail_url,
            .keep_all = TRUE
          ),
        detail_catalogue_path
      )
    }
    
    
    finished_empty <- (
      consecutive_empty >=
        stop_after_empty
    )
    
    
    if (finished_empty) {
      page_status <- "finished_empty"
    }
    
    
    page_duration <- as.numeric(
      difftime(
        Sys.time(),
        page_started_at,
        units = "secs"
      )
    )
    
    
    page_row <- tibble(
      publisher_id =
        publisher_row$publisher_id[[1]],
      publisher_name =
        publisher_row$publisher_name[[1]],
      website =
        publisher_row$website[[1]],
      year =
        year,
      timeframe_start =
        as.character(year_start),
      timeframe_end =
        as.character(year_end),
      search_url =
        base_search_url,
      page =
        page_number,
      page_url =
        page_url,
      http_status =
        http_status,
      detail_links_found =
        number_found,
      consecutive_empty_pages =
        consecutive_empty,
      status =
        page_status,
      checked_at =
        timestamp_now()
    )
    
    
    new_page_log <- bind_rows(
      new_page_log,
      page_row
    )
    
    
    write_csv_atomic(
      bind_rows(
        existing_page_log,
        new_page_log
      ),
      page_log_path
    )
    
    
    message(
      sprintf(
        paste0(
          "%s | %d | page %d | cases %d | ",
          "empty %d/%d | %.1fs"
        ),
        publisher_row$publisher_id[[1]],
        year,
        page_number,
        number_found,
        consecutive_empty,
        stop_after_empty,
        page_duration
      )
    )
    
    
    if (finished_empty) {
      break
    }
    
    
    Sys.sleep(
      page_pause_seconds
    )
  }
  
  
  combined_details <- bind_rows(
    existing_details,
    new_details
  )
  
  if (
    nrow(combined_details) > 0L &&
    "detail_url" %in%
    names(combined_details)
  ) {
    
    combined_details <- combined_details |>
      distinct(
        detail_url,
        .keep_all = TRUE
      )
  }
  
  
  combined_page_log <- bind_rows(
    existing_page_log,
    new_page_log
  )
  
  
  write_csv_atomic(
    combined_details,
    detail_catalogue_path
  )
  
  write_csv_atomic(
    combined_page_log,
    page_log_path
  )
  
  
  list(
    detail_catalogue =
      combined_details,
    page_log =
      combined_page_log,
    base_search_url =
      base_search_url
  )
}


# ============================================================
# 6. Extract only full-size obituary image URLs
# ============================================================

extract_full_obituary_image_urls <- function(
    detail_html,
    detail_url,
    image_selector,
    image_link_selector,
    image_alt_pattern,
    image_url_pattern,
    exclude_image_pattern
) {
  
  clean_urls <- function(urls) {
    
    urls <- urls[
      !is.na(urls) &
        nzchar(urls)
    ]
    
    if (length(urls) == 0L) {
      return(character())
    }
    
    
    urls <- url_absolute(
      urls,
      detail_url
    )
    
    urls <- unique(
      urls
    )
    
    
    urls <- urls[
      grepl(
        image_url_pattern,
        urls,
        ignore.case = TRUE,
        perl = TRUE
      )
    ]
    
    
    if (
      !is.na(exclude_image_pattern) &&
      nzchar(exclude_image_pattern)
    ) {
      
      urls <- urls[
        !grepl(
          exclude_image_pattern,
          urls,
          ignore.case = TRUE,
          perl = TRUE
        )
      ]
    }
    
    
    unique(urls)
  }
  
  
  extract_srcset_urls <- function(srcsets) {
    
    srcsets <- srcsets[
      !is.na(srcsets) &
        nzchar(srcsets)
    ]
    
    if (length(srcsets) == 0L) {
      return(character())
    }
    
    
    unlist(
      lapply(
        srcsets,
        function(srcset) {
          
          entries <- strsplit(
            srcset,
            ",",
            fixed = TRUE
          )[[1]]
          
          entries <- trimws(
            entries
          )
          
          sub(
            "\\s+.*$",
            "",
            entries
          )
        }
      ),
      use.names = FALSE
    )
  }
  
  
  # ----------------------------------------------------------
  # Preferred source: link around the obituary image
  # ----------------------------------------------------------
  
  linked_urls <- detail_html |>
    html_elements(
      image_link_selector
    ) |>
    html_attr("href") |>
    clean_urls()
  
  
  # Do not combine linked full-size images with img src values.
  if (length(linked_urls) > 0L) {
    return(linked_urls)
  }
  
  
  # ----------------------------------------------------------
  # Fallback: attributes inside obituary-image container
  # ----------------------------------------------------------
  
  selected_images <- detail_html |>
    html_elements(
      image_selector
    )
  
  
  selected_urls <- c(
    selected_images |>
      html_attr("data-original"),
    
    selected_images |>
      html_attr("data-full"),
    
    selected_images |>
      html_attr("data-src"),
    
    selected_images |>
      html_attr("srcset") |>
      extract_srcset_urls(),
    
    selected_images |>
      html_attr("src")
  ) |>
    clean_urls()
  
  
  if (length(selected_urls) > 0L) {
    return(selected_urls)
  }
  
  
  # ----------------------------------------------------------
  # Final fallback: alt text contains "Traueranzeige"
  # ----------------------------------------------------------
  
  all_images <- detail_html |>
    html_elements("img")
  
  all_alt <- all_images |>
    html_attr("alt")
  
  
  matching_images <- all_images[
    !is.na(all_alt) &
      grepl(
        image_alt_pattern,
        all_alt,
        ignore.case = TRUE,
        perl = TRUE
      )
  ]
  
  
  c(
    matching_images |>
      html_attr("data-original"),
    
    matching_images |>
      html_attr("data-full"),
    
    matching_images |>
      html_attr("data-src"),
    
    matching_images |>
      html_attr("srcset") |>
      extract_srcset_urls(),
    
    matching_images |>
      html_attr("src")
  ) |>
    clean_urls()
}


# ============================================================
# 7. Process one detail page in a parallel worker
# ============================================================

process_one_detail_page <- function(
    detail_row,
    publisher_row,
    image_output_dir,
    overwrite,
    user_agent_text,
    timeout_seconds,
    detail_pause_min,
    detail_pause_max,
    image_pause_min,
    image_pause_max
) {
  
  started_at <- Sys.time()
  
  detail_url <- detail_row$detail_url[[1]]
  
  
  base_log <- tibble(
    publisher_id =
      detail_row$publisher_id[[1]],
    publisher_name =
      detail_row$publisher_name[[1]],
    website =
      detail_row$website[[1]],
    year =
      detail_row$year[[1]],
    timeframe_start =
      detail_row$timeframe_start[[1]],
    timeframe_end =
      detail_row$timeframe_end[[1]],
    search_url =
      detail_row$search_url[[1]],
    search_page =
      detail_row$search_page[[1]],
    search_page_url =
      detail_row$search_page_url[[1]],
    detail_url =
      detail_url
  )
  
  
  random_pause(
    detail_pause_min,
    detail_pause_max
  )
  
  
  response <- get_response_safely(
    url =
      detail_url,
    user_agent_text =
      user_agent_text,
    timeout_seconds =
      timeout_seconds
  )
  
  
  if (inherits(response, "error")) {
    
    return(
      base_log |>
        mutate(
          detail_http_status =
            NA_integer_,
          image_url =
            NA_character_,
          filename =
            NA_character_,
          local_path =
            NA_character_,
          file_size_bytes =
            NA_real_,
          status = paste0(
            "detail_request_error: ",
            conditionMessage(response)
          ),
          processed_at =
            timestamp_now(),
          duration_seconds =
            as.numeric(
              difftime(
                Sys.time(),
                started_at,
                units = "secs"
              )
            )
        )
    )
  }
  
  
  detail_http_status <- status_code(
    response
  )
  
  
  if (detail_http_status != 200L) {
    
    return(
      base_log |>
        mutate(
          detail_http_status =
            detail_http_status,
          image_url =
            NA_character_,
          filename =
            NA_character_,
          local_path =
            NA_character_,
          file_size_bytes =
            NA_real_,
          status = paste0(
            "detail_http_",
            detail_http_status
          ),
          processed_at =
            timestamp_now(),
          duration_seconds =
            as.numeric(
              difftime(
                Sys.time(),
                started_at,
                units = "secs"
              )
            )
        )
    )
  }
  
  
  detail_html <- tryCatch(
    read_html(response),
    error = function(e) e
  )
  
  
  if (inherits(detail_html, "error")) {
    
    return(
      base_log |>
        mutate(
          detail_http_status =
            detail_http_status,
          image_url =
            NA_character_,
          filename =
            NA_character_,
          local_path =
            NA_character_,
          file_size_bytes =
            NA_real_,
          status =
            "detail_parse_error",
          processed_at =
            timestamp_now(),
          duration_seconds =
            as.numeric(
              difftime(
                Sys.time(),
                started_at,
                units = "secs"
              )
            )
        )
    )
  }
  
  
  image_urls <- extract_full_obituary_image_urls(
    detail_html =
      detail_html,
    detail_url =
      detail_url,
    image_selector =
      publisher_row$image_selector[[1]],
    image_link_selector =
      publisher_row$image_link_selector[[1]],
    image_alt_pattern =
      publisher_row$image_alt_pattern[[1]],
    image_url_pattern =
      publisher_row$image_url_pattern[[1]],
    exclude_image_pattern =
      publisher_row$exclude_image_pattern[[1]]
  )
  
  
  if (length(image_urls) == 0L) {
    
    return(
      base_log |>
        mutate(
          detail_http_status =
            detail_http_status,
          image_url =
            NA_character_,
          filename =
            NA_character_,
          local_path =
            NA_character_,
          file_size_bytes =
            NA_real_,
          status =
            "no_full_image_found",
          processed_at =
            timestamp_now(),
          duration_seconds =
            as.numeric(
              difftime(
                Sys.time(),
                started_at,
                units = "secs"
              )
            )
        )
    )
  }
  
  
  image_results <- vector(
    "list",
    length(image_urls)
  )
  
  
  for (image_index in seq_along(image_urls)) {
    
    image_url <- image_urls[[image_index]]
    
    original_filename <- basename(
      sub(
        "\\?.*$",
        "",
        image_url
      )
    )
    
    original_filename <- safe_filename(
      original_filename
    )
    
    
    # Prevent collisions between identical filenames.
    url_hash <- substr(
      digest(
        image_url,
        algo = "xxhash64"
      ),
      1,
      12
    )
    
    
    filename <- paste0(
      url_hash,
      "_",
      original_filename
    )
    
    
    destination <- file.path(
      image_output_dir,
      filename
    )
    
    
    if (
      file_exists(destination) &&
      !overwrite
    ) {
      
      existing_size <- tryCatch(
        as.numeric(
          file_info(destination)$size
        ),
        error = function(e) NA_real_
      )
      
      image_results[[image_index]] <-
        base_log |>
        mutate(
          detail_http_status =
            detail_http_status,
          image_url =
            image_url,
          filename =
            filename,
          local_path =
            path_abs(destination),
          file_size_bytes =
            existing_size,
          status =
            "already_exists",
          processed_at =
            timestamp_now(),
          duration_seconds =
            as.numeric(
              difftime(
                Sys.time(),
                started_at,
                units = "secs"
              )
            )
        )
      
      next
    }
    
    
    random_pause(
      image_pause_min,
      image_pause_max
    )
    
    
    image_response <- tryCatch(
      GET(
        image_url,
        user_agent(
          user_agent_text
        ),
        write_disk(
          destination,
          overwrite = overwrite
        ),
        timeout(
          timeout_seconds
        )
      ),
      error = function(e) e
    )
    
    
    successful_download <- (
      !inherits(image_response, "error") &&
        status_code(image_response) == 200L
    )
    
    
    if (successful_download) {
      
      downloaded_size <- tryCatch(
        as.numeric(
          file_info(destination)$size
        ),
        error = function(e) NA_real_
      )
      
      image_results[[image_index]] <-
        base_log |>
        mutate(
          detail_http_status =
            detail_http_status,
          image_url =
            image_url,
          filename =
            filename,
          local_path =
            path_abs(destination),
          file_size_bytes =
            downloaded_size,
          status =
            "downloaded",
          processed_at =
            timestamp_now(),
          duration_seconds =
            as.numeric(
              difftime(
                Sys.time(),
                started_at,
                units = "secs"
              )
            )
        )
      
    } else {
      
      if (file_exists(destination)) {
        file_delete(destination)
      }
      
      
      failure_status <- if (
        inherits(image_response, "error")
      ) {
        
        paste0(
          "image_request_error: ",
          conditionMessage(image_response)
        )
        
      } else {
        
        paste0(
          "image_http_",
          status_code(image_response)
        )
      }
      
      
      image_results[[image_index]] <-
        base_log |>
        mutate(
          detail_http_status =
            detail_http_status,
          image_url =
            image_url,
          filename =
            filename,
          local_path =
            path_abs(destination),
          file_size_bytes =
            NA_real_,
          status =
            failure_status,
          processed_at =
            timestamp_now(),
          duration_seconds =
            as.numeric(
              difftime(
                Sys.time(),
                started_at,
                units = "secs"
              )
            )
        )
    }
  }
  
  
  bind_rows(
    image_results
  )
}


# ============================================================
# 8. Identify completed detail URLs
# ============================================================

completed_detail_urls <- function(
    download_log
) {
  
  if (
    nrow(download_log) == 0L ||
    !"detail_url" %in%
    names(download_log)
  ) {
    return(character())
  }
  
  
  terminal_status_pattern <- paste(
    "^downloaded$",
    "^already_exists$",
    "^no_full_image_found$",
    "^detail_http_404$",
    sep = "|"
  )
  
  
  download_log |>
    group_by(
      detail_url
    ) |>
    summarise(
      completed = any(
        grepl(
          terminal_status_pattern,
          status,
          ignore.case = TRUE
        ),
        na.rm = TRUE
      ),
      .groups = "drop"
    ) |>
    filter(
      completed
    ) |>
    pull(
      detail_url
    )
}


# ============================================================
# 9. Download one publisher-year in parallel
# ============================================================

download_one_publisher_year_parallel <- function(
    publisher_row,
    year,
    workers,
    batch_size,
    overwrite,
    user_agent_text,
    timeout_seconds,
    detail_pause_min,
    detail_pause_max,
    image_pause_min,
    image_pause_max
) {
  
  year_catalogue_dir <- file.path(
    catalogue_dir,
    publisher_row$publisher_id[[1]],
    as.character(year)
  )
  
  detail_catalogue_path <- file.path(
    year_catalogue_dir,
    paste0(
      "detail_urls_",
      year,
      ".csv"
    )
  )
  
  
  year_image_dir <- file.path(
    images_dir,
    publisher_row$publisher_id[[1]],
    as.character(year)
  )
  
  dir_create(
    year_image_dir,
    recurse = TRUE
  )
  
  
  year_log_dir <- file.path(
    logs_dir,
    publisher_row$publisher_id[[1]],
    as.character(year)
  )
  
  dir_create(
    year_log_dir,
    recurse = TRUE
  )
  
  
  download_log_path <- file.path(
    year_log_dir,
    paste0(
      "download_log_",
      year,
      ".csv"
    )
  )
  
  progress_path <- file.path(
    year_log_dir,
    paste0(
      "download_progress_",
      year,
      ".csv"
    )
  )
  
  
  if (!file_exists(detail_catalogue_path)) {
    
    message(
      sprintf(
        "%s | %d | no detail catalogue",
        publisher_row$publisher_id[[1]],
        year
      )
    )
    
    return(NULL)
  }
  
  
  detail_catalogue <- read_existing_csv(
    detail_catalogue_path
  )
  
  
  if (
    nrow(detail_catalogue) == 0L ||
    !"detail_url" %in%
    names(detail_catalogue)
  ) {
    
    message(
      sprintf(
        "%s | %d | detail catalogue is empty",
        publisher_row$publisher_id[[1]],
        year
      )
    )
    
    return(tibble())
  }
  
  
  detail_catalogue <- detail_catalogue |>
    distinct(
      detail_url,
      .keep_all = TRUE
    )
  
  
  existing_download_log <- read_existing_csv(
    download_log_path
  )
  
  
  completed_urls <- completed_detail_urls(
    existing_download_log
  )
  
  
  remaining_details <- detail_catalogue |>
    filter(
      !detail_url %in%
        completed_urls
    )
  
  
  total_details <- nrow(
    detail_catalogue
  )
  
  remaining_count <- nrow(
    remaining_details
  )
  
  
  if (remaining_count == 0L) {
    
    message(
      sprintf(
        "%s | %d | downloads already complete | %d cases",
        publisher_row$publisher_id[[1]],
        year,
        total_details
      )
    )
    
    return(
      existing_download_log
    )
  }
  
  
  batch_ids <- ceiling(
    seq_len(remaining_count) /
      batch_size
  )
  
  detail_batches <- split(
    remaining_details,
    batch_ids
  )
  
  
  message(
    sprintf(
      paste0(
        "%s | %d | download starting | ",
        "%d remaining | %d workers | %d batches"
      ),
      publisher_row$publisher_id[[1]],
      year,
      remaining_count,
      workers,
      length(detail_batches)
    )
  )
  
  
  cumulative_log <- existing_download_log
  
  
  for (
    batch_number in seq_along(
      detail_batches
    )
  ) {
    
    batch_started_at <- Sys.time()
    
    current_batch <- detail_batches[[batch_number]]
    
    
    batch_rows <- split(
      current_batch,
      seq_len(
        nrow(current_batch)
      )
    )
    
    
    batch_results <- future_map(
      batch_rows,
      process_one_detail_page,
      
      publisher_row =
        publisher_row,
      
      image_output_dir =
        year_image_dir,
      
      overwrite =
        overwrite,
      
      user_agent_text =
        user_agent_text,
      
      timeout_seconds =
        timeout_seconds,
      
      detail_pause_min =
        detail_pause_min,
      
      detail_pause_max =
        detail_pause_max,
      
      image_pause_min =
        image_pause_min,
      
      image_pause_max =
        image_pause_max,
      
      .options = furrr_options(
        seed = TRUE,
        scheduling = Inf
      )
    ) |>
      bind_rows()
    
    
    cumulative_log <- bind_rows(
      cumulative_log,
      batch_results
    )
    
    
    if (
      nrow(cumulative_log) > 0L &&
      "processed_at" %in%
      names(cumulative_log)
    ) {
      
      cumulative_log <- cumulative_log |>
        arrange(
          processed_at
        )
    }
    
    
    if (
      nrow(cumulative_log) > 0L &&
      all(
        c(
          "detail_url",
          "image_url",
          "status"
        ) %in%
        names(cumulative_log)
      )
    ) {
      
      cumulative_log <- cumulative_log |>
        distinct(
          detail_url,
          image_url,
          status,
          .keep_all = TRUE
        )
    }
    
    
    write_csv_atomic(
      cumulative_log,
      download_log_path
    )
    
    
    completed_now <- completed_detail_urls(
      cumulative_log
    )
    
    
    completed_count <- length(
      completed_now
    )
    
    
    successful_images <- if (
      "status" %in%
      names(cumulative_log)
    ) {
      
      sum(
        cumulative_log$status %in%
          c(
            "downloaded",
            "already_exists"
          ),
        na.rm = TRUE
      )
      
    } else {
      
      0L
    }
    
    
    failure_count <- if (
      "status" %in%
      names(cumulative_log)
    ) {
      
      sum(
        grepl(
          "error|http_[^2]",
          cumulative_log$status,
          ignore.case = TRUE
        ),
        na.rm = TRUE
      )
      
    } else {
      
      0L
    }
    
    
    batch_duration <- as.numeric(
      difftime(
        Sys.time(),
        batch_started_at,
        units = "secs"
      )
    )
    
    
    progress_row <- tibble(
      publisher_id =
        publisher_row$publisher_id[[1]],
      publisher_name =
        publisher_row$publisher_name[[1]],
      website =
        publisher_row$website[[1]],
      year =
        year,
      total_detail_pages =
        total_details,
      completed_detail_pages =
        completed_count,
      remaining_detail_pages =
        max(
          0L,
          total_details -
            completed_count
        ),
      completion_percentage =
        round(
          100 *
            completed_count /
            max(
              1L,
              total_details
            ),
          2
        ),
      downloaded_or_existing_images =
        successful_images,
      failed_rows =
        failure_count,
      current_batch =
        batch_number,
      total_batches =
        length(detail_batches),
      workers =
        workers,
      image_output_directory =
        year_image_dir,
      last_updated_at =
        timestamp_now()
    )
    
    
    write_csv_atomic(
      progress_row,
      progress_path
    )
    
    
    message(
      sprintf(
        paste0(
          "%s | %d | batch %d/%d | cases %d/%d | ",
          "images %d | failures %d | %.1fs"
        ),
        publisher_row$publisher_id[[1]],
        year,
        batch_number,
        length(detail_batches),
        completed_count,
        total_details,
        successful_images,
        failure_count,
        batch_duration
      )
    )
  }
  
  
  cumulative_log
}


# ============================================================
# 10. Master pipeline
# ============================================================

run_obituary_pipeline <- function(
    publisher_configuration,
    first_year,
    last_year,
    workers = 8L,
    batch_size = 100L,
    crawl_search_pages = TRUE,
    download_images = TRUE
) {
  

  enabled_publishers <- publisher_configuration |>
    filter(
      enabled %in% TRUE,
      website != "https://trauer.hersfelder-zeitung.de"
    )
  
  
  if (nrow(enabled_publishers) == 0L) {
    stop(
      "No publishers are enabled in:\n",
      publisher_config_path
    )
  }
  
  
  plan(
    multisession,
    workers = workers
  )
  
  
  on.exit(
    plan(sequential),
    add = TRUE
  )
  
  
  overall_started_at <- Sys.time()
  
  # ----------------------------------------------------------
  # Read or initialise overall summary
  # ----------------------------------------------------------
  
  overall_summary <- read_existing_csv(
    overall_summary_path
  )
  
  required_summary_columns <- c(
    "publisher_id",
    "publisher_name",
    "website",
    "year",
    "detail_pages_found",
    "downloaded_or_existing_images",
    "crawl_status",
    "download_status",
    "started_at",
    "completed_at",
    "duration_minutes"
  )
  
  
  # If no usable previous summary exists, create an empty one
  if (
    nrow(overall_summary) == 0L ||
    !all(
      required_summary_columns %in%
      names(overall_summary)
    )
  ) {
    
    overall_summary <- tibble(
      publisher_id = character(),
      publisher_name = character(),
      website = character(),
      year = integer(),
      detail_pages_found = integer(),
      downloaded_or_existing_images = integer(),
      crawl_status = character(),
      download_status = character(),
      started_at = character(),
      completed_at = character(),
      duration_minutes = numeric()
    )
    
  } else {
    
    # Standardise column types so old CSVs and new rows
    # can always be combined safely
    overall_summary <- overall_summary |>
      mutate(
        publisher_id = as.character(publisher_id),
        publisher_name = as.character(publisher_name),
        website = as.character(website),
        
        year = as.integer(year),
        
        detail_pages_found =
          as.integer(detail_pages_found),
        
        downloaded_or_existing_images =
          as.integer(downloaded_or_existing_images),
        
        crawl_status =
          as.character(crawl_status),
        
        download_status =
          as.character(download_status),
        
        started_at =
          as.character(started_at),
        
        completed_at =
          as.character(completed_at),
        
        duration_minutes =
          as.numeric(duration_minutes)
      )
  }
  
  # ----------------------------------------------------------
  # Process publishers
  # ----------------------------------------------------------
  
  for (
    publisher_index in seq_len(
      nrow(enabled_publishers)
    )
  ) {
    
    publisher_row <- enabled_publishers[
      publisher_index,
      ,
      drop = FALSE
    ]
    
    
    current_publisher_id <-
      publisher_row$publisher_id[[1]]
    
    
    message(
      sprintf(
        "%s | publisher starting | %s",
        current_publisher_id,
        publisher_row$website[[1]]
      )
    )
    
    
    # --------------------------------------------------------
    # Process years
    # --------------------------------------------------------
    
    for (current_year in first_year:last_year) {
      
      year_started_at <- Sys.time()
      
      crawl_result <- NULL
      download_result <- NULL
      
      
      if (crawl_search_pages) {
        
        crawl_result <- tryCatch(
          crawl_one_publisher_year(
            publisher_row =
              publisher_row,
            year =
              current_year,
            stop_after_empty =
              stop_after_empty_pages,
            max_pages =
              maximum_pages_per_year,
            page_pause_seconds =
              search_page_pause_seconds,
            user_agent_text =
              user_agent_text,
            timeout_seconds =
              request_timeout_seconds
          ),
          error = function(e) e
        )
      }
      
      
      crawl_failed <- inherits(
        crawl_result,
        "error"
      )
      
      
      if (
        download_images &&
        !crawl_failed
      ) {
        
        download_result <- tryCatch(
          download_one_publisher_year_parallel(
            publisher_row =
              publisher_row,
            year =
              current_year,
            workers =
              workers,
            batch_size =
              batch_size,
            overwrite =
              overwrite_existing_images,
            user_agent_text =
              user_agent_text,
            timeout_seconds =
              request_timeout_seconds,
            detail_pause_min =
              detail_pause_min_seconds,
            detail_pause_max =
              detail_pause_max_seconds,
            image_pause_min =
              image_pause_min_seconds,
            image_pause_max =
              image_pause_max_seconds
          ),
          error = function(e) e
        )
      }
      
      
      year_completed_at <- Sys.time()
      
      
      # ------------------------------------------------------
      # Status values
      # ------------------------------------------------------
      
      crawl_status <- if (
        inherits(crawl_result, "error")
      ) {
        
        paste0(
          "error: ",
          conditionMessage(crawl_result)
        )
        
      } else if (is.null(crawl_result)) {
        
        "not_run"
        
      } else {
        
        "completed"
      }
      
      
      download_status <- if (
        inherits(download_result, "error")
      ) {
        
        paste0(
          "error: ",
          conditionMessage(download_result)
        )
        
      } else if (is.null(download_result)) {
        
        "not_run"
        
      } else {
        
        "completed"
      }
      
      
      # ------------------------------------------------------
      # Counts
      # ------------------------------------------------------
      
      detail_count <- if (
        !is.null(crawl_result) &&
        !inherits(crawl_result, "error") &&
        nrow(
          crawl_result$detail_catalogue
        ) > 0L &&
        "detail_url" %in%
        names(
          crawl_result$detail_catalogue
        )
      ) {
        
        n_distinct(
          crawl_result$detail_catalogue$detail_url
        )
        
      } else {
        
        0L
      }
      
      
      image_count <- if (
        !is.null(download_result) &&
        !inherits(download_result, "error") &&
        nrow(download_result) > 0L &&
        "status" %in%
        names(download_result)
      ) {
        
        sum(
          download_result$status %in%
            c(
              "downloaded",
              "already_exists"
            ),
          na.rm = TRUE
        )
        
      } else {
        
        0L
      }
      
      
      duration_minutes <- round(
        as.numeric(
          difftime(
            year_completed_at,
            year_started_at,
            units = "mins"
          )
        ),
        2
      )
      
      
      summary_row <- tibble(
        publisher_id =
          current_publisher_id,
        publisher_name =
          publisher_row$publisher_name[[1]],
        website =
          publisher_row$website[[1]],
        year =
          current_year,
        detail_pages_found =
          detail_count,
        downloaded_or_existing_images =
          image_count,
        crawl_status =
          crawl_status,
        download_status =
          download_status,
        started_at =
          format(
            year_started_at,
            "%Y-%m-%d %H:%M:%S"
          ),
        completed_at =
          format(
            year_completed_at,
            "%Y-%m-%d %H:%M:%S"
          ),
        duration_minutes =
          duration_minutes
      )
      
      
      # ------------------------------------------------------
      # Replace existing publisher-year record safely
      # ------------------------------------------------------
      
      overall_summary <- overall_summary |>
        filter(
          !(
            .data$publisher_id ==
              current_publisher_id &
              .data$year ==
              current_year
          )
        ) |>
        bind_rows(
          summary_row
        ) |>
        arrange(
          .data$publisher_id,
          .data$year
        )
      
      
      write_csv_atomic(
        overall_summary,
        overall_summary_path
      )
      
      
      message(
        sprintf(
          paste0(
            "%s | %d | year complete | cases %d | ",
            "images %d | %.1f min"
          ),
          current_publisher_id,
          current_year,
          detail_count,
          image_count,
          duration_minutes
        )
      )
      
      
      if (current_year < last_year) {
        Sys.sleep(
          pause_between_years_seconds
        )
      }
    }
    
    
    message(
      sprintf(
        "%s | publisher complete",
        current_publisher_id
      )
    )
    
    
    if (
      publisher_index <
      nrow(enabled_publishers)
    ) {
      
      Sys.sleep(
        pause_between_publishers_seconds
      )
    }
  }
  
  
  total_hours <- as.numeric(
    difftime(
      Sys.time(),
      overall_started_at,
      units = "hours"
    )
  )
  
  
  message(
    sprintf(
      paste0(
        "Pipeline complete | publishers %d | ",
        "years %d–%d | %.1f hours"
      ),
      nrow(enabled_publishers),
      first_year,
      last_year,
      total_hours
    )
  )
  
  
  invisible(
    overall_summary
  )
}


# ============================================================
# 11. Run pipeline
# ============================================================

results <- run_obituary_pipeline(
  publisher_configuration =
    publisher_configuration,
  
  first_year =
    first_year,
  
  last_year =
    last_year,
  
  workers =
    number_of_workers,
  
  batch_size =
    download_batch_size,
  
  crawl_search_pages =
    TRUE,
  
  download_images =
    TRUE
)