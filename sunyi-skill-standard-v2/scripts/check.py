"""Portable V2 checker. No third-party imports. See README.md."""
import argparse, datetime as dt, hashlib, json, os, re, shutil, tempfile
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
import unicodedata, subprocess, sys, contextlib, uuid

BASE = Path(__file__).resolve().parents[1]
STD = 'sunyi-skill-standard-v2'
VER = r'(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)'
QUESTIONS = 'purpose routing completion failure preservation isolation dependencies implementation'.split()
NOTICE = '설정과 기록이 보존되지 않음'

def read(p):
    return p.read_text(encoding='utf-8')

def files(p):
    result = {}
    def fail(err):
        raise err
    def entries():
        for parent, dirs, names in os.walk(p,onerror=fail):
            for name in dirs + names:
                yield Path(parent)/name
    for f in sorted(entries()):
        if f.is_symlink():
            raise ValueError('Symlink refused: '+str(f))
        if f.is_dir():
            continue
        if not f.is_file():
            raise ValueError('Unsupported file type: '+str(f))
        if f.name == '.DS_Store' or f.suffix == '.pyc' or '__pycache__' in f.relative_to(p).parts:
            continue
        result[f.relative_to(p).as_posix()] = f.read_bytes()
    return result

def digest(p, full=False):
    h = hashlib.sha256()
    items = files(p)
    if 'SKILL.md' not in items:
        raise ValueError('Missing SKILL.md')
    for k,v in sorted(items.items()):
        if k == 'skill-review.json' and not full:
            continue
        for b in (k.encode(),v):
            h.update(len(b).to_bytes(8,'big'))
            h.update(b)
    return h.hexdigest()

def parse(md):
    # Restricted mapping and block scalar subset, never evaluate YAML tags.
    if not md.startswith('---\n') or '\n---\n' not in md[4:]:
        raise ValueError('Invalid front matter')
    head, body = md[4:].split('\n---\n',1)
    data, meta = {}, {}
    lines = head.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        i += 1
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        m = re.fullmatch(r'(  )?([\w-]+): *(.*)',line)
        if not m:
            raise ValueError('Unsupported YAML mapping')
        indent,k,v = m.groups()
        d = meta if indent else data
        if k in d or (indent and 'metadata' not in data):
            raise ValueError('Duplicate or misplaced key '+k)
        if v in ('|','>','|-','>-'):
            block = []
            while i < len(lines) and (lines[i].startswith('  ') or not lines[i].strip()):
                block.append(lines[i][2:])
                i += 1
            v = (' ' if v.startswith('>') else '\n').join(block)
        elif v.startswith('"'):
            v = json.loads(v)
        elif v.startswith("'") and v.endswith("'"):
            v = v[1:-1].replace("''","'")
        elif v.startswith(('[','{','!','*','&')) or (not v and k!='metadata'):
            raise ValueError('Unsupported YAML value '+k)
        if not isinstance(v,str):
            raise ValueError('Expected text for '+k)
        d[k] = v
    return data,meta,body

def resolve_path(value, root, name, output=None):
    if not value:
        raise ValueError('Missing output/configuration')
    value = value.replace('${OUTPUT_ROOT}',str(root)).replace('${SKILL_NAME}',name).replace('${HOME}',str(Path.home()))
    if output is not None:
        value = value.replace('${output}',str(output))
    if '${' in value or not Path(value).is_absolute():
        raise ValueError('Unresolved or relative path')
    return Path(value).resolve()

def paths(m, root, name):
    out = resolve_path(m.get('output',''),root,name)
    return out,resolve_path(m.get('configuration',''),root,name,out)

def inside(child,parent):
    child,parent = child.resolve(),parent.resolve()
    return child == parent or parent in child.parents

RULE_TITLES = dict(enumerate(('Independence','Name','Routing','Version','Reserved','History','Stamp','Record','Size','Hygiene','Verification','References','Paths','Evidence','Dependencies','Freshness','Version monotonicity','Authorisation','Style','Output','Configuration','Documentation')))

def safe_output(out, root, name, package):
    out,root,package = out.resolve(),root.resolve(),package.resolve()
    if root == Path(root.anchor) or root == Path.home().resolve() or 'skills' in root.parts:
        return False
    if any(inside(root,Path(x)) for x in ('/etc','/usr','/bin','/sbin','/System','/Library','/private/etc')):
        return False
    allowed = {name}
    if name == STD:
        allowed.add('Quick Skill Standard-v2')
    if out.parent != root or out.name not in allowed or 'skills' in out.parts or inside(out,package):
        return False
    # The workflow deliberately stores isolated copies below output/working.
    if inside(package,out) and package.relative_to(out).parts[:1] != ('working',):
        return False
    return True

def rules_of(p):
    body=parse(read(p/'SKILL.md'))[2].partition('## Version Log')[0]
    return {key:line.strip() for key,line in re.findall(r'(?m)^- (S[0-9]+) (.+)$',body)}

def scope_of(p):
    return dict(file_hashes={k:hashlib.sha256(v).hexdigest() for k,v in files(p).items() if k!='skill-review.json'},
                rule_hashes={k:hashlib.sha256(v.encode()).hexdigest() for k,v in rules_of(p).items()})

def rule_delta(p, previous):
    a=rules_of(previous) if previous else {}
    b=rules_of(p)
    return dict(added=sorted(set(b)-set(a)),removed=sorted(set(a)-set(b)),
                modified=sorted(k for k in set(a)&set(b) if a[k]!=b[k]))

def prior_identity(p):
    data,meta,_=parse(read(p/'SKILL.md'))
    r=json.loads(read(p/'skill-review.json'))
    when=dt.datetime.fromisoformat(r['reviewed_at'])
    if r['skill']!=data['name'] or r['version']!=meta['version'] or r['status']!='approved' or r['content_hash']!=digest(p) or when.tzinfo is None:
        raise ValueError('Previous release review is not bound to its content')
    return dict(version=meta['version'],content_hash=digest(p),reviewed_at=r['reviewed_at'])

def strip_fences(text):
    return re.sub(r'(?ms)^(`{3,}|~{3,})[^\n]*\n.*?^\1[ \t]*$','',text)

def mask_text(text):
    return ''.join('\n' if char=='\n' else ' ' for char in text)

def code_span_end(text,start,stop):
    backslashes=len(text[:start])-len(text[:start].rstrip('\\'))
    if backslashes%2:return None
    ending=re.search(r'(?<!`)`{'+str(stop-start)+r'}(?!`)',text[stop:])
    if ending and not re.search(r'\n[ \t]*\n',text[stop:stop+ending.start()]):
        return stop+ending.end()
    return None

def markdown_blocks(text):
    output=[];fence=None;paragraph=False;indented=False;list_indent=None
    comment=False;inline_until=0;offset=0
    for line in text.splitlines(keepends=True):
        start=offset;offset+=len(line)
        marker=re.match(r'^ {0,3}(`{3,}|~{3,})([^\r\n]*)',line)
        expanded=line.expandtabs(4);indent=len(expanded)-len(expanded.lstrip(' '))
        bullet=re.match(r' *(?:[-+*]|[0-9]+[.)])[ \t]+',line)
        if fence:
            output.append(mask_text(line))
            if re.match(r'^ {0,3}'+re.escape(fence[0])+r'{'+str(fence[1])+r',}[ \t]*(?:\r?\n)?$',line):fence=None
            paragraph=False;continue
        plain=not comment and inline_until<=start
        if plain and marker and not (marker[1][0]=='`' and '`' in marker[2]):
            fence=(marker[1][0],len(marker[1]));output.append(mask_text(line));paragraph=False;continue
        if not line.strip():output.append(line);paragraph=False;continue
        if plain and list_indent is not None and indent<list_indent and not bullet:list_indent=None
        if plain and indent>=(list_indent or 0)+4 and (indented or not paragraph):
            output.append(mask_text(line));indented=True;continue
        indented=False;visible=[];index=0
        while index<len(line):
            if comment:
                end=line.find('-->',index)
                stop=len(line) if end<0 else end+3
                visible.append(mask_text(line[index:stop]));index=stop
                if end>=0:comment=False
            elif start+index<inline_until:
                stop=min(len(line),inline_until-start);visible.append(line[index:stop]);index=stop
            elif line.startswith('<!--',index):
                comment=True
            elif line[index]=='`':
                marker=re.match(r'`+',line[index:]);stop=index+len(marker[0])
                end=code_span_end(text,start+index,start+stop)
                if end:inline_until=end
                visible.append(line[index:stop]);index=stop
            else:
                visible.append(line[index]);index+=1
        line_visible=''.join(visible);output.append(line_visible)
        if not line_visible.strip():paragraph=False;continue
        if bullet and (indent<4 or list_indent is not None):list_indent=len(bullet[0].expandtabs(4))
        paragraph=not bool(re.match(r'^ {0,3}(?:#{1,6}[ \t]|(?:[-*_][ \t]*){3,}$)',line_visible))
    return ''.join(output)

def markdown_visible(text):
    text=markdown_blocks(text)
    result=[];position=0
    for marker in re.finditer(r'`+',text):
        if marker.start()<position:continue
        stop=code_span_end(text,marker.start(),marker.end())
        if stop:
            result.extend((text[position:marker.start()],mask_text(text[marker.start():stop])))
            position=stop
    result.append(text[position:])
    return ''.join(result)

def markdown_unescape(value):
    return re.sub(r'\\([!"#$%&\'()*+,\-./:;<=>?@\[\]^_`{|}~\\])',r'\1',value)

def markdown_label(value):
    return ' '.join(markdown_unescape(value).split()).casefold()

def markdown_label_end(text,start):
    index=start+1;depth=1
    while index<len(text) and depth:
        if text[index]=='\\':index+=2;continue
        if text[index]=='[':depth+=1
        elif text[index]==']':depth-=1
        index+=1
    return index if not depth else None

def markdown_destination(text,index,inline=False):
    if index>=len(text):return None
    begin=index
    if text[index]=='<':
        index+=1;begin=index
        while index<len(text) and text[index]!='>':
            if text[index] in '\r\n':return None
            index+=2 if text[index]=='\\' else 1
        return (markdown_unescape(text[begin:index]),index+1) if index<len(text) else None
    depth=0
    while index<len(text):
        char=text[index]
        if char=='\\':index+=2;continue
        if text.startswith('{{',index):
            close=text.find('}}',index+2)
            if close!=-1:index=close+2;continue
        if char=='(':depth+=1
        elif char==')':
            if depth==0:
                if inline:break
                return None
            depth-=1
        elif char.isspace():break
        index+=1
    if depth:return None
    return markdown_unescape(text[begin:index]),index

def markdown_title_end(text,index):
    if index>=len(text) or text[index] not in "\"'(":return None
    closing=')' if text[index]=='(' else text[index]
    begin=index;index+=1
    while index<len(text) and text[index]!=closing:
        if text[index]=='\\':index+=2;continue
        if text[index]=='\n' and re.match(r'\n[ \t]*\n',text[index:]):return None
        index+=1
    return index+1 if index<len(text) and index>begin else None

