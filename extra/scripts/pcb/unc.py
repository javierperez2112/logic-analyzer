import json,re,collections
d=json.load(open('C:/Users/jbplo/AppData/Local/Temp/xt/drc.json'))
c=collections.Counter()
for u in d['unconnected_items']:
    m=re.search(r'\[([^\]]+)\]',u['items'][0]['description']); c[m.group(1) if m else '?']+=1
pw={'GND','+3V3','+3V3A','-5VA','+5V','+5VA','V+','DVDD','VIO','VREF'}
print('power:',{k:v for k,v in c.items() if k in pw})
print('signal:',sorted(((k,v) for k,v in c.items() if k not in pw), key=lambda x:x[0]))
