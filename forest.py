"""Polygonize disturbance classes and compare dissolved buffer footprints."""
import argparse
import csv
from pathlib import Path

import numpy as np
from osgeo import gdal, ogr, osr

gdal.UseExceptions()
ogr.UseExceptions()
DISTANCES = (200, 500, 1000, 10000)


def example(site):
    """Two synthetic 100 m grids in a metric equal-area CRS."""
    values = np.zeros((64, 72), dtype=np.int16)
    values[9:13, 10:13] = 1
    values[26:28, 30:35] = 2
    values[30:33, 31:36] = 3
    values[15:18, 14:17] = 2
    if site == 2:
        values[30:31, 31:33] = 0
        values[44:52, 65:70] = 1
    ds = gdal.GetDriverByName("MEM").Create("", 72, 64, 1, gdal.GDT_Int16)
    crs = osr.SpatialReference()
    crs.ImportFromEPSG(6933)
    ds.SetProjection(crs.ExportToWkt())
    ds.SetGeoTransform((site * 60000, 100, 0, 0, 0, -100))
    ds.GetRasterBand(1).WriteArray(values)
    return ds


def patches(ds, codes, minimum):
    srs = ds.GetSpatialRef()
    if not srs or not srs.IsProjected() or abs(srs.GetLinearUnits()-1) > 1e-8:
        raise ValueError("Use a projected equal-area grid in meters")
    if not codes or not np.isfinite(minimum) or minimum < 0:
        raise ValueError("Provide loss codes and a nonnegative minimum area")
    band = ds.GetRasterBand(1)
    keep = np.isin(band.ReadAsArray(), codes) & (band.GetMaskBand().ReadAsArray() != 0)
    mask = gdal.GetDriverByName("MEM").Create("", ds.RasterXSize, ds.RasterYSize, 1, gdal.GDT_Byte)
    mask.SetGeoTransform(ds.GetGeoTransform(can_return_null=False))
    mask.SetProjection(ds.GetProjection())
    binary = mask.GetRasterBand(1)
    binary.WriteArray(keep.astype("uint8"))
    temp = ogr.GetDriverByName("Memory").CreateDataSource("")
    layer = temp.CreateLayer("patches", srs, ogr.wkbPolygon)
    gdal.Polygonize(binary, binary, layer, -1, [])
    features = [f.GetGeometryRef().Clone() for f in layer]
    return [g for g in features if g.GetArea() >= minimum*10000]


def dissolve(polygons):
    group = ogr.Geometry(ogr.wkbMultiPolygon)
    for geom in polygons:
        group.AddGeometry(geom)
    return group.UnionCascaded()


def add_layer(db, name, crs, items):
    layer = db.CreateLayer(name, crs, ogr.wkbMultiPolygon)
    layer.CreateField(ogr.FieldDefn("area_ha", ogr.OFTReal))
    for geom in items:
        feature = ogr.Feature(layer.GetLayerDefn())
        feature.SetGeometry(ogr.ForceToMultiPolygon(geom.Clone()))
        feature.SetField("area_ha", geom.GetArea()/10000)
        layer.CreateFeature(feature)


def process(ds, output, codes, minimum):
    if output.exists():
        raise FileExistsError(f"Choose a fresh destination for {output}")
    selected = patches(ds, codes, minimum)
    db = ogr.GetDriverByName("GPKG").CreateDataSource(str(output))
    crs = ds.GetSpatialRef()
    add_layer(db, "loss", crs, selected)
    core = dissolve(selected) if selected else None
    area = core.GetArea() if core else 0
    stats = {"site": output.stem, "patches": len(selected), "loss_ha": round(area/10000, 3)}
    for meters in DISTANCES:
        # One dissolved footprint for each distance prevents overlapping buffers from adding twice.
        outer = core.Buffer(meters, 32) if core else None
        halo = outer.Difference(core) if core else None
        add_layer(db, f"surroundings_{meters}m", crs, [halo] if halo else [])
        stats[f"outside_{meters}m_ha"] = round(halo.GetArea()/10000, 3) if halo else 0
    db = None
    return stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rasters", nargs="*", type=Path)
    parser.add_argument("--loss-codes", nargs="+", type=int)
    parser.add_argument("--minimum-ha", type=float, default=10)
    parser.add_argument("--output", type=Path, default=Path("outputs"))
    args = parser.parse_args()
    if args.rasters and not args.loss_codes:
        parser.error("Supply --loss-codes from the source classification legend")
    args.output.mkdir(parents=True, exist_ok=True)
    pairs = ((p.stem, gdal.Open(str(p))) for p in args.rasters) if args.rasters else (
        (f"demo_{i}", example(i)) for i in (1, 2))
    rows = [process(ds, args.output/(name+".gpkg"), args.loss_codes or [1,2,3],
                    args.minimum_ha) for name, ds in pairs]
    with (args.output/"summary.csv").open("x", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(args.output/"summary.csv")


if __name__ == "__main__":
    main()
