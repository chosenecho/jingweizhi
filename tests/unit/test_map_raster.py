import tempfile
import unittest
from pathlib import Path
import numpy as np
import rasterio
from rasterio.transform import from_origin
from src.jingweizhi.geography.map_raster import summarize

META = dict(source='fixture', date='2025', license='test')
def polygon(x0,y0,x1,y1):
    return {'type':'Polygon','coordinates':[[[x0,y0],[x1,y0],[x1,y1],[x0,y1],[x0,y0]]]}

class RasterStatisticsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name)/'grid.tif'
        with rasterio.open(self.path,'w',driver='GTiff',width=2,height=2,count=1,dtype='float32',crs='EPSG:4326',transform=from_origin(0,60,1,30),nodata=-9999) as d:
            d.write(np.array([[1,2],[3,-9999]],dtype='float32'),1)
    def tearDown(self): self.temp.cleanup()
    def test_population_and_missing(self):
        r=summarize(self.path,polygon(0,0,2,60),quantity='population_per_cell',unit='persons/cell',**META)
        self.assertEqual((r['value'],r['selected_cells'],r['valid_cells'],r['missing_cells']),(6,4,3,1))
    def test_elevation_area_weighted(self):
        r=summarize(self.path,polygon(0,0,2,60),quantity='elevation',unit='m',**META)
        a=np.sin(np.radians(60))-np.sin(np.radians(30));b=np.sin(np.radians(30))
        self.assertAlmostEqual(r['value'],(3*a+3*b)/(2*a+b))
    def test_center_outside_and_empty(self):
        r=summarize(self.path,polygon(0,0,.4,10),quantity='elevation',unit='m',**META)
        self.assertIsNone(r['value']);self.assertEqual(r['selected_cells'],0)
        self.assertIsNone(summarize(self.path,polygon(10,0,11,1),quantity='elevation',unit='m',**META)['value'])
    def test_reject_wrong_units_and_dateline(self):
        with self.assertRaises(ValueError): summarize(self.path,polygon(0,0,1,1),quantity='population_per_cell',unit='persons/km2',**META)
        with self.assertRaises(ValueError): summarize(self.path,polygon(-179,0,179,1),quantity='elevation',unit='m',**META)
    def test_hole(self):
        p=polygon(0,0,2,60);p['coordinates'].append([[0.1,31],[0.9,31],[0.9,59],[0.1,59],[0.1,31]])
        r=summarize(self.path,p,quantity='population_per_cell',unit='persons/cell',**META)
        self.assertEqual(r['value'],5);self.assertEqual(r['selected_cells'],3)
if __name__=='__main__': unittest.main()

