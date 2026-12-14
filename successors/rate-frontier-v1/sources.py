"""Read the unchanged order-stage source adapters with their own record module."""
import importlib.util
from pathlib import Path
import sys
PARENT=Path(__file__).resolve().parents[1]/'coordinate-order-v1'


def module(name,path,dependency=None):
    if name in sys.modules:return sys.modules[name]
    spec=importlib.util.spec_from_file_location(name,path);obj=importlib.util.module_from_spec(spec);sys.modules[name]=obj
    previous=sys.modules.get('record')
    try:
        if dependency is not None:sys.modules['record']=dependency
        spec.loader.exec_module(obj)
    finally:
        if previous is None:sys.modules.pop('record',None)
        else:sys.modules['record']=previous
    return obj


def cohort(secondary=False):
    rec=module('_rate_old_order_record',PARENT/'record.py')
    api=module('_rate_old_order_sources',PARENT/'sources.py',rec)
    return api.cohort(secondary)
