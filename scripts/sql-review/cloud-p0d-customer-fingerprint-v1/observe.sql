BEGIN READ ONLY;
SET LOCAL TIME ZONE 'UTC';
WITH source_rows AS (
  SELECT mutation_transaction_id FROM platform.runtime_command_receipt
    WHERE id='ebc5b1de-0496-567d-820a-12499c92d32d'
  UNION ALL SELECT mutation_transaction_id FROM app.customer_profiles
    WHERE id='cdfa190f-3235-5c98-b217-bf27a5d03d66'
  UNION ALL SELECT mutation_transaction_id FROM app.customer_profile_lifecycle_event
    WHERE command_receipt_id='ebc5b1de-0496-567d-820a-12499c92d32d'
  UNION ALL SELECT mutation_transaction_id FROM platform.owner_mutation_evidence
    WHERE command_receipt_id='ebc5b1de-0496-567d-820a-12499c92d32d'
  UNION ALL SELECT mutation_transaction_id FROM platform.runtime_outbox_message
    WHERE command_receipt_id='ebc5b1de-0496-567d-820a-12499c92d32d'
  UNION ALL SELECT mutation_transaction_id FROM platform.runtime_effect_receipt
    WHERE command_receipt_id='ebc5b1de-0496-567d-820a-12499c92d32d'
),
grant_rows AS (
  SELECT g.id, g.token_hash, jsonb_build_object(
    'id',g.id,'target_id',g.target_id,'target_kind',g.target_kind,
    'role',g.database_login_role,'issuer',g.issuer_service,'owner',g.owner_module_id,
    'action',g.action,'purpose',g.purpose,'principal',g.principal_user_id,
    'service_principal_null',g.service_principal IS NULL,
    'pid',g.backend_pid,'xid',g.transaction_id,'issuer_xid',g.mutation_transaction_id,
    'policy',g.policy_version,'security_generation',g.security_generation,'source_generation',g.source_generation,
    'field_count',cardinality(g.allowed_fields),
    'fields_sha256',encode(sha256(convert_to(array_to_string(g.allowed_fields,chr(10)),'UTF8')),'hex'),
    'row_sha256',encode(sha256(convert_to(to_jsonb(g)::text,'UTF8')),'hex'),
    'metadata_exact',g.revoked_at IS NULL AND g.expires_at>g.created_at
      AND g.expires_at<=g.created_at+CASE WHEN g.policy_version='ctx01-source-fixture.v1'
        THEN interval '300 seconds' ELSE interval '125 seconds' END
      AND g.token_hash::text ~ '^[0-9a-f]{64}$'
  ) AS body
  FROM platform.database_action_grant g
)
SELECT jsonb_build_object(
  'receipt',(SELECT jsonb_build_object(
    'id',q.id,'fingerprint',q.fingerprint,'state',q.state,'semantic_key',q.semantic_key,
    'result_digest',q.result_digest,'mutation_xid',q.mutation_transaction_id,
    'stored_fingerprint_exact',q.result_body #>> '{value,receipt,fingerprint}'=q.fingerprint,
    'stored_digest_exact',q.result_digest=encode(sha256(convert_to(q.result_body::text,'UTF8')),'hex')
    ) FROM platform.runtime_command_receipt q WHERE q.id='ebc5b1de-0496-567d-820a-12499c92d32d'),
  'group',(SELECT jsonb_build_object('total',count(*),'distinct_xids',count(DISTINCT mutation_transaction_id),
    'xid',min(mutation_transaction_id)) FROM source_rows),
  'grant_rows',(SELECT coalesce(jsonb_agg(body ORDER BY id),'[]'::jsonb) FROM grant_rows),
  'distinct_grant_tokens',(SELECT count(DISTINCT token_hash) FROM grant_rows),
  'restricted_clients',(SELECT count(*) FROM pg_stat_activity WHERE backend_type='client backend'
    AND usename IN ('wa_app_runtime','wa_context_issuer') AND datname=current_database())
);
COMMIT;