def markdown_references(text):
    references={};masked=list(text);occupied=0
    definition=re.compile(r'(?m)^ {0,3}\[((?:\\.|[^\[\]\\]){1,999})\]:')
    for match in definition.finditer(text):
        if match.start()<occupied:continue
        label=markdown_label(match[1])
        if not label:continue
        index=match.end()
        while index<len(text) and text[index] in ' \t':index+=1
        if index<len(text) and text[index] in '\r\n':
            index+=2 if text[index:index+2]=='\r\n' else 1
            while index<len(text) and text[index] in ' \t':index+=1
        parsed=markdown_destination(text,index)
        if parsed is None or not parsed[0]:continue
        destination,index=parsed
        endline=text.find('\n',index)
        if endline<0:endline=len(text)
        rest=text[index:endline]
        if rest.strip():
            title=index+len(rest)-len(rest.lstrip(' \t\r'))
            if title==index:continue
            stop=markdown_title_end(text,title)
            if stop is None:continue
            endline=text.find('\n',stop)
            if endline<0:endline=len(text)
            if text[stop:endline].strip():continue
        elif endline<len(text):
            # A title on its own following line is optional. If it is not a
            # valid title, that line remains ordinary Markdown.
            title=endline+1
            spaces=re.match(r' {0,3}',text[title:]);title+=len(spaces[0])
            stop=markdown_title_end(text,title)
            if stop is not None:
                following=text.find('\n',stop)
                if following<0:following=len(text)
                if not text[stop:following].strip():endline=following
        occupied=min(len(text),endline+1)
        references.setdefault(label,destination)
        masked[match.start():occupied]=mask_text(text[match.start():occupied])
    return references,''.join(masked)

def markdown_destinations(text,references=None):
    # Resolve reference definitions before uses. Recurse through images in an
    # outer link label so a valid outer destination cannot hide a broken image.
    if references is None:references,text=markdown_references(text)
    def scan(fragment,images_only=False):
        index=0
        while index<len(fragment):
            if fragment[index]=='\\':index+=2;continue
            if fragment[index]!='[':index+=1;continue
            start=index
            image=start>0 and fragment[start-1]=='!'
            if images_only and not image:index+=1;continue
            stop=markdown_label_end(fragment,start)
            if stop is None:index+=1;continue
            label=fragment[start+1:stop-1]
            index=stop;destination=None;end=None
            if index<len(fragment) and fragment[index]=='(':
                index+=1
                while index<len(fragment) and fragment[index].isspace():index+=1
                parsed=markdown_destination(fragment,index,inline=True)
                if parsed is not None:
                    candidate,index=parsed;gap=index
                    while index<len(fragment) and fragment[index].isspace():index+=1
                    if index>gap and index<len(fragment) and fragment[index] in "\"'(":
                        title=markdown_title_end(fragment,index)
                        index=title if title is not None else len(fragment)
                        while index<len(fragment) and fragment[index].isspace():index+=1
                    if index<len(fragment) and fragment[index]==')':destination=candidate;end=index+1
            if destination is None:
                index=stop
                if index<len(fragment) and fragment[index]=='[':
                    refend=markdown_label_end(fragment,index)
                    if refend is not None:
                        reference=fragment[index+1:refend-1]
                        key=markdown_label(reference if reference.strip() else label)
                        if key in references:destination=references[key];end=refend
                if destination is None and markdown_label(label) in references:
                    destination=references[markdown_label(label)];end=stop
            if destination is not None:
                yield destination
                if not image:yield from scan(label,images_only=True)
                index=end
            else:
                # An unresolved outer reference may still contain a real image.
                index=start+1
    yield from scan(text)


class DocLinks(HTMLParser):
    def __init__(self):
        super().__init__(); self.links=[]; self.ids=set()
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if a.get('id'): self.ids.add(a['id'])
        if tag=='a' and a.get('name'):self.ids.add(a['name'])
        for key in ('href','src'):
            if a.get(key): self.links.append(a[key])
    handle_startendtag=handle_starttag

def document_info(name,text):
    markdown=name.endswith('.md')
    visible=markdown_visible(text) if markdown else text
    if markdown:references,visible=markdown_references(visible)
    parser=DocLinks();parser.feed(visible)
    links=parser.links[:];ids=parser.ids.copy()
    if markdown:
        links += list(markdown_destinations(visible,references))
        counts={}
        for title in re.findall(r'(?m)^#{1,6} +(.+?)[ \t]*#*[ \t]*$',markdown_blocks(text)):
            title=re.sub(r'[`*_~]','',title).lower()
            slug=''.join(c for c in title if c.isspace() or c in '-_' or unicodedata.category(c)[0] in 'LN').replace(' ','-')
            index=counts.get(slug,0);counts[slug]=index+1
            ids.add(slug+('-'+str(index) if index else ''))
    else:
        ids.add('top')
    return links,ids

def sections_of(p):
    text=parse(read(p/'SKILL.md'))[2]
    headings=list(re.finditer(r'(?m)^ {0,3}##[ \t]+(.+?)[ \t]*#*[ \t]*$',markdown_blocks(text)))
    result={};counts={}
    for index,heading in enumerate(headings):
        title=heading[1].strip()
        if title.casefold()=='version log':continue
        count=counts.get(title,0)+1;counts[title]=count
        name=title if count==1 else title+' ['+str(count)+']'
        stop=headings[index+1].start() if index+1<len(headings) else len(text)
        result[name]=text[heading.end():stop]
    return result

def metadata_fields(p):
    data,meta,_=parse(read(p/'SKILL.md'))
    return dict([(key,value) for key,value in data.items() if key!='metadata']+
                [('metadata.'+key,value) for key,value in meta.items() if key!='version'])

def unsectioned_of(p):
    body=parse(read(p/'SKILL.md'))[2]
    heading=re.search(r'(?m)^ {0,3}##[ \t]+',markdown_blocks(body))
    return body[:heading.start()] if heading else body

def mapping_delta(before,after):
    return dict(added=sorted(set(after)-set(before)),removed=sorted(set(before)-set(after)),
                modified=sorted(key for key in set(before)&set(after) if before[key]!=after[key]))

def support_of(p):
    return {key:value for key,value in files(p).items() if key not in ('SKILL.md','skill-review.json')}

def conflict_copy(name):
    return any(re.search(r'\((?:[^()/]*[ \t]+)?conflicted copy(?:[ \t]+[^()]*)?\)',part,re.I) for part in Path(name).parts)

def history_rows(text):
    rows=[];valid=True
    for line in text.splitlines():
        if not line.lstrip().startswith('|'): continue
        cells=[c.strip() for c in line.strip().strip('|').split('|')]
        if cells==['Version','Date','Change'] or all(re.fullmatch(':?-+:?',c) for c in cells): continue
        if len(cells)!=3 or not re.fullmatch(VER,cells[0]) or not cells[2]:
            valid=False;continue
        try: dt.date.fromisoformat(cells[1])
        except ValueError: valid=False;continue
        rows.append(cells[0])
    return rows,valid

def settings(root, init=False, volatile=False, persistent=True):
    default = dict(schema_version='1.0.0',skill=STD,user={},runtime={'profile':'auto'},preferences={},
                   review={'external_scoring':'auto'},logging={'enabled':True},style_skill=None)
    if volatile:
        return default,NOTICE
    try:
        out,cfg = paths(parse(read(BASE/'SKILL.md'))[1],root,STD)
        if not safe_output(out,root,STD,BASE) or not inside(cfg,out) or cfg==out or inside(cfg,BASE):
            raise ValueError('Unsafe output/config path')
        writable=True
        for folder in (out,cfg.parent):
            ancestor=folder
            while not ancestor.exists() and ancestor!=ancestor.parent:
                ancestor=ancestor.parent
            if not ancestor.is_dir():
                raise ValueError('Output/configuration parent is not a folder')
            writable = writable and os.access(ancestor,os.W_OK | os.X_OK)
        if init and persistent and not cfg.exists() and writable:
            cfg.parent.mkdir(parents=True,exist_ok=True)
            try:
                with cfg.open('x',encoding='utf-8') as f:
                    json.dump(default,f,indent=2)
            except FileExistsError:
                pass
        if not cfg.exists():
            return default,NOTICE+' (configuration absent; in-memory defaults; no file created)'
        try:
            obj = json.loads(read(cfg))
            if not isinstance(obj,dict) or obj.get('schema_version')!='1.0.0' or obj.get('skill')!=STD:
                raise ValueError('Invalid configuration identity/schema')
            if any(not isinstance(obj.get(k,{}),dict) for k in ('user','runtime','preferences','review','logging')):
                raise ValueError('Invalid configuration object')
            if obj.get('runtime',{}).get('profile','auto') not in ('auto','generic','cowork','chat','agent'):
                raise ValueError('Unknown runtime profile')
            if not isinstance(obj.get('logging',{}).get('enabled',True),bool):
                raise ValueError('Invalid logging.enabled')
            style = obj.get('style_skill')
            if style is not None and (not isinstance(style,str) or not re.fullmatch('[a-z0-9-]+',style)):
                raise ValueError('Invalid style provider')
            for k in obj:
                if isinstance(default.get(k),dict):
                    default[k].update(obj[k])
                else:
                    default[k]=obj[k]
        except (ValueError,KeyError,TypeError,AttributeError) as error:
            raise ValueError('Invalid configuration at '+str(cfg)+': '+str(error)) from error
        return default,str(cfg) if writable and persistent else NOTICE+' (existing configuration loaded read-only: '+str(cfg)+'; persistence unconfirmed)'
    except OSError as e:
        if isinstance(e,IsADirectoryError):
            raise
        return default,NOTICE+' ('+str(e)+')'

def nonempty(x):
    return isinstance(x,str) and bool(x.strip())

def evidence(p,v,prior=False,previous=None):
    try:
        r = json.loads(read(p/'skill-review.json'))
        a,b,c,s = (r[k] for k in ('evaluator','behavioural_review','comparison','scoring'))
        score = s['score']
        when=dt.datetime.fromisoformat(r['reviewed_at'])
        if when.tzinfo is None or when > dt.datetime.now(dt.timezone.utc)+dt.timedelta(minutes=5):
            return False
        if r['review_scope']!=scope_of(p):
            return False
        change=r['rule_changes']
        if not nonempty(change['reason']) or any(not isinstance(change[k],list) for k in ('added','removed','modified')):
            return False
        previous_record=r['previous_release']
        if previous is not None:
            if previous_record!=prior_identity(previous) or any(change[k]!=v for k,v in rule_delta(p,previous).items()):
                return False
        elif previous_record is None:
            if any(change[k]!=v for k,v in rule_delta(p,None).items()):
                return False
        if previous_record is not None:
            oldtime=dt.datetime.fromisoformat(previous_record['reviewed_at'])
            if oldtime.tzinfo is None or when<=oldtime or not re.fullmatch(VER,previous_record['version']) or num(v)<=num(previous_record['version']) or not re.fullmatch('[0-9a-f]{64}',previous_record['content_hash']):
                return False
        return all((
            r['status']=='approved', r['version']==v, r['skill']==p.name,
            r['content_hash']==digest(p), dt.datetime.fromisoformat(r['reviewed_at']).tzinfo is not None,
            all(nonempty(a[k]) for k in ('platform','model','rubric_version')),
            r['structural_review']['result']=='PASS',nonempty(r['structural_review']['evidence']),
            all(r['semantic_review'][k]['pass'] is True and nonempty(r['semantic_review'][k]['evidence']) for k in QUESTIONS),
            isinstance(b,list) and bool(b) and all(t['result']=='PASS' and nonempty(t['case']) and nonempty(t['observed']) for t in b),
            isinstance(r['findings'],list),isinstance(r['waivers'],list),
            c['result']!='baseline' or (not prior and previous_record is None and previous is None),
            c['result'] in ('better','same','worse','baseline','unknown'),nonempty(c['reason']),
            c['result']!='worse' or any(w['approved_by']=='owner' and nonempty(w['reason']) and w['scope']=='regression' for w in r['waivers']),
            nonempty(s['reason']) if score is None else type(score) in (float,int) and nonempty(s['scorer']) and nonempty(s['rubric_version'])
        ))
    except (OSError,ValueError,KeyError,TypeError,AttributeError):
        return False

