BEGIN READ ONLY;
SET LOCAL TIME ZONE 'UTC';
WITH known AS (
  SELECT a.mutation_transaction_id AS fixture_xid, (
    a.user_id=u.id AND a.security_profile_id=s.id AND s.user_id=u.id
    AND a.status='active' AND a.revoked_at IS NULL AND a.provider_type='other'
    AND a.provider_account_id IS NULL AND a.provider_user_id IS NULL AND a.email IS NULL
    AND a.revision=0 AND s.revision=0 AND s.security_generation=0
    AND u.revision=0 AND u.privacy_generation=0
    AND a.mutation_transaction_id=u.mutation_transaction_id
    AND a.mutation_transaction_id=s.mutation_transaction_id
  ) AS coherent
  FROM app.auth_provider_accounts a
  JOIN app.users u ON u.id='8a9a4b27-ce71-52f9-aa47-c45f09f71952'
  JOIN app.user_security_profiles s ON s.id='24bb1d93-a33d-5de1-aee2-0a6844186ce0'
  WHERE a.id='e8181c41-caad-5c3d-bacc-4b07ec218909'
), grants AS (
  SELECT g.id,g.token_hash,jsonb_build_object(
    'id',g.id,'target_id',g.target_id,'target_kind',g.target_kind,
    'role',g.database_login_role,'issuer',g.issuer_service,'owner',g.owner_module_id,
    'action',g.action,'purpose',g.purpose,'principal',g.principal_user_id,
    'service_principal_null',g.service_principal IS NULL,
    'runtime_pid',g.backend_pid,'runtime_xid',g.transaction_id,'mutation_xid',g.mutation_transaction_id,
    'policy',g.policy_version,'security_generation',g.security_generation,'source_generation',g.source_generation,
    'field_count',cardinality(g.allowed_fields),
    'fields_sha256',encode(sha256(convert_to(array_to_string(g.allowed_fields,chr(10)),'UTF8')),'hex'),
    'row_sha256',encode(sha256(convert_to(to_jsonb(g)::text,'UTF8')),'hex'),
    'immutable_sha256',encode(sha256(convert_to((to_jsonb(g)-ARRAY['revoked_at','mutation_transaction_id'])::text,'UTF8')),'hex'),
    'revoked_at_ms',floor(extract(epoch FROM g.revoked_at)*1000)::bigint,
    'metadata_exact',g.expires_at>g.created_at AND g.expires_at<=g.created_at+interval '125 seconds'
      AND (g.revoked_at IS NULL OR (g.revoked_at>=g.created_at AND g.revoked_at<g.expires_at))
      AND g.token_hash::text ~ '^[0-9a-f]{64}$'
  ) AS body
  FROM platform.database_action_grant g
)
SELECT jsonb_build_object(
  'fixture',(SELECT jsonb_build_object('coherent',coherent,'xid',fixture_xid) FROM known),
  'grants',(SELECT coalesce(jsonb_agg(body ORDER BY id),'[]'::jsonb) FROM grants),
  'distinct_grant_tokens',(SELECT count(DISTINCT token_hash) FROM grants),
  'restricted_clients',(SELECT count(*) FROM pg_stat_activity WHERE backend_type='client backend'
    AND usename IN ('wa_app_runtime','wa_context_issuer') AND datname=current_database())
);
COMMIT;
