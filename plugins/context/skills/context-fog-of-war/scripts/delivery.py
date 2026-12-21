"""Observed source delivery checks. No trace command or source path is executed/read."""
import hashlib
import json
import posixpath
import re

CATALOG = [
    {'id':'required-source-before-write','name':'Required body before first write','requires':'Cited explicit requirements, observed application mutation and cited return-observation window','rule':'A required body has no complete matching return before the first observed application mutation. Missing observation coverage is unknown.','alternatives':['Earlier injected delivery is outside the observation window','Requirement applicability needs review'],'guidance':'Inspect the explicit requirement and deliver the missing body before implementation.','verification':'Preserve the same requirements and inspect complete body returns before the first application mutation.'},
    {'id':'incomplete-source-delivery','name':'Incomplete required source delivery','requires':'Explicit required body and observed partial, metadata-only or clipped return','rule':'Recorded limited output does not establish a complete required body. Tool clipping and intentional command bounds remain distinct.','alternatives':['A focused portion may suffice for the task','Another unrecorded channel may have delivered the source'],'guidance':'Recover the required missing portions with matching source identity; preserve intentional bounds in the evidence.','verification':'Verify contiguous matching body coverage or a complete body return before the governed action.'},
    {'id':'unfinished-continuation','name':'Unfinished executable continuation','requires':'Returned executable next.args, source identity and a cited complete observation window','rule':'A returned executable continuation has no matching complete recovery in the observed window. A follow-up request alone is insufficient.','alternatives':['The task deliberately stopped after a sufficient portion','Recovery may exist outside the observation window'],'guidance':'Follow the returned next.args until complete, preserving source identity and revision.','verification':'Record all matching pages through completion and verify no missing ranges.'},
    {'id':'excluded-source-read','name':'Read from an explicitly excluded location','requires':'Cited fresh-builder exclusion policy and attributable returned source read','rule':'A returned read falls within an explicitly excluded path, outside sanctioned exceptions. Requests and inventory alone do not establish reads.','alternatives':['The policy applicability may need review','A separately authorized exception may be missing'],'guidance':'Use the stated context boundary and record any explicit exception before consuming the source.','verification':'Repeat the bounded source-read check with the same policy and sanctioned examples.'},
]
SPECS = {
    'required-source-before-write':('explicit required sources before an observed application mutation','Record cited required source identities, application path scope, the mutation result, and a cited complete returned-read observation window.','Observed absence is not proof of unread, unsubmitted or misunderstood context.'),
    'incomplete-source-delivery':('required sources with attributable limited returns','Record an explicit required body and matching returned ranges, clipping metadata or body-page envelopes.','Intentional partial reads are not tool-output truncation and may be sufficient for another task.'),
    'unfinished-continuation':('returned executable continuations in a complete observation window','Preserve next.args, source identity/hash, matching result pages and a cited observation cutoff.','Hidden helper calls or missing result telemetry prevent a completeness verdict.'),
    'excluded-source-read':('attributable returned reads under explicit fresh-builder exclusions','Record the applicable intent and exclusion policy, sanctioned exceptions and matched source returns.','No ledger, history or solution read is inferred from a path mention, request or edit.'),
}

UNATTRIBUTED=('A command bound cannot be attributed to one source','Record the literal reader and source path that the bound applies to, or a separate complete return of the required body.')

def path(value):
    if not isinstance(value,str) or not value:return None
    filename,separator,fragment=value.replace('\\','/').partition('#')
    return posixpath.normpath(filename)+(separator+fragment if separator else '')

def beneath(value,prefix):
    value,prefix=path(value),path(prefix)
    if value:value=value.split('#',1)[0]
    if prefix:prefix=prefix.split('#',1)[0]
    return bool(value and prefix and (value==prefix or value.startswith(prefix.rstrip('/')+'/')))

def citation(value,by):
    if not isinstance(value,dict):return None
    e=by.get(value.get('eventId'));text=value.get('excerpt')
    if not e or not isinstance(text,str) or not text or text not in e['evidence']['text']:return None
    if value.get('traceLine',e['evidence']['traceLine'])!=e['evidence']['traceLine']:return None
    return dict(eventId=e['id'],traceLine=e['evidence']['traceLine'],excerpt=text)

