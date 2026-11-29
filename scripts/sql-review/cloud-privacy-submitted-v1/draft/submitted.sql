INSERT INTO app.privacy_requests (id,user_id,type,status,updated_at)
VALUES ('fb195a64-1658-50c4-a4be-050d6147d7fd'::uuid,'8136b2ae-cea6-5c8d-a04e-9bd70784c943'::uuid,'access','submitted',clock_timestamp());
WITH proof AS (
  SELECT jsonb_build_object(
    'schema','database-owner-evidence.v1', 'owner','privacy_data_erasure', 'model','PrivacyRequest',
    'primaryKey',jsonb_build_object('id',p.id), 'prior',NULL,
    'committed',jsonb_build_object('id',p.id,'userId',p.user_id,'type',p.type,'status',p.status,
      'revision',p.revision::text,'privacyGeneration',p.privacy_generation::text,
      'instructionGeneration',p.instruction_generation::text), 'decisionRef','synthetic-privacy-submitted-source-only-v1') AS body
  FROM app.privacy_requests p
  WHERE p.id='fb195a64-1658-50c4-a4be-050d6147d7fd'::uuid AND p.user_id='8136b2ae-cea6-5c8d-a04e-9bd70784c943'::uuid AND p.type='access' AND p.status='submitted'
    AND p.revision=0 AND p.privacy_generation=0 AND p.instruction_generation=0
    AND p.verified_at IS NULL AND p.due_at IS NULL AND p.completed_at IS NULL
    AND p.mutation_transaction_id=pg_current_xact_id()::text
)
INSERT INTO platform.runtime_command_receipt
  (id,owner_module_id,operation,subject_scope,semantic_key,fingerprint,state,source_revision,
   result_schema_id,result_schema_version,result_digest,result_body)
SELECT '57a288c8-73bc-5010-b83a-f16395705fb8'::uuid,'privacy_data_erasure','SH-049.v1','PrivacyRequest:fb195a64-1658-50c4-a4be-050d6147d7fd',
       'synthetic-privacy-submitted-v1-submitted','17c5d37a1ba719e54e8a745bc22cc4e35ade028c2ae3656594b9c9d6d58a0f15','committed',0,
       'urn:workinants:database-review:owner-evidence:v1#/$defs/PrivacyRequest','1',encode(sha256(convert_to(proof.body::text,'UTF8')),'hex'),NULL
FROM proof;
WITH proof AS (
  SELECT jsonb_build_object(
    'schema','database-owner-evidence.v1', 'owner','privacy_data_erasure', 'model','PrivacyRequest',
    'primaryKey',jsonb_build_object('id',p.id), 'prior',NULL,
    'committed',jsonb_build_object('id',p.id,'userId',p.user_id,'type',p.type,'status',p.status,
      'revision',p.revision::text,'privacyGeneration',p.privacy_generation::text,
      'instructionGeneration',p.instruction_generation::text), 'decisionRef','synthetic-privacy-submitted-source-only-v1') AS body
  FROM app.privacy_requests p
  WHERE p.id='fb195a64-1658-50c4-a4be-050d6147d7fd'::uuid AND p.user_id='8136b2ae-cea6-5c8d-a04e-9bd70784c943'::uuid AND p.type='access' AND p.status='submitted'
    AND p.revision=0 AND p.privacy_generation=0 AND p.instruction_generation=0
    AND p.verified_at IS NULL AND p.due_at IS NULL AND p.completed_at IS NULL
    AND p.mutation_transaction_id=pg_current_xact_id()::text
)
INSERT INTO platform.owner_mutation_evidence
  (id,command_receipt_id,owner_module_id,aggregate_kind,aggregate_id,previous_revision,
   committed_revision,action,decision_ref,evidence_schema_id,evidence_schema_version,evidence_digest,evidence_body)
SELECT '0563a612-56dd-547c-adee-1fb959f07e10'::uuid,'57a288c8-73bc-5010-b83a-f16395705fb8'::uuid,'privacy_data_erasure','PrivacyRequest','fb195a64-1658-50c4-a4be-050d6147d7fd',NULL,
       0,'SH-049.v1','synthetic-privacy-submitted-source-only-v1','urn:workinants:database-review:owner-evidence:v1#/$defs/PrivacyRequest','1',encode(sha256(convert_to(proof.body::text,'UTF8')),'hex'),proof.body
FROM proof;
SET CONSTRAINTS ALL IMMEDIATE;
