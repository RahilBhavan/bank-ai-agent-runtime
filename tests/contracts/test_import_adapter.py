"""Authored passive-import component tests, not upstream/domain certification."""
import copy
import hashlib
import json
import unittest
from bank_agent.contracts import ContractError, canonical_json
from bank_agent.import_adapter import import_evidence, prepare_imported
from tests.contracts.test_proposal import context


def package():
    text = 'Acme debt terms need review.'
    data = {'schema_version':'credit-evidence.import.v1',
            'origin':{'project':'authored-fixture','version':'1'},
            'issuer_id':'issuer-acme', 'as_of':context().as_of,
            'artifacts':[{'source_id':'upstream-doc','source_uri':'https://example.invalid/authored',
                          'content_utf8':text, 'bytes_hash':'sha256:'+hashlib.sha256(text.encode()).hexdigest(),
                          'available_at':'2026-11-01T00:00:00Z','period':'FY2026',
                          'spans':[{'span_id':'upstream-span','start_byte':0,'end_byte':len(text.encode())}]}],
            'claims':[{'text':'Debt terms require review.', 'period':'FY2026',
                       'evidence_refs':[{'artifact_id':'upstream-doc','span_id':'upstream-span'}]}]}
    return seal(data)


def seal(data):
    data.pop('manifest_hash', None)
    data['manifest_hash'] = 'sha256:' + hashlib.sha256(canonical_json(data)).hexdigest()
    return data