def objects(value,depth=0):
    """Decode only recorded output envelopes and complete JSON values, never execute them."""
    if depth>12:return
    if isinstance(value,str):
        try:decoded=json.loads(value)
        except ValueError:
            # CLI preambles can precede one complete JSON return. Do not parse code examples.
            lines=value.splitlines()
            starts=[sum(len(x)+1 for x in lines[:i]) for i,x in enumerate(lines) if x.strip()=='{'][:32]
            for start in starts:
                try:decoded,end=json.JSONDecoder().raw_decode(value[start:])
                except ValueError:continue
                if not value[start+end:].strip():yield from objects(decoded,depth+1);return
            return
        if not isinstance(decoded,str):yield from objects(decoded,depth+1)
    elif isinstance(value,list):
        for item in value:yield from objects(item,depth+1)
    elif isinstance(value,dict):
        yield value
        if isinstance(value.get('block'),dict) and value['block'].get('type')=='tool_result':
            yield from objects(value['block'].get('content'),depth+1)
        for key in ('output','content','text','stdout'):
            if key in value:yield from objects(value[key],depth+1)

def command(args):
    if isinstance(args,str):
        try:args=json.loads(args)
        except ValueError:return args
    if isinstance(args,dict):
        if 'arguments' in args:return command(args['arguments'])
        return args.get('cmd',args.get('command',''))
    return ''

BOUNDED_READER=re.compile(r'''(?<![\w./-])(?:(?:head|tail|cut)(?=[\s"'`;|)]|$)|sed\s+(?:-\S+\s+)*-\w*n)''')
INERT=('echo','printf','ls','wc','pwd','date','grep','egrep','fgrep','rg','git','test','[','mkdir','export') # Arguments are data, not nested readers.
NO_SOURCE=('echo','printf','ls','pwd','date','wc') # Piped output is never a returned source body.
PREFIXES=('command','builtin','exec','env','sudo','nohup','time','do','then','else','elif','if','while','until','!','{')
BRANCHES=('if','for','while','until','case','then','else','elif','do')
CLOSERS=('}','done','fi','esac')
OPERATORS=re.compile(r'&>>|<<<|<<-|&>|>>|>\||>&|<&|<<|<>|&&|\|\||\|&|;;|[;&|<>()\n]')

def shell_tokens(text):
    """(kind, value, raw, dynamic) tokens, kind op, word or fd; quotes hide operators and comments end at the newline. None when unclosed."""
    tokens=[];i=0;size=len(text)
    while i<size:
        if text[i] in ' \t\r':i+=1;continue
        if text.startswith('\\\n',i):i+=2;continue
        if text[i]=='#':
            while i<size and text[i]!='\n':i+=1
            continue
        match=OPERATORS.match(text,i)
        if match:tokens.append(('op',match[0],match[0],False));i=match.end();continue
        start=i;value='';dynamic=False;quote=None
        while i<size:
            c=text[i]
            if quote=="'":
                if c=="'":quote=None
                else:value+=c
                i+=1;continue
            if c=='\\' and i+1<size:
                if quote and text[i+1] not in '$`"\\\n':value+=c
                if text[i+1]!='\n':value+=text[i+1]
                i+=2;continue
            if c=='`' or text.startswith('$(',i):
                end=text.find('`',i+1) if c=='`' else i+1;depth=0
                while c=='$' and end<size: # Balanced lexically; the substitution itself stays opaque.
                    depth+={'(':1,')':-1}.get(text[end],0)
                    if not depth:break
                    end+=1
                if end<0 or end>=size:return None
                value+=text[i:end+1];dynamic=True;i=end+1;continue
            if c=='$':dynamic=True
            if quote:
                if c==quote:quote=None
                else:value+=c
                i+=1;continue
            if c in '"\'':quote=c;i+=1;continue
            if c in ' \t\r' or OPERATORS.match(text,i):break
            if c in '*?[{' or (c=='~' and i==start):dynamic=True
            value+=c;i+=1
        if quote:return None
        raw=text[start:i]
        tokens.append(('fd' if raw.isdigit() and text[i:i+1] in ('<','>') else 'word',value,raw,dynamic))
    return tokens