def num(v):
    return tuple(map(int,v.split('.')))

def check(p,root,pre=False,previous=None,profile='generic',skills=None):
    p = p.resolve()
    issues = []
    def test(rule,ok,msg,level='FAIL'):
        if not ok:
            issues.append((level,rule,msg))
    if not (p/'SKILL.md').is_file():
        return [('FAIL','S2','Missing SKILL.md')]
    fs = files(p)
    md = read(p/'SKILL.md')
    data,m,body = parse(md)
    name,v = data.get('name',''),m.get('version','')
    deps = m.get('depends')
    if STD in (p.name,name):
        test('S0',deps=='','Standard requires empty depends')
    test('S1',name==p.name and len(name)<=64 and re.fullmatch('sunyi-[a-z0-9]+(-[a-z0-9]+)*',name),'Invalid skill name')
    units = lambda s: len(s.encode('utf-16-le'))//2
    desc = data.get('description','')
    test('S2',0<units(desc)<=1024,'Description length')
    test('S2',all(x in desc for x in ('Use when','/'+name,'Do NOT use for')) and re.search('[가-힣]',desc) and len(desc.split('Use when')[0].split())<=60,'Review routing','WARN')
    test('S3',re.fullmatch(VER,v),'Invalid version')
    versions = re.findall(r'(?im)^\**(?:Current )?Version:\s*([^*\s]+)',body)
    test('S3',all(x==v for x in versions),'Version line mismatch')
    log = body.partition('## Version Log')[2]
    rows,valid_history = history_rows(log)
    test('S5',valid_history,'Malformed version history row')
    test('S5',1<=len(rows)<=2 and rows[0]==v and list(map(num,rows))==sorted(set(map(num,rows)),reverse=True),'Version log missing, unordered or stale')
    test('S6','YYYY-MM-DD hh:mm' in body,'Verify output stamp','WARN')
    test('S7','run.md' in body,'Verify run log','WARN')
    test('S8',len(md.splitlines())<500 and len(md)<20000,'Review instruction budget','WARN')
    test('S8',{'generic':True,'cowork':len(fs)<=21,'chat':units(md)<=30000,'agent':units(md)<=20000}[profile],'Profile limit')
    declared_support={unquote(urlsplit(x).path) for x in document_info('SKILL.md',md)[0] if not urlsplit(x).scheme}
    seen,known = set(),rows+versions
    for k,b in fs.items():
        if k=='skill-review.json' and pre:
            # A previous review may be the only surviving record of a higher release.
            try:
                prev=json.loads(b)
                if isinstance(prev,dict) and prev.get('skill')==name:
                    known.append(str(prev.get('version','')))
            except ValueError:
                pass
            continue
        test('S9',b and not conflict_copy(k) and not re.search(r'\.bak$|~$|(^|/)probe[.-]',k,re.I),k)
        for part in Path(k).parts:
            test('S12',(part in ('SKILL.md','README.md','CHANGES.md') or k=='LICENSE') or re.fullmatch('[a-z0-9._-]+',part),part)
        test('S12',k.lower() not in seen,k)
        seen.add(k.lower())
        if k not in ('README.md','SKILL.md','skill-review.json','references/CHANGES.md'):
            test('S11',k in declared_support,'Unlisted '+k)
            test('S11',k=='LICENSE' or k.count('/')==1,'Nested '+k,'WARN')
        if k.endswith(('.md','.html','.txt','.json','.py','.yml','.yaml')):
            text = b.decode()
            known += re.findall(r'(?<![\w-])'+re.escape(name)+r'\s+v('+VER+r')\b',text)
            if k.endswith('CHANGES.md') or 'conflict' in k.lower():
                known += re.findall(r'(?im)^(?:\| *|\**Version: *| *version: *["\x27]?)('+VER+r')',text)
            if k.endswith('.json'):
                try:
                    obj=json.loads(text)
                    if isinstance(obj,dict) and obj.get('skill')==name:
                        known.append(str(obj.get('version','')))
                except ValueError:
                    pass
    documents={k:document_info(k,b.decode()) for k,b in fs.items() if k.endswith(('.md','.html'))}
    for filename,(links,_) in documents.items():
        for link in links:
            if re.search(r'\{\{[\s\S]*?\}\}',link):
                test('S11',False,'Unresolved template link in '+filename,'WARN');continue
            link=link.strip()
            url=urlsplit(link)
            if url.scheme or url.netloc: continue
            target=(p/Path(filename).parent/unquote(url.path)).resolve() if url.path else (p/filename).resolve()
            if not inside(target,p):
                test('S11',False,'Escaping link in '+filename);continue
            key=target.relative_to(p).as_posix()
            test('S11',key in fs,'Broken link in '+filename+': '+key)
            if url.fragment and key in documents:
                test('S11',unquote(url.fragment) in documents[key][1],'Broken anchor in '+filename+': '+key+'#'+url.fragment)
    if previous is None:
        test('S16',False,'Previous V2 release not supplied; changed rules could not be determined and comparison was not verified','WARN')
    else:
        changes=rule_delta(p,previous)
        for kind,label in (('added','added'),('removed','removed'),('modified','changed')):
            for key in sorted(changes[kind],key=lambda value:int(value[1:])):
                test(key,False,label+' — inspect meaning and update review evidence','REVIEW')
        section_changes=mapping_delta(sections_of(previous),sections_of(p))
        file_changes=mapping_delta(support_of(previous),support_of(p))
        for delta,prefix in ((section_changes,'section '),(file_changes,'')):
            for kind,label in (('added','added'),('removed','removed'),('modified','changed')):
                for key in delta[kind]:
                    test(prefix+key,False,label+' — inspect changes and update review evidence','REVIEW')
        field_changes=mapping_delta(metadata_fields(previous),metadata_fields(p))
        for kind,label in (('added','added'),('removed','removed'),('modified','changed')):
            for key in field_changes[kind]:
                test('field '+key,False,label+' — inspect field meaning and update review evidence','REVIEW')
        unsectioned_changed=unsectioned_of(p)!=unsectioned_of(previous)
        if unsectioned_changed:
            test('SKILL.md',False,'introductory content changed — inspect changes','REVIEW')
        if not any(changes.values()) and not any(section_changes.values()) and not any(file_changes.values()) and not any(field_changes.values()) and not unsectioned_changed:
            test('S13',False,'No changes detected (metadata.version, Version Log and review record excluded); direct review still required','INFO')
    if name==STD:
        found=rules_of(p)
        test('S13',set(found)=={'S'+str(i) for i in RULE_TITLES},'Standard rule inventory is incomplete or duplicated')
        identifiers=re.findall(r'(?m)^- (S[0-9]+) ',body.partition('## Version Log')[0])
        test('S13',len(identifiers)==len(set(identifiers)),'Duplicate standard rule')
        for i,title in RULE_TITLES.items():
            text=found.get('S'+str(i),'')
            test('S13',text.startswith(title+'. ') and len(text)>len(title)+20,'Missing or truncated standard rule S'+str(i))
        for section in ('Workflow','Rules','Configuration','Style procedure','S13 evidence contract','Version Log'):
            test('S13','## '+section+'\n' in body,'Missing standard section '+section)
    for filename,blob in fs.items():
        if not filename.endswith(('.md','.html','.txt','.json','.py','.yml','.yaml','.sh','.svg')): continue
        text=blob.decode()
        if re.search(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}',text):
            test('S9',False,'Review email candidate in '+filename,'WARN')
        if re.search(r"(?i)\b(?:password|api[_-]?key|access[_-]?token|secret)\b[\"']?\s*[:=]\s*[\"']?[^\s\"'{}<>;,]{4,}",text):
            test('S9',False,'Review credential candidate in '+filename,'WARN')
        if filename.endswith('CHANGES.md') or filename=='skill-review.json': continue
        current_text=strip_fences(text).partition('## Version Log')[0]
        stamps=re.findall(r'(?<![\w-])'+re.escape(name)+r'\s+v('+VER+r')\b',current_text)
        test('S6',all(x==v for x in stamps),'Outdated own version stamp in '+filename,'WARN')
    test('S14',deps is not None,'Missing depends')
    def walk(d,stack):
        if not d:
            return
        for key in map(str.strip,d.split(',')):
            if not re.fullmatch('[a-z0-9-]+',key) or key in stack:
                test('S14',False,'Cycle or invalid dependency '+key)
                continue
            f=(skills or p.parent)/key/'SKILL.md'
            test('S14',f.is_file(),'Missing '+key)
            if f.is_file():
                declared,meta,_=parse(read(f))
                test('S14',declared.get('name')==key,'Dependency name mismatch '+key)
                test('S14','depends' in meta,'Missing depends in '+key)
                if declared.get('name')==key:
                    walk(meta.get('depends'),stack+[key])
    walk(deps,[name])
    if re.fullmatch(VER,v):
        test('S16',all(num(x)<=num(v) for x in known if re.fullmatch(VER,x)),'Higher own version found')
        if previous:
            old,meta,_=parse(read(previous/'SKILL.md'))
            test('S16',old.get('name')==name and num(v)>num(meta['version']),'Must exceed previous release')
    test('S19',m.get('output'),'Missing output')
    test('S20',m.get('configuration'),'Missing configuration')
    out=None
    if m.get('output'):
        try:
            out=resolve_path(m['output'],root,name)
            test('S19',safe_output(out,root,name,p),'Output must be a dedicated folder below the storage root; skills trees and escapes are forbidden')
        except ValueError as e:
            test('S19',False,str(e))
    if m.get('configuration'):
        try:
            cfg=resolve_path(m['configuration'],root,name,out)
            test('S20',out is not None and inside(cfg,out) and not inside(cfg,p) and cfg!=out,'Configuration must be inside the dedicated output folder')
        except ValueError as e:
            test('S20',False,str(e))
    doc=fs.get('README.md',b'').decode()
    for label in ('Purpose','Architecture','Special considerations'):
        test('S21',re.search(r'(?im)^#{1,6} +(?:'+label+r')[ \t]*\n\s*[^#\s]',doc),'README '+label)
    if not pre:
        test('S13',evidence(p,v,previous is not None or len(rows)>1,previous),'Missing, pending, incomplete or stale review')
    return issues

def run_paths(root,run_id):
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,95}',run_id):
        raise ValueError('Invalid run ID')
    out=paths(parse(read(BASE/'SKILL.md'))[1],root,STD)[0]
    if not safe_output(out,root,STD,BASE):raise ValueError('Unsafe administration root')
    folder=out/'runs'/run_id
    for part in (out,out/'runs',folder):
        if part.is_symlink():raise ValueError('Symlink in run path')
    return out,folder

def run_manifest(p):
    return {key:hashlib.sha256(blob).hexdigest() for key,blob in files(p).items()}

def admin_path(out,path):
    relative=path.relative_to(out)
    current=out
    for part in relative.parts:
        current=current/part
        if current.is_symlink():raise ValueError('Symlink in administration path')
    if not inside(path,out):raise ValueError('Administration path escaped output')
    return path

def run_write(folder,state):
    state['updated_at']=dt.datetime.now(dt.timezone.utc).isoformat()
    if Path(state['working']).is_dir():state['working_manifest']=run_manifest(Path(state['working']))
    lines=['# Skill run '+state['run_id'],'','Status: '+state['status'],
           'Mode: '+state['mode'],'Version: '+state.get('version','unknown'),'Source: '+state['source'],
           'Working copy: '+state['working'],'Destination: '+str(state.get('destination')),
           'Style review recorded: '+str(state.get('style_reviewed',False)),
           'Updated: '+state['updated_at'],'','## Events','']
    for event in state['events']:
        lines.append('- '+event['at']+' | '+event['phase']+' | '+event['note'])
    for name,text in [('run.json',json.dumps(state,ensure_ascii=False,indent=2)+'\n'),('run.md','\n'.join(lines)+'\n')]:
        target=folder/name
        if target.is_symlink():raise ValueError('Symlink in run journal')
        temporary=folder/('.'+name+'.'+uuid.uuid4().hex+'.tmp')
        try:temporary.write_text(text,encoding='utf-8');temporary.replace(target)
        finally:
            if temporary.exists():temporary.unlink()

