# Independent base R calculations on identical 2 x 2 tables and p-value vectors.
args <- commandArgs(trailingOnly = TRUE)
tab <- read.delim(args[1])
p <- read.delim(args[2])
sink(args[3])
cat(R.version.string, "\n", sep = "")
for (i in seq_len(nrow(tab))) {
  m <- matrix(as.integer(tab[i, 1:4]), nrow = 2, byrow = TRUE)
  value <- fisher.test(m, alternative = as.character(tab$alternative[i]))$p.value
  cat(sprintf("%.17g\n", value))
}
for (group in unique(p$group)) {
  x <- p[p$group == group, ]
  for (method in c("BH","BY","holm","bonferroni","none")) {
    cat(sprintf("%.17g\n", p.adjust(x$p, method = method)), sep = "")
  }
}
sink()