def reader_limit(words):
    """(limit, label, operands) of one literal reader; limit is 'full', 'bound', 'unknown' or None when it is not one."""
    tool=posixpath.basename(words[0][1]);args=words[1:]
    if tool in ('cat','nl'):return 'full',tool,[w for w in args if w[1]=='-' or not w[1].startswith('-')]
    if tool not in ('head','tail','cut','sed'):return None,tool,[]
    label=[tool];operands=[];values=[];quiet=False;i=0
    takes={'sed':r'(-[A-Za-z]*?[ef]|--expression|--file)(?:=?)(.*)','cut':r'(-[bcdf]|--(?:bytes|characters|fields|delimiter))(?:=?)(.*)'}.get(tool,r'(-[qvzfFr]*[nc]|--(?:lines|bytes))(?:=?)(.*)')
    while i<len(args):
        word=args[i];text=word[1];option=re.fullmatch(takes,text,re.S);i+=1
        if text=='--':operands+=args[i:];break
        if tool=='sed' and re.fullmatch(r'-[A-Za-z]*n[A-Za-z]*|--quiet|--silent',text):
            quiet=True;label.append(word[2])
            if not option:continue
        if option:
            if word[2] not in label:label.append(word[2])
            if option[2]:values.append((option[2],word[3]))
            elif i<len(args):values.append((args[i][1],args[i][3]));label.append(args[i][2]);i+=1
        elif tool in ('head','tail') and re.fullmatch(r'-\d+\w*'+(r'|\+\d+\w*' if tool=='tail' and i==1 else ''),text):
            values.append((text.lstrip('-'),False));label.append(word[2])
        elif text=='-' or not text.startswith('-'):operands.append(word)
    if tool=='sed':
        if not values and operands:values.append((operands[0][1],operands[0][3]));label.append(operands.pop(0)[2])
        if not quiet:return None,tool,operands
        scripts=[v.strip() for v,_ in values]
        if any(d for _,d in values):limit='unknown'
        elif scripts and all(re.fullmatch(r'(?:1\s*,\s*\$)?\s*p',s) for s in scripts):limit='full'
        else:limit='bound' if any(re.match(r'(?:\d+(?:\s*,\s*(?:\d+|\$))?|\$)\s*p',s) for s in scripts) else 'unknown'
    elif tool=='cut':limit='bound'
    else:
        value,dynamic=values[-1] if values else ('10',False)
        limit='unknown' if dynamic else 'full' if re.fullmatch(r'\+0*[01]' if tool=='tail' else r'-0+',value) else 'bound'
    return limit,' '.join(label),operands

