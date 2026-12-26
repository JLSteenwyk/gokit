"""Compare the optional average-linkage history to SciPy on untied test inputs."""

from itertools import combinations

import numpy as np
from benchlib import RESULTS, table
from scipy.cluster.hierarchy import linkage
from scipy.spatial.distance import squareform

from gokit.core.clustering import average_linkage


def main():
    rng = np.random.default_rng(7757)
    fields = ["studies", "replicate", "step", "left", "right", "size", "distance", "scipy_distance"]
    with table(RESULTS / "linkage.tsv", fields) as out:
        for n in (2, 3, 5, 12, 30):
            names = [f"set{i:03d}" for i in range(n)]
            for rep in range(20):
                scores = {(name, name): 1.0 for name in names}
                for a, b in combinations(names, 2):
                    scores[a, b] = scores[b, a] = float(rng.random())
                distance = np.array([[1 - scores[a, b] for b in names] for a in names])
                ref = linkage(squareform(distance), method="average")
                labels, merges = average_linkage(names[::-1], scores)
                if labels != names:
                    raise ValueError("Leaf order changed")
                for step, (own, row) in enumerate(zip(merges, ref, strict=True)):
                    a, b = sorted((own.left, own.right))
                    if (a, b, own.size) != (int(row[0]), int(row[1]), int(row[3])):
                        raise ValueError("Different merge")
                    if abs(own.distance - row[2]) > 1e-14:
                        raise ValueError("Different height")
                    out.writerow([n, rep, step, a, b, own.size, own.distance, float(row[2])])


if __name__ == "__main__":
    main()
