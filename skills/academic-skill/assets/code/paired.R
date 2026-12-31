scores <- read.csv("scores.csv", stringsAsFactors = FALSE)
stopifnot(!anyNA(scores[c("person", "wave")]),
          !anyDuplicated(scores[c("person", "wave")]),
          all(scores$wave %in% c("before", "after")),
          is.numeric(scores$score) || all(is.na(scores$score)))

pre <- subset(scores, wave == "before", select = c(person, score))
post <- subset(scores, wave == "after", select = c(person, score))
pairs <- merge(pre, post, by = "person", all = TRUE, suffixes = c(".pre", ".post"))
change <- pairs$score.post - pairs$score.pre
n <- sum(!is.na(change))
print(data.frame(n_pairs = n, n_incomplete = nrow(pairs) - n,
                 mean_change = if (n > 0) mean(change, na.rm = TRUE) else NA_real_))