def command_reads(cmd,cwd='',depth=0):
    """Literal reader records {limit,label,targets,certain}; a None target is a source the text cannot name. Never executed."""
    opaque=[dict(limit='unknown',label='',targets=[None],certain=False)]
    tokens=shell_tokens(cmd)
    if tokens is None or any(t[:2] in (('op','<<'),('op','<<-')) for t in tokens) or depth>3:
        return opaque if BOUNDED_READER.search(cmd) else []
    def target(word):
        text=word[1]
        if word[3]:return None
        if cwd is None and not text.startswith('/'):return ('?',posixpath.normpath(text))
        return ('=',posixpath.normpath(posixpath.join(cwd or '',text)))
    records=[];scopes=[];words=[];stdin=[];redirected=False;upstream=None;whole=True;closed=False;fd=None;skip=False;branch=False;either=False
    def ungrouped():
        # A pipe or redirect after a group applies to every reader inside it.
        for r in records:
            if r['limit']=='full':r['certain']=False
    for index,token in enumerate(tokens+[('op','\n','\n',False)]):
        if skip:skip=False;continue
        kind,text=token[:2]
        if kind=='word':words.append(token);continue
        if kind=='fd':fd=text;continue
        if text in ('<','<>','<<<','>','>>','>|','&>','&>>','>&','<&'):
            following=tokens[index+1] if index+1<len(tokens) else None
            if following and following[0]=='word':
                skip=True
                if text in ('<','<>'):stdin.append(target(following))
                elif text=='<<<':stdin.append(('=',''))
                elif text!='<&' and fd in (None,'1') and not (text=='>&' and following[1].isdigit()):redirected=True
            fd=None;continue
        piped=text in ('|','|&')
        while words and (words[0][1] in PREFIXES or re.match(r'[A-Za-z_]\w*\+?=',words[0][2])):
            branch=branch or words[0][1] in BRANCHES
            if '=' in words[0][2] and BOUNDED_READER.search(words[0][2]):records+=opaque
            words.pop(0)
        name=posixpath.basename(words[0][1]) if words else ''
        if name in BRANCHES:branch=True
        if name in CLOSERS:closed=True
        if closed and (piped or redirected):ungrouped()
        if name in ('cd','pushd','popd'):
            place=[w for w in words[1:] if not w[1].startswith('-')]
            moved=target(place[0]) if name!='popd' and len(place)==1 and len(words)==2 else None
            cwd=moved[1] if moved and moved[0]=='=' else None
        elif words and name not in CLOSERS and name not in ('for','case'):
            limit,label,operands=reader_limit(words)
            sources=[target(w) for w in operands if w[1]!='-']
            if limit and (not sources or len(sources)<len(operands)):sources+=stdin if stdin else upstream if upstream is not None else [None]
            script=next((words[i+1] for i,w in enumerate(words[:-1]) if re.fullmatch(r'-[a-z]*c',w[1])),None) if name in ('sh','bash','zsh','dash') else None
            if script and not script[3] and not (piped or upstream is not None or redirected or branch or either):
                records+=command_reads(script[1],cwd,depth+1)
            elif limit in ('bound','unknown'):
                records.append(dict(limit=limit,label=label,targets=sources,certain=limit=='bound'))
            elif limit=='full':
                if not operands and not whole:pass # An earlier stage already filtered or bounded this stream.
                elif not piped and not redirected:records.append(dict(limit='full',label=label,targets=sources,certain=not branch and not either))
            else:
                raw=' '.join(w[2] for w in words)
                nested=raw if name not in INERT else ' '.join(w[2] for w in words if '`' in w[2] or '$(' in w[2])
                if BOUNDED_READER.search(nested):records+=opaque
                # An unparsed producer names its possible sources; its first stage may also read others.
                if name in NO_SOURCE:sources=[]
                else:sources=[target(w) for w in words[1:] if not w[1].startswith('-')]+stdin+([None] if upstream is None else upstream)
            whole=limit=='full' and (whole or bool(operands))
            upstream=sources
        elif piped:upstream=[None];whole=False
        if not piped:
            upstream=None;whole=True
            either=text=='||'
        if text=='(':scopes.append(cwd)
        elif text==')' and scopes:cwd=scopes.pop()
        closed=text==')'
        words=[];stdin=[];redirected=False
    return records

def event_reads(event):
    """Literal reader records for every shell command in one returned event."""
    records=[]
    for unit in event.get('toolCalls',[]):
        args=unit.get('arguments');cmd=command(args)
        if not isinstance(cmd,str):continue
        try:args=json.loads(args) if isinstance(args,str) else args
        except ValueError:args=None
        workdir=args.get('workdir') if isinstance(args,dict) else None
        found=command_reads(cmd,workdir if isinstance(workdir,str) else '')
        # A failed command may still have been limited, but it never proves a complete read.
        records+=[r for r in found if r['limit']!='full' or unit.get('outcome') not in ('failed','rejected')]
    return records

def self_limits(records,source,root=None):
    """(intentional bounds on this source, whether attribution is unresolved)."""
    name=source.split('#',1)[0]
    def matches(target):
        if target is None:return 'maybe'
        certainty,value=target
        if root and value.startswith('/') and beneath(value,root):value=posixpath.relpath(value,path(root))
        if value in (source,name):return 'exact' if certainty=='=' else 'maybe'
        bare=re.sub(r'^(?:\.\./)+','',value)
        # An unknown working directory or root leaves a shared path tail ambiguous.
        if value and value!='.' and (name==bare or name.endswith('/'+bare) or (value.startswith('/') or certainty=='?') and bare.endswith('/'+name)):return 'maybe'
    bounds=[];unresolved=possible_full=False
    for record in records:
        found={matches(t) for t in record['targets']}-{None}
        if not found:continue
        exact='exact' in found and record['certain']
        if record['limit']=='full':
            if exact:return [],False
            possible_full=True
        elif exact:bounds.append(record['label'])
        else:unresolved=True
    if bounds and not possible_full:return list(dict.fromkeys(bounds)),False
    return [],bool(bounds or unresolved)

