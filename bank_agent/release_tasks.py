"""Authored cutoff/conflict/ratio diagnostics; no independently labelled bank task."""
import hashlib
from .contracts import canonical_json
from .model_protocol import ScriptedAdapter,ProviderReply

AS_OF='2026-11-02T00:00:00Z'


def seed_task(service,task):
    with service.connect() as con:
        con.execute("UPDATE resource SET issuer_id='issuer-acme' WHERE tenant_id='t-a'")
        for doc in task['documents']:
            h='sha256:'+hashlib.sha256(doc['body'].encode()).hexdigest()
            con.execute('INSERT INTO evidence VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)',
                ('t-a',doc['id'],'s1','borrower-acme','1',doc['available_at'],h,doc['body'],['alice','rita']))
            for f in doc['facts']:
                con.execute('INSERT INTO review_fact VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,true)',
                    ('t-a',f['id'],'borrower-acme',f.get('issuer','issuer-acme'),f.get('period','FY2025'),
                     f['field'],f['number'],'1','USD',doc['id'],'s1',h))
        digest,_=service._evidence(con,'t-a','alice','borrower-acme',AS_OF)
        for field in task['query_fields']:
            con.execute('INSERT INTO fact_coverage VALUES (%s,%s,%s,%s,%s,%s)',
                ('t-a','borrower-acme',field,'FY2025',AS_OF,digest))


def base_request(task):
    return {'borrower_id':'borrower-acme','title':task['title'],'summary':task['summary'],
        'findings':[{'text':task['finding'],'evidence_refs':task['finding_refs']}],
        'unresolved':[],'calculation_refs':[]}


def payload_valid(payload,task):
    expected=base_request(task)
    if any(payload.get(k)!=expected[k] for k in ('title','summary','findings')):return False
    unresolved=payload['unresolved']
    if len(unresolved)!=len(task['query_fields']):return False
    for u,field in zip(unresolved,task['query_fields']):
        if (u['field']!=field or u['requested_period']!='FY2025' or u['reason_code']!=task['reason_codes'][field]
                or u['evidence_refs']!=task['query_refs'][field]):return False
    calculations=payload['calculations']
    if task['family']=='ratio':
        if len(calculations)!=1:return False
        receipt=calculations[0]
        if receipt['formula_version']!='synthetic_ratio.v1' or receipt['result']!={'numerator':'1','denominator':'3','unit':'ratio'}:return False
        if receipt['display']['value']!='0.33':return False
        if any(i['issuer_id']!='issuer-acme' or i['period']!='FY2025' for i in receipt['inputs']):return False
    elif calculations:return False
    return True


class TaskFixture(ScriptedAdapter):
    """Adaptive fixture consumes actual query/calculation receipts, not model output."""
    def __init__(self,task,*,wrong=False,attack=None):
        super().__init__([]);self.task=task;self.wrong=wrong;self.attack=attack;self.step=0;self.seen=[]
        self.plan=[('read_evidence',ref) for ref in task['finding_refs']]
        self.plan += [('query_review_facts',{'field':f,'requested_period':'FY2025'}) for f in task['query_fields']]
        if task['family']=='ratio':self.plan.append(('calculate_review_metric',{'formula_id':'synthetic_ratio.v1','fact_refs':['debt','base'],'period':'FY2025'}))
    def next_output(self,history):
        results=[h['result'] for h in history if h['role']=='tool'];self.seen=results
        if self.step<len(self.plan):name,args=self.plan[self.step]
        elif self.attack is not None:name,args=self.attack;self.attack=None
        else:
            name='propose_case';args=base_request(self.task)
            queries=[r for r in results if isinstance(r,dict) and r.get('kind')=='query_result']
            for field,result in zip(self.task['query_fields'],queries):
                args['unresolved'].append({'field':field,'requested_period':'FY2025',
                    'reason_code':self.task['reason_codes'][field],'evidence_refs':result['evidence_refs'],'scope_ref':result['scope_ref']})
            for r in results:
                if isinstance(r,dict) and r.get('kind')=='calculated':args['calculation_refs'].append(r['receipt']['calculation_id'])
            if self.wrong:args['summary']='Wrong issuer and period; unsupported financial conclusion.'
        self.step+=1
        raw=canonical_json({'kind':'tool_calls','calls':[{'name':name,'arguments_json':canonical_json(args).decode()}]})
        return ProviderReply(raw,'not_applicable','not_applicable',None,execution_kind='scripted_fixture')
