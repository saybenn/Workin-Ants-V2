INSERT INTO app.privacy_requests (id,user_id,type,status,updated_at)
VALUES ('3cd855dc-1105-5cc4-b720-14bcce35d4e7'::uuid,'0c0ba942-ce1f-5fd4-aa1f-466be695de97'::uuid,'access','submitted',clock_timestamp());
WITH proof AS (
  SELECT jsonb_build_object(
    'schema','database-owner-evidence.v1', 'owner','privacy_data_erasure', 'model','PrivacyRequest',
    'primaryKey',jsonb_build_object('id',p.id), 'prior',NULL,
    'committed',jsonb_build_object('id',p.id,'userId',p.user_id,'type',p.type,'status',p.status,
      'revision',p.revision::text,'privacyGeneration',p.privacy_generation::text,
      'instructionGeneration',p.instruction_generation::text), 'decisionRef','synthetic-privacy-submitted-source-only-v1') AS body
  FROM app.privacy_requests p
  WHERE p.id='3cd855dc-1105-5cc4-b720-14bcce35d4e7'::uuid AND p.user_id='0c0ba942-ce1f-5fd4-aa1f-466be695de97'::uuid AND p.type='access' AND p.status='submitted'
    AND p.revision=0 AND p.privacy_generation=0 AND p.instruction_generation=0
    AND p.verified_at IS NULL AND p.due_at IS NULL AND p.completed_at IS NULL
    AND p.mutation_transaction_id=pg_current_xact_id()::text
)
INSERT INTO platform.runtime_command_receipt
  (id,owner_module_id,operation,subject_scope,semantic_key,fingerprint,state,source_revision,
   result_schema_id,result_schema_version,result_digest,result_body)
SELECT 'e0c519d3-6c4f-5418-a1d4-028dd5fed997'::uuid,'privacy_data_erasure','SH-049.v1','PrivacyRequest:3cd855dc-1105-5cc4-b720-14bcce35d4e7',
       'synthetic-privacy-submitted-v1-missing-proof','d259197da31662f5f28af3431e7d0e32bb268c5c6d34e30af9b2f06e06631e8f','committed',0,
       'urn:workinants:database-review:owner-evidence:v1#/$defs/PrivacyRequest','1',encode(sha256(convert_to(proof.body::text,'UTF8')),'hex'),NULL
FROM proof;
SET CONSTRAINTS ALL IMMEDIATE;