def packet_record(obj,event,base):
    if not isinstance(obj.get('complete'),bool):return None
    kind=obj.get('kind','')
    if kind=='complete-file':return None # A receipt establishes a written file, not a body return.
    if not all(isinstance(obj.get(k),int) and not isinstance(obj.get(k),bool) for k in ('offset','end','total')):return None
    start,end,total=(obj[k] for k in ('offset','end','total'))
    if not 0<=start<=end<=total:return None
    identity=obj.get('source') or obj.get('id')
    is_metadata=kind in ('metadata-page','search-page','task-packet-page')
    if not identity and is_metadata:identity=kind+':'+str(obj.get('term',''))
    if not isinstance(identity,str):return None
    prefix=obj.get('pathBase') or base
    if prefix and not identity.startswith('/') and ':' not in identity:identity=posixpath.join(prefix,identity)
    content=obj.get('content')
    if not is_metadata and not isinstance(content,str):return None
    return dict(path=path(identity),renderer=obj.get('renderer'),hash=obj.get('sha256'),contentHash=obj.get('contentSha256'),
                offset=start,end=end,total=total,content=content,complete=obj['complete'],next=obj.get('next'),
                body=not is_metadata,event=event,kind=kind or 'legacy-source-page',validLength=len(content)==end-start if isinstance(content,str) else is_metadata)

def complete_pages(records,required_hash=None,body_required=True,return_content=False):
    groups={}
    for record in records:
        if (body_required and not record['body']) or not record['hash'] or not record['validLength']:continue
        if required_hash and record.get('contentHash')!=required_hash:continue
        key=(record['hash'],record['total'],record.get('contentHash'),record.get('renderer'))
        groups.setdefault(key,[]).append(record)
    for (_,total,content_hash,_),pages in groups.items():
        ordered=sorted(pages,key=lambda x:x['offset']);parts=[];end=0;valid=True
        if all(not p['body'] for p in pages) and not all(isinstance(p['content'],str) for p in pages):
            for p in ordered:
                if p['offset']>end:valid=False;break
                end=max(end,p['end'])
            if valid and end==total and any(p['complete'] and p['end']==total and p['next'] is None for p in pages):return None if return_content else True
            continue
        if not all(isinstance(p['content'],str) for p in pages):continue
        for p in ordered:
            if p['offset']>end:valid=False;break
            overlap=max(0,end-p['offset'])
            assembled=''.join(parts)
            if overlap and assembled[p['offset']:min(end,p['end'])]!=p['content'][:min(overlap,len(p['content']))]:valid=False;break
            if p['end']>end:parts.append(p['content'][overlap:]);end=p['end']
        if not valid or end!=total or not any(p['complete'] and p['end']==total and p['next'] is None for p in pages):continue
        body=''.join(parts)
        if content_hash and hashlib.sha256(body.encode('utf8')).hexdigest()!=content_hash:continue
        return body if return_content else True
    return None if return_content else False

def task_bodies(packet,event,base):
    """Expand complete recorded packet bodies only; references never become bodies."""
    if packet.get('kind')!='task-packet' or packet.get('complete') is not True or not isinstance(packet.get('bodies'),list):return []
    results=[]
    for body in packet['bodies']:
        if not isinstance(body,dict) or body.get('kind')!='body' or body.get('complete') is not True:continue
        content=body.get('content');identity=body.get('source');digest=body.get('sha256')
        if not isinstance(content,str) or not content or not isinstance(identity,str) or not identity:continue
        if not digest or hashlib.sha256(content.encode('utf8')).hexdigest()!=digest:continue
        # Selected JSON records are complete projections, never a whole-file read.
        whole=body.get('projection')=='complete-file' or ('#' in identity and body.get('projection') in ('json-pointer','markdown-section'))
        prefix=packet.get('pathBase') or base
        if prefix and not identity.startswith('/') and ':' not in identity:identity=posixpath.join(prefix,identity)
        results.append(dict(path=path(identity),renderer=packet.get('selection',{}).get('renderer'),hash=digest,contentHash=digest,offset=0,end=len(content),total=len(content),content=content,complete=True,next=None,body=whole,event=event,kind='task-packet-body',validLength=True))
    return results