class ImportAdapterTests(unittest.TestCase):
    def load(self, value=None, *, ctx=None, allowed=None):
        value = package() if value is None else value
        allowed = frozenset({package()['artifacts'][0]['bytes_hash']}) if allowed is None else allowed
        return import_evidence(json.dumps(value).encode(), ctx or context(),
                               expected_issuer='issuer-acme', allowed_source_hashes=allowed, acl_revision='1')

    def test_valid_import_remaps_ids_and_prepares_v2_without_approval(self):
        imported = self.load()
        self.assertEqual(imported.artifacts[0].tenant_id, context().tenant_id)
        self.assertEqual(imported.artifacts[0].allowed_subjects, (context().subject_id,))
        self.assertNotEqual(imported.artifacts[0].artifact_id, 'upstream-doc')
        self.assertNotEqual(imported.findings[0].evidence_refs[0].span_id, 'upstream-span')
        self.assertNotEqual(imported.context.evidence_manifest_hash, context().evidence_manifest_hash)
        snapshot = prepare_imported(imported, title='Imported review', summary='Authored fixture only')
        self.assertEqual(snapshot.envelope.schema_version, 'case-proposal.v2')
        self.assertEqual(snapshot.envelope.payload.findings, imported.findings)
        self.assertNotIn('approval', snapshot.canonical_bytes.decode())

    def test_unknown_versions_and_upstream_authority_reject(self):
        for key, value in [('schema_version','credit-review.v0.1'), ('approval_id','upstream-approval'),
                           ('execute',True), ('tenant_id','t-b')]:
            changed = package(); changed[key] = value; seal(changed)
            with self.assertRaisesRegex(ContractError,'schema_invalid'): self.load(changed)

    def test_tamper_hash_or_bytes_rejects(self):
        changed = package(); changed['claims'][0]['text'] = 'Tampered'
        with self.assertRaisesRegex(ContractError,'import_manifest_mismatch'): self.load(changed)
        changed = package(); changed['artifacts'][0]['content_utf8'] += 'changed'; seal(changed)
        with self.assertRaisesRegex(ContractError,'source_hash_mismatch'): self.load(changed)

    def test_denied_source_issuer_and_cutoff_reject(self):
        with self.assertRaisesRegex(ContractError,'source_denied'): self.load(allowed=frozenset())
        changed = package(); changed['issuer_id'] = 'issuer-foreign'; seal(changed)
        with self.assertRaisesRegex(ContractError,'issuer_mismatch'): self.load(changed)
        changed = package(); changed['artifacts'][0]['available_at']='2027-01-01T00:00:00Z'; seal(changed)
        with self.assertRaisesRegex(ContractError,'evidence_after_cutoff'): self.load(changed)
        changed = package(); changed['as_of']='2027-01-01T00:00:00Z'; seal(changed)
        with self.assertRaisesRegex(ContractError,'import_cutoff_mismatch'): self.load(changed)

    def test_missing_refs_wrong_period_and_duplicate_ids_reject(self):
        changed = package(); changed['claims'][0]['evidence_refs'][0]['span_id']='missing'; seal(changed)
        with self.assertRaisesRegex(ContractError,'import_reference_invalid'): self.load(changed)
        changed = package(); changed['claims'][0]['period']='FY2025'; seal(changed)
        with self.assertRaisesRegex(ContractError,'period_mismatch'): self.load(changed)
        changed = package(); changed['artifacts'].append(copy.deepcopy(changed['artifacts'][0])); seal(changed)
        with self.assertRaisesRegex(ContractError,'duplicate_source_id'): self.load(changed)

    def test_invalid_span_boundaries_and_missing_bytes_reject(self):
        for start, end in [(0,9999),(10,1),(0,0)]:
            changed=package(); changed['artifacts'][0]['spans'][0].update(start_byte=start,end_byte=end);seal(changed)
            with self.assertRaises(ContractError): self.load(changed)
        changed=package(); del changed['artifacts'][0]['content_utf8'];seal(changed)
        with self.assertRaisesRegex(ContractError,'schema_invalid'): self.load(changed)

    def test_local_acl_change_changes_action_hash(self):
        first=prepare_imported(self.load(), title='Review', summary='Fixture')
        second=prepare_imported(self.load(ctx=context().model_copy(update={'tenant_id':'t-b'})),
                                title='Review', summary='Fixture')
        self.assertNotEqual(first.action_hash, second.action_hash)
        self.assertNotEqual(first.envelope.payload.findings[0].evidence_refs,
                            second.envelope.payload.findings[0].evidence_refs)

    def test_unicode_span_must_not_split_utf8(self):
        changed=package(); artifact=changed['artifacts'][0];artifact['content_utf8']='évidence'
        artifact['bytes_hash']='sha256:'+hashlib.sha256('évidence'.encode()).hexdigest()
        artifact['spans'][0].update(start_byte=1,end_byte=3);seal(changed)
        with self.assertRaisesRegex(ContractError,'span_invalid'):
            self.load(changed,allowed=frozenset({artifact['bytes_hash']}))

    def test_changed_source_or_acl_invalidates_old_v2_binding(self):
        from bank_agent.proposal_v2 import require_v2_binding
        first=prepare_imported(self.load(),title='Review',summary='Fixture')
        value=package(); artifact=value['artifacts'][0]
        artifact['content_utf8']='Changed debt terms require review.'
        artifact['bytes_hash']='sha256:'+hashlib.sha256(artifact['content_utf8'].encode()).hexdigest()
        artifact['spans'][0]['end_byte']=len(artifact['content_utf8'].encode());seal(value)
        changed=prepare_imported(self.load(value,allowed=frozenset({artifact['bytes_hash']})),title='Review',summary='Fixture')
        with self.assertRaisesRegex(ContractError,'hash_mismatch'):
            require_v2_binding(changed,first.action_hash,'1','case-proposal.v2')
        reacl=import_evidence(json.dumps(package()).encode(),context(),expected_issuer='issuer-acme',
            allowed_source_hashes=frozenset({package()['artifacts'][0]['bytes_hash']}),acl_revision='2')
        with self.assertRaisesRegex(ContractError,'hash_mismatch'):
            require_v2_binding(prepare_imported(reacl,title='Review',summary='Fixture'),first.action_hash,'1','case-proposal.v2')

    def test_duplicate_json_unknown_nested_fields_and_bounds(self):
        raw=json.dumps(package()).encode().replace(b'"issuer_id": "issuer-acme"', b'"issuer_id":"issuer-acme","issuer_id":"other"')
        with self.assertRaisesRegex(ContractError,'duplicate_json_key'):
            import_evidence(raw,context(),expected_issuer='issuer-acme',allowed_source_hashes=frozenset(),acl_revision='1')
        for alter in ['nested_authority','boolean_offset','too_many_artifacts','empty_claims']:
            changed=package()
            if alter=='nested_authority':changed['artifacts'][0]['allowed_subjects']=['admin']
            if alter=='boolean_offset':changed['artifacts'][0]['spans'][0]['start_byte']=False
            if alter=='too_many_artifacts':changed['artifacts']*=11
            if alter=='empty_claims':changed['claims']=[]
            seal(changed)
            with self.assertRaisesRegex(ContractError,'schema_invalid'):self.load(changed)

    def test_materialized_fixture_and_schema_match_models(self):
        from pathlib import Path
        from bank_agent.import_adapter import ImportPackage
        from bank_agent.contracts import ActionContext, _parse
        root=Path(__file__).resolve().parents[2]
        raw=(root/'fixtures/import-v1/package.json').read_bytes()
        ctx=_parse((root/'fixtures/import-v1/context.json').read_bytes(),ActionContext)
        imported=import_evidence(raw,ctx,expected_issuer='issuer-acme',
            allowed_source_hashes=frozenset({package()['artifacts'][0]['bytes_hash']}),acl_revision='1')
        snapshot=prepare_imported(imported,title='Imported evidence review',
                                  summary='Passive fixture import; source claims require review.')
        self.assertEqual(snapshot.action_hash,'sha256:58a2d98f6f91af677f22ea15386ef308bc9119609d2873f911d9917cc02ec379')
        self.assertEqual(json.loads((root/'schemas/credit-evidence.import.v1.json').read_text()),
                         ImportPackage.model_json_schema())
