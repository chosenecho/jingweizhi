from src.jingweizhi.national.japan.japan_fetch import *
import openpyxl,io,re
def sheet(k):
 ws=openpyxl.load_workbook(io.BytesIO((root/k).read_bytes()),data_only=True).worksheets[0]
 return {c.coordinate:c.value for row in ws for c in row if c.value!=None and str(c.value).strip()}
if __name__=='__main__':
 for a in sys.argv[1:]:
  k,_,rng=a.partition(':')
  if not (root/k).exists():continue
  d=sheet(k);print(k)
  for n in range(1,120):
   if rng and not any(int(r.split('-')[0])<=n<=int(r.split('-')[-1]) for r in rng.split(',')):continue
   l=' '.join(re.sub('[0-9]','',c)+str(v).replace('\n',' ')[:36] for c,v in d.items() if int(re.sub('[A-Z]','',c))==n)
   if l:print(n,l[:165])
