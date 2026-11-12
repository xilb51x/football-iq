Floor hit rates W5..W7 MNF (harness CSVs)

| cat              | rule                             |   n |   hit |   ratio | W5      | W6      | W7early   | W7late   | W7MNF   |   round14 | check   |
|:-----------------|:---------------------------------|----:|------:|--------:|:--------|:--------|:----------|:---------|:--------|----------:|:--------|
| pass att         | k walk-forward tau 0.92          |  72 | 0.917 |   0.701 | 21/23   | 24/24   | 13/16     | 7/8      | 1/1     |     0.917 | OK      |
| completions      | k walk-forward tau 0.9           |  72 | 0.917 |   0.672 | 22/23   | 23/24   | 13/16     | 8/8      | 0/1     |     0.917 | OK      |
| pass yds         | k walk-forward tau 0.92          |  72 | 0.903 |   0.558 | 22/23   | 22/24   | 12/16     | 8/8      | 1/1     |     0.903 | OK      |
| pass TD          | published floor column (Poisson) |  47 | 0.936 |   0.378 | nan     | 20/22   | 16/16     | 7/8      | 1/1     |     0.936 | OK      |
| INT              | published floor column (Poisson) |  83 | 0.952 |   0.14  | 30/30   | 28/28   | 12/16     | 8/8      | 1/1     |     0.952 | OK      |
| rush att         | k walk-forward tau 0.92          | 104 | 0.923 |   0.448 | 32/37   | 31/33   | 23/24     | 9/9      | 1/1     |     0.923 | OK      |
| rush yds         | k walk-forward tau 0.75          | 124 | 0.774 |   0.473 | 34/44   | 32/39   | 22/31     | 7/9      | 1/1     |     0.774 | OK      |
| receptions       | Poisson tau 0.91                 | 472 | 0.881 |   0.388 | 139/158 | 142/158 | 89/102    | 39/44    | 7/10    |     0.881 | OK      |
| rec yds          | k walk-forward tau 0.8           | 387 | 0.809 |   0.379 | 98/123  | 114/132 | 66/88     | 28/35    | 7/9     |     0.809 | OK      |
| rush+rec yds     | k walk-forward tau 0.75          | 104 | 0.75  |   0.591 | 17/28   | 21/24   | 15/19     | 19/26    | 6/7     |     0.75  | OK      |
| team points      | k walk-forward tau 0.9           |  86 | 0.907 |   0.464 | 28/30   | 26/28   | 15/18     | 7/8      | 2/2     |     0.907 | OK      |
| team FGs         | published floor column (Poisson) |  54 | 0.87  |   0.45  | nan     | 23/26   | 14/18     | 8/8      | 2/2     |     0.87  | OK      |
| team sacks       | Poisson tau 0.85                 |  86 | 0.826 |   0.473 | 28/30   | 20/28   | 15/18     | 7/8      | 1/2     |     0.826 | OK      |
| team total yards | k walk-forward tau 0.96          |  86 | 0.977 |   0.58  | 29/30   | 28/28   | 18/18     | 7/8      | 2/2     |     0.977 | OK      |
