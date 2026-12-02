import hashlib, struct

def need(v, msg):
    if not v: raise ValueError(msg)
def sha(b): return hashlib.sha256(b).hexdigest()
def snapshot():
    data={k:(ROOT/p).read_bytes() for k,(p,_) in PINS.items()}
    for k,(_,h) in PINS.items(): need(sha(data[k])==h,k+' pin')
    for p,h in TOOL_PINS.items(): need(sha(p.read_bytes())==h,p.name+' pin')
    return data

def uleb(raw):
    out=[]; p=0
    while p<len(raw):
        start=p; value=0
        for i in range(5):
            need(p<len(raw),'ULEB truncated')
            b=raw[p]; p+=1
            need(i!=4 or b<=15,'ULEB32 overflow')
            value |= (b&127)<<(7*i)
            if b<128:
                need(i == 0 or b != 0, 'noncanonical ULEB')
                break
        else: raise ValueError('ULEB32 overflow')
        out.append({'offset':start,'bytes':raw[start:p].hex(),'index':value})
    return out

def inspect(data):
    def unpack(fmt, off):
        need(0<=off<=len(data)-struct.calcsize(fmt),'ELF bounds')
        return struct.unpack_from(fmt,data,off)
    h=unpack('<16sHHIIIIIHHHHHH',0)
    need(h[0]==b'\x7fELF\x01\x01\x01'+bytes(9) and h[1:4]==(1,243,1),'ELF identity')
    need(h[4]==0 and h[5]==0 and h[7]==1 and h[8]==52 and h[10]==0 and h[11]==40 and h[12]>0 and h[13]<h[12],'ELF header')
    need(h[6]+40*h[12]<=len(data),'section table bounds')
    rows=[unpack('<10I',h[6]+40*i) for i in range(h[12])]
    def content(r):
        if r[1]==8: return b''
        need(r[4]+r[5]<=len(data),'section bounds')
        return data[r[4]:r[4]+r[5]]
    def text(b,n):
        need(n<len(b),'string offset'); end=b.find(b'\0',n); need(end>=0,'string termination')
        return b[n:end].decode('utf8')
    need(rows[h[13]][1]==3,'section names')
    names=content(rows[h[13]])
    secs=[dict(index=i,name=text(names,r[0]),type=r[1],flags=r[2],address=r[3],offset=r[4],size=r[5],link=r[6],info=r[7],align=r[8],entsize=r[9],raw=content(r).hex()) for i,r in enumerate(rows)]
    tables={}
    for i,r in enumerate(rows):
        if r[1]!=2: continue
        need(r[6]<len(rows) and rows[r[6]][1]==3 and r[9]==16 and r[5]%16==0,'symtab metadata')
        strings=content(rows[r[6]]); tab=[]
        for n in range(r[5]//16):
            no,val,size,info,other,idx=unpack('<IIIBBH',r[4]+16*n)
            need(idx<len(rows) or idx in (0xfff1,0xfff2),'unsupported symbol section')
            section=secs[idx]['name'] if idx<len(rows) else {0xfff1:'SHN_ABS',0xfff2:'SHN_COMMON'}[idx]
            tab.append(dict(index=n,name=text(strings,no),value=val,size=size,bind=info>>4,type=info&15,other=other,shndx=idx,section=section))
        tables[i]=tab
    need(len(tables)==1,'symtab inventory')
    relocations=[]
    for i,r in enumerate(rows):
        if r[1] not in (4,9): continue
        size=12 if r[1]==4 else 8
        need(r[6] in tables,'relocation sh_link')
        need(0<r[7]<len(rows),'relocation sh_info')
        need(r[9]==size and r[5]%size==0,'relocation entry size')
        need(r[4]+r[5]<=len(data),'relocation extent')
        entries=[]
        for n in range(r[5]//size):
            fields=unpack('<IIi' if r[1]==4 else '<II',r[4]+n*size)
            offset,info=fields[:2]; symbol=info>>8
            need(symbol<len(tables[r[6]]),'relocation symbol index')
            need(offset<rows[r[7]][5],'relocation target offset')
            entry={'offset':offset,'symbol_index':symbol,'type':info&255}
            if r[1]==4: entry['addend']=fields[2]
            entries.append(entry)
        relocations.append({'section':i,'type':r[1],'link':r[6],'target':r[7],'entries':entries})
    signatures=[s for s in secs if s['type']==0x6fff4c03 or s['name']=='.llvm_addrsig']
    need(len(signatures)==1 and signatures[0]['type']==0x6fff4c03 and signatures[0]['name']=='.llvm_addrsig','addrsig inventory')
    sig=signatures[0]; entries=uleb(bytes.fromhex(sig['raw']))
    # sh_link=0 output is not interpreted as a linked symtab. Numerical lookup is explicitly hypothetical.
    table_index=next(iter(tables)); table=tables[table_index]
    need(sig['link'] in (0,table_index),'addrsig sh_link')
    for entry in entries:
        index=entry['index']; need(index<len(table),'addrsig index out of bounds')
        entry['numeric_symtab_candidate']=table[index]
        entry['resolution']='linked' if sig['link']==table_index else 'unlinked_numeric_lookup_only'
    return {'sha256':sha(data),'size':len(data),'sections':secs,'symtab_index':table_index,'symbols':table,'relocations':relocations,'addrsig':dict(section=sig['index'],link=sig['link'],raw=sig['raw'],entries=entries)}