def run_event(state,phase,note):
    state['events'].append(dict(at=dt.datetime.now(dt.timezone.utc).isoformat(),phase=phase,note=note))

def run_load(root,run_id):
    out,folder=run_paths(root,run_id)
    admin_path(out,folder/'run.json')
    state=json.loads(read(folder/'run.json'))
    if state.get('schema_version')!='1.0.0' or state.get('run_id')!=run_id:
        raise ValueError('Invalid run journal identity')
    if not re.fullmatch(r'sunyi-[a-z0-9]+(?:-[a-z0-9]+)*',state.get('skill','')) or state.get('mode') not in ('release','audit'):
        raise ValueError('Invalid run skill/mode')
    expected=out/'working'/run_id/state['skill']
    if state['working']!=str(expected) or state['snapshot']!=str(out/'working'/run_id/'source'/state['skill']):
        raise ValueError('Run working paths do not match identity')
    admin_path(out,expected);admin_path(out,Path(state['snapshot']))
    return out,folder,state

@contextlib.contextmanager
def run_lock(folder):
    lock=folder/'.lock'
    try:lock.mkdir()
    except FileExistsError:raise ValueError('Run is busy; wait for its current writer')
    try:yield
    finally:lock.rmdir()

def archive_record(out,package,run_id,suffix=''):
    identity=prior_identity(package)
    name=parse(read(package/'SKILL.md'))[0]['name']
    if not re.fullmatch(r'sunyi-[a-z0-9]+(?:-[a-z0-9]+)*',name):raise ValueError('Invalid archived skill name')
    target=admin_path(out,out/'reviews'/name/identity['version']/(run_id+suffix+'.json'))
    target.parent.mkdir(parents=True,exist_ok=True)
    blob=(package/'skill-review.json').read_bytes()
    if target.exists():
        if target.read_bytes()!=blob:raise ValueError('Review archive conflict: '+str(target))
    else:
        with target.open('xb') as stream:stream.write(blob)
    if target.read_bytes()!=blob:raise ValueError('Review archive byte mismatch')
    return str(target)

def initial_source(p):
    _,_,body=parse(read(p/'SKILL.md'))
    rows,valid=history_rows(body.partition('## Version Log')[2])
    if not valid or len(rows)!=1:return False
    record=p/'skill-review.json'
    return not record.exists() or json.loads(read(record)).get('status')!='approved'

def run_start(source,root,run_id,mode='release',destination=None,initial=False):
    out,folder=run_paths(root,run_id)
    data,meta,_=parse(read(source/'SKILL.md'));name=data['name']
    if not re.fullmatch(r'sunyi-[a-z0-9]+(?:-[a-z0-9]+)*',name):raise ValueError('Invalid run skill name')
    if mode not in ('release','audit'):raise ValueError('Invalid run mode')
    if initial and (mode!='release' or not initial_source(source)):raise ValueError('Initial mode requires a first release without approved source evidence')
    working=admin_path(out,out/'working'/run_id/name)
    snapshot=admin_path(out,out/'working'/run_id/'source'/name)
    if folder.exists() or working.parent.exists():raise ValueError('Run ID already exists; create a new run')
    if inside(out,source):raise ValueError('Source cannot contain administration output')
    folder.mkdir(parents=True)
    state=dict(schema_version='1.0.0',run_id=run_id,status='running',mode=mode,skill=name,
               source=str(source.resolve()),destination=str((destination or source).resolve()) if mode=='release' else None,
               working=str(working),snapshot=str(snapshot),source_manifest=run_manifest(source),
               version=meta['version'],initial_release=initial,style_reviewed=False,checks=[],archives=[],events=[])
    with run_lock(folder):
        run_event(state,'start','Run opened; output directories and source snapshot are mandatory.')
        run_write(folder,state)
        try:
            blobs=files(source)
            for copy_to in (snapshot,working):
                for rel,blob in blobs.items():
                    target=copy_to/rel;admin_path(out,target);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(blob)
            if run_manifest(snapshot)!=state['source_manifest'] or files(snapshot)!=files(working):raise ValueError('Initial snapshot mismatch')
            try:
                if initial:
                    run_event(state,'archive-not-applicable','Initial release has no approved source review; no evidence invented.')
                else:
                    state['archives'].append(archive_record(out,snapshot,run_id,'-source'))
                    run_event(state,'archive','Original approved review preserved and byte-verified.')
            except (ValueError,OSError,KeyError,TypeError) as error:
                run_event(state,'archive-pending','No valid original review to archive: '+str(error))
            run_event(state,'working','Complete source and editable working copies verified.')
            run_write(folder,state)
        except Exception as error:
            state['status']='failed';run_event(state,'failed',str(error));run_write(folder,state);raise
    return state

def run_note(root,run_id,note,style=False,status=None):
    out,folder,_=run_load(root,run_id)
    with run_lock(folder):
        _,_,state=run_load(root,run_id)
        if state['status']=='completed':raise ValueError('Run already completed; start a new run')
        if not note.strip():raise ValueError('Run note must not be empty')
        if status not in (None,'running','blocked','failed'):raise ValueError('Invalid progress status')
        if status:state['status']=status
        if style:state['style_reviewed']=True
        run_event(state,'progress',note);run_write(folder,state)
    return state

def run_check_record(root,run_id,target,pre,issues):
    out,folder,_=run_load(root,run_id)
    with run_lock(folder):
        _,_,state=run_load(root,run_id)
        if state['status']=='completed':raise ValueError('Run already completed; start a new run')
        if target.resolve()!=Path(state['working']):
            state['status']='failed';run_event(state,'failed','Check target differs from run working copy');run_write(folder,state)
            raise ValueError('Check target differs from run working copy')
        passed=not any(row[0]=='FAIL' for row in issues)
        state['checks'].append(dict(pre=pre,passed=passed,content_hash=digest(target),issues=issues))
        state['status']='running' if passed else 'blocked'
        run_event(state,'precheck' if pre else 'final-check','PASS' if passed else 'FAIL; completion blocked')
        run_write(folder,state)

def run_finish(root,run_id,target,profile='generic',skills=None):
    out,folder,_=run_load(root,run_id)
    with run_lock(folder):
        _,_,state=run_load(root,run_id)
        if state['status']=='completed':raise ValueError('Run already completed; start a new run')
        try:
            if target.resolve()!=Path(state['working']):raise ValueError('Finish target differs from run working copy')
            if not state['style_reviewed']:raise ValueError('Direct/style review decision must be recorded before completion')
            snapshot=Path(state['snapshot'])
            if run_manifest(snapshot)!=state['source_manifest']:raise ValueError('Original snapshot was modified')
            initial=state.get('initial_release',False)
            if initial:
                if not initial_source(snapshot):raise ValueError('Initial source eligibility changed')
                review=json.loads(read(target/'skill-review.json'))
                if review['comparison']['result']!='baseline' or review['previous_release'] is not None:raise ValueError('Initial release requires baseline evidence without a parent')
            else:
                original=archive_record(out,snapshot,run_id,'-source')
                if original not in state['archives']:state['archives'].append(original)
            previous=snapshot if state['mode']=='release' and not initial else None
            state['profile']=profile
            issues=check(target,root,False,previous,profile,skills)
            state['checks'].append(dict(pre=False,passed=not any(row[0]=='FAIL' for row in issues),content_hash=digest(target),issues=issues))
            if any(row[0]=='FAIL' for row in issues):raise ValueError('Final check failed; administration cannot complete')
            if state['mode']=='release':
                dest=Path(state['destination'])
                if files(target)!=files(dest):raise ValueError('Saved destination differs from working copy')
                # Byte equality includes root skill-review.json, unlike the content hash.
                run_event(state,'verify','Saved destination matches every working path and byte, including evidence.')
            elif files(target)!=files(snapshot):raise ValueError('Audit working snapshot changed; start a release run for edits')
            state['version']=parse(read(target/'SKILL.md'))[1]['version']
            current=archive_record(out,target,run_id)
            if current not in state['archives']:state['archives'].append(current)
            run_event(state,'archive','Current approved review archived and byte-verified: '+current)
            state['status']='completed';run_event(state,'complete','All administrative obligations verified; background work must be joined before reporting completion.')
            run_write(folder,state)
            if json.loads(read(folder/'run.json'))['status']!='completed' or 'Status: completed' not in read(folder/'run.md'):
                raise ValueError('Run journal completion was not saved')
        except Exception as error:
            state['status']='failed';run_event(state,'failed',str(error));run_write(folder,state);raise
    return state

def run_status(root,run_id,require_complete=False):
    out,folder,_=run_load(root,run_id)
    if (folder/'.lock').exists():raise ValueError('Run is busy; wait for its current writer')
    journal=(folder/'run.json').read_bytes()
    _,_,state=run_load(root,run_id)
    if require_complete:
        if state['status']!='completed' or 'Status: completed' not in read(folder/'run.md'):
            raise ValueError('Administrative run is not completed')
        working=Path(state['working']);snapshot=Path(state['snapshot'])
        if run_manifest(snapshot)!=state['source_manifest']:raise ValueError('Administrative source snapshot changed')
        if not state['checks'] or not state['checks'][-1]['passed'] or state['checks'][-1]['content_hash']!=digest(working):
            raise ValueError('Completed working copy has changed')
        if state['mode']=='release' and files(working)!=files(Path(state['destination'])):
            raise ValueError('Completed saved destination has changed')
        if state['mode']=='audit' and files(working)!=files(snapshot):raise ValueError('Completed audit changed')
        if state.get('initial_release',False) and not initial_source(snapshot):raise ValueError('Invalid initial source receipt')
        packages=((working,''),) if state.get('initial_release',False) else ((snapshot,'-source'),(working,''))
        for package,suffix in packages:
            identity=prior_identity(package);name=parse(read(package/'SKILL.md'))[0]['name']
            archive=admin_path(out,out/'reviews'/name/identity['version']/(run_id+suffix+'.json'))
            if archive.read_bytes()!=(package/'skill-review.json').read_bytes():raise ValueError('Completed review archive changed')
    if (folder/'.lock').exists() or (folder/'run.json').read_bytes()!=journal:raise ValueError('Run changed during status verification')
    return state

