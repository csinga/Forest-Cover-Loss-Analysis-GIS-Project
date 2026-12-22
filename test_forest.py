import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from osgeo import ogr
from forest import example, patches, process


class ForestTests(unittest.TestCase):
    def test_exact_threshold(self):
        self.assertEqual(sorted(g.GetArea()/10000 for g in patches(example(1),[1,2,3],10)),
                         [10,12,15])

    def test_nodata(self):
        ds = example(1)
        ds.GetRasterBand(1).SetNoDataValue(2)
        self.assertEqual(len(patches(ds,[2],1)),0)

    def test_five_layers_and_overlaps(self):
        with TemporaryDirectory() as folder:
            path = Path(folder)/"a.gpkg"
            ds = example(1)
            row = process(ds,path,[1,2,3],10)
            self.assertEqual(ogr.Open(str(path)).GetLayerCount(),5)
            self.assertLess(row["outside_200m_ha"], row["outside_500m_ha"])
            naive = sum(g.Buffer(500).GetArea()-g.GetArea() for g in patches(ds,[1,2,3],10))
            self.assertLess(row["outside_500m_ha"], naive/10000)
            with self.assertRaises(FileExistsError):
                process(ds,path,[1],10)

    def test_empty(self):
        with TemporaryDirectory() as folder:
            self.assertEqual(process(example(1),Path(folder)/"b.gpkg",[99],0)["loss_ha"],0)

    def test_geographic_rejected(self):
        ds = example(1)
        ds.SetProjection("EPSG:4326")
        with self.assertRaises(ValueError):
            patches(ds,[1],10)
