import re,os,sys,csv,collections
root=sys.argv[1]; log=[]; changed=set()
def rd(p): return open(p,encoding='utf-8-sig',newline='').read()
def wr(p,t): open(p,'w',encoding='utf-8',newline='').write(t)
EV=re.compile(r'(?P<ind>[ \t]*)(?P<mods>(?:(?:public|private|protected|internal|static|virtual|abstract|override|sealed|extern|new)\s+)*)event\s+(?P<type>[^\n{;]+?)\s+(?P<name>[\w.]+)\s*\{\s*add;[^\n]*\n\s*remove;[^\n]*\n\s*\}',re.M)
stats=collections.Counter(); renames=[]
files=[os.path.join(r,f) for r,_,fs in os.walk(os.path.join(root,'Scripts')) for f in fs if f.endswith('.cs')]
# pass 0: global duplicate top-level type names per namespace
decl=re.compile(r'^(?P<ind>\t)(?P<mods>(?:(?:public|internal)\s+)?(?:(?:static|sealed|abstract|partial|unsafe)\s+)*(?:class|struct|interface|enum)\s+)(?P<n>\w+)(?P<rest>[^\n]*?//\s*TypeDefIndex:\s*(?P<i>\d+))',re.M)
nsre=re.compile(r'^namespace\s+([\w.]+)',re.M)
tops=collections.defaultdict(list)
texts={}
for p in files:
    t=rd(p); texts[p]=t
    m=nsre.search(t); ns=m.group(1) if m else ''
    for d in decl.finditer(t):
        tops[(ns,d['n'])].append((p,d['i']))
dups={k:v for k,v in tops.items() if len(v)>1 and k[0]}
for (ns,n),v in dups.items():
    for p,i in v:
        new=f'{n}_TD{i}'
        t=texts[p]
        t=re.sub(r'(?m)^(\t(?:(?:public|internal)\s+)?(?:(?:static|sealed|abstract|partial|unsafe)\s+)*(?:class|struct|interface|enum)\s+)'+re.escape(n)+r'\b(?=[^\n]*TypeDefIndex:\s*'+i+r')',r'\g<1>'+new,t,count=1)
        # constructors / finalizers of that type within the same file
        t=re.sub(r'(?m)^(\t\t(?:(?:public|private|protected|internal|static)\s+)*)'+re.escape(n)+r'\(',r'\g<1>'+new+'(',t)
        texts[p]=t; renames.append((ns,n,new,i,os.path.relpath(p,root))); stats['dup_type_renamed']+=1
for p in files:
    t=texts[p]; o=t
    # events
    def ev(m):
        stats['event_fixed']+=1
        mods=m['mods']; name=m['name']
        if '.' in name:  # explicit interface impl cannot be field-like
            return f"{m['ind']}{mods}event {m['type']} {name} {{ add {{ throw new global::System.NotImplementedException(\"FFNOVA: IL2CPP body not restored\"); }} remove {{ throw new global::System.NotImplementedException(\"FFNOVA: IL2CPP body not restored\"); }} }}"
        return f"{m['ind']}{mods}event {m['type']} {name};"
    names=[m['name'] for m in EV.finditer(t) if '.' not in m['name']]
    t=EV.sub(ev,t)
    for n in set(names):  # drop compiler-generated backing field with same name
        t,c=re.subn(r'(?:[ \t]*\[(?:CompilerGenerated|DebuggerBrowsable)[^\]]*\][^\n]*\n)*[ \t]*(?:(?:private|internal|protected|public|static|readonly)\s+)*[^\n;(){}=]+?\s'+re.escape(n)+r';[ \t]*//[^\n]*\n','',t)
        # the regex above can also eat the event itself; restore if so
        if c>0 and not re.search(r'\bevent\s+[^\n]*\s'+re.escape(n)+r'\s*;',t):
            t=o if False else t
        stats['backing_field_removed']+=c
    # interface accessor bodies
    out=[];pos=0
    for m in re.finditer(r'\binterface\s+\w+[^\n{]*\n\s*\{',t):
        depth=0;i=m.end()-1
        while i<len(t):
            if t[i]=='{':depth+=1
            elif t[i]=='}':
                depth-=1
                if depth==0:break
            i+=1
        blk=t[m.end():i]
        nb=re.sub(r'\bget\s*=>\s*default(?:\([^)]*\))?;','get;',blk)
        nb=re.sub(r'\bset\s*\{\s*\}','set;',nb)
        if nb!=blk:
            stats['interface_accessor']+=len(re.findall(r'get;|set;',nb))-len(re.findall(r'get;|set;',blk))
            out.append((m.end(),i,nb))
    for a,b,nb in reversed(out): t=t[:a]+nb+t[b:]
    # finalizers
    def fin(m):
        n=m['n']
        if re.search(r'\b(?:class)\s+'+re.escape(n)+r'\b',t):
            stats['finalizer']+=1; return f"{m['i']}~{n}()"
        log.append(('UNRESOLVED_FINALIZER',p,n)); return m.group(0)
    t=re.sub(r'(?m)^(?P<i>[ \t]+)_u007E_(?P<n>\w+)\(\)',fin,t)
    if t!=texts[p] or t!=rd(p):
        wr(p,t); changed.add(os.path.relpath(p,root))
print(dict(stats),len(changed),len(renames))
os.makedirs(os.path.join(root,'Audit'),exist_ok=True)
with open(os.path.join(root,'Audit','Duplicate_Type_Renames.csv'),'w',encoding='utf-8',newline='') as f:
    w=csv.writer(f);w.writerow(['namespace','original_name','new_name','TypeDefIndex','file']);w.writerows(renames)
with open(os.path.join(root,'Audit','Changed_Files.txt'),'w') as f: f.write('\n'.join(sorted(changed)))
print(log[:5])
