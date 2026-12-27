"""Exact GM057 capabilities; no change to v1-v3, math or production authority."""
from pathlib import Path
from ..common import strict_load as _read,reject_reparse
from ..cpu_replay.contract import ROOT,FLAGS,RESOURCE_ENVELOPE,binding,verify,need
def read(p):return _read(Path(p))
SCHEMA='cpu-application-execution-v4'
QUAL='adaptive-first-qualification-v1'
RECOVERY='adaptive-first-recovery-qualification-v1'
PARTIAL='adaptive-first-actual-b-recovery-v1'
E = None
W = None
I = None
POLICY=dict(schema='application-native-idle-lease-v1',idle_seconds=120,renew_interval_seconds=30,request_seconds=120,TEST_ONLY=False,native_authorized=True,scope='GM057_EXACT_FIRST_FIT_REFINE_ONLY')
LIMITS=dict(fast_compute=7200,fine_compute=8400,fit_worker=3600,fit_launcher=3630,r0_worker=900,r0_launcher=930,solver_worker=1000,solver_launcher=1030,range_worker=600,cpu_worker=3600,cpu_launcher=3630,fast_control=7500,fine_control=8700,fast_root=10000,fine_root=12000,request=120,resident_control=300,export=1200,cleanup=30)
RECOVERY_LIMITS=dict(LIMITS,fast_compute=1800,fast_control=2100,fast_root=3600)
def distribution_metadata(q,inventory):
 rows=inventory.get('distribution_metadata')
 if rows is None:return
 need(type(rows)is dict and set(rows)=={'numpy','scipy'},'FIRST_DISTRIBUTION_METADATA_FIELDS')
 table={x['path']:x for x in inventory['files']};site=Path(q['interpreters']['solver']['path']).resolve().parent.parent/'Lib/site-packages'
 for name,version in (('numpy','2.5.3'),('scipy','1.18.1')):
  row=rows[name];p=(site/(name+'-'+version+'.dist-info')/'METADATA').resolve();need(Path(row['path']).resolve()==p and table.get(row['path'])==row,'FIRST_DISTRIBUTION_METADATA_IDENTITY');verify(row)
  lines=p.read_text('utf-8').splitlines();need(lines.count('Name: '+name)==1 and lines.count('Version: '+version)==1,'FIRST_DISTRIBUTION_METADATA_VERSION')
def pointer(p):
    return False
def native(c):return bool(c and c.get('schema')==SCHEMA)
def authorize(path,request,*,cleanup=False):
 from .portable_contract import pointer as portable_pointer
 if portable_pointer(path):
  from .portable_contract import authorize as portable_authorize
  return portable_authorize(path,request,cleanup=cleanup)
 from .calibration_contract import pointer as calibration_pointer
 if calibration_pointer(path):
  from .calibration_contract import authorize as calibration_authorize
  return calibration_authorize(path,request,cleanup=cleanup)
 need(False, 'EXECUTION_NOT_QUALIFIED')