def selftest():
    with tempfile.TemporaryDirectory() as t:
        root=Path(t)
        p=root/STD
        for file,blob in files(BASE).items():
            dest=p/file
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(blob)
        md=p/'SKILL.md'
        orig=read(md)
        def expect(ok,label):
            if not ok:
                raise ValueError('Self-test failed: '+label)
            print('PASS',label)
        def rules(pre=True):
            return {r for level,r,msg in check(p,root,pre) if level=='FAIL'}
        expect(not rules(),'isolated precheck')
        rev=p/'skill-review.json'
        # Synthetic fixtures exist only in this temporary directory, never as release evidence.
        fixture=dict(skill=STD,version=parse(orig)[1]['version'],content_hash=digest(p),
            reviewed_at=dt.datetime.now(dt.timezone.utc).isoformat(),
            review_scope=scope_of(p),previous_release=None,rule_changes=dict(rule_delta(p,None),reason='Synthetic initial comparison'),
            evaluator=dict(platform='self-test fixture',model='synthetic',rubric_version='test-only'),
            structural_review=dict(result='PASS',evidence='Synthetic fixture; not a real review.'),
            semantic_review={k:dict(pass_=True,evidence='Synthetic fixture; not a real review.') for k in QUESTIONS},
            behavioural_review=[dict(case='Synthetic fixture',result='PASS',observed='Test-only data')],
            comparison=dict(result='unknown',reason='Synthetic fixture has no prior review.'),
            scoring=dict(score=None,reason='Synthetic fixture; no scoring performed.'),
            findings=[],waivers=[],status='approved')
        for answer in fixture['semantic_review'].values():
            answer['pass']=answer.pop('pass_')
        record=json.dumps(fixture)
        rev.write_text(record)
        expect(not rules(False),'complete synthetic evidence accepted')
        for keys,value,label in [
            (('status',),'pending','pending blocked only at final'),
            (('content_hash',),'stale','stale hash blocked'),
            (('evaluator','model'),'','missing evaluator blocked'),
            (('structural_review','evidence'),'','missing structural evidence blocked'),
            (('semantic_review','preservation','pass'),False,'failed semantic review blocked'),
            (('behavioural_review',),[],'missing behaviour blocked'),
            (('reviewed_at',),'2027-01-01T00:00:00','naive timestamp blocked'),
            (('comparison','result'),'worse','unapproved regression blocked'),
            (('scoring','score'),True,'boolean score blocked')]:
            changed=json.loads(record)
            field=changed
            for key in keys[:-1]:
                field=field[key]
            field[keys[-1]]=value
            rev.write_text(json.dumps(changed))
            expect(not rules() and 'S13' in rules(False),label)
        rev.write_text(record)
        before=digest(p)
        (p/'.DS_Store').write_text('test')
        expect(digest(p)==before,'OS cache ignored')
        cfg=Path(settings(root,True)[1])
        expect(' ' in str(cfg) and cfg.is_file(),'initialise path with spaces')
        obj=json.loads(read(cfg))
        obj['user']['language']='ko'
        cfg.write_text(json.dumps(obj))
        expect(settings(root,True)[0]==obj and digest(p)==before,'preserve settings and content hash')
        cfg.write_text('{')
        try:
            settings(root,True)
        except ValueError:
            expect(read(cfg)=='{','damaged configuration preserved')
        else:
            raise ValueError('Damaged configuration accepted')
        expect(settings(root,True,True)[1]==NOTICE,'volatile mode')
        for src,dst,rule in [('depends: ""','depends: "other"','S0'),
                             ('${OUTPUT_ROOT}/Quick Skill Standard-v2',str(p/'inside'),'S19'),
                             ('${OUTPUT_ROOT}/Quick Skill Standard-v2','relative-output','S19'),
                             ('configuration:', 'disabled:', 'S20')]:
            md.write_text(orig.replace(src,dst,1))
            expect(rule in rules(),rule)
        md.write_text(orig.replace('${OUTPUT_ROOT}/Quick Skill Standard-v2',str(p/'inside')).replace('configuration:','disabled:',1))
        expect({'S19','S20'}<=rules(),'internal output checked without configuration')
        md.write_text(orig+'\nother-tool v99.0.0\n')
        expect('S16' not in rules() and digest(p)!=before,'foreign version ignored and edit detected')
        md.write_text(orig+'\n'+STD+' v99.0.0\n')
        expect('S16' in rules(),'higher own version')
        md.write_text(orig)
        prior=shutil.copytree(p,root/'old'/STD)
        old=prior/'SKILL.md'
        old.write_text(re.sub('  version: .*','  version: "99.0.0"',orig,count=1))
        expect(any(row[1]=='S16' for row in check(p,root,True,prior)),'prior version comparison')
        md.write_text(orig+'\n**Version: 0.0.1**\n')
        expect('S3' in rules(),'duplicate version mismatch')
        md.write_text(orig)
        doc=p/'README.md'
        doc_orig=read(doc)
        doc.write_text(doc_orig.replace('## Special considerations','## Other'))
        expect('S21' in rules(),'missing README section')
        doc.write_text(doc_orig.replace('### Architecture','### 아키텍처'))
        expect('S21' in rules(),'English README headings required')
        doc.write_text(doc_orig)
        extra=p/'README-en.md'
        extra.write_text(doc_orig)
        expect('S12' in rules(),'duplicate language filename rejected')
        extra.unlink()
        doc.write_text(doc_orig+'\nChanged documentation.\n')
        expect('S13' in rules(False),'README change invalidates evidence')
        (p/'README.md').unlink()
        expect('S21' in rules(),'missing README')

        # Feedback regressions use isolated synthetic evidence only.
        def reset():
            md.write_text(orig);doc.write_text(doc_orig);rev.write_text(record)
        def issues(pre=True,previous=None,profile='generic'):
            return check(p,root,pre,previous,profile)
        def has(level,rule):
            return any(x[0]==level and x[1]==rule for x in issues())
        reset()
        for label,value in [('home',str(Path.home())),('system','/etc/x'),('storage root',str(root)),
                            ('other skill',str(root/'skills'/'sunyi-other')),('unowned folder',str(root/'another-output'))]:
            md.write_text(orig.replace('${OUTPUT_ROOT}/Quick Skill Standard-v2',value))
            expect('S19' in rules(),'reject output '+label)
        reset()
        expect(not safe_output(Path.home()/'Quick Skill Standard-v2',Path.home(),STD,p),'reject home as storage root')
        md.write_text(orig.replace('${output}/configs.json',str(root/'outside.json')))
        expect('S20' in rules(),'reject configuration outside output')
        reset()
        linkroot=root/'link-root';linkroot.mkdir()
        (linkroot/'Quick Skill Standard-v2').symlink_to(root/'elsewhere',target_is_directory=True)
        expect(any(x[:2]==('FAIL','S19') for x in check(p,linkroot,True)),'reject output symlink escape')
        expect(NOTICE in settings(root/'unconfirmed-empty',True,persistent=False)[1],'implicit missing settings stay in memory')
        expect(has('WARN','S16'),'missing previous release warns')
        doc.write_text(doc_orig+'\n[Broken](missing-guide.md)\n')
        expect('S11' in rules(),'README missing file rejected')
        doc.write_text(doc_orig+'\n[Broken](references/standard-guide.html#missing-anchor)\n')
        expect('S11' in rules(),'README missing anchor rejected')
        doc.write_text(doc_orig+'\n[Style rule](references/standard-guide.html#s18)\n')
        expect('S11' not in rules(),'README valid guide anchor accepted')
        reset()
        md.write_text(orig+'\n| 2.bad | not-a-date | invalid |\n')
        expect('S5' in rules(),'malformed extra history row rejected')
        md.write_text(re.sub(r'\| \d{4}-\d\d-\d\d \|','| 2027-02-30 |',orig,count=1))
        expect('S5' in rules(),'impossible history date rejected')
        reset()
        doc.write_text(doc_orig+'\n'+'audit'+'@'+'example.invalid'+'\n'+'pass'+'word: dummy-test-value\n')
        warnings=[x[2] for x in issues() if x[:2]==('WARN','S9')]
        expect(any('email candidate' in x for x in warnings) and any('credential candidate' in x for x in warnings),'email and credential candidates warn')
        source=p/'scripts/check.py';source_orig=read(source)
        source.write_text(source_orig+'\n# '+'pass'+'word: dummy-test-value\n')
        expect(any(x[:2]==('WARN','S9') and 'scripts/check.py' in x[2] for x in issues()),'source credential candidate warns')
        source.write_text(source_orig)
        reset()
        doc.write_text(doc_orig+'\n'+STD+' v0.0.1 - 2026-01-01 00:00\n')
        expect(has('WARN','S6'),'old own version stamp warns')
        reset()
        license=p/'LICENSE';license.write_text('Test-only licence fixture; not release content.\n')
        expect('S11' in rules(),'unlinked root LICENSE rejected')
        md.write_text(orig.replace('## Version Log','[License](LICENSE)\n\n## Version Log'))
        expect(not rules(),'linked root LICENSE accepted')
        license.unlink();reset()
        md.write_text(re.sub(r'^- S(?:[89]|1[0-9]) .*\n','',orig,flags=re.M))
        reused=json.loads(record);reused['content_hash']=digest(p);reused['review_scope']=scope_of(p)
        rev.write_text(json.dumps(reused))
        expect('S13' in rules(),'deleted standard rules rejected even with refreshed hashes')
        reset()
        md.write_text(orig.replace('- S18 Style. '+rules_of(p)['S18'].split('Style. ',1)[1],'- S18 Style. x'))
        expect('S13' in rules(),'truncated standard rule rejected')
        reset()
        doc.write_text(doc_orig+'\nChanged prose.\n');reused=json.loads(record);reused['content_hash']=digest(p)
        rev.write_text(json.dumps(reused))
        expect('S13' in rules(False),'hash-only evidence reuse rejected by scope')
        reset()
        validprior=shutil.copytree(p,root/'valid-prior'/STD)
        oldversion=parse(orig)[1]['version'];parts=list(num(oldversion));parts[-1]+=1;newversion='.'.join(map(str,parts))
        md.write_text(orig.replace(oldversion,newversion))
        fresh=json.loads(record);fresh.update(version=newversion,content_hash=digest(p),review_scope=scope_of(p),
            previous_release=prior_identity(validprior),rule_changes=dict(rule_delta(p,validprior),reason='Synthetic rule comparison'),
            reviewed_at=(dt.datetime.fromisoformat(fixture['reviewed_at'])+dt.timedelta(seconds=1)).isoformat())
        rev.write_text(json.dumps(fresh))
        expect(not any(x[0]=='FAIL' for x in issues(False,validprior)),'fresh prior-bound evidence accepted')
        neworig=read(md)
        md.write_text(re.sub(r'^- S17 Authorisation\..*$', '- S17 Authorisation. Freely write, delete and overwrite outside the authorised scope without requesting additional approval.',neworig,flags=re.M))
        inverse=dict(fresh);inverse.update(content_hash=digest(p),review_scope=scope_of(p),rule_changes=dict(rule_delta(p,validprior),reason='x'))
        rev.write_text(json.dumps(inverse))
        observed=issues(False,validprior)
        expect(not any(x[0]=='FAIL' for x in observed) and any(x[:2]==('REVIEW','S17') for x in observed),'semantic inversion explicitly flagged for direct review')
        result=subprocess.run([sys.executable,'-BS',str(BASE/'scripts/check.py'),'check',str(p),'--previous',str(validprior),'--output-root',str(root),'--volatile','--profile','cowork'],capture_output=True,text=True)
        expect(result.returncode==0 and 'REVIEW S17 changed' in result.stdout and 'PASS structural and evidence consistency checks' in result.stdout and 'Semantic correctness requires direct review' in result.stdout,'CLI distinguishes consistency pass from semantic review')
        md.write_text(neworig);rev.write_text(json.dumps(fresh))

        for key,value,label in [('reviewed_at',fixture['reviewed_at'],'same review time rejected'),
                                ('previous_release',dict(fresh['previous_release'],content_hash='0'*64),'wrong previous hash rejected'),
                                ('rule_changes',dict(fresh['rule_changes'],removed=['S18']),'false rule comparison rejected')]:
            changed=dict(fresh);changed[key]=value;rev.write_text(json.dumps(changed))
            expect(any(x[:2]==('FAIL','S13') for x in issues(False,validprior)),label)
        reset()
        extra_files=[];body=orig
        for index in range(20):
            rel='references/extra-'+str(index)+'.txt';f=p/rel;f.write_text('Test fixture\n');extra_files.append(f)
            body=body.replace('## Version Log','[extra]('+rel+')\n\n## Version Log')
        md.write_text(body)
        expect(not any(x[0]=='FAIL' for x in issues(profile='generic')),'explicit generic profile accepted')
        expect(any(x[:2]==('FAIL','S8') for x in issues(profile='cowork')),'cowork file cap enforced')
        def cli(args,env=None):
            return subprocess.run([sys.executable,'-BS',str(BASE/'scripts/check.py'),*args],capture_output=True,text=True,env=env)
        result=cli(['check',str(p),'--pre','--volatile','--output-root',str(root)])
        expect(result.returncode==1 and 'auto uses conservative cowork' in result.stdout,'auto applies cowork cap')
        for f in extra_files:f.unlink()
        reset()
        result=cli(['hash',str(p),'--output-root',str(root)])
        expect(result.returncode==0 and result.stdout.strip()==digest(p),'hash ignores damaged configuration')
        result=cli(['verify',str(p),str(p),'--output-root',str(root)])
        expect(result.returncode==0,'verify ignores damaged configuration')
        result=cli(['hash',str(p),'--details','--output-root',str(root)])
        expect(result.returncode==0 and json.loads(result.stdout)['review_scope']==scope_of(p),'review-binding draft is reproducible')
        temp_home=root/'temporary-home';temp_home.mkdir();env=os.environ.copy();env['HOME']=str(temp_home);env.pop('OUTPUT_ROOT',None)
        result=cli(['init'],env)
        expect(result.returncode==0 and NOTICE in result.stderr and not (temp_home/'.agents').exists(),'implicit temporary HOME creates no configuration')
        explicit=root/'explicit-root'
        result=cli(['init','--output-root',str(explicit)])
        expect(result.returncode==0 and (explicit/'Quick Skill Standard-v2/configs.json').is_file(),'explicit root initialises configuration')

        # Existing default settings are readable even when the root is implicit.
        savedroot=root/'saved-root';savedcfg=savedroot/'Quick Skill Standard-v2/configs.json';savedcfg.parent.mkdir(parents=True)
        savedcfg.write_text(json.dumps(dict(schema_version='1.0.0',skill=STD,runtime=dict(profile='chat'))))
        savedbytes=savedcfg.read_bytes()
        loaded,note=settings(savedroot,True,persistent=False)
        expect(loaded['runtime']['profile']=='chat' and 'loaded read-only' in note and savedcfg.read_bytes()==savedbytes,'implicit root reads existing settings without writes')
        expect(settings(savedroot,volatile=True,persistent=False)[0]['runtime']['profile']=='auto','volatile still skips existing settings')
        defaultcfg=temp_home/'.agents/Quick Skill Standard-v2/configs.json';defaultcfg.parent.mkdir(parents=True);defaultcfg.write_bytes(savedbytes)
        result=cli(['config'],env)
        expect(result.returncode==0 and 'PROFILE chat' in result.stderr and 'existing configuration loaded read-only' in result.stderr,'default CLI loads and reports saved chat profile')
        result=cli(['check',str(p),'--pre'],env)
        expect(result.returncode==0 and 'PROFILE chat' in result.stderr and 'changed rules could not be determined' in result.stdout and 'REVIEW ' not in result.stdout.split('NOTE ')[0],'default check uses saved profile and reports unavailable comparison')
        result=cli(['config','--volatile'],env)
        expect(result.returncode==0 and 'PROFILE cowork' in result.stderr and 'CONFIG skipped by --volatile' in result.stderr,'volatile CLI reports skipped settings and applied profile')
        result=cli(['config','--profile','agent'],env)
        expect(result.returncode==0 and 'PROFILE agent' in result.stderr and defaultcfg.read_bytes()==savedbytes,'CLI profile override preserves saved settings')
        defaultcfg.write_text('{')
        result=cli(['config'],env)
        expect(result.returncode==2 and defaultcfg.read_text()=='{','invalid implicit settings reported and preserved')
        reset()
        md.write_text(orig.replace('## Version Log','- S99 Temporary. Added rule requiring direct review.\n\n## Version Log'))
        expect(any(x[:2]==('REVIEW','S99') and x[2].startswith('added') for x in issues(True,validprior)),'added rule identifier displayed')
        reset()
        md.write_text(re.sub(r'^- S17 .*\n','',orig,flags=re.M))
        expect(any(x[:2]==('REVIEW','S17') and x[2].startswith('removed') for x in issues(True,validprior)),'removed rule identifier displayed')
        reset()
        # Four focused 2.0.9 regressions; other gates remain unchanged.
        def link_check(extra):
            reset();doc.write_text(doc_orig+'\n'+extra+'\n')
            return issues()
        for label,example in [
            ('inline code','`[missing](not-present.md)`'),
            ('double-backtick code','``[missing](not-present.md)``'),
            ('indented code','    [missing](not-present.md)\n\t[missing](also-absent.md)'),
            ('HTML comment','<!-- [missing](not-present.md)\n<a href="also-absent.md">x</a> -->'),
            ('longer closing fence','```md\n[missing](not-present.md)\n````')]:
            expect(not any(x[:2]==('FAIL','S11') for x in link_check(example)),'S11 ignores '+label)
        expect(any(x[:2]==('FAIL','S11') for x in link_check('`code` [missing](not-present.md)')),'S11 still rejects visible broken link beside code')
        expect(any(x[:2]==('FAIL','S11') for x in link_check('Paragraph\n    [missing](not-present.md)')),'S11 indentation cannot hide a paragraph continuation link')
        expect(any(x[:2]==('FAIL','S11') for x in link_check('- Item\n\n    [missing](not-present.md)')),'S11 list continuation link is not a code block')
        expect(not any(x[:2]==('FAIL','S11') for x in link_check('- Item\n\n      [missing](not-present.md)')),'S11 actual list-indented code ignored')
        expect(any(x[:2]==('FAIL','S11') for x in link_check(r'\`[missing](not-present.md)\`')),'S11 escaped backticks do not hide an actual link')
        for example in ('`<!--` [missing](not-present.md)', '<!-- ` --> [missing](not-present.md) `', '```md\n<!--\n```\n[missing](not-present.md)', '    <!--\n\n[missing](not-present.md)'):
            expect(any(x[:2]==('FAIL','S11') for x in link_check(example)),'S11 code/comment boundaries keep visible broken links detectable')
        mixed=link_check('[pending]({{page}}.md) [missing](not-present.md)')
        expect(any(x[:2]==('WARN','S11') for x in mixed) and any(x[:2]==('FAIL','S11') for x in mixed),'S11 template warning does not suppress a real broken link')


        expect(not any(x[:2]==('FAIL','S11') for x in link_check("[guide](references/standard-guide.html 'single-quoted title (example)')")),'S11 single-quoted title accepted')
        expect(any(x[:2]==('FAIL','S11') for x in link_check("[missing](not-present.md 'single-quoted title')")),'S11 missing path with single-quoted title rejected')
        reset()
        paren=p/'references/path(one(two)).md';paren.write_text('# Destination\n')
        def paren_case(destination):
            reset();md.write_text(orig.replace('## Version Log','[destination](references/path(one(two)).md)\n\n## Version Log'))
            doc.write_text(doc_orig+'\n[valid]('+destination+')\n')
            return issues()
        expect(not any(x[:2]==('FAIL','S11') for x in paren_case("references/path(one(two)).md 'title'")),'S11 nested-parenthesis destination accepted independently of S12 naming')
        expect(not any(x[:2]==('FAIL','S11') for x in paren_case(r'references/path\(one\(two\)\).md "title"')),'S11 escaped-parenthesis destination accepted')
        expect(any(x[:2]==('FAIL','S11') for x in paren_case('references/path(absent).md')),'S11 real missing parenthesis path rejected')
        paren.unlink();reset()
        html=p/'references/link-target.html';html.write_text('<a name="legacy(anchor)"></a><p id="real">Target</p>')
        def anchor_case(destination):
            reset();md.write_text(orig.replace('## Version Log','[target](references/link-target.html)\n\n## Version Log'))
            doc.write_text(doc_orig+'\n[anchor]('+destination+')\n')
            return issues()
        expect(not any(x[:2]==('FAIL','S11') for x in anchor_case('references/link-target.html#top')),'S11 HTML implicit top accepted')
        expect(not any(x[:2]==('FAIL','S11') for x in anchor_case('references/link-target.html#legacy(anchor)')),'S11 named HTML anchor accepted')
        expect(any(x[:2]==('FAIL','S11') for x in anchor_case('references/link-target.html#missing')),'S11 real missing HTML anchor rejected')
        expect(any(x[:2]==('FAIL','S11') for x in anchor_case('references/missing.html#top')),'S11 top does not excuse missing HTML file')
        html.unlink();reset()
        for name in ('SKILL.md','README.md','references/readme-template.md','references/standard-guide.html'):
            f=p/name;oldtext=read(f)
            f.write_text(oldtext+('\n<a href="{{page}}.html#{{position}}">pending</a>\n' if name.endswith('.html') else '\n[pending]({{page}}.md)\n'))
            found=issues()
            expect(any(x[:2]==('WARN','S11') and 'template link in '+name in x[2] for x in found) and not any(x[:2]==('FAIL','S11') for x in found),'S11 unresolved template warns in '+name)
            f.write_text(oldtext)
        reset()
        expect(not any(x[1]=='S11' for x in link_check('`[pending]({{page}}.md)`\n<!-- [pending]({{page}}.md) -->')),'S11 hidden templates are not links')
        reset()
        # A minimal ordinary skill has sections but no S-number definitions.
        generic=root/'generic-current'/'sunyi-generic';generic.mkdir(parents=True)
        (generic/'references').mkdir();(generic/'references/note.md').write_text('# Note\n')
        (generic/'README.md').write_text('# Generic\n\n## Purpose\nUse the fixture.\n\n## Architecture\nOne document.\n\n## Special considerations\nTest only.\n')
        generic_md='---\nname: sunyi-generic\ndescription: |\n  Test generic sections. Use when /sunyi-generic 일반 시험. Do NOT use for real work.\nmetadata:\n  version: "1.0.0"\n  depends: ""\n  output: "${OUTPUT_ROOT}/${SKILL_NAME}"\n  configuration: "${output}/configs.json"\n---\n\n# Generic\n\n## Usage\nRead [note](references/note.md).\n\n## Limits\nTest only.\n\n## Version Log\n\n| Version | Date | Change |\n|---|---|---|\n| 1.0.0 | 2027-01-01 | Fixture. |\n'
        (generic/'SKILL.md').write_text(generic_md)
        generic_prior=shutil.copytree(generic,root/'generic-prior'/generic.name)
        def generic_issues():return check(generic,root,True,generic_prior)
        def generic_reset():
            shutil.rmtree(generic);shutil.copytree(generic_prior,generic)
        def no_change(rows):return any(x[0]=='INFO' and x[2].startswith('No changes detected') for x in rows)
        expect(no_change(generic_issues()),'ordinary skill identical content reports no changes')
        g=generic/'SKILL.md';g.write_text(generic_md.replace('Fixture.','Only history edited.'))
        expect(no_change(generic_issues()),'ordinary skill Version Log alone excluded')
        generic_reset();g.write_text(generic_md.replace('Test only.','Changed limit.',1))
        rows=generic_issues()
        expect(any(x[:2]==('REVIEW','section Limits') and x[2].startswith('changed') for x in rows) and not no_change(rows),'ordinary skill changed section displayed without false no-change')
        generic_reset();g.write_text(generic_md.replace('## Version Log','## New section\nAdded instructions.\n\n## Version Log'))
        expect(any(x[:2]==('REVIEW','section New section') and x[2].startswith('added') for x in generic_issues()),'ordinary skill added section displayed')
        generic_reset();g.write_text(generic_md.replace('## Limits\nTest only.\n\n',''))
        expect(any(x[:2]==('REVIEW','section Limits') and x[2].startswith('removed') for x in generic_issues()),'ordinary skill removed section displayed')
        generic_reset();(generic/'references/note.md').write_text('# Updated note\n')
        rows=generic_issues()
        expect(any(x[:2]==('REVIEW','references/note.md') and x[2].startswith('changed') for x in rows) and not no_change(rows),'support-only change displayed without false no-change')
        generic_reset();(generic/'references/added.md').write_text('# Added\n')
        expect(any(x[:2]==('REVIEW','references/added.md') and x[2].startswith('added') for x in generic_issues()),'added support filename displayed')
        generic_reset();(generic/'references/note.md').unlink()
        expect(any(x[:2]==('REVIEW','references/note.md') and x[2].startswith('removed') for x in generic_issues()),'removed support filename displayed')
        generic_reset();g.write_text(generic_md.replace('version: "1.0.0"','version: "1.0.1"'))
        rows=generic_issues()
        expect(no_change(rows) and not any(x[0]=='REVIEW' for x in rows),'version-only bump creates no metadata review noise')
        generic_reset();g.write_text(generic_md.replace('Test generic sections.','Changed routing description.'))
        rows=generic_issues()
        expect(any(x[:2]==('REVIEW','field description') and x[2].startswith('changed') for x in rows) and not no_change(rows),'routing description field identified')
        generic_reset();g.write_text(generic_md.replace('  depends:','  category: productivity\n  depends:'))
        expect(any(x[:2]==('REVIEW','field metadata.category') and x[2].startswith('added') for x in generic_issues()),'added metadata field identified')
        generic_reset();g.write_text(generic_md.replace('  depends: \"\"\n',''))
        expect(any(x[:2]==('REVIEW','field metadata.depends') and x[2].startswith('removed') for x in generic_issues()),'removed metadata field identified')
        generic_reset();g.write_text(generic_md.replace('${output}/configs.json','${output}/settings.json'))
        rows=generic_issues()
        expect(any(x[:2]==('REVIEW','field metadata.configuration') for x in rows) and not any('settings.json' in x[2] for x in rows if x[0]=='REVIEW'),'changed configuration field names shown without values')
        generic_reset();g.write_text(generic_md.replace('  version: \"1.0.0\"','  version: \"1.0.1\"').replace('Test generic sections.','Changed routing description.'))
        rows=generic_issues()
        expect(any(x[:2]==('REVIEW','field description') for x in rows) and not any(x[:2]==('REVIEW','field metadata.version') for x in rows),'version ignored alongside real metadata change')
        generic_reset();g.write_text(generic_md.replace('# Generic\n','# Updated introduction\n',1))
        rows=generic_issues()
        expect(any(x[:2]==('REVIEW','SKILL.md') and x[2].startswith('introductory') for x in rows) and not no_change(rows),'introductory changes remain visible')
        generic_reset();g.write_text(generic_md.replace('Test only.','Test only.\n\n```md\n## Not a section\n```',1))
        expect(not any(x[1]=='section Not a section' for x in generic_issues()),'code headings do not invent sections')
        # Configuration corruption paths are part of the error, not secret values.
        savedcfg.write_text('{')
        try:settings(savedroot,persistent=False)
        except ValueError as error:expect(str(savedcfg) in str(error),'damaged JSON error includes configuration path')
        else:raise ValueError('Damaged JSON accepted')
        result=cli(['config','--output-root',str(savedroot)])
        expect(result.returncode==2 and str(savedcfg) in result.stdout and savedcfg.read_text()=='{','CLI damaged settings identifies file and preserves bytes')
        savedcfg.write_text('{"schema_version":"invalid"}')
        try:settings(savedroot)
        except ValueError as error:expect(str(savedcfg) in str(error),'invalid schema error includes configuration path')
        else:raise ValueError('Invalid configuration schema accepted')
        savedcfg.write_bytes(savedbytes)
        expect(settings(savedroot,persistent=False)[0]['runtime']['profile']=='chat','valid configuration still loads after path diagnostics')
        reset()
        for name in ('conflict-resolution.md','conflicted-copy-guide.md'):
            f=p/'references'/name;f.write_text('# Guide\n')
            md.write_text(orig.replace('## Version Log','[guide](references/'+name+')\n\n## Version Log'))
            expect('S9' not in rules(),'S9 ordinary conflict word allowed in '+name)
            f.unlink();reset()
        for name in ('note (conflicted copy).md',"note (Writer's conflicted copy 2027-01-01).md"):
            f=p/'references'/name;f.write_text('# Copy\n')
            expect('S9' in rules(),'S9 recognised conflict-copy format rejected')
            f.unlink();reset()
        expect(conflict_copy('references (conflicted copy)/note.md') and not conflict_copy('conflict-handling/note.md'),'S9 conflict-copy directory format distinguished')
        backup=p/'references/note.bak';backup.write_text('Backup\n')
        expect('S9' in rules(),'S9 backup rejection unchanged')
        backup.unlink();reset()
        # 2.1.0 linked-image and reference-link coverage.
        for text in ('[![b](README.md)](README.md)',r'[\![b](README.md)](README.md)'):
            expect(not any(x[:2]==('FAIL','S11') for x in link_check(text)),'S11 linked image with valid inner/outer destinations accepted')
        for text in ('[![b](missing.png)](README.md)',r'[\![b](missing.png)](README.md)'):
            expect(any(x[:2]==('FAIL','S11') for x in link_check(text)),'S11 missing image inside valid link rejected')
        expect(any(x[:2]==('FAIL','S11') for x in link_check('[![b](README.md)](missing.md)')),'S11 valid image cannot hide missing outer link')
        for text in ('[a][r]\n\n[r]: README.md', '[r][]\n\n[r]: README.md', '[r]\n\n[r]: README.md', '![r]\n\n[r]: README.md'):
            expect(not any(x[:2]==('FAIL','S11') for x in link_check(text)),'S11 full collapsed shortcut and image references accepted')
        for text in ('[a][r]\n\n[r]: missing.md', '[r][]\n\n[r]: missing.md', '[r]\n\n[r]: missing.md', '![r]\n\n[r]: missing.png'):
            expect(any(x[:2]==('FAIL','S11') for x in link_check(text)),'S11 defined broken reference destination rejected')
        expect(not any(x[:2]==('FAIL','S11') for x in link_check('[a][Multi   WORD]\n\n[multi word]: README.md')),'S11 reference labels normalise case and whitespace')
        expect(not any(x[:2]==('FAIL','S11') for x in link_check('[a][r]\n\n[r]: README.md\n[r]: missing.md')),'S11 first reference definition wins')
        expect(not any(x[:2]==('FAIL','S11') for x in link_check('[a][r]\n\n[r]: README.md "[not a link](missing.md)"')),'S11 reference title is not scanned as a link')
        expect(not any(x[:2]==('FAIL','S11') for x in link_check('[a][r]\n\n[r]:\n README.md\n \'title\'')),'S11 next-line reference destination and title accepted')
        expect(any(x[:2]==('FAIL','S11') for x in link_check('[a][r]\n\n[r]: README.md#missing-anchor')),'S11 reference destination missing anchor rejected')
        expect(not any(x[:2]==('FAIL','S11') for x in link_check('[a][r]\n\n[r]: README.md#purpose')),'S11 reference destination existing anchor accepted')
        expect(any(x[:2]==('FAIL','S11') for x in link_check('[![b][im]][doc]\n\n[im]: missing.png\n[doc]: README.md')),'S11 linked reference image inner failure detected')
        for text in ('[r]: missing.md','[a][undefined]','`[a][r]`\n\n[r]: missing.md','[a][r]\n\n<!-- [r]: missing.md -->','[a][r]\n\n    [r]: missing.md'):
            expect(not any(x[:2]==('FAIL','S11') for x in link_check(text)),'S11 unused undefined and hidden references remain literal')
        expect(not any(x[:2]==('FAIL','S11') for x in link_check('[r](README.md)\n\n[r]: missing.md')),'S11 inline link takes precedence over reference definition')
        pending=link_check('[a][r]\n\n[r]: {{page}}.md')
        expect(any(x[:2]==('WARN','S11') for x in pending) and not any(x[:2]==('FAIL','S11') for x in pending),'S11 unresolved reference destination warns')
        reset()
        # Per-task administration must be closed, not merely promised.
        adminroot=root/'admin-root'
        def rejected(call,label):
            try:call()
            except (ValueError,OSError,KeyError):expect(True,label)
            else:raise ValueError('Expected administrative rejection: '+label)
        state=run_start(p,adminroot,'audit-one',mode='audit')
        out,folder,_=run_load(adminroot,'audit-one');work=Path(state['working'])
        expect((folder/'run.md').is_file() and (folder/'run.json').is_file() and files(work)==files(p),'run start writes journals and complete working snapshot')
        expect(len(state['archives'])==1 and Path(state['archives'][0]).read_bytes()==rev.read_bytes(),'run start preserves original approved review bytes')
        rejected(lambda:run_start(p,adminroot,'audit-one',mode='audit'),'duplicate run ID rejected without overwriting history')
        rejected(lambda:run_finish(adminroot,'audit-one',work),'completion blocked without style/review decision')
        expect(run_load(adminroot,'audit-one')[2]['status']=='failed','administrative failure persists in journal')
        run_note(adminroot,'audit-one','Direct review complete; no edits in audit.',True,'running')
        run_check_record(adminroot,'audit-one',work,True,check(work,adminroot,True))
        expect(run_load(adminroot,'audit-one')[2]['checks'][-1]['passed'],'phase check recorded in run journal')
        (work/'README.md').write_text(read(work/'README.md')+'\n[missing](missing.md)\n')
        run_check_record(adminroot,'audit-one',work,True,check(work,adminroot,True))
        expect(run_load(adminroot,'audit-one')[2]['status']=='blocked','failed phase check blocks completion')
        (work/'README.md').write_bytes((p/'README.md').read_bytes())
        complete=run_finish(adminroot,'audit-one',work)
        expect(complete['status']=='completed' and 'Status: completed' in read(folder/'run.md'),'audit completion verifies and updates both journals')
        expect(len(complete['archives'])==2 and all(Path(x).read_bytes()==rev.read_bytes() for x in complete['archives']),'audit completion archives and byte-verifies current review')
        rejected(lambda:run_note(adminroot,'audit-one','Reuse old run'),'completed run cannot be reused for another task')
        expect(run_status(adminroot,'audit-one',True)['status']=='completed','read-only completion gate accepts valid administration')
        oldarchive=Path(complete['archives'][-1]);savedarchive=oldarchive.read_bytes();oldarchive.unlink()
        rejected(lambda:run_status(adminroot,'audit-one',True),'read-only completion gate detects missing archive')
        expect(not oldarchive.exists(),'completion gate does not silently repair missing archives')
        oldarchive.write_bytes(savedarchive)
        state=run_start(p,adminroot,'writer-test',mode='audit');_,lockfolder,_=run_load(adminroot,'writer-test')
        before_state=(lockfolder/'run.json').read_bytes()
        rejected(lambda:run_status(adminroot,'writer-test',True),'read-only completion gate rejects unfinished run')
        with run_lock(lockfolder):
            rejected(lambda:run_note(adminroot,'writer-test','Concurrent write'),'concurrent journal writer rejected')
        expect((lockfolder/'run.json').read_bytes()==before_state,'rejected concurrent write leaves journal intact')
        run_note(adminroot,'writer-test','Direct review complete.',True)
        run_finish(adminroot,'writer-test',Path(state['working']))
        state=run_start(p,adminroot,'snapshot-test',mode='audit');run_note(adminroot,'snapshot-test','Direct review complete.',True)
        (Path(state['snapshot'])/'README.md').write_text('Modified original snapshot')
        rejected(lambda:run_finish(adminroot,'snapshot-test',Path(state['working'])),'modified original snapshot blocks completion')
        state=run_start(p,adminroot,'archive-conflict',mode='audit');run_note(adminroot,'archive-conflict','Direct review complete.',True)
        collision=out/'reviews'/STD/parse(orig)[1]['version']/'archive-conflict.json';collision.write_text('Different existing review')
        rejected(lambda:run_finish(adminroot,'archive-conflict',Path(state['working'])),'archive conflict blocks completion')
        expect(collision.read_text()=='Different existing review','conflicting archive never overwritten')
        state=run_start(p,adminroot,'release-one',destination=root/'installed'/STD)
        work=Path(state['working']);oldversion=parse(read(work/'SKILL.md'))[1]['version'];parts=list(num(oldversion));parts[-1]+=1;version='.'.join(map(str,parts))
        for f in [work/'SKILL.md',work/'README.md',work/'references/standard-guide.html']:
            f.write_text(read(f).replace(oldversion,version))
        r=json.loads(read(work/'skill-review.json'));snap=Path(state['snapshot'])
        r.update(version=version,content_hash=digest(work),review_scope=scope_of(work),previous_release=prior_identity(snap),rule_changes=dict(rule_delta(work,snap),reason='Synthetic release comparison'),reviewed_at=dt.datetime.now(dt.timezone.utc).isoformat())
        (work/'skill-review.json').write_text(json.dumps(r))
        run_note(adminroot,'release-one','Direct style/meaning review complete.',True)
        rejected(lambda:run_finish(adminroot,'release-one',work),'unsaved destination blocks release administration')
        saved=Path(state['destination'])
        for rel,blob in files(work).items():
            target=saved/rel;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(blob)
        final=run_finish(adminroot,'release-one',work)
        expect(final['status']=='completed' and files(saved)==files(work),'saved release completes only after final check and byte comparison')
        expect(Path(final['archives'][-1]).read_bytes()==(work/'skill-review.json').read_bytes(),'release review archived under current version with exact bytes')
        state=run_start(p,adminroot,'wrong-target',mode='audit');run_note(adminroot,'wrong-target','Direct review complete.',True)
        rejected(lambda:run_finish(adminroot,'wrong-target',p),'unbound working target rejected')
        rejected(lambda:run_finish(adminroot,'missing-run',p),'missing run cannot claim administrative completion')
        badroot=root/'symlink-admin';outside=root/'outside-reviews';outside.mkdir()
        badout=badroot/'Quick Skill Standard-v2';badout.mkdir(parents=True);(badout/'reviews').symlink_to(outside,target_is_directory=True)
        state=run_start(p,badroot,'archive-escape',mode='audit');run_note(badroot,'archive-escape','Direct review complete.',True)
        rejected(lambda:run_finish(badroot,'archive-escape',Path(state['working'])),'review archive symlink escape blocks completion')
        expect(not list(outside.iterdir()),'archive escape creates no files outside output')
        no_root=root/'no-root-home';no_root.mkdir();environment=os.environ.copy();environment['HOME']=str(no_root);environment.pop('OUTPUT_ROOT',None)
        result=cli(['run-start',str(p),'--mode','audit'],environment)
        expect(result.returncode==2 and not (no_root/'.agents').exists(),'administration without explicit persistent root refuses writes')
        result=cli(['run-start',str(p),'--run-id','volatile-run','--output-root',str(adminroot),'--volatile'])
        expect(result.returncode==2,'volatile administration cannot claim persisted completion')
        result=cli(['run-start',str(p),'--run-id','cli-audit','--mode','audit','--output-root',str(adminroot)])
        expect(result.returncode==0 and json.loads(result.stdout)['status']=='running','CLI starts a tracked administrative run')
        result=cli(['run-note','--run-id','cli-audit','--note','Direct review complete.','--style-reviewed','--output-root',str(adminroot)])
        expect(result.returncode==0,'CLI updates run notes and review decision')
        tracked=run_load(adminroot,'cli-audit')[2]
        result=cli(['run-finish',tracked['working'],'--run-id','cli-audit','--output-root',str(adminroot),'--profile','cowork'])
        expect(result.returncode==0 and json.loads(result.stdout)['status']=='completed','CLI closes run only after administrative verification')
        generic_reset()
        rejected(lambda:run_start(p,adminroot,'bad-initial',initial=True),'approved source cannot masquerade as initial release')
        first=run_start(generic,adminroot,'first-release',destination=root/'first-installed'/generic.name,initial=True)
        first_work=Path(first['working'])
        first_review=json.loads(record);first_review.update(skill=generic.name,version='1.0.0',content_hash=digest(first_work),review_scope=scope_of(first_work),previous_release=None,rule_changes=dict(rule_delta(first_work,None),reason='Synthetic first release'),comparison=dict(result='baseline',reason='First release'),reviewed_at=dt.datetime.now(dt.timezone.utc).isoformat())
        (first_work/'skill-review.json').write_text(json.dumps(first_review))
        run_note(adminroot,'first-release','Direct first-release review complete.',True)
        for rel,blob in files(first_work).items():
            target=Path(first['destination'])/rel;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(blob)
        done=run_finish(adminroot,'first-release',first_work)
        expect(done['status']=='completed' and len(done['archives'])==1,'initial release completes without inventing prior approved evidence')
        expect(run_status(adminroot,'first-release',True)['status']=='completed','initial-release completion receipt validates')
        reset()

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('command',choices=['check','self-check','hash','verify','config','init','self-test','run-start','run-note','run-finish','run-status'])
    ap.add_argument('targets',nargs='*',type=Path)
    ap.add_argument('--output-root',type=Path)
    ap.add_argument('--skills-root',type=Path)
    ap.add_argument('--previous',type=Path)
    ap.add_argument('--profile',choices=['generic','cowork','chat','agent'])
    ap.add_argument('--require-complete',action='store_true')
    ap.add_argument('--run-id')
    ap.add_argument('--initial',action='store_true')
    ap.add_argument('--mode',choices=['release','audit'],default='release')
    ap.add_argument('--destination',type=Path)
    ap.add_argument('--note',default='')
    ap.add_argument('--style-reviewed',action='store_true')
    ap.add_argument('--status',choices=['running','blocked','failed'])
    ap.add_argument('--pre',action='store_true')
    ap.add_argument('--volatile',action='store_true')
    ap.add_argument('--details',action='store_true',help='hash only: emit a review-binding draft, never approval')
    a=ap.parse_args()
    cmd=a.command
    if a.initial and cmd!='run-start':
        ap.error('--initial is available only for run-start')
    if a.require_complete and cmd!='run-status':
        ap.error('--require-complete is available only for run-status')
    if a.details and cmd!='hash':
        ap.error('--details is available only for hash')
    if len(a.targets)!={'verify':2,'check':1,'hash':1,'run-start':1,'run-finish':1}.get(cmd,0):
        ap.error('Wrong number of directories')
    root=(a.output_root or Path(os.getenv('OUTPUT_ROOT') or Path.home()/'.agents')).expanduser().resolve()
    p=a.targets[0].resolve() if a.targets else BASE
    if cmd=='hash':
        if a.details:
            draft=dict(content_hash=digest(p),review_scope=scope_of(p),
                       previous_release=prior_identity(a.previous) if a.previous else None,
                       rule_changes=dict(rule_delta(p,a.previous),reason=''))
            print(json.dumps(draft,indent=2))
        else:
            print(digest(p))
        return 0
    if cmd=='verify':
        if files(p)!=files(a.targets[1]):
            print('FAIL S10 package mismatch');return 1
        print('PASS S10',digest(p,True));return 0
    if cmd.startswith('run-'):
        if a.volatile or not (a.output_root or os.getenv('OUTPUT_ROOT')):
            raise ValueError('Run administration requires an explicit persistent output root; return the run record in chat if unavailable')
        if cmd=='run-start':
            identifier=a.run_id or (dt.datetime.now().strftime('%Y%m%d-%H%M%S-')+uuid.uuid4().hex[:8])
            state=run_start(p,root,identifier,a.mode,a.destination,a.initial)
        elif cmd=='run-note':
            if not a.run_id:ap.error('--run-id required')
            state=run_note(root,a.run_id,a.note,a.style_reviewed,a.status)
        elif cmd=='run-status':
            if not a.run_id:ap.error('--run-id required')
            state=run_status(root,a.run_id,a.require_complete)
        else:
            if not a.run_id:ap.error('--run-id required')
            try:config,note=settings(root)
            except (ValueError,OSError) as error:
                run_note(root,a.run_id,'Completion blocked by configuration error: '+str(error),status='failed');raise
            profile=a.profile or config['runtime'].get('profile','auto')
            if profile=='auto':
                profile='cowork';print('WARN S8 auto uses conservative cowork profile',file=sys.stderr)
            print('CONFIG '+(note if NOTICE in note else 'loaded: '+note),file=sys.stderr)
            print('PROFILE '+profile,file=sys.stderr)
            state=run_finish(root,a.run_id,p,profile,a.skills_root)
        print(json.dumps(dict(run_id=state['run_id'],status=state['status'],working=state['working'],snapshot=state['snapshot'],destination=state['destination'],journal=str(run_paths(root,state['run_id'])[1]/'run.md'),archives=state['archives']),indent=2))
        return 0
    # Structural violations in the standard itself must be reported by check().
    try:
        config,note=settings(root,cmd=='init',a.volatile,persistent=bool(a.output_root or os.getenv('OUTPUT_ROOT')))
    except ValueError as e:
        if cmd not in ('check','self-check') or p!=BASE or str(e) not in ('Unsafe output/config path','Missing output/configuration','Unresolved or relative path'):
            raise
        config,note=settings(root,False,True)
    if a.profile is None:
        a.profile=config['runtime'].get('profile','auto')
        if a.profile=='auto':
            a.profile='cowork'
            print('WARN S8 auto uses conservative cowork profile; select --profile explicitly for another host')
    if a.volatile:
        print('CONFIG skipped by --volatile; in-memory defaults; '+note,file=sys.stderr)
    else:
        print('CONFIG '+(note if NOTICE in note else 'loaded: '+note),file=sys.stderr)
    print('PROFILE '+a.profile,file=sys.stderr)
    if cmd=='self-test':
        try:selftest()
        except Exception as error:
            if a.run_id:run_note(root,a.run_id,'Self-test failed: '+str(error),status='failed')
            raise
        if a.run_id:run_note(root,a.run_id,'Built-in self-test passed')
    elif cmd in ('check','self-check'):
        try:issues=check(p,root,a.pre,a.previous,a.profile,a.skills_root)
        except Exception as error:
            if a.run_id:run_note(root,a.run_id,'Check failed: '+str(error),status='failed')
            raise
        if a.run_id:run_check_record(root,a.run_id,p,a.pre,issues)
        for row in issues:
            print(*row)
        print('NOTE Semantic correctness requires direct review; REVIEW notices are not approval.')
        print('NOTE Task administration remains incomplete until run-finish reports completed.')
        if any(i[0]=='FAIL' for i in issues):
            return 1
        print('PASS', 'structural checks (review evidence excluded)' if a.pre else 'structural and evidence consistency checks')
    return 0

if __name__=='__main__':
    try:
        raise SystemExit(main())
    except (OSError,ValueError,KeyError,TypeError,AttributeError) as e:
        print('ERROR',e)
        raise SystemExit(2)
