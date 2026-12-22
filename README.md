# Forest loss across two Central African study areas

[Portfolio study](https://csinga.github.io/projects/loss/) · [Figure 1](https://csinga.github.io/media/loss-1.jpg) · [Figure 2](https://csinga.github.io/media/loss-2.jpg)

How much land surrounds a forest loss patch? Adding the buffers of neighboring patches can count a hectare several times. This workflow merges adjacent loss cells, applies a 10 ha threshold and measures the union around the retained patches.

## Original FACET analysis

I used forest change classes covering primary forest, secondary forest and wooded savanna. These are the figures recorded for the original study, before the public example was built.

| Study area | Total area (ha) | Loss patches of at least 10 ha |
| --- | ---: | ---: |
| AOI 1 | 11,254,680 | 2,511 |
| AOI 2 | 15,704,936.28 | 6,277 |

FACET stands for Forests of Central Africa Evaluated by Remote Sensing. The broader atlas work was collaborative. The public code here is my independent reconstruction. Restricted source rasters and boundaries are excluded.

## Reproduce a small example

Use a GDAL build with GEOS and NumPy support. The demonstration constructs two artificial grids in EPSG:6933.

```sh
conda env create -f environment.yml
conda activate forest-loss
python forest.py
python -m unittest -v
```

Open the two GeoPackages under `outputs/` in QGIS. Compare `summary.csv` with the [worked example](example-summary.csv). Each GeoPackage includes the filtered patches and the surrounding area at 200 m, 500 m, 1 km and 10 km. Choose a new output directory for each run.

## Use your own classified rasters

Clip each raster to its study boundary, mask excluded cells as NoData and use a suitable equal-area projection in meters. Check the source legend for the class codes. The numbers below are examples.

```sh
python forest.py basin_a.tif basin_b.tif --loss-codes 1 2 3 --minimum-ha 10 --output local/run01
```

The [pipeline](forest.py) treats side-connected loss pixels as one patch. Diagonals remain separate. It measures planar polygon areas, merges retained patches before buffering and subtracts their footprint. Each distance is cumulative and may extend beyond the input boundary. Do not add the four columns. The pipeline checks metric units, but the choice of an equal-area projection belongs to the analyst. Each input band must fit in memory.

Author · Cedric Singa
