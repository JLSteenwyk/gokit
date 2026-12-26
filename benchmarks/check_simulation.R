# Recalculate Tables S5 and S5b independently from raw study outcomes in base R.
args <- commandArgs(trailingOnly = TRUE)
raw <- read.delim(gzfile(args[1]), stringsAsFactors = FALSE)
summary <- read.delim(file.path(args[2], "S5_simulations.tsv"), stringsAsFactors = FALSE)
paired <- read.delim(file.path(args[2], "S5b_paired.tsv"), stringsAsFactors = FALSE)
stopifnot(nrow(raw) == 91000L, nrow(summary) == 19L, nrow(paired) == 4L)
matches <- function(actual, expected) {
    if (!isTRUE(all.equal(as.numeric(actual), as.numeric(expected), tolerance = 1e-12))) {
        stop("Recalculated value ", actual, " differs from ", expected)
    }
}
mcse <- function(x) sd(x) / sqrt(length(x))
by_design <- split(raw, paste(raw$scenario, raw$mode, sep = "_"))
stopifnot(length(by_design) == nrow(summary))
vectors <- list()
for (i in seq_len(nrow(summary))) {
    row <- summary[i, ]
    key <- paste(row$scenario, row$mode, sep = "_")
    x <- by_design[[key]]
    x <- x[order(x$replicate), ]
    stopifnot(identical(x$replicate, seq_len(row$replicates) - 1L))
    stopifnot(all(x$study == row$study), all(x$population == row$population))
    positives <- x$bh_fp + x$bh_tp
    events <- sum(positives > 0)
    stopifnot(events == row$events)
    # A score interval without continuity correction is the Wilson interval.
    limits <- prop.test(events, nrow(x), correct = FALSE)$conf.int
    matches(limits, c(row$ci_low, row$ci_high))
    measures <- list(
        any = as.integer(positives > 0),
        fdr = ifelse(positives > 0, x$bh_fp / positives, 0),
        raw_fpr = x$raw_fp / x$tested_null
    )
    if (all(x$signals > 0)) {
        measures$power <- x$bh_tp / x$signals
    } else {
        stopifnot(all(x$signals == 0), is.na(row$power), is.na(row$power_mcse))
    }
    for (name in names(measures)) {
        matches(mean(measures[[name]]), row[[name]])
        matches(mcse(measures[[name]]), row[[paste0(name, "_mcse")]])
    }
    vectors[[key]] <- measures
}
for (i in seq_len(nrow(paired))) {
    row <- paired[i, ]
    a <- vectors[[row$first]][[row$metric]]
    b <- vectors[[row$second]][[row$metric]]
    stopifnot(length(a) == row$replicates, length(a) == length(b))
    d <- a - b
    matches(mean(d), row$difference)
    matches(mcse(d), row$difference_mcse)
    stopifnot(sum(d > 0) == row$first_larger, sum(d == 0) == row$tie,
              sum(d < 0) == row$second_larger)
}
cat("R verified 19 sets of simulation outcomes and four paired contrasts.\n")