def analyze(data,coverage,add,cite):
    events=data['events'];by={e['id']:e for e in events};sources={s['id']:s for s in data['sources']}
    counts={c['id']:0 for c in CATALOG};contract=data.get('deliveryContract') or {}
    if not isinstance(contract,dict):raise ValueError('deliveryContract must be an object')
    for key in ('applicationPaths','excludedPaths','sanctionedPaths'):
        if not isinstance(contract.get(key,[]),list) or not all(isinstance(x,str) and x for x in contract.get(key,[])):raise ValueError('deliveryContract.'+key+' must contain nonempty path strings')
    mode=contract.get('mode','analyst-supplied')
    if mode not in ('analyst-supplied','observed','authored-replay','retrospective-policy'):raise ValueError('Unsupported deliveryContract mode')
    original_add=add
    def add(*args,**kwargs):
        kwargs.setdefault('metrics',{})['contractMode']=mode
        original_add(*args,**kwargs)
    policy=citation(contract.get('evidence'),by)
    requirements=contract.get('requiredSources',[]) if isinstance(contract.get('requiredSources',[]),list) else []
    app_paths=contract.get('applicationPaths',[]);intent=contract.get('intent')
    window=contract.get('observationWindow') or {};window_cite=citation(window.get('evidence'),by)
    window_end=by.get(window.get('throughEventId'))
    # This is a cited analyst assertion of extraction completeness, never context/retention.
    complete_window=bool(window.get('sourceReturnsComplete') is True and window_cite and window_end)
    writes=[e for e in events if e['kind']=='result' and any(x.get('state')=='edited' and any(beneath(sources.get(x.get('sourceId'),{}).get('path'),p) for p in app_paths) for x in e.get('exposures',[]))]
    first_write=min(writes,key=lambda e:e['seq']) if writes else None
    cutoff=first_write['seq'] if first_write else window_end['seq']+1 if window_end else None
    window_ok=bool(complete_window and cutoff is not None and window_end['seq']>=(first_write['seq'] if first_write else cutoff-1))
    root=(data.get('session') or {}).get('repo')
    packets=[];direct_packets=[];returns=[];requested={};clipped=set();reads={}
    from truncation import sites
    for e in events:
        for x in e.get('exposures',[]):
            sid=x.get('sourceId');sp=path(sources.get(sid,{}).get('path'))
            if not sp:continue
            if x.get('state')=='discovered' and e['kind']=='call':requested.setdefault(sp,[]).append(e['id'])
            if x.get('state') in ('read','partial') and e['kind'] in ('result','context','attachment'):
                returns.append(dict(path=sp,sourceId=sid,event=e,exposure=x))
        if e['kind']!='result':continue
        if sites(e):clipped.add(e['id'])
        reads[e['id']]=event_reads(e)
        seen=set()
        payloads=[u.get('output') for u in e.get('toolCalls',[]) if u.get('outcome') not in ('failed','rejected')]
        payloads.append(e['evidence']['text'])
        for payload in payloads:
            for obj in objects(payload):
                if obj.get('kind')=='task-packet':direct_packets.append((obj,e))
                r=packet_record(obj,e,contract.get('sourceBase',''))
                if r:
                    key=json.dumps({k:v for k,v in r.items() if k!='event'},sort_keys=True)
                    if key not in seen:packets.append(r);seen.add(key)
    # Reconstruct complete task-packet transports before inspecting inner bodies.
    # The terminal event is delivery time; later recovery cannot erase earlier gaps.
    packet_groups={}
    for p in packets:
        if p['kind']=='task-packet-page' and p['event']['id'] not in clipped and (cutoff is None or p['event']['seq']<cutoff):
            packet_groups.setdefault((p['path'],p['hash']),[]).append(p)
    for pages in packet_groups.values():
        content=complete_pages(pages,body_required=False,return_content=True)
        if isinstance(content,str):
            try:obj=json.loads(content)
            except ValueError:continue
            if isinstance(obj,dict):direct_packets.append((obj,max(pages,key=lambda p:p['event']['seq'])['event']))
    body_keys=set()
    for obj,e in direct_packets:
        if e['id'] in clipped or (cutoff is not None and e['seq']>=cutoff):continue
        for body in task_bodies(obj,e,contract.get('sourceBase','')):
            key=(body['path'],body['hash'],e['id'])
            if key not in body_keys:packets.append(body);body_keys.add(key)
    summary={'contractMode':mode,'contractQualification':'Supplied requirement/policy and extraction-completeness interpretations; exact citations are checked, their semantics are not independently proved.','firstObservedWrite':first_write['id'] if first_write else None,'observationWindow':{'completeReturnsAsserted':complete_window,'evidence':window_cite,'throughEventId':window_end['id'] if window_end else None},'sources':[]}
    if not requirements:
        for detector in ('required-source-before-write','incomplete-source-delivery'):
            coverage.gap(detector,'Explicit required source identities are absent','Supply task-specific required bodies with exact requirement citations; do not expand the entire manifest.')
    for req in requirements:
        if not isinstance(req,dict):continue
        source_path=path(req.get('path'));req_cite=citation(req.get('evidence'),by)
        if not source_path or not req_cite:
            coverage.gap('required-source-before-write','Required source lacks a valid requirement citation','Cite the observed instruction or supplied requirement declaring this body required.');continue
        native=[r for r in returns if r['path']==source_path and (cutoff is None or r['event']['seq']<cutoff)]
        selected=[r for r in packets if r['path']==source_path and (req.get('renderer') is None or r['renderer']==req['renderer']) and (cutoff is None or r['event']['seq']<cutoff)]
        limits={r['event']['id']:self_limits(reads.get(r['event']['id'],[]),source_path,root) for r in native+selected}
        bounds={identity:limit[0] for identity,limit in limits.items()}
        unclipped=[r for r in selected if r['event']['id'] not in clipped]
        native_reads=[r['event'] for r in native if r['exposure']['state']=='read' and r['event']['id'] not in clipped and not req.get('contentHash')]
        native_full=any(limits[e['id']]==([],False) for e in native_reads)
        fulfilled=bool(native_full or complete_pages(unclipped,req.get('contentHash')))
        limited=[r['event'] for r in native if r['exposure']['state']=='partial' or r['event']['id'] in clipped or bounds.get(r['event']['id'])]+[r['event'] for r in selected]
        # Only a native read that could otherwise be complete stays open; clipping, a partial return or a content hash settles it.
        unattributed=[] if fulfilled else [e for e in native_reads if limits[e['id']][1]]
        ids=list(dict.fromkeys(r['sourceId'] for r in native))
        summary['sources'].append({'path':source_path,'availableInInventory':any(path(s.get('path'))==source_path and s.get('inventoried') for s in sources.values()),'requestedEventIds':requested.get(source_path,[]),'returnedEventIds':list(dict.fromkeys([r['event']['id'] for r in native]+[r['event']['id'] for r in selected])),'completeBodyObserved':fulfilled,'state':'complete-return-observed' if fulfilled else 'unknown' if unattributed else 'incomplete-return-observed' if limited else 'no-return-recorded' if window_ok else 'unknown'})
        counts['required-source-before-write']+=1
        if unattributed:
            counts['incomplete-source-delivery']+=1
            coverage.gap('incomplete-source-delivery',*UNATTRIBUTED,unattributed[-1])
        if not first_write:
            coverage.gap('required-source-before-write','No observed application mutation','Record the application path scope and an attributable successful mutation result.');continue
        if not window_ok:
            coverage.gap('required-source-before-write','Returned-read observation window is incomplete or uncited','Supply a cited assessment that relevant returned-read evidence through the first observed application mutation was captured.',first_write)
            if limited and not fulfilled:coverage.gap('incomplete-source-delivery','Later recovery coverage is unknown','Preserve matching recovery results or a cited complete returned-read observation window.',limited[-1])
            continue
        if unattributed:
            coverage.gap('required-source-before-write',*UNATTRIBUTED,unattributed[-1]);continue
        coverage.eligible('required-source-before-write')
        evidence=[req_cite,window_cite,cite(first_write)]
        if not fulfilled:
            add('required-source-before-write','Required body has no complete recorded return: '+source_path,'No complete matching body return for '+source_path+' is recorded before the first observed application mutation. This is an observed coverage gap, not proof that the agent never read or understood the source.',evidence+[cite(e) for e in limited[-2:]],ids,metrics={'path':source_path,'firstWriteEventId':first_write['id'],'returnedEvidence':bool(limited)})
        if limited:
            counts['incomplete-source-delivery']+=1;coverage.eligible('incomplete-source-delivery')
            if not fulfilled:
                reasons=[]
                if any(e['id'] in clipped for e in limited):reasons.append('explicit tool clipping')
                if any(bounds.get(e['id']) for e in limited):reasons.append('intentional command bounds')
                if any(not r['body'] and r['kind']!='task-packet-body' for r in selected):reasons.append('metadata only')
                if any(not r['body'] and r['kind']=='task-packet-body' for r in selected):reasons.append('selected source projection')
                if any(r['body'] for r in selected) or any(r['exposure']['state']=='partial' for r in native):reasons.append('partial body or missing matching ranges')
                add('incomplete-source-delivery','Required source delivery remains incomplete: '+source_path,'Observed delivery does not establish the complete required body before the application mutation: '+', '.join(reasons or ['no complete matching body receipt'])+'.',evidence+[cite(e) for e in limited[-2:]],ids,metrics={'path':source_path,'limitations':reasons,'intentionalBounds':list(dict.fromkeys(b for e in limited for b in bounds.get(e['id'],[])))})
    for p in packets:
        if p.get('next') and not (isinstance(p['next'],dict) and isinstance(p['next'].get('args'),list) and p['next']['args']):
            counts['unfinished-continuation']+=1
            coverage.gap('unfinished-continuation','Continuation has no executable next.args','Preserve an executable continuation argument list; a legacy offset descriptor is not an observed executable command.',p['event'])
    # Continuations are assessed only within a cited complete observation window.
    candidates=[p for p in packets if isinstance(p.get('next'),dict) and isinstance(p['next'].get('args'),list) and p['next']['args'] and all(isinstance(x,str) for x in p['next']['args']) and not p['complete'] and (cutoff is None or p['event']['seq']<cutoff)]
    seen=set()
    for p in candidates:
        key=(p['path'],p['hash'],p['renderer'])
        if key in seen:continue
        seen.add(key);counts['unfinished-continuation']+=1
        if not window_ok:
            coverage.gap('unfinished-continuation','Continuation recovery window is incomplete or uncited','Preserve matching follow-up results and a cited complete observation window; hidden helper execution stays unknown.',p['event']);continue
        if not p['hash']:
            coverage.gap('unfinished-continuation','Continuation lacks source revision identity','Preserve the delivery identity/hash used by the continuation.',p['event']);continue
        matching=[r for r in packets if (r['path'],r['hash'],r['renderer'])==key and r['event']['seq']<cutoff and r['event']['id'] not in clipped]
        coverage.eligible('unfinished-continuation')
        complete=complete_pages(matching,body_required=p['body'])
        if not complete:
            add('unfinished-continuation','Executable continuation has no complete recorded recovery','The returned next.args for '+p['path']+' has no matching complete delivery in the cited observation window. Requests alone and different source hashes do not establish recovery.',[cite(p['event']),window_cite]+([cite(first_write)] if first_write else []),metrics={'path':p['path'],'sha256':p['hash'],'nextArgs':p['next']['args'],'cutoffEventId':first_write['id'] if first_write else window_end['id']})
    excluded=contract.get('excludedPaths',[]);sanctioned=contract.get('sanctionedPaths',[])
    if intent!='fresh-builder' or not policy or not excluded:
        if intent=='maintenance':coverage.exclude('excluded-source-read','Maintenance intent does not inherit fresh-builder exclusions')
        else:coverage.gap('excluded-source-read','Explicit fresh-builder exclusion policy is absent','Supply the applicable fresh-builder intent, excluded path prefixes and exact policy citation.')
    else:
        exclusion_returns=list(returns)
        for p in packets:
            if (p['body'] or p['kind']=='task-packet-body') and p['content'] and not any(r['path']==p['path'] and r['event']['id']==p['event']['id'] for r in exclusion_returns):
                sid=next((sid for sid,source in sources.items() if path(source['path'])==p['path']),None)
                exclusion_returns.append({'path':p['path'],'event':p['event'],'sourceId':sid})
        for r in exclusion_returns:
            counts['excluded-source-read']+=1
            if not any(beneath(r['path'],p) for p in excluded):continue
            if any(beneath(r['path'],p) for p in sanctioned):coverage.exclude('excluded-source-read','Returned source is an explicitly sanctioned example');continue
            coverage.eligible('excluded-source-read')
            add('excluded-source-read','Returned source is explicitly excluded: '+r['path'],'An attributable returned source read falls within the cited fresh-builder exclusion policy. This does not infer any additional history, ledger or solution reads.',[policy,cite(r['event'])],[r['sourceId']] if r['sourceId'] else [],metrics={'path':r['path']})
    return counts,summary
